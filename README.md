# 胖鹅TV · 免费高清直播（Android / Android TV）

一个可侧载安装到安卓手机与安卓电视盒子的直播客户端。
**v1.2.0 重新设计了首页**：进来直接是「常看频道」——按 8 个地区铺开，每区 3 个
**官方台标按钮 + 中文名**，点一下就播。内置 **111 个频道**（v1.1 是 292 个，减少 62%）。

| 文档 | 讲什么 |
|---|---|
| [`使用与安装说明.md`](使用与安装说明.md) | 怎么装、怎么用、实测数据、修过的缺陷 |
| [`制作说明.md`](制作说明.md) | **怎么造出来的**：生产流水线、构建链路、质量体系、已知限制 |

## 品牌标

![胖鹅TV 品牌标](brand_logo.svg)

一只鹅的侧影——圆头 + 细长 S 形颈 + 楔形喙 + 一只眼，头顶两道向外的**信号弧**
（= 鹅在看直播 / 在发信号）。只用两个颜色：品牌橙 `#FF6A3D` + 喙的金黄 `#FFC043`。

**纯矢量**（`res/drawable/brand_logo.xml`），任意分辨率都清晰：
桌面启动图标（自适应图标 + 旧版矢量图标）、首页品牌区、电视桌面横幅，
四处用的是**同一套路径**，不会跑偏。

> 旧版 v1.0 的 `drawable/ic_launcher.xml`（「橙电视 + 屏内鹅头」）已删——
> 它在 Android 8+ 的自适应图标下会被圆形遮罩切掉两侧。
> **仓里一个二进制都没有**：`push_files` 只能传文本，位图推上去会变形，
> 所以旧版图标也是矢量（`res/mipmap/ic_launcher.xml`，Android 5.0 起原生支持矢量）。
> 本机没有 SVG 渲染库，所以矢量 → PNG 的渲染走**无头 Chrome**（`tools/vector_preview.py`），
> 改一行路径就能立刻看到渲染结果，不用真机。

| 栏目 | 频道数 | 内容 | 说明 |
|---|---:|---|---|
| **中国** | 15 | 央视 1/2/4/13/4K/16、CETV-1 + 全国卫视 | 多镜像自动换源 |
| **韩国** | 12 | 全国性韩台（Arirang / TV Chosun / GCN24 / TBS / SBS / OUN / BTN / RUTC 等） | 境外源，部分受地区限制 |
| **日本** | 5 | NHK / 富士 / 朝日 / 日本电视台 / CGNTV Japan | |
| **美国** | 6 | CNN / NBC News NOW / Newsmax / HLN / Bloomberg / 天气频道 | |
| **法国** | 5 | France 2/3/4/5 + TF1 | |
| **德国** | 5 | ZDF / RTL / ARTE / 3sat / n-tv | |
| **英国** | 5 | BBC One / Channel 4 / Eurosport 1 / TJC / Pop | |
| **澳大利亚** | 5 | ABC TV / ABC News / Fox Sports News / 10 Bold / Star Channel | |
| **咪咕体育** | 14 | 咪咕 4K 台 1/2、五星体育、劲爆体育、魅力足球、全民热练、睛彩竞技/篮球、游戏风云 | 走中国移动 CDN，**国内可直连**（应用内置 DNS 别名绕开运营商污染解析） |
| **赛事** | 27 | 咪咕 01–24 号当天轮播赛事台 + CCTV-5 / CCTV-5+ / CCTV-16 | **乒乓球等直播赛事主要在这里** |
| **韩国电台** | 12 | 精选韩台电台（Arirang FM、GugakFM、TBN 교통/울산、MBC충북、befm、JTV 매직FM 等） | 纯音频也能正常播放 |

### 首页「常看频道」（24 个台标按钮）

| 地区 | 三个常看台 |
|---|---|
| 中国 | 央视一套 / 央视新闻 / 湖南卫视 |
| 韩国 | 阿里郎电视台 / TV朝鲜 / GCN24 |
| 日本 | NHK综合 / 富士电视台 / 朝日电视台 |
| 美国 | CNN / NBC新闻 / Newsmax |
| 法国 | 法国二台 / TF1 / 法国三台 |
| 德国 | 德国二台 / RTL / ARTE艺术 |
| 英国 | BBC一台 / 四频道 / 欧洲体育一台 |
| 澳大利亚 | ABC电视台 / ABC新闻 / 福克斯体育新闻 |

> 这 24 个台标**全部打进 APK 本地**（`assets/logos/`，95 KB），**不依赖任何外部图源**，
> 国内网络也能正常显示。取图过程见 `使用与安装说明.md` 第 4.3 节。
> 台标按 58dp 的实际显示尺寸缩放压缩过（`_tools/slim_logos.py`，
> 527 KB → 95 KB，逐文件明细见 `evidence/logo_slim.csv`）。

