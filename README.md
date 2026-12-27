# Coda 波点音乐插件（coda-bodian-plugin）

[![Build Bodian Plugin](https://github.com/swz637/coda-bodian-plugin/actions/workflows/build.yml/badge.svg)](https://github.com/swz637/coda-bodian-plugin/actions/workflows/build.yml)
[![License: AGPL-3.0-or-later](https://img.shields.io/badge/License-AGPL--3.0--or--later-blue.svg)](LICENSE)

Coda 音乐客户端的**波点音乐插件**独立仓库。上游没有公开的独立波点插件源码仓库，本仓库把社区分发的 `.codaplugin` 中的源码整理为可跟踪、可修改、可自动打包的源码工程，并附带会话持久化修复版。

- Coda 主项目 Fork：[`swz637/Coda`](https://github.com/swz637/Coda)（上游 [`Wow-CaiCai/Coda`](https://github.com/Wow-CaiCai/Coda)）
- 插件 ID：`bodian`，支持 Mac 与 iOS 端 Coda（Mac / iOS 通用同一个 `.codaplugin`）

## 仓库结构

| 路径 | 说明 |
| --- | --- |
| `plugin.json` | 当前插件清单（v1.1.0） |
| `index.js` | 当前插件源码（v1.1.0，包含会话持久化修复与个性推荐增强） |
| `upstream/v1.0.2/` | 从上游 `1.0.2` `.codaplugin` 解包出的**未修改原始文件**，方便对照 diff |
| `dist/bodian.codaplugin` | GitHub Actions 自动打包并提交的插件安装包 |
| `index.json` | Coda 在线插件源索引（已写入最新包的 `url` 与 `sha256`） |
| `scripts/build.py` | 纯标准库构建脚本：校验上游包哈希、生成修复源码、打包并更新 `index.json` |
| `.github/workflows/build.yml` | CI 自动打包、回写构建产物并上传 Actions Artifact |

## 安装方法

### 方式一：直接安装 `.codaplugin` 文件

1. 下载本仓库的 [`dist/bodian.codaplugin`](https://github.com/swz637/coda-bodian-plugin/raw/main/dist/bodian.codaplugin)（或到 Actions 最新构建记录下载 `bodian-codaplugin` 附件）。
2. 发送到 iPhone（隔空投送并存入“文件”App）或放在 Mac 本地。
3. 在 Coda 中打开 **设置 → 插件 → 从文件安装…**，选中该文件并点 **安装并启用**。
   - 本插件代码未做开发者签名，Coda 首次安装会固定包的摘要；包内容有更新时需重新确认权限，属正常机制。

### 方式二：添加为 Coda 在线插件源（便于检查更新）

在 Coda **设置 → 插件 → 插件源（添加插件源…）** 中添加以下 raw 地址：

```text
https://raw.githubusercontent.com/swz637/coda-bodian-plugin/main/index.json
```

## v1.1.0 个性推荐与私人漫游增强

上游 `1.0.2` 把首页「推荐歌曲」直接映射成了和「潮趣日推」完全相同的首个 AI 歌单（`aiPlaylist(0, '')`），所以“推荐歌曲”和“日推”内容几乎重复。

`1.1.0` 在保留 `1.0.3` 会话持久化修复的基础上：

1. 推荐歌曲改走波点个性推荐接口 `service/music/recommendList`（每次返回一小批并按账号口味轮换），连续拉取 3 批并按歌曲 ID 去重合并，得到最多 18 首个性推荐；带 5 分钟本地缓存，下拉刷新（refresh）时强制换一批。
2. 在 `coda.home@1` 首页新增 `personalRecommend` 槽位与块 `{ title: '个性推荐', layout: 'songs' }` 并放在首位；「潮趣日推」仍保留为 `getDailySongs()`。
3. 显式声明 `continuousMix: 'personalFM'`，并让 `getPersonalFm()` 每次合并 2 批最新个性推荐（约 12 首）供「私人漫游」连续播放补歌。
4. 构建脚本 `scripts/build.py` 同步加入 `--regenerate` 可复现的 `apply_recommendation_upgrade()` 补丁，与根目录 `index.js` 保持一致。

## v1.0.3 相比上游 1.0.2 的改动

上游 `1.0.2` 只把登录后的 `session` 保存在 JS 内存变量中。一旦插件 JS 上下文重启（iOS 切后台、系统回收或运行时重建），而宿主异步推送凭证又未成功或被跳过，取流请求就会退回匿名 `uid=-1`，服务端返回 `status=3` 后被插件统一误报为“当前波点账号仅可试听此歌曲”。即使 Coda 界面显示已登录、会员状态查询正常，会员歌曲也无法播放。

本版做了以下最小改动（可通过 `git diff` 对比根目录与 `upstream/v1.0.2/` 查看）：

1. 将 `session` 持久化到 `coda.storage`，启动时自动恢复，`logout` 与凭证过期时同步清除。
2. 扫码确认成功时立即在插件内部写入 `session`，避免刚登录就点播放的异步推送空档。
3. `checkRight` 返回 `status=3` 且插件内部未登录时，明确抛出 `auth-required`，不再误报为“仅可试听”。
4. 非匿名业务接口的 `11027` 按会话失效处理（保留扫码轮询 `11027` 返回“已扫码未确认”的原逻辑，并保留 `details.code`）。
5. `freeSign` 透传前做一次安全的 `decodeURIComponent`，避免百分号被二次编码。

> 注意：如果插件内部会话已持久化且确实在服务端返回“非会员/仅可试听”，仍不能播放的少数曲目可能是单独购买的数字专辑、地区版权或端间权益限制，需以波点官方规则为准。

## 本地构建与测试

只需要 Python 3.10+ 标准库，无需安装第三方依赖：

```bash
# 打包当前根目录 plugin.json + index.js，生成 dist/bodian.codaplugin 与 index.json
python3 scripts/build.py

# 如需从上游 1.0.2 重新生成修复版 index.js（会覆盖根目录 index.js 的手动改动）：
python3 scripts/build.py --regenerate
```

## 许可与来源

详见 [NOTICE.md](NOTICE.md)。本项目源码与衍生包按 **AGPL-3.0-or-later** 许可发布，仅供个人学习、测试与备份使用，与酷我音乐、波点音乐或腾讯音乐娱乐官方无关。
