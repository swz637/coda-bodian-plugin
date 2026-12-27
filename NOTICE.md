# 来源、第三方许可与修改声明

## 1. Coda 宿主项目

- 上游仓库：https://github.com/Wow-CaiCai/Coda
- 本账号下的 Fork：https://github.com/swz637/Coda
- 许可证：AGPL-3.0-or-later（Coda 部分文件保留各自标注的许可证）

## 2. 波点插件原包来源

- 社区分发仓库：https://github.com/GJY1026/coda-plugins
- 本仓库固定引用的上游提交：`6773e41ee71cad12a3b60c395608197e479b62d4`
- 上游包路径：`plugins/bodian.codaplugin`（版本 `1.0.2`）
- 上游包 SHA-256：`d5115156f00ab303f95cd5f076a319b164fc8bc52b94d4b6a7d2c3eb610e0f7d`
- 原包清单中标注的作者字段：`coda-plugins`
- 原插件说明注明：请求签名与登录流程移植自 `Mintcolour/bodian-music-api`（AGPL-3.0；亦见 Coda 仓库 `ThirdPartyNotices` 对该项目的索引说明）。
- 上游未公开独立的波点插件源码仓库。`upstream/v1.0.2/` 中的 `plugin.json` 与 `index.js` 是从上述 `.codaplugin`（标准 ZIP 容器）中**原样解包、未经修改**的文件。

## 3. 修改说明（按 AGPL-3.0 要求记录）

- 修改后版本号：`1.0.3`（清单 `author` 标记为 `coda-plugins (session fix by swz637)`）。
- 修改文件：根目录 `index.js` 与 `plugin.json`（`index.js` 初始由 `scripts/build.py` 从上游 `1.0.2` 自动打补丁生成，具体补丁逻辑见 `apply_session_fix`）。
- 修改要点：插件登录会话持久化存储与恢复、扫码确认即写入会话、`status=3` 未登录区分报错、`11027` 业务失效处理、`freeSign` 解码。
- 许可证：本仓库衍生源码与构建产物整体按 **AGPL-3.0-or-later** 发布（见 `LICENSE`），保留原代码及文件头声明。

## 4. 免责声明

本项目为社区插件的整理与修复分支，仅供个人学习、测试与合法备份。与酷我音乐、波点音乐、腾讯音乐娱乐及其关联方无任何隶属或授权关系。请遵守各平台用户协议与版权法规，不要将本插件用于未经授权的复制或分发受保护内容。
