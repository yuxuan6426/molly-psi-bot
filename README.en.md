[简体中文](README.md) · **English**　/　2.0.0-beta.2　/　Windows x64　/　[Product Page](https://yuxuan6426.github.io/molly-psi-bot/?lang=en)　/　[Apache-2.0](LICENSE)

# Molly Tea Store Workbench

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/cover-en-dark.svg">
  <img alt="Molly Tea Store Workbench" width="100%" src="docs/cover-en-light.svg">
</picture>

Two daily reports arrive for the same date with different totals. Overwriting loses evidence; summing inflates sales. The workbench keeps both originals and lets you pick which total enters the close draft.

**This repository is the local chat workbench and accounting assistant edition** (runs synthetic checks with zero model keys). For a headless CLI and AI-agent skill edition with local rule persistence, see [**Molly Tea Monthly Close Skill**](https://github.com/yuxuan6426/molly-store-psi) ([Product Page](https://yuxuan6426.github.io/molly-store-psi/?lang=en)).

## Reproduce with a coding agent

Paste this prompt into an AI coding agent that can run local commands (Codex, Claude Code, Antigravity, etc.):

```text
Reproduce main from https://github.com/yuxuan6426/molly-psi-bot on Windows in a permanent workspace at D:/StoreLab/molly-psi-bot (preserve any existing local work).
Read README.en.md and AGENTS.md, then run tools/check.py in a dedicated Python virtual environment as documented.
Use synthetic cases only. Do not access real ledgers, upload documents, set model keys or sign off on a period.
Refer to https://github.com/yuxuan6426/molly-psi-bot/blob/main/tests/conflicts.py and explain: Why can only one total count for a day, and how can I verify the choice after a restart?
Report the exact commands, observed output and verification evidence, plus which fields to map for another store export.
```

## Follow one transaction

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/flow-en-dark.svg">
  <img alt="Molly Tea Monthly Close Flow" width="100%" src="docs/flow-en-light.svg">
</picture>

The synthetic check creates two daily reports for **501** and **502** in a temporary directory. Selecting the new report and reopening the ledger returns 502; keeping the original in a fresh ledger returns 501. Neither run finalizes a month.

## At the store desk

![Molly Tea Store Workbench](docs/desk.png)

The screenshot shows an empty desktop workspace. The Web preview shares the same chat interface, monthly folder and browser entry points. Store commands and workbook labels are in Chinese.

1. **File by calendar month** — Collect purchase orders (Excel or ZIP), stock counts, daily revenue and the prior financial workbook. State the period in chat or place copies in the monthly folder.
2. **Resolve conflicts first** — Send `请核对 2026-10 资料`. Identical files deduplicate by content; when daily revenue conflicts appear, inspect both originals before choosing the new or original version.
3. **Review draft and version** — Generate the close draft once files are complete. Check the finance workbook, manager summary, order detail and discrepancy report before signing off.

**A person signs off.** Compare originals, discrepancies and the draft, then confirm the period and eight-character version shown in the workbench before approving.

> Full formula recalculation requires LibreOffice on Windows in its standard installation directory. Validate material categories, units and freight rules on copies first.

## Run and verify locally

Requires Windows x64, Python 3.12+ and Git. Run in PowerShell (skip cloning if you already have a checkout):

```powershell
git clone https://github.com/yuxuan6426/molly-psi-bot.git D:/StoreLab/molly-psi-bot
Set-Location D:/StoreLab/molly-psi-bot
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -B tools/check.py
```

Check for `采用新版 502 persisted / 保留原版 501 persisted` · [Inspect test source](tests/conflicts.py)

To launch the local chat workbench, also install Node.js 24 and pnpm 10.33.0 and run from the repository root:

```powershell
pnpm --dir app install --frozen-lockfile --ignore-scripts
node tools/start.mjs
```

Open `http://127.0.0.1:18832/` and wait for the local backend. Configure your own model provider in Settings for AI chat, try `请核对 2026-10 资料`, and press `Ctrl+C` to stop.

## Adapt to another store format

- **[Chat entry](app/server/store-workspace-mcp.ts)** — Track attachments, accounting periods and draft requests
- **[Month bridge](runtime/native/month.py)** — Validate inputs and outputs passed to the engine
- **[Calculation engine](runtime/suite/molly_engine.py)** — File classification, workbook build and formula verification
- **[Category rules](runtime/suite/category_rules.json)** — Replace example rules with store categories on copies first
- **[Regression check](tools/check.py)** — Verify SHA-256 digests and replay synthetic cases

After reviewing changes to the engine or rules, update SHA-256 digests in [the manifest](runtime/config/asc-suites-manifest.json) and rerun checks. Keep store-specific configuration off public branches.

## Data and version boundaries

The public repository contains sanitized source code, an empty-workspace screenshot and synthetic examples. It excludes store originals, real closing reports, accounts and credentials. Web state lives under `.local/`. Run on a trusted machine; connecting an external model provider sends chat context to that provider, so confirm store authorization first.

This branch provides Web development sources and standalone accounting checks. The historical `v1.0.0` installer predates this branch. This is an independent open-source project; brand names identify the use cases.

## Dual edition and sibling stores

- **[Molly Tea Monthly Close Skill](https://github.com/yuxuan6426/molly-store-psi)** `CLI & AI Agent Skill` · [Product Page](https://yuxuan6426.github.io/molly-store-psi/?lang=en)  
  Headless CLI and AI-agent skill edition for the same store format with local rule persistence.
- **[Fandeng Bookstore Workbench](https://github.com/yuxuan6426/fandeng-psi-bot)** `Bot Workbench` · [Product Page](https://yuxuan6426.github.io/fandeng-psi-bot/?lang=en)  
  POS deduplication, suspect-cost review drafts and finance confirmation
- **[Paris Baguette Workbench](https://github.com/yuxuan6426/paris-baguette-psi-bot)** `Bot Workbench` · [Product Page](https://yuxuan6426.github.io/paris-baguette-psi-bot/?lang=en)  
  26th–25th cutoff accounting, dual counts and carryover verification

Based on [OpenMausBot 0.1.209](app/UPSTREAM_PROVENANCE.json) · [NOTICE](NOTICE) · [Lucide](LICENSE-lucide) · [Third-party licenses](app/third_party/) · [Changes](CHANGES.md)
