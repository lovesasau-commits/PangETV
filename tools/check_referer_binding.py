#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Referer 归属对照：旧版列表写法 vs 修好的写法，App 到底拿到哪个 Referer。

背景（真实 bug 的完整因果链）：

  #EXTVLCOPT:http-referrer=... 描述的是**紧随其后**的 URL。
  旧版生成器把它写在 URL **后面**，于是：
    - App 的 M3uParser（EXTINF 不清 referer，粘性）→ 频道拿到**上一个频道**的 referer
    - 实测脚本（flush 在清 referer 之前）      → 也是**上一个频道**的 referer
  两边虽然都「错一位」，但对同一条列表来说结果可能不同：
  日 Fuji TV 需要的正是 https://mov3.co/，
  旧列表里排在它前面的是 日 CGNTV Japan 的 referer（japan.cgntv.net），
  App 拿到错的 → 403；而实测脚本恰好拿到 mov3.co → 200，
  于是「实测全通、App 里播不出」。

本脚本把两种解析逻辑并排跑一遍，直接把每个频道拿到的 referer 打出来。

用法:
    python tools/check_referer_binding.py [playlist.m3u]
"""
import io
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.join(HERE, "..", "app", "src", "main", "assets", "playlist.m3u")


def parse_sticky(text):
    """旧版 App 逻辑：EXTINF 不清 referer，referer 粘到下一个频道。"""
    out = []
    ref = None
    name = ""
    group = ""
    urls = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#EXTINF:"):
            if urls:
                out.append((group, name, ref, list(urls)))
            urls = []
            name = s.rsplit(",", 1)[-1].strip()
            continue
        if s.startswith("#EXTGRP:"):
            continue
        if s.startswith("#EXTVLCOPT:"):
            kv = s[len("#EXTVLCOPT:"):]
            if kv.lower().startswith("http-referrer="):
                ref = kv.split("=", 1)[1].strip()
            continue
        if s.startswith("#"):
            continue
        urls.append(s)
    if urls:
        out.append((group, name, ref, list(urls)))
    return out


def parse_fixed(text):
    """修好的 App 逻辑：EXTINF 处 referer 归零，EXTVLCOPT 写在 URL 前面。"""
    out = []
    ref = None
    name = ""
    group = ""
    urls = []
    for raw in text.replace("\r\n", "\n").split("\n"):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#EXTINF:"):
            if urls:
                out.append((group, name, ref, list(urls)))
            urls = []
            ref = None                      # ← 新频道开始，referer 归零
            name = s.rsplit(",", 1)[-1].strip()
            continue
        if s.startswith("#EXTGRP:"):
            continue
        if s.startswith("#EXTVLCOPT:"):
            kv = s[len("#EXTVLCOPT:"):]
            if kv.lower().startswith("http-referrer="):
                ref = kv.split("=", 1)[1].strip()
            continue
        if s.startswith("#"):
            continue
        urls.append(s)
    if urls:
        out.append((group, name, ref, list(urls)))
    return out


def main():
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else DEFAULT)
    text = io.open(path, encoding="utf-8").read()
    print("列表：%s\n" % path)

    old = parse_sticky(text)
    new = parse_fixed(text)
    old_map = {n: r for _, n, r, _ in old}
    new_map = {n: r for _, n, r, _ in new}

    print("%-26s %-42s %s" % ("频道", "旧版解析逻辑拿到的 referer", "当前解析逻辑拿到的 referer"))
    print("-" * 110)
    diff = 0
    for _, name, ref, _ in new:
        o = old_map.get(name)
        if o != ref:
            diff += 1
            print("%-26s %-42s %s" % (name[:25], o or "(无)", ref or "(无)"))
    print("\n两种解析逻辑结果不一致的频道：%d 个" % diff)
    if diff:
        print("  → 也就是说：如果 App 还用旧的那套粘性解析，这 %d 个频道拿到的 Referer 都会是错的。" % diff)
        print("  → 当前列表 + 修正后的解析器，每个频道拿到的都是**自己的** referer（没有就是没有）。")
    else:
        print("✔ 当前列表里没有 Referer 归属歧义")
    return 0


if __name__ == "__main__":
    sys.exit(main())
