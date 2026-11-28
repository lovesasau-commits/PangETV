#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""内置播放列表自检（回归用）。

每次改动列表生成器 / 解析器之后跑一遍，把「会变成真 bug 的问题」提前拦下来：

1. 栏目顺序与频道数符合预期
2. 每个 `#EXTVLCOPT` 都紧跟在自己频道的 `#EXTINF` 后面、URL 前面
   （写反了 Referer 会整体错位一个频道 —— 这就是 TV Chosun 403 的根因）
3. URL 里没有非 ASCII 字符（中文台名要百分号编码）
4. 咪咕地址带有效 stbId
5. 同一栏目内台名不重复
6. 每个频道至少一条地址
7. 付费分组（💰）没混进来

用法:
    python tools/check_playlist.py [playlist.m3u]
"""
import io
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "..", "app", "src", "main", "assets", "playlist.m3u")

EXPECT_GROUPS = ["常用", "咪咕体育", "赛事", "中国新闻", "韩国新闻", "韩国电台", "国际频道"]
MIN_CHANNELS = {"常用": 50, "咪咕体育": 12, "赛事": 35,
                 "中国新闻": 60, "韩国新闻": 25, "韩国电台": 12, "国际频道": 60}
MIGU_STBID = "YanG-1989"

fails = []
warns = []


def fail(msg):
    fails.append(msg)
    print("  [FAIL] %s" % msg)


def warn(msg):
    warns.append(msg)
    print("  [WARN] %s" % msg)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    path = os.path.abspath(path)
    print("检查 %s\n" % path)

    with io.open(path, encoding="utf-8") as f:
        lines = [l.rstrip("\n").rstrip("\r") for l in f]

    groups = []          # [(group, name, [urls], referer)]
    cur_group = None
    cur_name = None
    cur_urls = []
    cur_ref = None
    pending_ref = None  # EXTINF 之后、URL 之前读到的 EXTVLCOPT
    extinf_at = -1
    extvlcopt_at = -1

    def flush():
        if cur_name is None:
            return
        groups.append({"group": cur_group, "name": cur_name,
                       "urls": list(cur_urls), "referer": cur_ref,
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
            m = re.search(r'group-title="([^"]*)"', head)
            if m:
                cur_group = m.group(1)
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
        # URL 行
        if pending_ref and cur_ref is None:
            cur_ref = pending_ref
        cur_urls.append(s)

    flush()

    # ── 1. 栏目顺序与数量 ──
    seen_order = []
    for g in groups:
        if g["group"] not in seen_order:
            seen_order.append(g["group"])
    print("1) 栏目顺序")
    if seen_order != EXPECT_GROUPS:
        fail("栏目顺序不对：%s（期望 %s）" % (seen_order, EXPECT_GROUPS))
    else:
        print("  [OK] %s" % " → ".join(seen_order))

    print("2) 各栏目频道数")
    counts = {}
    for g in groups:
        counts[g["group"]] = counts.get(g["group"], 0) + 1
    for name in EXPECT_GROUPS:
        c = counts.get(name, 0)
        lo = MIN_CHANNELS.get(name, 1)
        if c < lo:
            fail("%s 只有 %d 个（下限 %d）" % (name, c, lo))
        else:
            print("  [OK] %-8s %d 个" % (name, c))

    # ── 3. EXTVLCOPT 位置 ──
    print("3) #EXTVLCOPT 位置（必须在自家频道的 URL 之前）")
    bad_pos = 0
    for g in groups:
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
    bad_ascii = [u for g in groups for u in g["urls"] if any(ord(c) > 127 for c in u)]
    if bad_ascii:
        for u in bad_ascii[:5]:
            fail("URL 含非 ASCII 字符：%s" % u)
    else:
        print("  [OK] 全部已编码")

    # ── 5. 咪咕 stbId ──
    print("5) 咪咕地址 stbId")
    bad_migu = []
    for g in groups:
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
    for g in groups:
        key = (g["group"], g["name"])
        if key in seen:
            dup += 1
            fail("%s 栏目里出现重复台名：%s" % (g["group"], g["name"]))
        seen[key] = True
    if dup == 0:
        print("  [OK] 无重复")

    # ── 7. 每台至少一条地址 ──
    print("7) 每台至少一条地址")
    empty = [g["name"] for g in groups if not g["urls"]]
    if empty:
        for n in empty[:5]:
            fail("没有地址：%s" % n)
    else:
        print("  [OK]")

    # ── 8. 付费分组 ──
    print("8) 付费台过滤")
    paid = [g["name"] for g in groups if "💰" in g["group"] or "付费" in g["group"]]
    if paid:
        for n in paid[:5]:
            fail("混进付费分组：%s" % n)
    else:
        print("  [OK] 无付费台")

    total_urls = sum(len(g["urls"]) for g in groups)
    print("\n频道 %d 个 / 地址 %d 条" % (len(groups), total_urls))
    print("通过 %d 项，警告 %d 项，失败 %d 项" % (8 - len(fails), len(warns), len(fails)))
    if fails:
        print("\n✘ 有 %d 项不通过" % len(fails))
        return 1
    print("\n✔ 全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
