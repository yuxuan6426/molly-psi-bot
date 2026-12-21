**简体中文** · [English](README.en.md)　/　2.0.0-beta.2　/　Windows x64　/　[产品页](https://yuxuan6426.github.io/molly-psi-bot/)　/　[Apache-2.0](LICENSE)

# 茉莉奶白月结工作台

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-zh-dark.svg">
  <img alt="茉莉奶白月结工作台" width="100%" src="docs/cover-zh-light.svg">
</picture>

同一天收到两份营业日报，金额却不同。覆盖原件会丢掉依据，相加又会重复记账。工作台保留两份原件，等你选定一份生效，再将结果带入月结草稿。

**本仓库为本机对话工作台与核算助手形态**（支持先用合成单据无密钥试跑）。如果你习惯在命令行或 AI 编程助手中直接处理目录并沉淀本机规则，可使用同店 [**茉莉奶白月结 Skill**](https://github.com/yuxuan6426/molly-store-psi)（[产品页](https://yuxuan6426.github.io/molly-store-psi/)）。

## 交给 AI 助手一键复现

将下面这段提示词复制给能在本机执行命令的 AI 助手（如 Codex、Claude Code、Antigravity 等）：

```text
请在 Windows 上复现 https://github.com/yuxuan6426/molly-psi-bot 的 main 分支，放到固定永久目录 D:/StoreLab/molly-psi-bot（如目录已有内容，先核对远端与本地改动，保留已有工作）。
先读 README.md 与 AGENTS.md，按说明在独立 Python 虚拟环境中运行 tools/check.py。
仅使用合成案例，禁止访问真实账本、上传单据、配置模型密钥或确认定稿。
结合 https://github.com/yuxuan6426/molly-psi-bot/blob/main/tests/conflicts.py 解释：同日两份营收数据，为什么只能选一份？如何在重启后核实选择？
请给出实际执行的命令、关键输出与核对依据，并说明接入自有导出格式需要调整哪些字段。
```

## 跟着一笔业务走

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/flow-zh-dark.svg">
  <img alt="茉莉奶白月结业务流程" width="100%" src="docs/flow-zh-light.svg">
</picture>

合成自检会在临时目录创建两份同日报表，金额分别为 **501 元** 与 **502 元**。选择新版后重新打开账本应读到 502；在空账本中选择原版应读到 501。两轮演示均不生成正式定稿。

## 从门店工作台开始

![茉莉奶白月结工作台](docs/desk.png)

上图为桌面版空工作区；Web 预览沿用同一套对话界面、工作文件夹与本机浏览器入口。

1. **按自然月归档资料**　整理订货单或订货 ZIP、盘点表、日营收与上期财务表，在聊天中指定账期或将副本放入对应月份的工作文件夹。
2. **核对冲突与缺件**　发送「请核对 2026-10 资料」。相同附件按内容自动去重；遇到同日营收冲突时，先查原始日报再选择「采用新版」或「保留原版」。
3. **审核草稿与版本定稿**　资料齐备后生成月结草稿，核对财务工作簿、管理简报、订货明细与差异报告；已结月份更正前先看对后续月份的影响。

**定稿始终由负责人确认。** 先核对原始单据、差异说明与草稿内容，确认账期与界面显示的八位版本号后再执行确认。

> 完整月结的公式重算需要 Windows 版 LibreOffice（默认安装于系统程序目录）。首次接入门店时，先用资料副本核对物料分类、计量单位与运费口径。

## 在本机运行与验证

需要 Windows x64、Python 3.12+ 与 Git。在 PowerShell 中运行（已有副本时跳过克隆）：

```powershell
git clone https://github.com/yuxuan6426/molly-psi-bot.git D:/StoreLab/molly-psi-bot
Set-Location D:/StoreLab/molly-psi-bot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -B tools/check.py
```

核对关键输出 `采用新版 502 persisted / 保留原版 501 persisted` · [查看验证源码](tests/conflicts.py)

如需启动本机对话工作台，额外准备 Node.js 24 与 pnpm 10.33.0，从仓库根目录运行：

```powershell
pnpm --dir app install --frozen-lockfile --ignore-scripts
node tools/start.mjs
```

启动后访问 `http://127.0.0.1:18832/`，等待本机后端就绪。需要智能问答时可在设置中填入自有模型接口；可试发「请核对 2026-10 资料」，按 `Ctrl+C` 停止服务。

## 适配其他门店格式

- **[对话入口](app/server/store-workspace-mcp.ts)**　跟踪附件、账期与草稿请求
- **[月结桥接](runtime/native/month.py)**　校验传入核算引擎的参数与结果
- **[核算引擎](runtime/suite/molly_engine.py)**　文件角色识别、工作簿生成与公式校验
- **[分类配置](runtime/suite/category_rules.json)**　按门店口径替换示例分类并在副本复算
- **[回归自检](tools/check.py)**　校验文件指纹并以合成单据回放验证

修改核算引擎或规则后，先审阅差异，再更新 [校验清单](runtime/config/asc-suites-manifest.json) 中的 SHA-256 并重跑自检；请勿向公开分支提交门店专属配置。

## 数据与版本边界

公开仓库仅包含脱敏源码、空工作台截图与代码生成的合成案例，不随仓分发原始表格、真实月结结果、账号与密钥。Web 运行数据保留在 `.local/`，请仅在可信本机运行；若启用外部模型接口，对话与相关资料将发往所选服务商，接入前请确认门店授权。

本分支提供 Web 开发版与独立核算验证，历史 `v1.0.0` 安装包早于当前分支且架构不同。本项目为独立开源实践，品牌名称仅用于说明业务场景。

## 同店双形态与同系列门店

- **[茉莉奶白月结 Skill](https://github.com/yuxuan6426/molly-store-psi)** `AI 助手与命令行套件` · [产品页](https://yuxuan6426.github.io/molly-store-psi/)  
  同一家门店的命令行与 AI 助手套件形态，适合直接对接 AI 编程助手并沉淀本机规则。
- **[樊登书店月结工作台](https://github.com/yuxuan6426/fandeng-psi-bot)** `Bot 工作台` · [产品页](https://yuxuan6426.github.io/fandeng-psi-bot/)  
  收银重复销售去重、疑似错价复核底稿与财务草稿确认
- **[巴黎贝甜月结工作台](https://github.com/yuxuan6426/paris-baguette-psi-bot)** `Bot 工作台` · [产品页](https://yuxuan6426.github.io/paris-baguette-psi-bot/)  
  上月 26 日至本月 25 日跨月切期、双盘点与跨期结存核对

基于 [OpenMausBot 0.1.209](app/UPSTREAM_PROVENANCE.json) · [NOTICE](NOTICE) · [Lucide](LICENSE-lucide) · [Third-party licenses](app/third_party/) · [Changes](CHANGES.md)
