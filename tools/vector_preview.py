#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""VectorDrawable → SVG → PNG 预览 / 出图。

**为什么需要它**：品牌标是手写的 VectorDrawable，不渲染出来根本没法判断
"简洁不简洁、32px 下认不认得出"。这台机器没有 SVG 渲染库，但装了 Chrome，
所以用无头 Chrome 截图来渲染——零安装、SVG 语义完全一致。

用法:
    python _tools/vector_preview.py preview <矢量xml> [输出png] [尺寸]
    python _tools/vector_preview.py legacy   <矢量xml>        # 出 5 档 mipmap 图标
    python _tools/vector_preview.py sheet    <矢量xml>        # 出多尺寸对照图
"""
import os
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _find_project():
    """向上找带 app/src/main/res 的目录，脚本放 _tools/ 或 PangETV/tools/ 都能跑。"""
    cur = HERE
    for _ in range(4):
        if os.path.isdir(os.path.join(cur, "app", "src", "main", "res")):
            return cur
        cur = os.path.dirname(cur)
    return os.path.join(ROOT, "PangETV")


PROJECT = _find_project()
OUT = os.path.join(os.path.dirname(PROJECT), "_preview")

CHROME_CANDIDATES = [
    os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]

NAMED = {
    "black": "#000000", "white": "#FFFFFF", "red": "#FF0000", "green": "#008000",
    "blue": "#0000FF", "yellow": "#FFFF00", "cyan": "#00FFFF", "magenta": "#FF00FF",
    "transparent": "none", "none": "none",
}


def chrome():
    for p in CHROME_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def parse_color(v, alpha=None):
    """Android 颜色 → (hex, opacity)。"""
    if not v:
        return "none", 0
    v = v.strip()
    if v.startswith("@"):
        return "none", 0
    low = v.lower()
    if low in NAMED:
        return NAMED[low], (1.0 if alpha is None else alpha)
    if v.startswith("#"):
        h = v[1:]
        if len(h) == 3:
            r, g, b = (int(c * 2, 16) for c in h)
            a = 255
        elif len(h) == 4:  # ARGB
            a, r, g, b = (int(c * 2, 16) for c in h)
        elif len(h) == 6:
            a, r, g, b = (255, int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        elif len(h) == 8:  # AARRGGBB
            a = int(h[0:2], 16)
            r, g, b = int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16)
        else:
            return "none", 0
        op = a / 255.0
        if alpha is not None:
            op *= alpha
        return "#%02X%02X%02X" % (r, g, b), op
    return "none", 0


ANDROID_NS = "http://schemas.android.com/apk/res/android"


def attr(el, name, default=None):
    """取 android: 命名空间属性。

    ElementTree 会把 `android:pathData` 解析成
    `{http://schemas.android.com/apk/res/android}pathData`，
    直接 el.get("android:pathData") 取不到，必须按 URI 形式取。
    """
    v = el.get("{%s}%s" % (ANDROID_NS, name))
    if v is None:
        v = el.get("android:" + name)
    return default if v is None else v


def parse_vector(path):
    """读 VectorDrawable，返回 (width, height, [svg 子元素])."""
    tree = ET.parse(path)
    root = tree.getroot()
    vw = float(attr(root, "viewportWidth", "108"))
    vh = float(attr(root, "viewportHeight", "108"))
    parts = []

    def walk(node, tf):
        for el in node:
            tag = el.tag.split("}")[-1]
            if tag == "group":
                ntf = dict(tf)
                ntf["translate"] = (
                    tf.get("translate", (0, 0))[0] + float(attr(el, "translateX", 0)),
                    tf.get("translate", (0, 0))[1] + float(attr(el, "translateY", 0)),
                )
                # scaleX / scaleY 是**分轴**缩放，不是相乘
                ntf["scaleX"] = tf.get("scaleX", 1.0) * float(attr(el, "scaleX", 1))
                ntf["scaleY"] = tf.get("scaleY", 1.0) * float(attr(el, "scaleY", 1))
                ntf["rotate"] = tf.get("rotate", 0.0) + float(attr(el, "rotation", 0))
                ntf["pivot"] = (float(attr(el, "pivotX", 0)), float(attr(el, "pivotY", 0)))
                walk(el, ntf)
            elif tag == "path":
                d = attr(el, "pathData", "")
                if not d.strip():
                    continue
                fill, fa = parse_color(attr(el, "fillColor"), attr(el, "fillAlpha"))
                stroke, sa = parse_color(attr(el, "strokeColor"), attr(el, "strokeAlpha"))
                sw = attr(el, "strokeWidth")
                attrs = []
                if fill != "none" and fa > 0:
                    attrs.append('fill="%s"' % fill)
                    if fa < 1:
                        attrs.append('fill-opacity="%.3f"' % fa)
                else:
                    attrs.append('fill="none"')
                if stroke != "none" and sa > 0 and sw:
                    attrs.append('stroke="%s"' % stroke)
                    attrs.append('stroke-width="%s"' % sw)
                    attrs.append('stroke-linecap="%s"' % attr(el, "strokeLineCap", "butt"))
                    attrs.append('stroke-linejoin="%s"' % attr(el, "strokeLineJoin", "miter"))
                    if sa < 1:
                        attrs.append('stroke-opacity="%.3f"' % sa)
                # SVG 只允许一个 transform 属性：必须合成一个
                # 顺序 translate → scale，等价 Android 的 p' = s*p + t（pivot 默认 0,0）
                tf_ops = []
                if tf.get("translate") != (0, 0):
                    tf_ops.append('translate(%g %g)' % tf["translate"])
                if tf.get("scaleX", 1.0) != 1.0 or tf.get("scaleY", 1.0) != 1.0:
                    tf_ops.append('scale(%g %g)' % (tf.get("scaleX", 1.0), tf.get("scaleY", 1.0)))
                if tf.get("rotate"):
                    px, py = tf.get("pivot", (0, 0))
                    tf_ops.append('rotate(%g %g %g)' % (tf["rotate"], px, py))
                xf = (' transform="%s"' % " ".join(tf_ops)) if tf_ops else ""
                parts.append('<path %s %s d="%s"/>' % (" ".join(attrs), xf, d))
            elif tag in ("clip-path", "mask"):
                continue

    walk(root, {"translate": (0, 0), "scale": 1.0, "rotate": 0.0, "pivot": (0, 0)})
    return vw, vh, parts


def to_svg(vw, vh, parts, bg=None, pad=0.0, size=None, radius=None):
    """size 不为 None 时，把 SVG 的显示尺寸设成 size（viewBox 不变 → 整体缩放）。

    bg   : 底色（#RRGGBB）；None = 透明
    radius: 底板圆角半径（占画布比例，如 0.22）；None = 直角
    """
    w = vw + pad * 2
    h = vh + pad * 2
    disp_w = size if size else w
    disp_h = size if size else h
    style = ""
    if bg:
        if radius:
            r = w * radius
            style = ('<rect x="%g" y="%g" width="%g" height="%g" rx="%g" ry="%g" fill="%s"/>'
                     % (pad, pad, vw, vh, r, r, bg))
        else:
            style = '<rect x="%g" y="%g" width="%g" height="%g" fill="%s"/>' % (
                pad, pad, vw, vh, bg)
    inner = []
    for p in parts:
        if pad:
            p = p.replace('<path ', '<path transform="translate(%g %g)" ' % (pad, pad), 1)
        inner.append(p)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%g" height="%g" '
            'viewBox="0 0 %g %g">%s%s</svg>' % (disp_w, disp_h, w, h, style, "".join(inner)))


def big_size(size):
    """统一的渲染大图尺寸：Chrome 对小窗口有最小尺寸限制，统一大图渲染再降采样。"""
    return max(512, size * 2)


def render(svg_text, out_png, size, bg_transparent=True):
    """渲染成 out_png（精确 size×size）。

    Chrome 对小窗口有最小尺寸限制（--window-size=96 会渲出白图），
    所以**统一按大图渲染再降采样**，既躲开限制又更锐。
    """
    os.makedirs(OUT, exist_ok=True)
    stem = os.path.splitext(os.path.basename(out_png))[0]
    svg_path = os.path.join(OUT, "_tmp_render_%s.svg" % stem)
    big = big_size(size)
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg_text)
    profile = os.path.join(OUT, "_chrome_profile")
    cmd = [
        chrome(),
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        "--user-data-dir=%s" % profile,
        "--default-background-color=%s" % ("00000000" if bg_transparent else "FFFFFFFF"),
        "--screenshot=%s" % out_png,
        "--window-size=%d,%d" % (big, big),
        "file:///" + svg_path.replace("\\", "/"),
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not os.path.exists(out_png):
        cmd[1] = "--headless"
        p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not os.path.exists(out_png):
        print("渲染失败：", (p.stdout or "")[:400], (p.stderr or "")[:400])
        return False
    if big != size:
        from PIL import Image
        im = Image.open(out_png).convert("RGBA").resize((size, size), Image.LANCZOS)
        im.save(out_png)
    return True


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    mode = sys.argv[1]
    src = sys.argv[2]
    if not chrome():
        print("找不到 Chrome，无法渲染")
        return 1
    vw, vh, parts = parse_vector(src)
    print("矢量: %s  viewport %gx%g  路径 %d 条" % (os.path.basename(src), vw, vh, len(parts)))

    if mode == "preview":
        out = sys.argv[3] if len(sys.argv) > 3 else os.path.join(OUT, "preview.png")
        size = int(sys.argv[4]) if len(sys.argv) > 4 else 432
        # 深色底（模拟 App 首页背景），看真实观感
        svg = to_svg(vw, vh, parts, bg="#0A0D12", size=big_size(size))
        render(svg, out, size, bg_transparent=False)
        print("预览: %s (%dpx)" % (out, size))
        return 0

    if mode == "sheet":
        # 多尺寸对照：512 / 192 / 96 / 48 / 32，检查小尺寸还认不认得出
        sizes = [512, 192, 96, 48, 32]
        cells = []
        for s in sizes:
            cells.append((s, os.path.join(OUT, "_cell_%d.png" % s)))
        for s, p in cells:
            svg = to_svg(vw, vh, parts, bg="#0A0D12", size=big_size(s))
            render(svg, p, s, bg_transparent=False)
        print("对照图: %s" % ", ".join("%dpx" % s for s, _ in cells))
        print("目录: %s" % OUT)
        return 0

    if mode == "legacy":
        # 旧版图标（API 21–25）现在是矢量 res/mipmap/ic_launcher.xml；
        # 这个模式只出**预览图**到 _preview/，不写进 res/（二进制推不上 GitHub）
        densities = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
        for d, size in densities.items():
            svg = to_svg(vw, vh, parts, bg="#0E1116", radius=0.22, size=big_size(size))
            out = os.path.join(OUT, "ic_launcher_%s_%d.png" % (d, size))
            ok = render(svg, out, size, bg_transparent=True)
            print("  %-8s %3dpx  %s" % (d, size, "OK" if ok else "失败"))
        return 0

    print("未知模式：%s" % mode)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
