[English](README.en.md) · [在线产品页](https://yuxuan6426.github.io/molly-psi-bot/)

# 茉莉奶白门店月结助手

[![下载 Windows 安装包 v1.0.0](https://img.shields.io/badge/Windows-v1.0.0-2f6f54?style=for-the-badge)](https://github.com/yuxuan6426/molly-psi-bot/releases/latest/download/molly-psi-bot-setup-1.0.0.exe)

月末，订货、盘点和营收资料常常分散在多个文件里。把本月资料放进一个文件夹，助手会按茉莉奶白的工作流整理月结报表、订货汇总和核对结果，并把需要店员判断的差异单独列出。

## 以前与现在

- 以前，店员逐份打开资料，反复汇总和核对。
- 现在，提供一个资料文件夹即可集中生成结果，店员把时间留给需要判断的事项。

## 开始使用

下载安装包并启动。首次打开会载入茉莉奶白月结协作团队。配置自己的模型服务后，选择本月资料文件夹。原始文件保留在本机，结果写入同级的产出文件夹。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture-zh-dark.svg">
  <img alt="茉莉奶白月结工作流" src="assets/architecture-zh-light.svg" width="100%">
</picture>

## 相关项目

- [茉莉奶白 ASC 工作流](https://github.com/yuxuan6426/molly-store-psi)
- [巴黎贝甜 ASC 工作流](https://github.com/yuxuan6426/paris-baguette-psi)
- [樊登书店 ASC 工作流](https://github.com/yuxuan6426/fandeng-bookstore-psi)
- [巴黎贝甜月结助手](https://github.com/yuxuan6426/paris-baguette-psi-bot) · [樊登书店月结助手](https://github.com/yuxuan6426/fandeng-psi-bot)

Apache-2.0。仓库保留上游 LICENSE 与 NOTICE。

<details>
<summary>开发者说明</summary>

源码基于 OpenMausBot v0.1.209。需要 Node.js 24 与 pnpm 10。运行 pnpm install 后使用 pnpm dev 启动。

</details>
