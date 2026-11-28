#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""胖鹅TV · 内置列表逐条实测（端到端口径）

按应用内完全相同的规则去探活：
  1. 普通源：直连 GET（带浏览器 UA），跟随 302
  2. 咪咕源：先取 302 的签名地址，再把
     cache.ott.*.itv.cmvideo.cn 钉到真实 CDN IP 上取流
     （等价于应用里的自定义 Dns）

v1.1 起改成**端到端**判据（关键）：
  - 拿到 HLS 播放列表还不够，要**真去取第一个分片**。
    之前只验列表，所以「列表通、分片 404」的台被误判成能播，
    结果就是「实测全通、手机上播不出」。
  - 非 HLS（电台的直连音频/视频流）要求 200 + 媒体类型 + 不是 HTML 错误页。

用法:
    python tools/check_streams.py --playlist app/src/main/assets/playlist.m3u \
        --json out.json --csv out.csv
"""
import argparse
import csv
import http.client
import json
import os
import re
import socket
import sys
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

UA = ("Mozilla/5.0 (Linux; Android 13; PangETV) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/122.0 Safari/537.36")
MIGU_REFERER = "https://www.miguvideo.com/"
MIGU_ALIAS_HOST = "base-v4v6-cm-miguvideo.e.cdn.chinamobile.com"
TIMEOUT = 12
HTML_RE = re.compile(rb"<\s*(!doctype|html|head|body)", re.I)


def safe_text(b, limit=120):
    """把响应正文转成可读文本。

    流媒体源返回的正文经常是**二进制**（TS 分片之类），
    直接 decode 会把不可见字节写进 CSV 证据文件，
    还会让「逐字节比对远端与本地」这种校验失真。
    这里只保留可打印字符，其余替换成 ·。
    """
    if not b:
        return ""
    s = b[:limit].decode("utf-8", "replace")
    out = "".join(c if (c.isprintable() or c in "\t") else "·" for c in s)
    return out.replace("\r", " ").replace("\n", " ")


# ── HTTP 基础件 ─────────────────────────────────────────────────
class PinnedConnection(http.client.HTTPConnection):
    """连接时用指定 IP，但 Host/SNI 仍用原域名（等价 curl --resolve）。"""

    def __init__(self, host, port, timeout=TIMEOUT, pin_ip=None):
        super().__init__(host, port, timeout=timeout)
        self._pin_ip = pin_ip

    def connect(self):
        self.sock = socket.create_connection(
            (self._pin_ip or self.host, self.port), self.timeout, self.source_address)
        if self._tunnel_host:
            self._tunnel()


def raw_get(url, referer=None, pin_ip=None, timeout=TIMEOUT, limit=8192):
    """返回 (status, body_bytes, content_type, location)。不跟随跳转。"""
    p = urllib.parse.urlparse(url)
    host = p.hostname
    if not host:
        return 0, b"bad url", "", None
    port = p.port or (443 if p.scheme == "https" else 80)
    path = p.path or "/"
    if p.query:
        path += "?" + p.query
    headers = {"User-Agent": UA, "Accept": "*/*", "Connection": "close"}
    if referer:
        headers["Referer"] = referer
    try:
        if p.scheme == "https":
            import ssl
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            conn = http.client.HTTPSConnection(host, port, timeout=timeout, context=ctx)
        else:
            conn = PinnedConnection(host, port, timeout=timeout, pin_ip=pin_ip)
        conn.request("GET", path, headers=headers)
        resp = conn.getresponse()
        body = resp.read(limit)
        status = resp.status
        ct = resp.getheader("Content-Type") or ""
        loc = resp.getheader("Location")
        conn.close()
        return status, body, ct, loc
    except Exception as e:  # noqa: BLE001
        return 0, ("%s: %s" % (type(e).__name__, e)).encode(), "", None


def resolve_alias_ip():
    try:
        infos = socket.getaddrinfo(MIGU_ALIAS_HOST, None, socket.AF_INET)
        return infos[0][4][0]
    except Exception:
        return None


def is_hls(body):
    return body[:5] == b"#EXTM" or b"#EXTINF" in body[:400]


def first_segment(body, base_url):
    """从 HLS 播放列表里取第一个分片（相对路径按 base 拼）。"""
    text = body.decode("utf-8", "replace")
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith("http"):
            line = urllib.parse.urljoin(base_url, line)
        return line
    return None


def looks_like_media(status, ct, body):
    """非 HLS 的直连流：200 + 媒体类型 + 不是 HTML 错误页。"""
    if status != 200 or not body:
        return False
    if HTML_RE.match(body):
        return False
    low = ct.lower()
    if any(k in low for k in ("mpegurl", "audio", "video", "mp4", "octet-stream",
                               "mp3", "aac", "mpeg")):
        return True
    return False


def finish(status, body, ct, final_url, referer=None, pin_ip=None):
    """按端到端口径给出结论。"""
    if status != 200:
        return status, safe_text(body), ct, False
    if is_hls(body):
        seg = first_segment(body, final_url)
        if not seg:
            return status, "HLS 列表里没有分片", ct, False
        s2, b2, c2, _ = raw_get(seg, referer=referer, pin_ip=pin_ip, limit=2048)
        if s2 != 200 or not b2:
            return s2, "分片取不到 %s" % safe_text(b2, 60), ct, False
        return status, "HLS + 分片 OK", ct, True
    if looks_like_media(status, ct, body):
        return status, "直连媒体流 OK (%s)" % ct[:40], ct, True
    return status, "正文不像流: %s" % safe_text(body, 60), ct, False


def probe(url, referer=None):
    """端到端探活：咪咕走「302 + DNS 别名」两步，HLS 还要真取到分片。"""
    host = urllib.parse.urlparse(url).hostname or ""
    is_migu = "cmvideo.cn" in host
    ref = referer or MIGU_REFERER

    target = url
    if is_migu:
        status, body, ct, loc = raw_get(url, referer=ref)
        if status in (301, 302, 303, 307, 308) and loc:
            target = loc
        else:
            # 有些咪咕地址直接返回列表，不跳转
            return finish(status, body, ct, url, referer=ref)

    pin = None
    tgt_host = urllib.parse.urlparse(target).hostname or ""
    if tgt_host.startswith("cache.ott.") and tgt_host.endswith("itv.cmvideo.cn"):
        pin = resolve_alias_ip()
        if not pin:
            return 0, "无法解析别名 %s" % MIGU_ALIAS_HOST, "", False

    status, body, ct, loc = raw_get(target, referer=ref, pin_ip=pin)
    hops = 0
    while status in (301, 302, 303, 307, 308) and loc and hops < 3:
        target = loc
        hops += 1
        status, body, ct, loc = raw_get(target, referer=ref, pin_ip=pin)

    return finish(status, body, ct, target, referer=ref, pin_ip=pin)


# ── 列表解析 ────────────────────────────────────────────────────
def parse_playlist(path):
    """解析 M3U：每个 EXTINF 块产出一个频道，块内所有镜像 URL 归到该频道。"""
    text = open(path, encoding="utf-8").read()
    channels = []
    state = {"group": "其它", "name": "", "attrs": {}, "urls": [], "referer": None}

    def flush():
        if state["urls"]:
            channels.append({"group": state["group"], "name": state["name"],
                             "attrs": state["attrs"], "referer": state["referer"],
                             "urls": list(state["urls"])})
        state["urls"] = []
        state["referer"] = None

    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            flush()
            payload = line[len("#EXTINF:"):]
            i = payload.rfind(",")
            head, name = (payload[:i], payload[i + 1:].strip()) if i >= 0 else ("", payload.strip())
            attrs = {k.lower(): v for k, v in re.findall(r'([A-Za-z0-9_.-]+)\s*=\s*"([^"]*)"', head)}
            state["attrs"] = attrs
            state["name"] = name
            if attrs.get("group-title"):
                state["group"] = attrs["group-title"]
            state["urls"] = []
            state["referer"] = None
            continue
        if line.startswith("#EXTGRP:"):
            flush()
            state["group"] = line[len("#EXTGRP:"):].strip()
            continue
        if line.startswith("#EXTVLCOPT:"):
            kv = line[len("#EXTVLCOPT:"):]
            if kv.lower().startswith("http-referrer="):
                state["referer"] = kv.split("=", 1)[1].strip()
            continue
        if line.startswith("#"):
            continue
        state["urls"].append(line)
    flush()
    return channels


def check_channel(ch):
    attempts = []
    for u in ch["urls"]:
        status, head, ct, ok = probe(u, ch.get("referer"))
        attempts.append({"url": u, "status": status, "head": head, "ok": ok})
        if ok:
            break
    return {
        "group": ch["group"], "name": ch["name"],
        "tvg_id": ch["attrs"].get("tvg-id", ""),
        "ok": any(a["ok"] for a in attempts),
        "used": next((a["url"] for a in attempts if a["ok"]), ""),
        "attempts": attempts,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--playlist", default=os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "..", "app", "src", "main", "assets", "playlist.m3u"))
    ap.add_argument("--json", default="")
    ap.add_argument("--csv", default="")
    ap.add_argument("--jobs", type=int, default=6)
    args = ap.parse_args()

    channels = parse_playlist(args.playlist)
    print("共 %d 个频道，开始端到端实测（并发 %d）…" % (len(channels), args.jobs), flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(check_channel, channels))

    ok = [r for r in results if r["ok"]]
    bad = [r for r in results if not r["ok"]]
    print("\n==== 通过 %d / %d ====" % (len(ok), len(results)))
    by_group = {}
    for r in results:
        g = by_group.setdefault(r["group"], [0, 0])
        g[1] += 1
        if r["ok"]:
            g[0] += 1
    for g, (o, t) in by_group.items():
        print("  %-10s %d/%d" % (g, o, t))
    if bad:
        print("\n---- 未通过 ----")
        for r in bad:
            last = r["attempts"][-1] if r["attempts"] else {}
            print("  [%s] %-28s %s  %s" % (r["group"], r["name"], last.get("status"), (last.get("head") or "")[:70]))

    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=1)
        print("\nJSON -> %s" % args.json)
    if args.csv:
        with open(args.csv, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["分组", "频道", "tvg-id", "是否可用", "命中地址", "尝试数", "状态码", "响应摘要"])
            for r in results:
                for i, a in enumerate(r["attempts"]):
                    w.writerow([r["group"], r["name"], r["tvg_id"],
                                "是" if a["ok"] else "否",
                                a["url"] if a["ok"] else "",
                                len(r["attempts"]), a["status"], a["head"][:120]])
        print("CSV  -> %s" % args.csv)


if __name__ == "__main__":
    main()
