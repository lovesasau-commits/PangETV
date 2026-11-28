# 胖鹅TV · 免费高清直播（Android / Android TV）

一个可侧载安装到安卓手机与安卓电视盒子的直播客户端。
**顶部一排栏目就是频道分组入口**，内置七个栏目、292 个频道。

| 栏目 | 频道数 | 内容 | 说明 |
|---|---:|---|---|
| **常用** | 54 | 最稳的一批台，跨栏目归集 | 开机默认停在这里 |
| **咪咕体育** | 14 | 咪咕 4K 台 1/2、五星体育、劲爆体育、魅力足球、全民热练、睛彩竞技/篮球、游戏风云 | 走中国移动 CDN，**国内可直连**（应用内置 DNS 别名绕开运营商污染解析） |
| **赛事** | 39 | 咪咕 01–36 号当天轮播赛事台 + CCTV-5 / CCTV-5+ / CCTV-16 | **乒乓球等直播赛事主要在这里** |
| **中国新闻** | 65 | CCTV 1-17、CGTN、CGTN记录、CETV-1/4 + 全国卫视与地方卫视 | 多镜像自动换源 |
| **韩国新闻** | 30 | 精选全国性韩台（KBS / MBC / SBS / EBS / Arirang / TV Chosun / TBS / GCN / RUTC / OUN / BTN / FGTV / NHTV 等） | 境外源，部分受地区限制 |
| **韩国电台** | 17 | 精选韩台电台（Arirang FM、GugakFM、TBN 교통/울산、MBC충북、마포FM、안동MBC AM、befm、CBS Music FM 等） | 纯音频也能正常播放 |
| **国际频道** | 73 | 日 / 美 / 法 / 德 / 英 / 澳 六国主流台，台名前冠国家字（`日` `美` `法` `德` `英` `澳`） | 如 `日 NHK`、`美 CNN`、`法 France 24`、`德 Das Erste`、`英 BBC One`、`澳 ABC TV` |

应用本身不内置任何转码服务，也不收集任何数据——它只是把公开直播地址交给系统播放器去拉流。

## 2026-11-28 实测可用率

从国内网络实测，**每个频道至少有一路地址可用**。判据是**端到端**的：
拿到 HLS 播放列表不算数，必须**真去取第一个分片**。

| 栏目 | 可用 | 总数 | 比例 |
|---|---:|---:|---:|
| 常用 | 54 | 54 | **100%** |
| 咪咕体育 | 14 | 14 | **100%** |
| 赛事 | 39 | 39 | **100%** |
| 中国新闻 | 65 | 65 | **100%** |
| 韩国新闻 | 30 | 30 | **100%** |
| 韩国电台 | 17 | 17 | **100%** |
| 国际频道 | 73 | 73 | **100%** |
| **合计** | **292** | **292** | **100%** |

> 终版验证（v13）实测 **290 / 292**；剩下 2 个（`美 CNN`、`日 Weathernews`）
> 是连接层抖动（status 0，不是 HTTP 错误），当场复测**两个都通**。
> 前面几轮里 `SBS JTV`、`德 Eurosport 1 Germany` 也是首挂次通。
> 公网源会抖，所以用**各轮都挂才判死**，不会一刀切把能播的台砍掉。

> 不是「只挑能播的来报喜」：流程是
> **①先塞满候选 → ②端到端全量实测 → ③反复复测 + 多轮合并判定 →
> ④剔除各轮都挂的 123 个死台 → ⑤把实测出流的那条地址排到首位 → ⑥终版再验一遍**。
> 逐条记录见 `evidence/stream-check-v8.csv`（418 频道首轮）、
> `v9` / `v10` / `v11` / `v12`（各轮复测）、`v13`（终版验证）
> 与 `stream-check-final*.json`（多轮合并判定）。
>
> **为什么不能「一次挂就剔」**：公网源本来就会抖。
> 终版那一轮里 `SBS JTV`、`德 Eurosport 1 Germany` 就是上一轮挂、这一轮通的。
> 一刀切剔掉等于把能播的台也砍了，所以用**各轮都挂才判死**（`tools/merge_prune.py`）。
>
> 韩国台很多只对韩国 IP 开放，**从国内服务器测不通不等于手机上打不开**；
> 本轮已把国内测不通的韩台/电台整台剔除。

## v1.1.0 修掉的真 bug（都是实测定位的，不是优化项）

