#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并两轮端到端实测，只把「两轮都挂」的频道判定为真死。

一轮挂 = 网络抖动（超时 / SSL EOF / 连接被重置）——这类要留着，
App 里有十几路镜像兜底，用户碰到时会自动换源。
两轮都挂 = 确定性失败（403 / 404 / 分片 404 / 域名解析失败）——这类剔除。

用法:
    python tools/merge_prune.py evidence/v8.json evidence/v9.json > evidence/final.json
"""
import io
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")
paths = sys.argv[1:-1]
out_path = sys.argv[-1]

runs = []
for p in paths:
    with io.open(p, encoding="utf-8") as f:
        runs.append({r["name"]: r for r in json.load(f)})

names = set()
for run in runs:
    names |= set(run.keys())

merged = []
hard_dead = []
for n in sorted(names):
    per = [run.get(n) for run in runs]
    per = [r for r in per if r]
    if not per:
        continue
    fails = [r for r in per if not r.get("ok")]
    oks = [r for r in per if r.get("ok")]
    if not oks and len(fails) == len(per):
        # 两轮全挂 → 判定真死
        hard_dead.append(n)
        merged.append(per[0])
    else:
        # 只要有一轮通过就留；取最近一轮通过的地址（后面的文件更新）
        good = oks[-1]
        merged.append(good)

with io.open(out_path, "w", encoding="utf-8") as f:
    json.dump(merged, f, ensure_ascii=False, indent=1)

print("合并 %d 轮 → %d 个频道" % (len(runs), len(merged)), file=sys.stderr)
print("判定真死（各轮全挂）: %d 个" % len(hard_dead), file=sys.stderr)
for n in hard_dead:
    print("   - %s" % n, file=sys.stderr)
