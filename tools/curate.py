#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""策展层：把上游候选清单收敛成最终内置列表。

分工：
  build_playlist.py  →  从上游抓候选、剔死台、镜像前置（老规矩，已实测验证）
  curate.py          →  按 tools/curation.json 的策展表挑台、分地区、改中文名、打常看标记

输出格式的变化（v1.2.0）：
  - group-title 变成**地区**（中国 / 韩国 / 日本 / 美国 / 法国 / 德国 / 英国 / 澳大利亚）
    或**分类**（咪咕体育 / 赛事 / 韩国电台），首页按地区铺「常看频道」
  - 台名换成策展表里的中文名
  - 带 x-pick="1" 的是首页「常看频道」专区要用的（每个地区 3 个）
  - 常看频道的台标用打进 APK 的本地图（tvg-logo="local:logos/xxx.png"），
    其它台仍用上游的远程台标

用法:
    python tools/curate.py --in <候选.m3u> --out <最终.m3u>
"""
import argparse
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))


def parse(path):
    """解析 M3U → [(group, name, attrs, urls, referer)]"""
    out = []
    group = ""
    name = ""
    attrs = {}
    urls = []
    referer = None

    def flush():
        if urls:
            out.append({"group": group, "name": name, "attrs": dict(attrs),
                        "urls": list(urls), "referer": referer})

    for raw in io.open(path, encoding="utf-8", errors="replace"):
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#EXTINF:"):
            flush()
            p = s[len("#EXTINF:"):]
            i = p.rfind(",")
            head = p[:i] if i >= 0 else ""
            name = p[i + 1:].strip() if i >= 0 else s
            attrs = {k.lower(): v for k, v in
                     __import__("re").findall(r'([A-Za-z0-9_.-]+)\s*=\s*"([^"]*)"', head)}
            if attrs.get("group-title"):
                group = attrs["group-title"]
            urls = []
            referer = None
        elif s.startswith("#EXTGRP:"):
            flush()
            group = s[len("#EXTGRP:"):].strip()
            urls = []
            referer = None
        elif s.startswith("#EXTVLCOPT:"):
            kv = s[len("#EXTVLCOPT:"):]
            if kv.lower().startswith("http-referrer="):
                referer = kv.split("=", 1)[1].strip()
        elif s.startswith("#"):
            pass
        else:
            urls.append(s)
    flush()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", default=os.path.join(
        HERE, "..", "app", "src", "main", "assets", "playlist.m3u"))
    ap.add_argument("--out", dest="dst", default=os.path.join(
        HERE, "..", "app", "src", "main", "assets", "playlist.m3u"))
    ap.add_argument("--manifest", default=os.path.join(HERE, "curation.json"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    manifest = json.load(io.open(args.manifest, encoding="utf-8"))
    pool = {c["name"]: c for c in parse(args.src)}

    sections = manifest["regions"] + manifest["categories"]
    missing, picks, total = [], 0, 0
    rows = []
    for sec in sections:
        gname = sec["key"]
        gitems = []
        for item in sec["channels"]:
            ch = pool.get(item["id"])
            if not ch:
                missing.append((gname, item["id"]))
                continue
            attrs = {
                "tvg-id": ch["attrs"].get("tvg-id", ""),
                "tvg-logo": "",
                "group-title": gname,
            }
            if item.get("pick"):
                attrs["x-pick"] = "1"
                attrs["tvg-logo"] = "local:logos/%s" % item["logo"]
                picks += 1
            else:
                attrs["tvg-logo"] = ch["attrs"].get("tvg-logo", "")
            gitems.append({"attrs": attrs, "name": item.get("cn") or item["id"],
                           "urls": ch["urls"], "referer": ch["referer"],
                           "source": item["id"]})
        total += len(gitems)
        rows.append((gname, gitems))

    print("策展后：%d 个频道（其中常看 %d 个）" % (total, picks))
    for g, items in rows:
        print("  %-8s %d 个" % (g, len(items)))
    if missing:
        print("\n!! 策展表里有 %d 个台在上游候选里找不到：" % len(missing))
        for g, i in missing:
            print("   [%s] %s" % (g, i))
    if args.dry_run:
        return 1 if missing else 0

    lines = ["#EXTM3U x-tvg-url=\"https://iptv-org.github.io/epg/guides/kr/seezntv.com.epg.xml,"
             "https://iptv-org.github.io/epg/guides/kr/wavve.com.epg.xml\"", ""]
    for g, items in rows:
        if not items:
            continue
        lines.append("#EXTGRP:%s" % g)
        for ch in items:
            a = []
            if ch["attrs"].get("tvg-id"):
                a.append('tvg-id="%s"' % ch["attrs"]["tvg-id"])
            if ch["attrs"].get("tvg-logo"):
                a.append('tvg-logo="%s"' % ch["attrs"]["tvg-logo"])
            if ch["attrs"].get("x-pick"):
                a.append('x-pick="1"')
            a.append('group-title="%s"' % ch["attrs"]["group-title"])
            lines.append("#EXTINF:-1 %s,%s" % (" ".join(a), ch["name"]))
            if ch["referer"]:
                lines.append("#EXTVLCOPT:http-referrer=%s" % ch["referer"])
            for u in ch["urls"]:
                lines.append(u)
        lines.append("")

    os.makedirs(os.path.dirname(os.path.abspath(args.dst)), exist_ok=True)
    with io.open(args.dst, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines))
    print("\n✔ 已写出 %s" % os.path.abspath(args.dst))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