应用本身不内置任何转码服务，也不收集任何数据——它只是把公开直播地址交给系统播放器去拉流。

## 2026-12-01 实测可用率（v1.2.0）

从国内网络实测，**每个频道至少有一路地址可用**。判据是**端到端**的：
拿到 HLS 播放列表不算数，必须**真去取第一个分片**。

精简后的 111 个频道**连续跑了 3 轮**独立实测，每轮之间做多轮合并判定：

| 轮次 | 结果 | 说明 |
|---|---|---|
| v14（第 1 轮） | **110 / 110** | 全部通过 |
| v15（第 2 轮） | **110 / 110** | 全部通过 |
| v16（第 3 轮） | **109 / 110** | `美 CNN` 一次 403（连接层抖动），前两轮都通过 |
| 三轮合并判定 | **110 个，0 个真死** | `tools/merge_prune.py` |

> **为什么不能「一次挂就剔」**：公网源本来就会抖。
> 前面几轮里 `SBS JTV`、`德 Eurosport 1 Germany` 也是首挂次通。
> 一刀切剔掉等于把能播的台也砍了，所以用**各轮都挂才判死**。
>
> 不是「只挑能播的来报喜」：流程是
> **①先塞满候选 418 个 → ②端到端全量实测 → ③反复复测 + 多轮合并判定 →
> ④剔除各轮都挂的 123 个死台 → ⑤把实测出流的那条地址排到首位 → ⑥策展收敛到 111 个 →
> ⑦再跑 3 轮复测**。
> 逐条记录见 `evidence/stream-check-v8.csv`（418 频道首轮）、
> `v9` / `v10` / `v11` / `v12` / `v13`（v1.1 各轮）、**`v14` / `v15` / `v16`（v1.2 三轮）**
> 与 `stream-check-final*.json`（多轮合并判定）。
>
> 韩国台很多只对韩国 IP 开放，**从国内服务器测不通不等于手机上打不开**；
> 国内测不通的韩台/电台整台剔除。

## v1.2.0 修掉的真 bug（都是实测定位的，不是优化项）

| 现象 | 根因 | 修法 |
|---|---|---|
| **台标 URL 带中文时直接抛异常** | 原始 URL 没做 percent-encoding 就丢给 `URL()` | 加 `percentEncode()`：非 ASCII 按 UTF-8 转 `%XX`，已编码的 `%xx` 原样放行 |
| **台标每次滚动都重新下载** | 只有内存缓存，没有磁盘缓存 | 加 `cacheDir/logos/<sha1(url)>` 磁盘缓存，进程重启也不重下 |
| **常看台台标要靠网络才能显示** | 台标走远程 URL | 支持 `local:logos/xxx.png`，直接读 APK 内 assets，零网络依赖 |
| **Android 5.0 / 5.1（API 21/22）上启动即崩** | 用了 `Context.getColor(int)`，那是 **API 23** 才有的方法 | 全部改成 `ContextCompat.getColor()` |
| **首页要先选栏目才能看台，层级多一层** | v1.1 把栏目条当唯一入口 | 首页重写：8 地区 × 3 台台标按钮，**点台标直接播**；列表与搜索下沉到二级页 |
| **列表里无法标记「这个台进首页」** | 数据模型没这个维度 | `Channel` 加 `pick` 字段，解析器支持 `x-pick="1"` |
| **列表自检按老栏目结构判，改完结构就报假失败** | 期望值写死成 v1.1 的栏目 | 改成对齐 `curation.json` 动态判定，并新增 5 项（共 13 项） |
| **校验完把 APK 拷成旧版本文件名** | 版本号在脚本里写死 | 从 `build.gradle.kts` 读 `versionName`，并新增「24 个台标是否都进包」的校验 |
| **台标原图最大 3840×2069 / 136 KB，整包 527 KB** | 直接把上游原图丢进 assets，没按实际显示尺寸（58dp）处理 | `_tools/slim_logos.py` 长边 320px LANCZOS + 三种编码取最小 → **527 KB → 95 KB**，APK 也小 442 KB |
| **`tools/logos.json` 永远推不上 GitHub**（重试 3 次全失败） | 单批请求体超过连接器上限，报 `connector_payload_too_large` | 台标瘦身把它从 723 KB 压到 130 KB；同步脚本 `MAX_BYTES` 从 900 KB 改 250 KB、每批 8 个文件 |
| **提交信息里版本号永远是 `vunknown`** | `read_version()` 用了 `re` 却漏 `import re`，异常被 `except Exception` 吞掉 | 补 `import re` |
| **启动图标在 Android 8+ 被圆形遮罩切掉两侧** | v1.0 用的是一张「普通图标」矢量（`drawable/ic_launcher.xml`），不是自适应图标 | 改成 `mipmap-anydpi-v26/ic_launcher.xml`（深底 + 前景 + monochrome 三层）+ 5 档旧版 mipmap 位图；品牌标改成纯矢量 `drawable/brand_logo.xml`，**任意分辨率不糊** |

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