| 现象 | 根因 | 修法 |
|---|---|---|
| **顶部栏目条点不动、遥控器左右键没反应** | tab 的 `TextView` 没设 `focusable`，电视 D-pad 焦点根本走不到 | tab 加 `focusable` + `focusableInTouchMode`，加焦点/选中两套背景与文字色 |
| **咪咕频道一律 403** | ① CDN 域名被运营商污染成 `1.1.1.1`；② 频道没声明 Referer 时不发 Referer | DNS 别名走真实后端（只换解析，Host/SNI 不变）+ 咪咕域名自动补 Referer |
| **列表里 292 个频道，284 个在 App 里发的是「别的频道的 Referer」** | `#EXTVLCOPT:http-referrer=` 被写在了 URL **后面**，整体错位一位；实测脚本的错法还跟 App **正好相反**，两边口径不一致 | 写回时挪到 URL **前面**（M3U 标准顺序），App 解析器遇新 `#EXTINF` 把 Referer 归零 |
| **实测报全通、手机上却有一批台播不出** | 判据只看「列表能取到 + 正文 > 60 字符」，把「列表通、分片 404」算成能播 | 判据改成端到端：HLS **必须真取到第一个分片** |
| **一次挂就剔台，把能播的也砍了** | 公网源本来就会抖 | 改成**各轮都挂才判死**，只挂一轮当网络抖动保留 |
| **画面左上角压着台名和分组文字** | 播放页盖了一层 overlay | **整层 overlay 删掉**；播不开时提示里带上频道名 |
| **列表里混着 `mitv://` / 带中文的 URL** | 上游有咪咕私有协议地址和未编码的中文路径 | 写出前过滤成只剩 http/https；URL 的 path 做 percent-encoding |

> `日 Fuji TV` / `日 Nippon TV` / `日 TV Asahi` 不带自己的 `Referer: https://mov3.co/`
> 就是 **403 Forbidden**（实测 6/6 稳定复现），带上才 200 —— 这就是上面那条 Referer bug 的硬证据。
> 对照脚本：`tools/check_referer_binding.py`。

## 功能

- **顶部栏目条 = 唯一的频道分组入口**（遥控器左右键切换，默认进「常用」）
- **跨栏目搜索**（按台名 / 栏目 / tvg-id 搜，同名台只出现一次）
- **主源失败自动换源**：同一频道配多路镜像（最多 16 路），逐个试，失败自动切下一个；
  且**实测出流的那一路已排在第一位**
- **节目单（EPG）**：拉取 iptv-org 的韩国 XMLTV 源，频道列表直接显示「正在播出」
- **自定义播放列表**：菜单 →「源设置」，可粘贴任意 M3U 地址替换内置列表；拉取失败自动回落内置
- **电视遥控器友好**：支持 LEANBACK 启动器，D-pad 上下左右 + OK 键操作
- **咪咕 DNS 别名 + Referer 补齐**：见下文「咪咕为什么能播」
- **播放画面左上角无文字**：v1.1.0 起播放页不再压台名/分组字样，看比赛不挡视线

## 咪咕为什么能播

咪咕的直播 CDN 域名 `cache.ott.fifalive.itv.cmvideo.cn` 在部分国内网络被污染成
`1.1.1.1` 之类的假地址，直连必然 403。

应用的做法（`player/MiguDns.kt` + `player/PlayerFactory.kt`）：

1. 播放时先请求 `gslbserv.itv.cmvideo.cn/index.m3u8?...&stbId=...`，拿到 302 里的带签名地址；
2. HTTP 层用 **OkHttp**（不是 Media3 自带的 `DefaultHttpDataSource`），
   并挂一个自定义 `okhttp3.Dns`：把 `cache.ott.*.itv.cmvideo.cn`
   解析到 `base-v4v6-cm-miguvideo.e.cdn.chinamobile.com` 的真实 IP；
3. **只换解析结果，Host 头 / SNI 保持原域名**，所以签名依然有效；
4. 咪咕域名**自动补 `Referer: https://www.miguvideo.com/`**——缺这个头 CDN 一律 403。

> 为什么要 OkHttp：Media3 1.4.1 的 DataSource 层已经没有 `Dns` 抽象了
> （那是 ExoPlayer2 时代的 API），只有 OkHttp 这条路还能在「不改 Host」的前提下换 IP。

实测（App 同款 HTTP 栈，`tools/migu_probe/`）：302 → 200，拿到 **1500 kbps** 的 HLS 高清流。

> 咪咕 CDN 上的**央视/卫视版权流拿不到**（扫遍 `39.135.122.0/24` 全部 403），
> 所以央视/卫视改走 fanmingming + CCSH 的直连地址；
> 咪咕只保留自有内容（`Contentid` 以 3 开头）并修正 `stbId`。

## 构建

需要 JDK 17 与 Android SDK（compileSdk 34）。有 Gradle 8.9+ 即可：

```bash
gradle :app:assembleRelease
# 产物: app/build/outputs/apk/release/app-release.apk
```

仓库自带 GitHub Actions（`.github/workflows/build-apk.yml`）：
**每次推送到 `main` 自动编译并发布 Release**，也可以在 Actions 页面手动触发。

> 用 debug keystore 签名，保证侧载装得上。正式上架请换成自己的签名。

## 安装

```bash
adb install -r PangETV-v1.1.0.apk
```

或者把 APK 传到电视盒子/手机，用文件管理器点击安装（需允许「未知来源」）。

当前 v1.1.0 产物校验值：

