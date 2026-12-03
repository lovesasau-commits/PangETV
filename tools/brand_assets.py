#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""品牌标出图：给文档 / 交付用的 PNG 与展示图。

产出：
  PangETV/brand_logo.png        512×512 透明底品牌标（仓里，README 引用）
  _preview/brand_showcase.png   展示图：桌面图标 / 首页品牌区 / 电视横幅

用法:
    python _tools/brand_assets.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vector_preview as vp  # noqa: E402

PROJECT = vp.PROJECT
BRAND = os.path.join(PROJECT, "app", "src", "main", "res", "drawable", "brand_logo.xml")
BANNER = os.path.join(PROJECT, "app", "src", "main", "res", "drawable", "app_banner.xml")
OUT = vp.OUT


def main():
    vw, vh, parts = vp.parse_vector(BRAND)

    # 1) 仓里的品牌标 **SVG**（文本，GitHub push_files 能推；README 直接引用）
    repo_svg = os.path.join(PROJECT, "brand_logo.svg")
    svg = vp.to_svg(vw, vh, parts, size=512)
    with io.open(repo_svg, "w", encoding="utf-8", newline="\n") as f:
        f.write(svg + "\n")
    print("品牌标 SVG : %s (%d 字节)" % (repo_svg, os.path.getsize(repo_svg)))

    # 2) 交付用的 PNG（透明底，放预览目录，**不进仓**：二进制推不上 GitHub）
    repo_png = os.path.join(OUT, "brand_logo.png")
    svg = vp.to_svg(vw, vh, parts, size=vp.big_size(512))
    if vp.render(svg, repo_png, 512, bg_transparent=True):
        print("品牌标 PNG : %s (%d 字节)" % (repo_png, os.path.getsize(repo_png)))

    # 2) 展示图：桌面图标（圆角深底）+ 首页品牌区（深底小标）+ 电视横幅
    from PIL import Image

    tiles = []

    icon_png = os.path.join(OUT, "_showcase_icon.png")
    svg = vp.to_svg(vw, vh, parts, bg="#0E1116", radius=0.22, size=vp.big_size(256))
    vp.render(svg, icon_png, 256, bg_transparent=True)
    tiles.append(Image.open(icon_png).convert("RGBA"))

    home_png = os.path.join(OUT, "_showcase_home.png")
    svg = vp.to_svg(vw, vh, parts, bg="#0A0D12", size=vp.big_size(128))
    vp.render(svg, home_png, 128, bg_transparent=False)
    tiles.append(Image.open(home_png).convert("RGBA"))

    bw, bh, bparts = vp.parse_vector(BANNER)
    banner_png = os.path.join(OUT, "_showcase_banner.png")
    svg = vp.to_svg(bw, bh, bparts, size=vp.big_size(640))
    vp.render(svg, banner_png, 640, bg_transparent=False)
    banner = Image.open(banner_png).convert("RGB")
    # 横幅是 320×180，按 2 倍渲染后裁出中间那条
    top = (banner.height - 360) // 2
    banner = banner.crop((0, top, 640, top + 360))
    banner = banner.resize((640, 180), Image.LANCZOS)

    pad = 24
    canvas = Image.new("RGB", (640 + pad * 2, 256 + 180 + pad * 3), (18, 22, 28))
    canvas.paste(tiles[0], (pad, pad), tiles[0])
    canvas.paste(tiles[1], (pad + 256 + 24, pad), tiles[1])
    canvas.paste(banner, (pad, pad + 256 + 24))
    out = os.path.join(OUT, "brand_showcase.png")
    canvas.save(out)
    print("展示图     : %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