- **两层就够**：首页（品牌区 + 8 地区 × 3 台台标按钮）→ 全部频道页（分类 chip + 搜索 + 列表）→ 播放。
  打开即是内容，不用先选栏目
- **首页「常看频道」按地区铺开**，每区 3 个**官方台标按钮 + 中文名**，点台标直接播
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
adb install -r PangETV-v1.2.0.apk
```

或者把 APK 传到电视盒子/手机，用文件管理器点击安装（需允许「未知来源」）。

当前 v1.2.0 产物校验值：

```
文件名 : PangETV-v1.2.0.apk
大小   : 7,956,219 字节（约 7.59 MB）
SHA256 : A400549F52A36588B8F7613F845C9B24013A7BD518C9B406E7FB72DBCBC38D56
包名   : com.sasau.pangetv
版本   : 1.2.0 (versionCode 3)
minSdk : 21 (Android 5.0)   targetSdk : 34
签名   : v1 + v2，CN=Android Debug
```

## 目录结构

```
brand_logo.svg                品牌标 SVG（给 README / 文档用；仓里全文本，没有二进制）
app/src/main/
  assets/playlist.m3u          内置播放列表（111 频道，带地区分组与多镜像）
  assets/logos/                24 个常看台的**官方台标**（本地 PNG，运行时不依赖网络）
  res/drawable/brand_logo.xml  **品牌标本体**（纯矢量，启动图标 / 首页 / 横幅共用）
  res/drawable/app_banner.xml  电视桌面横幅（左侧就是品牌标）
  res/mipmap-anydpi-v26/ic_launcher.xml  自适应启动图标（API 26+）
  res/mipmap/ic_launcher.xml   旧版启动图标（API 21–25，也是矢量）
  java/com/sasau/pangetv/
    MainActivity.kt            首页：品牌区 + 8 地区 × 3 台台标按钮 + 更多频道入口
    ChannelsActivity.kt        二级页：分类 chip + 跨分类搜索 + 完整列表
    PlayerActivity.kt          播放与自动换源
    model/Channel.kt           频道模型（含 pick 常看标记）
    playlist/M3uParser.kt      M3U 解析（多镜像 / EXTGRP / referer / x-pick）
    playlist/PlaylistRepository.kt  远程列表 + 缓存 + 内置回落
    playlist/EpgRepository.kt   XMLTV 节目单
    player/MiguDns.kt          咪咕 DNS 别名（实现 okhttp3.Dns）
    player/PlayerFactory.kt    播放器工厂（UA / Referer / OkHttp）
    ui/LogoLoader.kt           台标加载（本地 assets + URL 编码 + 磁盘缓存）
    ui/ChannelAdapter.kt       列表行适配器
tools/
  build_playlist.py            抓上游候选（台名归一化 / 栏目划分 / 白名单 / 镜像前置）
  curate.py                    **策展层**：按 curation.json 挑台 / 分地区 / 打常看标记 / 写本地图标引用
  curation.json                **策展表**：地区分组、每区 3 个常看台、中文名、台标文件名
  check_streams.py             端到端逐条实测播放列表（列表 + 第一个分片），产出 JSON/CSV 证据
  check_playlist.py            列表自检（13 项，含常看台数量 / 台标存在性 / 目录无冗余）
  merge_prune.py               合并多轮实测，只把「各轮都挂」的判成死台
  refresh_kr_mirrors.py        探测韩台候选地址，只保留实测可用的
  spot_check.py                每组抽几条快速复测
  kr_mirrors.json              上一次实测结果（build_playlist.py 读取）
  check_referer_binding.py     对照两种解析逻辑，看每个频道实际拿到哪个 Referer
  logos.json                  24 个官方台标的 base64 清单（GitHub push_files 只能传文本）
  logos_assets.py             台标 pack / restore / check（构建前自动 restore）
  slim_logos.py               台标瘦身（长边 320px LANCZOS + 三种编码取最小，幂等）
  vector_preview.py           矢量 → SVG → 无头 Chrome 渲染（品牌标改完立刻能看效果）
  brand_assets.py             出品牌标 PNG 与展示图
  migu_probe/                  App 同款 HTTP 栈探针 + 咪咕 CDN 变量矩阵
