#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""台标瘦身：把 assets/logos/*.png 缩到可显示尺寸内并重新压缩。

**为什么需要它**：台标只在首页「常看频道」里以 58dp 的按钮显示，
上游给的原图动辄 3000×2000，整包 assets/logos/ 有 527 KB；
base64 进 tools/logos.json 后变成 723 KB，单文件直接超了
GitHub 连接器 `push_files` 的请求体上限，推不上去。

**做法**（只降像素密度，不改构图）：
1. 长边超过 MAX_DIM 的按 LANCZOS 等比缩放到 MAX_DIM
2. 依次尝试「原样 optimize」→「RGBA optimize」→「256 色量化」三种编码，取最小
3. 缩放后重新打开校验，确认不是坏图

幂等：已经是缩放过的图再跑一次不会变大（没有更小的编码就保留原文件）。

用法:
    python tools/slim_logos.py             # 瘦身 + 写 evidence/logo_slim.csv
    python tools/slim_logos.py --max 320  # 指定长边上限
"""
import csv
import io
import os
import sys

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
LOGO_DIR = os.path.join(PROJECT, "app", "src", "main", "assets", "logos")
EVIDENCE = os.path.join(PROJECT, "evidence")
REPORT = os.path.join(EVIDENCE, "logo_slim.csv")
BASELINE = os.path.join(EVIDENCE, "logo_slim_baseline.csv")
MAX_DIM = 320


def load_baseline():
    """读上游原图的基线清单（首次体检记录），用于「原图 → 现状」对照。"""
    if not os.path.exists(BASELINE):
        return {}
    base = {}
    with io.open(BASELINE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        try:
            base[r["file"]] = (int(r["orig_bytes"]), r["orig_size"])
        except (KeyError, TypeError, ValueError):
            continue
    return base


def fit(im, max_dim):
    w, h = im.size
    if max(w, h) <= max_dim:
        return im
    scale = max_dim / float(max(w, h))
    nw = max(1, int(round(w * scale)))
    nh = max(1, int(round(h * scale)))
    return im.resize((nw, nh), Image.LANCZOS)


def encode_candidates(im):
    """产出几种编码的候选字节。"""
    out = []

    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True, compress_level=9)
    out.append(("optimize", buf.getvalue()))

    rgba = im.convert("RGBA")
    buf = io.BytesIO()
    rgba.save(buf, format="PNG", optimize=True, compress_level=9)
    out.append(("rgba-optimize", buf.getvalue()))

    try:
        q = rgba.quantize(colors=256, method=Image.Quantize.FASTOCTREE)
        buf = io.BytesIO()
        q.save(buf, format="PNG", optimize=True, compress_level=9)
        out.append(("quant256", buf.getvalue()))
    except Exception as exc:  # 个别图可能不支持量化
        print("  量化跳过：%s" % exc)

    return out


def valid(data):
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        return im.size[0] > 0 and im.size[1] > 0
    except Exception:
        return False


def main():
    global MAX_DIM
    if "--max" in sys.argv:
        MAX_DIM = int(sys.argv[sys.argv.index("--max") + 1])
    if not os.path.isdir(LOGO_DIR):
        print("台标目录不存在：%s" % LOGO_DIR)
        return 1

    rows = []
    before_total = 0
    after_total = 0
    changed = 0
    for name in sorted(os.listdir(LOGO_DIR)):
        full = os.path.join(LOGO_DIR, name)
        if not os.path.isfile(full) or name.startswith("."):
            continue
        with open(full, "rb") as f:
            raw = f.read()
        before_total += len(raw)

        im = Image.open(io.BytesIO(raw))
        osize = im.size
        small = fit(im, MAX_DIM)
        best_mode, best = min(encode_candidates(small), key=lambda c: len(c[1]))
        if not valid(best):
            print("  %s 编码全部损坏，保留原图" % name)
            best, best_mode = raw, "keep-original"
        if len(best) >= len(raw) and osize == small.size:
            best, best_mode = raw, "keep-original"
        if best != raw:
            changed += 1

        with open(full, "wb") as f:
            f.write(best)
        after_total += len(best)

        chk = Image.open(full)
        chk.load()
        assert chk.size == small.size, "%s 尺寸异常" % name

        rows.append([name, len(raw), best_mode, "%dx%d" % osize,
                     "%dx%d" % chk.size, len(best)])
        print("%-22s %8d -> %7d B  %-14s %s -> %s" % (
            name, len(raw), len(best), best_mode, "%dx%d" % osize, "%dx%d" % chk.size))

    print("\n合计 %d -> %d 字节（%.1f -> %.1f KB，-%.0f%%）" % (
        before_total, after_total, before_total / 1024.0, after_total / 1024.0,
        100.0 * (1 - after_total / float(before_total))))
    if not changed:
        print("无文件变化")

    # 报告固定按「上游原图基线 → 当前文件」出，不随重跑漂移
    baseline = load_baseline()
    os.makedirs(EVIDENCE, exist_ok=True)
    cur = {r[0]: r for r in rows}
    base_bytes = 0
    base_total = 0
    out_rows = []
    for name in sorted(baseline):
        b_bytes, b_size = baseline[name]
        base_bytes += b_bytes
        base_total += b_bytes
        row = cur.get(name)
        if row:
            out_rows.append([name, b_bytes, b_size, row[3], row[5], row[4]])
        else:
            out_rows.append([name, b_bytes, b_size, "?", "?", "缺文件"])
    with io.open(REPORT, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "upstream_bytes", "upstream_size",
                    "new_size", "new_bytes", "mode"])
        w.writerows(out_rows)
        w.writerow(["TOTAL", base_total, "", "",
                    sum(r[4] for r in out_rows if isinstance(r[4], int)), ""])
    print("报告：%s（基线 %s）" % (REPORT, os.path.basename(BASELINE)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
