[简体中文](README.md) · **English**　 /　 2.0.0-beta.2　 /　 Windows x64　 /　 [Apache-2.0](LICENSE)

# Molly Tea · Monthly Close Assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-en-dark.svg">
  <img alt="Why can only one total count for a day, and how can I check it after a restart?" width="100%" src="docs/cover-en-light.svg">
</picture>

Two reports disagree about the same day. Adding both would inflate sales. Overwriting the first would lose evidence. The assistant keeps both documents and asks which total the draft should use.

**Try a synthetic case first.** It creates disposable workbooks and needs no model key.

## Run it with a coding agent

Paste this into a coding agent that can run commands locally.

```text
Reproduce main from https://github.com/yuxuan6426/molly-psi-bot on Windows.
Use D:/StoreLab/molly-psi-bot as a persistent workspace. Preserve any existing changes.
Read README.en.md and AGENTS.md. Follow the README to run tools/check.py in a dedicated Python environment.
Use synthetic cases only. Do not read real ledgers, upload documents, set credentials or sign off on a period.
Refer to https://github.com/yuxuan6426/molly-psi-bot/blob/main/tests/conflicts.py
Why can only one total count for a day, and how can I check it after a restart?
Report the exact commands, observed output and evidence. Identify fields to map for a new store export.
```

## Follow one transaction

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/flow-en-dark.svg">
  <img alt="Intake, reconciliation, review and result verification" width="100%" src="docs/flow-en-light.svg">
</picture>

The test creates two synthetic daily reports for **501** and **502**. Choosing the new report and reopening the ledger returns 502. Keeping the original in a separate workspace returns 501. Neither run finalizes a month.

## At the store desk

![Molly Tea · Monthly Close Assistant](docs/desk.png)

The desktop screenshot shows an empty workspace. The Web preview uses the same chat, folder and browser entry points. The store commands and workbooks use Chinese labels.

1. **File by calendar month**　Collect purchase orders or their ZIP, stock counts, daily revenue and the previous financial workbook. Include the period in chat or put copies in the corresponding monthly folder.
2. **Resolve a conflict**　Send “请核对 2026-10 资料”. Identical content is counted once. Compare the disputed reports before choosing the new or original version. Incomplete periods show the figures that can be checked.
3. **Check the revision**　Review the finance workbook, management summary, order detail and discrepancy report. For a closed month, review the proposed revision and its effect on later periods before approving it.

**A person signs off.** Compare originals, discrepancies and the draft, then check the period and eight-character version shown in the assistant before confirming.

> Install LibreOffice in its standard Windows location for full formula recalculation. Validate material categories, units and freight rules on copies first.

## Run locally

Use Windows x64, Python 3.12 or newer and Git. Run in PowerShell. Skip the clone if you already have a checkout.

```powershell
git clone https://github.com/yuxuan6426/molly-psi-bot.git D:/StoreLab/molly-psi-bot
Set-Location D:/StoreLab/molly-psi-bot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -B tools/check.py
```

Check for `采用新版 502 persisted / 保留原版 501 persisted` · [ See the example ](tests/conflicts.py)

For the chat UI, use Node.js 24 and pnpm 10.33.0. From the repository root run

```powershell
pnpm --dir app install --frozen-lockfile --ignore-scripts
node tools/start.mjs
```

Open `http://127.0.0.1:18832/`. Wait for the local backend. Configure your own provider in Settings for AI chat. Try “请核对 2026-10 资料”. Press Ctrl+C to stop.

## Adapt to a different store

- [Chat entry](app/server/store-workspace-mcp.ts)　Trace attachments, periods and draft requests.
- [Month bridge](runtime/native/month.py)　Check the inputs and results passed between the app and engine.
- [Calculation engine](runtime/suite/molly_engine.py)　Follow file recognition, workbook creation and result verification.
- [Category rules](runtime/suite/category_rules.json)　Map the example to local categories and retest on copies.
- [Regression checks](tools/check.py)　Verify file digests and replay synthetic data.

After reviewing changes to the engine or rules, update their SHA-256 entries and rerun the checks. Keep site-specific configuration off public branches. [Manifest](runtime/config/asc-suites-manifest.json)

## Data and version boundaries

The public source contains an empty-workspace screenshot and generated examples. It excludes store originals, real closing reports, account state and credentials. Web data lives under `.local/`. Run on a trusted computer. External providers may receive chat and related context. Check store authorization before connecting one.

This branch provides Web development sources and standalone accounting tests. The historical v1.0.0 installer predates this code. This is an independent project. Brand names identify the use cases.

Based on [OpenMausBot 0.1.209](app/UPSTREAM_PROVENANCE.json) · [NOTICE](NOTICE) · [Lucide](LICENSE-lucide) · [Third-party licenses](app/third_party/) · [Changes](CHANGES.md)