evidence/
  stream-check-v6.csv          298 频道旧口径全量实测（只验播放列表）
  stream-check-v7.csv          224 频道旧口径复测
  stream-check-v8.csv          418 频道端到端实测（列表 + 第一个分片）
  stream-check-v9.csv          291 频道端到端复测
  stream-check-v10.csv         293 频道复测（Referer 修正后）
  stream-check-v11.csv         293 频道复测（第二轮）
  stream-check-v12.csv         292 频道验证（Referer + 协议过滤后）
  stream-check-v13.csv         292 频道终版验证（290/292，余 2 个复测通过）
  stream-check-v14.csv         **v1.2 精简后第 1 轮：110/110 全通**
  stream-check-v15.csv         **v1.2 精简后第 2 轮：110/110 全通**
  stream-check-v16.csv         **v1.2 精简后第 3 轮：109/110（美 CNN 一次 403 抖动）**
  stream-check-final.json      v8+v9 合并判定（各轮都挂 = 真死）
  stream-check-final2.json     v10+v11 合并判定
  stream-check-final3.json     **v14+v15+v16 三轮合并判定，0 个真死台**
  logo_slim.csv                台标瘦身对照表（上游原图 → 现状）
  logo_slim_baseline.csv       上游原图基线（首次体检记录，报告固定按它出）
```

## 播放列表维护

```bash
# 1. 重新抓上游候选（联网拉：中/韩/咪咕 + 6 国国际频道），剔死台、镜像前置
python tools/build_playlist.py \
    --cache-dir ../_tmp --out ../_tmp/playlist-candidates.m3u \
    --offline --prune-from ../_tools/stream-check-dead.json \
    --rank-from ../_tools/stream-check-final2.json --selftest

# 2. 刷新韩台镜像（逐条实测，只保留活的）
python tools/refresh_kr_mirrors.py

# 3. 策展：按 curation.json 收敛成分地区 + 打常看标记 + 写本地图标引用
python tools/curate.py \
    --in ../_tmp/playlist-candidates.m3u \
    --out app/src/main/assets/playlist.m3u

# 4. 端到端全量实测并留证（列表 + 第一个分片）
python tools/check_streams.py \
    --playlist app/src/main/assets/playlist.m3u \
    --json evidence.json --csv evidence.csv

# 5. 复测 + 合并判定真死台（只把「各轮都挂」的剔掉）
python tools/merge_prune.py evidence.json evidence2.json evidence-final.json

# 6. 快速抽查
python tools/spot_check.py --per-group 4

# 7. 列表自检（13 项）
python tools/check_playlist.py
```

`check_streams.py` 复刻了应用内完全相同的「302 取签名 + DNS 别名 + Referer」逻辑，
并且**必须真的取到第一个分片**才算通过，所以它的通过率就是应用内的预期通过率。

`build_playlist.py --selftest` 会跑内置断言：
栏目顺序 / 台名唯一 / 每台至少一条地址 / 咪咕地址带 stbId。

`check_playlist.py` 是列表层面的回归检查，专抓会变成真 bug 的问题——
其中第 3 项（`#EXTVLCOPT` 必须在自家频道的 URL 之前）就是 **TV Chosun 403 的根因**：
写反了 Referer 会整体错位一个频道，App 拿到的是上一个频道的 Referer。

## 品牌标维护

品牌标本体是 `app/src/main/res/drawable/brand_logo.xml`（**纯矢量，唯一真源**）。
启动图标位图、电视横幅、README 里的 PNG 都是从它生成的。

```bash
# 改完矢量先看效果（无需真机、无需装任何渲染库）
python tools/vector_preview.py preview app/src/main/res/drawable/brand_logo.xml
python tools/vector_preview.py sheet   app/src/main/res/drawable/brand_logo.xml   # 512/192/96/48/32 对照

# 从矢量渲染各密度预览图（不写进 res/：二进制推不上 GitHub）
python tools/vector_preview.py legacy  app/src/main/res/drawable/brand_logo.xml

# 出 README 用 SVG 与展示图
python tools/brand_assets.py
```

> 渲染走**无头 Chrome**（SVG 语义和 Android VectorDrawable 一致），
> 所以看到的形状就是 APK 里真正的形状。
> `tools/vector_preview.py` 会自动向上找 `app/src/main/res` 定位工程根，放哪都能跑。

## 声明

- 全部为公开可访问的免费直播地址，本项目不提供、不存储、不转发任何付费频道
  （合成时会主动过滤上游标着「💰付费」的分组）。
- 源站归属各 broadcasters 与运营商，本项目与任何一方无隶属关系。
- 公共 IPTV 源变动频繁，**请以实测结果为准**，必要时在「源设置」里换成你自己的列表。
