# 茉莉奶白月度进销存发财务报表套件（molly-store-psi）

专为**茉莉奶白**门店设计的独立自增长 ASC 2.0 财务进销存套件。详见 [茉莉奶白口径规范](okf/molly-rules.md) 与 [活公式零错误不变量](okf/formula-invariants.md)。

## AI-Native 一键单目录运行（推荐 · 同级目录自动产出）

门店人员只需将当月订货单压缩包（`.zip`）、系统盘点单（`.xlsx`）与月度营收表放入一个目录，运行一条命令即可在同级 `<输入目录名>_产出` 自动输出全部成果（自动识别年月、自动扫描同级上月发财务表滚账结转）：

```bash
node "<suite>/run-folder.mjs" "<当月输入目录>"
```

- 自动输出 4 份成果至同级 `<输入目录名>_产出/`：`2026年XX月茉莉奶白入销存报表发财务.xlsx`（7 表活公式、0 错误）、`订货单明细汇总.xlsx`、`入销存管理汇报精简版.xlsx` 与 `核对与差异报告.md`。
- 若遇到陌生新品编码或需调整归类，系统将提示待归类清单；在对话中向店员确认后，通过 `evolve.mjs` 将确认规则写入本机 `rules.json` 与 OKF，下月自动命中：

```bash
node "<suite>/evolve.mjs" --proposal "<asc-rules-proposal.json>" --harness "<Harness>" --model "<Model>"
```

## 精细 CLI 调用（高级参数覆盖）

```bash
PYTHONPATH="<suite>/.local/runtime/python-libs" python "<suite>/domain/molly_engine.py" prepare \
  --year 2026 --month 11 \
  --input-dir "<输入目录>" \
  --output-dir "<输出目录>" \
  --prior-finance "<上月发财务.xlsx>" \
  --job "<输出目录>/job.json" --brief

node "<suite>/asc.mjs" plan --project "<输出目录>" --task molly-202611 --goal "生成2026年11月茉莉奶白发财务报表" \
  --input "job.json" --output "manifest.json"
node "<suite>/asc.mjs" run --project "<输出目录>" --task molly-202611
node "<suite>/asc.mjs" status --project "<输出目录>" --task molly-202611
```

## 独立自增长规则键（`rules.json`）

- `customCategoryOverrides`：`{"<物品编码>": "食品类" | "物耗类"}`，永久沉淀茉莉奶白陌生新品归类
- `orderDateBasis`：`order_date`（默认）/ `expected_ship_date` / `all`
- `includeWaterFeeInSubtotal`（默认 `true`）、`autoFreightFromOrders`（默认 `true`）、`preferExcelOverPdf`（默认 `true`）、`strictUnknownCategory`（默认 `true`）
