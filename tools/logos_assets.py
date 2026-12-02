#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""常看频道台标资产的打包 / 解包工具。

**为什么需要它**：GitHub 连接器的 `push_files` 只能传文本，
二进制 PNG 推上去会变形，所以台标在仓里以 **base64 文本**的形式存在
`tools/logos.json`，构建前再解回真正的 PNG。

- `pack`   ：把 app/src/main/assets/logos/*.png 打包进 tools/logos.json
- `restore`：把 tools/logos.json 解回 app/src/main/assets/logos/*.png
- `check`  ：校验两边是否一致（sha256 对得上）

用法:
    python tools/logos_assets.py pack
    python tools/logos_assets.py restore
    python tools/logos_assets.py check
"""
import base64
import hashlib
import io
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
LOGO_DIR = os.path.join(PROJECT, "app", "src", "main", "assets", "logos")
JSON_PATH = os.path.join(HERE, "logos.json")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def pack():
    if not os.path.isdir(LOGO_DIR):
        print("台标目录不存在：%s" % LOGO_DIR)
        return 1
    items = {}
    for name in sorted(os.listdir(LOGO_DIR)):
        if name.startswith("."):
            continue
        full = os.path.join(LOGO_DIR, name)
        if not os.path.isfile(full):
            continue
        with open(full, "rb") as f:
            data = f.read()
        items[name] = {"sha256": sha256(data), "bytes": len(data),
                       "b64": base64.b64encode(data).decode("ascii")}
    doc = {
        "note": "常看频道 24 个官方台标。仓里存 base64（GitHub push_files 只能传文本），"
                "构建前用 tools/logos_assets.py restore 解回 app/src/main/assets/logos/。",
        "source": "cls75/tv-logos · spencerthayer/IPTV-Logos · Wikimedia Commons · GCN24 官网",
        "count": len(items),
        "logos": items,
    }
    with io.open(JSON_PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(doc, ensure_ascii=False, indent=1))
    total = sum(v["bytes"] for v in items.values())
    print("打包 %d 个台标（%d 字节）-> %s" % (len(items), total, JSON_PATH))
    return 0


def restore(target=None):
    if not os.path.exists(JSON_PATH):
        print("缺少 %s，先跑 pack" % JSON_PATH)
        return 1
    target = target or LOGO_DIR
    doc = json.loads(io.open(JSON_PATH, encoding="utf-8").read())
    os.makedirs(target, exist_ok=True)
    n = 0
    for name, meta in doc["logos"].items():
        data = base64.b64decode(meta["b64"])
        if sha256(data) != meta["sha256"]:
            print("sha256 不符：%s" % name)
            return 1
        with open(os.path.join(target, name), "wb") as f:
            f.write(data)
        n += 1
    print("解出 %d 个台标 -> %s" % (n, target))
    return 0


def check():
    if not os.path.exists(JSON_PATH):
        print("缺少 %s" % JSON_PATH)
        return 1
    doc = json.loads(io.open(JSON_PATH, encoding="utf-8").read())
    bad = 0
    for name, meta in doc["logos"].items():
        full = os.path.join(LOGO_DIR, name)
        if not os.path.exists(full):
            print("缺文件：%s" % name)
            bad += 1
            continue
        with open(full, "rb") as f:
            data = f.read()
        if sha256(data) != meta["sha256"]:
            print("sha256 不符：%s" % name)
            bad += 1
    extra = []
    if os.path.isdir(LOGO_DIR):
        on_disk = {f for f in os.listdir(LOGO_DIR) if not f.startswith(".")}
        extra = sorted(on_disk - set(doc["logos"]))
        for f in extra:
            print("多余文件：%s" % f)
            bad += 1
    print("台标 %d 个，不一致 %d 处" % (len(doc["logos"]), bad))
    return 1 if bad else 0


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "check"
    fn = {"pack": pack, "restore": restore, "check": check}.get(mode)
    if not fn:
        print("用法: python tools/logos_assets.py [pack|restore|check] [目标目录]")
        raise SystemExit(2)
    if mode == "restore" and len(sys.argv) > 2:
        raise SystemExit(restore(sys.argv[2]))
    raise SystemExit(fn())