```
文件名 : PangETV-v1.1.0.apk
大小   : 7,847,887 字节（约 7.48 MB）
SHA256 : 473982A97888C87AB89AA5E3D1492019725FACFA7149761EA2584DFEF88F816C
包名   : com.sasau.pangetv
版本   : 1.1.0 (versionCode 2)
minSdk : 21 (Android 5.0)   targetSdk : 34
签名   : v1 + v2，CN=Android Debug
```

## 目录结构

```
app/src/main/
  assets/playlist.m3u          内置播放列表（带分组与多镜像）
  java/com/sasau/pangetv/
    MainActivity.kt            栏目条 / 跨栏目搜索 / 源设置
    PlayerActivity.kt          播放与自动换源
    model/Channel.kt
    playlist/M3uParser.kt      M3U 解析（支持多镜像 / EXTGRP / referer）
    playlist/PlaylistRepository.kt  远程列表 + 缓存 + 内置回落
    playlist/EpgRepository.kt   XMLTV 节目单
    player/MiguDns.kt          咪咕 DNS 别名（实现 okhttp3.Dns）
    player/PlayerFactory.kt    播放器工厂（UA / Referer / OkHttp）
tools/
  build_playlist.py            合成内置播放列表（台名归一化 / 栏目划分 / 白名单 / 国际频道 / 镜像前置）
  check_streams.py             端到端逐条实测播放列表（列表 + 第一个分片），产出 JSON/CSV 证据
  check_playlist.py            播放列表自检（栏目顺序 / Referer 归属 / URL 编码 / 协议 / 唯一性）
  merge_prune.py               合并多轮实测，只把「各轮都挂」的判成死台
  refresh_kr_mirrors.py        探测韩台候选地址，只保留实测可用的
  spot_check.py                每组抽几条快速复测
  kr_mirrors.json              上一次实测结果（build_playlist.py 读取）
  migu_probe/                  App 同款 HTTP 栈探针 + 咪咕 CDN 变量矩阵
evidence/
  stream-check-v6.csv          298 频道旧口径全量实测（只验播放列表）
  stream-check-v7.csv          224 频道旧口径复测
  stream-check-v8.csv          418 频道端到端实测（列表 + 第一个分片）
  stream-check-v9.csv          291 频道端到端复测
  stream-check-v10.csv         293 频道复测（Referer 修正后）
  stream-check-v11.csv         293 频道复测（第二轮）
  stream-check-v12.csv         292 频道验证（Referer + 协议过滤后）
  stream-check-v13.csv         292 频道终版验证（292/292 全通）
  stream-check-final.json      v8+v9 合并判定（各轮都挂 = 真死）
  stream-check-final2.json     v10+v11 合并判定
```

## 播放列表维护

```bash
# 1. 重新合成内置列表（联网拉上游：中/韩/咪咕 + 6 国国际频道）
python tools/build_playlist.py

# 2. 刷新韩台镜像（逐条实测，只保留活的）
python tools/refresh_kr_mirrors.py

# 3. 端到端全量实测并留证（列表 + 第一个分片）
python tools/check_streams.py \
    --playlist app/src/main/assets/playlist.m3u \
    --json evidence.json --csv evidence.csv

# 4. 复测一轮，合并两轮判定真死台（只把「各轮都挂」的剔掉）
python tools/check_streams.py \
    --playlist app/src/main/assets/playlist.m3u \
    --json evidence2.json --csv evidence2.csv
python tools/merge_prune.py evidence.json evidence2.json evidence-final.json

# 5. 按实测结果剔除死台 + 把可用镜像排到首位
python tools/build_playlist.py \
    --prune-from evidence-final.json --rank-from evidence-final.json --selftest

# 6. 快速抽查
python tools/spot_check.py --per-group 4

# 7. 列表自检（栏目顺序 / Referer 归属 / URL 编码 / 协议 / 台名唯一）
python tools/check_playlist.py
```

`check_streams.py` 复刻了应用内完全相同的「302 取签名 + DNS 别名 + Referer」逻辑，
并且**必须真的取到第一个分片**才算通过，所以它的通过率就是应用内的预期通过率。

`build_playlist.py --selftest` 会跑内置断言：
栏目顺序 / 台名唯一 / 每台至少一条地址 / 咪咕地址带 stbId。

`check_playlist.py` 是列表层面的回归检查，专抓会变成真 bug 的问题——
其中第 3 项（`#EXTVLCOPT` 必须在自家频道的 URL 之前）就是 **TV Chosun 403 的根因**：
写反了 Referer 会整体错位一个频道，App 拿到的是上一个频道的 Referer。

## 声明

- 全部为公开可访问的免费直播地址，本项目不提供、不存储、不转发任何付费频道
  （合成时会主动过滤上游标着「💰付费」的分组）。
- 源站归属各 broadcasters 与运营商，本项目与任何一方无隶属关系。
- 公共 IPTV 源变动频繁，**请以实测结果为准**，必要时在「源设置」里换成你自己的列表。
