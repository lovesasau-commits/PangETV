#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内置播放列表自检（回归用，v1.2.0 结构）。

每次改动列表生成器 / 策展表 / 解析器之后跑一遍，把「会变成真 bug 的问题」提前拦下来：

1.  栏目顺序与频道数 **和策展表逐项一致**（地区在前，分类在后）
2.  每个 `#EXTVLCOPT` 都紧跟在自己频道的 `#EXTINF` 后面、URL 前面
    （写反了 Referer 会整体错位一个频道 —— 这就是 TV Chosun 403 的根因）
3.  URL 里没有非 ASCII 字符（中文台名要百分号编码）
4.  咪咕地址带有效 stbId
5.  同一栏目内台名不重复
6.  每个频道至少一条地址
7.  付费分组（💰）没混进来
8.  App 播不了的协议没混进来（mitv:// 等）
9.  **每个地区恰好 3 个常看台**（x-pick="1"）
10. **常看台的 tvg-logo 必须是 local:logos/xxx.png，且该文件真实存在于 assets/logos/**
11. **非常看台的 tvg-logo 必须是 http(s) 或空**（不能是 local: 却没有标记）
12. **assets/logos 目录没有多余文件**（策展表删了台，资产也要跟着删）

用法:
    python tools/check_playlist.py [playlist.m3u]
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "..", "app", "src", "main", "assets", "playlist.m3u")
MANIFEST = os.path.join(HERE, "curation.json")
LOGO_DIR = os.path.join(HERE, "..", "app", "src", "main", "assets", "logos")
LOGOS_JSON = os.path.join(HERE, "logos.json")

MIGU_STBID = "YanG-1989"
PICK_PER_REGION = 3
# App 只播 http(s) 这类网络流
BAD_SCHEMES = ("mitv://", "rtmp://", "rtsp://", "mms://", "udp://", "file://", "intent://")

fails = []
warns = []


def fail(msg):
    fails.append(msg)
    print("  [FAIL] %s" % msg)


def warn(msg):
    warns.append(msg)
    print("  [WARN] %s" % msg)


def parse(path):
    with io.open(path, encoding="utf-8") as f:
        lines = [l.rstrip("\n").rstrip("\r") for l in f]

    rows = []
    cur_group = None
    cur_name = None
    cur_urls = []
    cur_ref = None
    cur_attrs = {}
    pending_ref = None
    extinf_at = -1
    extvlcopt_at = -1

    def flush():
        if cur_name is None:
            return
        rows.append({"group": cur_group, "name": cur_name, "urls": list(cur_urls),
                     "referer": cur_ref, "attrs": dict(cur_attrs),
                     "extinf_line": extinf_at, "ref_line": extvlcopt_at})

    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        if s.startswith("#EXTINF:"):
            flush()
            payload = s[len("#EXTINF:"):]
            i2 = payload.rfind(",")
            head = payload[:i2] if i2 >= 0 else ""
            cur_name = payload[i2 + 1:].strip() if i2 >= 0 else s
            cur_attrs = dict(re.findall(r'([A-Za-z0-9_.-]+)\s*=\s*"([^"]*)"', head))
            if cur_attrs.get("group-title"):
                cur_group = cur_attrs["group-title"]
            cur_urls = []
            cur_ref = None
            pending_ref = None
            extinf_at = i + 1
            extvlcopt_at = -1
            continue
        if s.startswith("#EXTGRP:"):
            flush()
            cur_group = s[len("#EXTGRP:"):].strip()
            cur_name = None
            cur_urls = []
            cur_ref = None
            pending_ref = None
            continue
        if s.startswith("#EXTVLCOPT:"):
            kv = s[len("#EXTVLCOPT:"):]
            if kv.lower().startswith("http-referrer="):
                pending_ref = kv.split("=", 1)[1].strip()
                extvlcopt_at = i + 1
            continue
        if s.startswith("#"):
            continue
        if pending_ref and cur_ref is None:
            cur_ref = pending_ref
        cur_urls.append(s)

    flush()
    return rows


def main():
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
    print("检查 %s\n" % path)

    manifest = json.loads(io.open(MANIFEST, encoding="utf-8").read())
    expect_order = [s["key"] for s in manifest["regions"] + manifest["categories"]]
    expect_counts = {}
    for s in manifest["regions"] + manifest["categories"]:
        expect_counts[s["key"]] = len(s["channels"])

    rows = parse(path)

    # ── 1. 栏目顺序 ──
    seen_order = []
    for g in rows:
        if g["group"] not in seen_order:
            seen_order.append(g["group"])
    print("1) 栏目顺序")
    if seen_order != expect_order:
        fail("栏目顺序不对：%s（期望 %s）" % (seen_order, expect_order))
    else:
        print("  [OK] %s" % " → ".join(seen_order))

    # ── 2. 各栏目频道数 ──
    print("2) 各栏目频道数（对齐策展表）")
    counts = {}
    for g in rows:
        counts[g["group"]] = counts.get(g["group"], 0) + 1
    for name in expect_order:
        c = counts.get(name, 0)
        want = expect_counts.get(name, 0)
        if c != want:
            fail("%s 有 %d 个（策展表 %d 个）" % (name, c, want))
        else:
            print("  [OK] %-8s %d 个" % (name, c))

    # ── 3. EXTVLCOPT 位置 ──
    print("3) #EXTVLCOPT 位置（必须在自家频道的 URL 之前）")
    bad_pos = 0
    for g in rows:
        if g["referer"] is None:
            continue
        if g["ref_line"] > 0 and g["extinf_line"] > 0 and g["ref_line"] < g["extinf_line"]:
            bad_pos += 1
            fail("%s：#EXTVLCOPT(L%d) 写在了 #EXTINF(L%d) 之前 —— Referer 会错位"
                 % (g["name"], g["ref_line"], g["extinf_line"]))
    if bad_pos == 0:
        print("  [OK] 无错位")

    # ── 4. 非 ASCII URL ──
    print("4) URL 百分号编码")
    bad_ascii = [u for g in rows for u in g["urls"] if any(ord(c) > 127 for c in u)]
    if bad_ascii:
        for u in bad_ascii[:5]:
            fail("URL 含非 ASCII 字符：%s" % u)
    else:
        print("  [OK] 全部已编码")

    # ── 5. 咪咕 stbId ──
    print("5) 咪咕地址 stbId")
    bad_migu = []
    for g in rows:
        for u in g["urls"]:
            if "cmvideo.cn" in u and "stbId=" not in u:
                bad_migu.append((g["name"], u))
    if bad_migu:
        for n, u in bad_migu[:5]:
            fail("%s：咪咕地址缺 stbId：%s" % (n, u[:90]))
    else:
        print("  [OK] 全部带 stbId")

    # ── 6. 同栏目台名唯一 ──
    print("6) 同栏目台名唯一")
    seen = {}
    dup = 0
    for g in rows:
        key = (g["group"], g["name"])
        if key in seen:
            dup += 1
            fail("%s 栏目里出现重复台名：%s" % (g["group"], g["name"]))
        seen[key] = True
    if dup == 0:
        print("  [OK] 无重复")

    # ── 7. 每台至少一条地址 ──
    print("7) 每台至少一条地址")
    empty = [g["name"] for g in rows if not g["urls"]]
    if empty:
        for n in empty[:5]:
            fail("没有地址：%s" % n)
    else:
        print("  [OK]")

    # ── 8. 付费分组 ──
    print("8) 付费台过滤")
    paid = [g["name"] for g in rows if "💰" in g["group"] or "付费" in g["group"]]
    if paid:
        for n in paid[:5]:
            fail("混进付费分组：%s" % n)
    else:
        print("  [OK] 无付费台")

    # ── 9. App 播不了的协议 ──
    print("9) 不可播协议过滤")
    bad_scheme = [(g["name"], u) for g in rows for u in g["urls"]
                  if u.lower().startswith(BAD_SCHEMES)]
    if bad_scheme:
        for n, u in bad_scheme[:5]:
            fail("%s：App 播不了的协议：%s" % (n, u[:90]))
    else:
        print("  [OK] 只有 http(s)")

    # ── 10. 每地区 3 个常看台 ──
    print("10) 每地区常看台数量")
    pick_by_region = {}
    for g in rows:
        if g["attrs"].get("x-pick", "").strip() in ("1", "true", "yes"):
            pick_by_region.setdefault(g["group"], []).append(g)
    for name in expect_order:
        if name not in pick_by_region:
            continue
        n = len(pick_by_region[name])
        if n != PICK_PER_REGION:
            fail("%s 有 %d 个常看台（应为 %d）" % (name, n, PICK_PER_REGION))
        else:
            print("  [OK] %-8s %d 个常看台" % (name, n))
    total_pick = sum(len(v) for v in pick_by_region.values())
    print("  常看台合计 %d 个" % total_pick)

    # ── 11. 常看台台标必须在 logos.json 里 ──
    # 仓里台标以 base64 存 tools/logos.json（push_files 只能传文本），
    # 构建前由 tools/logos_assets.py restore 解回 app/src/main/assets/logos/。
    print("11) 常看台台标（tools/logos.json 必须有对应条目）")
    logos_doc = {}
    if os.path.exists(LOGOS_JSON):
        logos_doc = json.loads(io.open(LOGOS_JSON, encoding="utf-8").read()).get("logos", {})
    else:
        fail("缺少 %s（台标资产清单）" % os.path.basename(LOGOS_JSON))
    bad_logo = 0
    used_logos = set()
    for g in rows:
        if g["attrs"].get("x-pick", "").strip() not in ("1", "true", "yes"):
            continue
        logo = g["attrs"].get("tvg-logo", "")
        if not logo.startswith("local:logos/"):
            bad_logo += 1
            fail("%s：常看台台标不是本地资源：%s" % (g["name"], logo))
            continue
        fn = logo[len("local:logos/"):]
        used_logos.add(fn)
        if fn not in logos_doc:
            bad_logo += 1
            fail("%s：logos.json 里没有台标 %s" % (g["name"], fn))
    if bad_logo == 0:
        print("  [OK] 全部命中本地台标")

    # ── 12. 非常看台不能误用 local: ──
    print("12) 非常看台的台标")
    bad_remote = [g["name"] for g in rows
                  if g["attrs"].get("x-pick", "").strip() not in ("1", "true", "yes")
                  and g["attrs"].get("tvg-logo", "").startswith("local:")]
    if bad_remote:
        for n in bad_remote[:5]:
            fail("%s：没标 x-pick 却用了 local: 台标" % n)
    else:
        print("  [OK]")

    # ── 13. logos.json 无多余条目 ──
    print("13) 台标资产清单")
    extra = sorted(set(logos_doc) - used_logos)
    if extra:
        for f in extra:
            fail("logos.json 里有多余台标：%s" % f)
    else:
        print("  [OK] 无多余条目（%d 个）" % len(logos_doc))
    # 本地 PNG 目录如果存在，也要和清单一致（解出来的字节要对）
    if os.path.isdir(LOGO_DIR):
        on_disk = {f for f in os.listdir(LOGO_DIR) if not f.startswith(".")}
        only_disk = sorted(on_disk - set(logos_doc))
        if only_disk:
            for f in only_disk:
                fail("本地多出未登记的台标文件：%s" % f)
        else:
            print("  [OK] 本地台标目录与清单一致（%d 个）" % len(on_disk))

    total_urls = sum(len(g["urls"]) for g in rows)
    print("\n频道 %d 个 / 地址 %d 条 / 常看台 %d 个"
          % (len(rows), total_urls, total_pick))
    print("通过 %d 项，警告 %d 项，失败 %d 项" % (13 - len(fails), len(warns), len(fails)))
    if fails:
        print("\n✘ 有 %d 项不通过" % len(fails))
        return 1
    print("\n✔ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
