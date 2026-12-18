[简体中文](README.md) · [Product page](https://yuxuan6426.github.io/molly-psi-bot/?lang=en)

# Molly Tea Store Monthly Close Assistant

[Download the Windows installer v1.0.0](https://github.com/yuxuan6426/molly-psi-bot/releases/latest/download/molly-psi-bot-setup-1.0.0.exe)

Month-end records often sit in separate ordering, inventory, and sales files. Give the assistant one folder for the month. It prepares Molly Tea's close report, order summary, and reconciliation results, then lists the differences that need a staff member's judgment.

## Before and after

- Before, staff opened each record, combined figures, and checked the same details repeatedly.
- Now, one folder produces a consistent set of results, leaving staff time for decisions that need a person.

## Get started

Install and launch the app. The first run loads the Molly Tea close team. Add your own model provider, then choose this month's records folder. Original files stay on this computer, and results are written to a sibling output folder.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-en-dark.svg">
  <img alt="Molly Tea monthly close workflow" src="assets/architecture-en-light.svg" width="100%">
</picture>

## Related projects

- [Molly Tea ASC workflow](https://github.com/yuxuan6426/molly-store-psi)
- [Paris Baguette ASC workflow](https://github.com/yuxuan6426/paris-baguette-psi)
- [Fan Deng Bookstore ASC workflow](https://github.com/yuxuan6426/fandeng-bookstore-psi)
- [Paris Baguette assistant](https://github.com/yuxuan6426/paris-baguette-psi-bot) · [Fan Deng Bookstore assistant](https://github.com/yuxuan6426/fandeng-psi-bot)

Apache-2.0. The upstream LICENSE and NOTICE remain in this repository.

<details>
<summary>Developer notes</summary>

Built from OpenMausBot v0.1.209. Requires Node.js 24 and pnpm 10. Run pnpm install, then pnpm dev.

</details>
