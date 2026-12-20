**简体中文** · [English](README.en.md)　 /　 2.0.0-beta.2　 /　 Windows x64　 /　 [Apache-2.0](LICENSE)

# 茉莉奶白门店月结助手

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-zh-dark.svg">
  <img alt="同日两份营收数据，为什么只能选一份？如何在重启后核实选择？" width="100%" src="docs/cover-zh-light.svg">
</picture>

同一天收到两份营业日报，金额却不同。覆盖原件会丢掉依据，相加又会重复记账。助手保留两份资料，等你选定一份，再把结果带入月结草稿。

**先用虚构单据试跑。** 无需模型密钥，测试会在临时目录中生成工作簿。

## 让 AI 帮你跑一遍

把下面这段复制给能在本机执行命令的 AI 助手。

```text
请在 Windows 上复现 https://github.com/yuxuan6426/molly-psi-bot 的 main 分支。
将项目放在固定目录 D:/StoreLab/molly-psi-bot。如目录已有内容，先核对远端和修改，保留本地工作。
先读 README.md 和 AGENTS.md，按 README 用独立 Python 环境运行 tools/check.py。
仅使用合成案例，禁止访问真实账本、上传单据、配置密钥或确认定稿。
结合 https://github.com/yuxuan6426/molly-psi-bot/blob/main/tests/conflicts.py 解释
同日两份营收数据，为什么只能选一份？如何在重启后核实选择？
请给出实际命令、关键输出和核对依据，再告诉我接入自己的导出格式需要调整哪些字段。
```

## 跟着一笔业务走

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/flow-zh-dark.svg">
  <img alt="收件、核对、人工复核和结果回查" width="100%" src="docs/flow-zh-light.svg">
</picture>

演示会在临时目录创建两份同日报表，金额分别为 **501 元**和 **502 元**。选择新版后重新打开账本，应读到 502。换一个空账本选择原版，应读到 501。两轮都没有生成定稿。

## 从门店工作台开始

![茉莉奶白门店月结助手](docs/desk.png)

上图是桌面版空工作区。Web 预览沿用同一套对话、工作文件夹和浏览器入口。

1. **归档当月资料**　按自然月整理订货单或订货 ZIP、盘点表、日营收和上期财务表。把账期写在聊天里，或把副本放入工作文件夹的对应月份。
2. **核对冲突**　发「请核对 2026-10 资料」。同一附件按内容去重。若提示营收冲突，先看原始日报，再按提示选择「采用新版」或「保留原版」。缺件时先看已核实部分。
3. **交付与更正**　资料齐备后准备月结草稿，核对财务表、管理汇报、订货明细和差异报告。已结月份如需更正，先看修订稿及对后续月份的影响，再确认。

**定稿由负责人决定。** 先核对原件、差异和草稿，确认账期与当前八位版本号后再按界面提示操作。

> 完整月结的公式复算需要 Windows 版 LibreOffice，默认安装位置为程序文件夹下的 LibreOffice。首次接入先用副本核对物料分类、计量单位和运费规则。

## 在本机运行

使用 Windows x64、Python 3.12 或更高版本和 Git。在 PowerShell 中执行，已有工作副本时跳过克隆。

```powershell
git clone https://github.com/yuxuan6426/molly-psi-bot.git D:/StoreLab/molly-psi-bot
Set-Location D:/StoreLab/molly-psi-bot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -B tools/check.py
```

对照输出 `采用新版 502 persisted / 保留原版 501 persisted` · [ 查看示例源码 ](tests/conflicts.py)

需要对话界面时，加装 Node.js 24 和 pnpm 10.33.0，再从仓库根目录运行

```powershell
pnpm --dir app install --frozen-lockfile --ignore-scripts
node tools/start.mjs
```

访问 `http://127.0.0.1:18832/`。首次启动等待本机后端就绪。需要智能问答时，在设置中添加自己的模型。试着发送「请核对 2026-10 资料」。用 Ctrl+C 停止服务。

## 接入另一家门店

- [对话入口](app/server/store-workspace-mcp.ts)　跟踪附件、账期和草稿请求。
- [月结入口](runtime/native/month.py)　核对传给业务引擎的参数和结果。
- [核算规则](runtime/suite/molly_engine.py)　从文件角色识别、工作簿生成到结果校验。
- [分类配置](runtime/suite/category_rules.json)　用本店允许的分类替换示例配置，先在副本中复算。
- [回归测试](tools/check.py)　核对文件指纹，再用虚构单据回放。

修改核算源码或规则后，先审阅差异，再更新对应清单中的 SHA-256 并重跑测试。不要在公开分支提交门店专属配置。 [校验清单](runtime/config/asc-suites-manifest.json)

## 数据与版本边界

公开版包含脱敏源码、空工作台图片和代码生成的示例。原始表格、真实月结结果、工作区、账号和密钥均不随仓库分发。Web 数据位于 `.local/`。仅在可信的本机上运行。启用外部模型可能把对话和相关资料发给所选服务商，接入前先确认门店授权。

本分支提供 Web 开发版和独立核算测试。历史 v1.0.0 安装包与本分支不同。此项目为独立实践，品牌名称用于说明应用场景。

基于 [OpenMausBot 0.1.209](app/UPSTREAM_PROVENANCE.json) · [NOTICE](NOTICE) · [Lucide](LICENSE-lucide) · [Third-party licenses](app/third_party/) · [Changes](CHANGES.md)
