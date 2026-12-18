from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from typing import Any
import zipfile

from openpyxl import Workbook, load_workbook

from psi_catering import run_catering_psi
from psi_common import audit_workbook, deduplicate_excel_over_pdf, resolve_policy, sha256_file


def emit(value: Any) -> None:
    print(json.dumps(value, ensure_ascii=False, allow_nan=False, sort_keys=True))


def _detect_molly_role(path: Path) -> str:
    name = path.name
    if path.suffix.lower() == ".zip":
        return "orders"
    if path.suffix.lower() not in {".xlsx", ".xlsm"}:
        return "other"
    if "营收" in name:
        return "revenues"
    if "盘点" in name or "苏州张家" in name:
        return "counts"
    if "发财务" in name:
        return "finance_candidate"
    if "订货单" in name and "汇总" not in name:
        return "orders"
    return "other"


def prepare_job(args: argparse.Namespace) -> dict[str, Any]:
    input_dir = Path(args.input_dir).resolve()
    output_dir = Path(args.output_dir).resolve()
    raw_files = sorted(
        p.resolve() for p in input_dir.iterdir()
        if p.is_file() and not p.name.startswith("~$") and p.suffix.lower() in {".xlsx", ".xlsm", ".zip", ".pdf"}
    )
    kept, skipped_pdfs = deduplicate_excel_over_pdf(raw_files, prefer_excel=True)
    hashes: dict[str, str] = {}
    inputs: dict[str, Any] = {"orders": [], "counts": [], "revenues": [], "prior_finance": None, "bootstrap_baseline": None}
    fin_cands: list[Path] = []
    ignored: list[str] = []

    def reg(p: Path) -> str:
        s = str(p.resolve())
        hashes[s] = sha256_file(p)
        return s

    for p in kept:
        role = _detect_molly_role(p)
        if role == "orders":
            inputs["orders"].append(reg(p))
        elif role == "counts":
            inputs["counts"].append(reg(p))
        elif role == "revenues":
            inputs["revenues"].append(reg(p))
        elif role == "finance_candidate":
            fin_cands.append(p)
        else:
            ignored.append(p.name)

    if args.prior_finance:
        inputs["prior_finance"] = reg(Path(args.prior_finance))
    if args.bootstrap_baseline:
        inputs["bootstrap_baseline"] = reg(Path(args.bootstrap_baseline))
    if not inputs["prior_finance"] and not inputs["bootstrap_baseline"] and fin_cands:
        tag = f"{args.year}年{args.month}月"
        m = next((p for p in fin_cands if tag in p.name), None)
        if m:
            inputs["bootstrap_baseline"] = reg(m)
        else:
            inputs["prior_finance"] = reg(fin_cands[0])

    exp_cfg = json.loads(Path(args.expenses).read_text(encoding="utf-8-sig")) if args.expenses else {}
    job = {
        "version": 1, "store": "molly", "year": args.year, "month": args.month,
        "period_start": args.period_start, "period_end": args.period_end,
        "preparer": args.preparer or "", "output_dir": str(output_dir),
        "export_order_audit": not args.no_order_audit, "export_brief": bool(args.brief),
        "inputs": inputs, "input_hashes": hashes, "skipped_pdfs": skipped_pdfs,
        "ignored_files": ignored, "expenses_config": exp_cfg,
    }
    validate_job(job, {})
    jp = Path(args.job).resolve()
    jp.parent.mkdir(parents=True, exist_ok=True)
    jp.write_text(json.dumps(job, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return job


def validate_job(job: dict[str, Any], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    policy = resolve_policy(rules)
    if not isinstance(job, dict) or job.get("version") != 1 or job.get("store") != "molly":
        raise ValueError("Invalid molly-store-psi job")
    for raw_p, expected_sha in job.get("input_hashes", {}).items():
        p = Path(raw_p)
        if not p.is_file() or sha256_file(p) != expected_sha:
            raise ValueError(f"Input file hash changed: {p.name}")
    return policy


def run_job(job: dict[str, Any], rules: dict[str, Any] | None = None) -> dict[str, Any]:
    return run_catering_psi(job, validate_job(job, rules))


def verify_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    artifacts = manifest.get("artifacts", [])
    if not artifacts:
        raise ValueError("No artifacts in manifest")
    checked = []
    for art in artifacts:
        p = Path(art["path"])
        if not p.is_file() or sha256_file(p) != art["sha256"]:
            raise ValueError(f"Artifact missing or hash mismatch: {p.name}")
        if p.suffix.lower() == ".xlsx":
            aud = audit_workbook(p)
            if aud["error_count"] > 0:
                raise ValueError(f"Workbook errors in {p.name}: {aud['errors'][:3]}")
            if art["role"] == "finance_workbook":
                req = {"月报表", "汇总", "食品类", "物耗类", "物料盘点结果", "物料入库-食品", "物料入库-物耗"}
                if not (req <= {s["sheet"] for s in aud["sheets"]}):
                    raise ValueError("Missing required Molly finance sheets")
            checked.append({"file": p.name, "formulas": aud["total_formulas"], "errors": aud["error_count"]})
    return {"ok": True, "store": "molly", "checked": checked}


def _xlsx_bytes(sheets: dict[str, list[list[Any]]]) -> bytes:
    wb = Workbook()
    first = True
    for sn, rows in sheets.items():
        ws = wb.active if first else wb.create_sheet(sn)
        ws.title = sn
        first = False
        for row in rows:
            ws.append(row)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def run_selftest(rules: dict[str, Any] | None = None) -> list[str]:
    checks: list[str] = []
    active = resolve_policy(rules or {})
    merged = resolve_policy({"a": {"orderDateBasis": "expected_ship_date"}, "b": {"customCategoryOverrides": {"019990001": "食品类"}}})
    assert merged["orderDateBasis"] == "expected_ship_date" and merged["customCategoryOverrides"]["019990001"] == "食品类"
    for bad in ({"a": {"badKey": 1}}, {"a": {"orderDateBasis": "order_date"}, "b": {"orderDateBasis": "all"}}):
        try:
            resolve_policy(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected error for {bad}")
    checks.append("molly-rules-schema-and-conflict-guards")

    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        f1, f2 = root / "a.xlsx", root / "a.pdf"
        f1.write_bytes(b"x"); f2.write_bytes(b"y")
        kept, skipped = deduplicate_excel_over_pdf([f1, f2], True)
        assert kept == [f1] and len(skipped) == 1
        checks.append("molly-excel-over-pdf-dedup")

        mi, mo = root / "in", root / "out"
        mi.mkdir()
        o1 = _xlsx_bytes({"Sheet0": [
            ["门店-订货单DH26110101"], ["供货机构", "米乐", "订货机构", "示例门店", "订单日期", "2026/11/05"],
            ["合计金额", 320.0, "配送费用", 170.0, "配送自定义费用", 5.5],
            ["序号", "物品编码", "物品名称", "规格型号", "物品类别", "订货单位", "订货数量", "接单数量", "合计金额", "折后合计金额", "供货机构", "基准单位", "基准单位数量", "预计发货日期"],
            [1, "010103035", "冷牛乳", "1L*12", "奶制品类", "箱", 1, 1, 120.0, 120.0, "米乐", "瓶", 12, "2026/11/06"],
            [2, "020101181", "中空纸杯", "500个", "纸杯类", "箱", 1, 1, 200.0, 200.0, "米乐", "个", 500, "2026/11/06"],
        ]})
        o2 = _xlsx_bytes({"Sheet0": [
            ["门店-订货单DH26113099"], ["供货机构", "米乐", "订货机构", "示例门店", "订单日期", "2026/11/30"],
            ["合计金额", 180.0, "配送费用", 170.0, "配送自定义费用", 0.0],
            ["序号", "物品编码", "物品名称", "规格型号", "物品类别", "订货单位", "订货数量", "接单数量", "合计金额", "折后合计金额", "供货机构", "基准单位", "基准单位数量", "预计发货日期"],
            [1, "010103035", "冷牛乳", "1L*12", "奶制品类", "箱", 1, 1, 130.0, 130.0, "米乐", "瓶", 12, "2026/12/01"],
            [2, "61088888", "神秘跨界新品", "", "成品套餐", "套", 1, 1, 50.0, 50.0, "米乐", "套", 1, "2026/12/01"],
        ]})
        zp = mi / "单据附件.zip"
        with zipfile.ZipFile(zp, "w") as zf:
            zf.writestr("o1.xlsx", o1); zf.writestr("o2.xlsx", o2)
        cnt_b = _xlsx_bytes({"Sheet0": [
            ["盘点单PD26113001"], ["单据编号", "PD26113001", "盘点日期", "2026/11/30", "实盘金额", 200.0],
            ["序号", "物品编码", "物品名称", "规格型号", "物品类别", "实盘合计数", "实盘合计单位", "实盘金额"],
            [1, "010103035", "冷牛乳", "", "奶制品类", 10, "瓶", 100.0],
            [2, "020101181", "中空纸杯", "", "纸杯类", 200, "个", 80.0],
        ]})
        c1, c2 = mi / "盘点单.xlsx", mi / "盘点单(1).xlsx"
        c1.write_bytes(cnt_b); c2.write_bytes(cnt_b)
        rev = mi / "营收.xlsx"
        rev.write_bytes(_xlsx_bytes({"11月": [["营收"], ["序号", "部门", "日期", "营业收入", "合计"], [], [1, "茉莉奶白", "2026-11-01", 3000.75, 3000.75], ["合计", None, None, 3000.75, 3000.75]]}))
        prior = mi / "10月发财务.xlsx"
        prior.write_bytes(_xlsx_bytes({
            "食品类": [["10月"], ["序号", "物料名称", "物料编码", "类别", "购买日期", "存放位置", "单位", "上月结存", None, None, "本月购进", None, None, "本月领出", None, None, "内部转入", None, None, "盘盈", None, None, "本月结存", None, None], [None]*7 + ["数量", "单价", "金额"]*6, [1, "冷牛乳", 10103035, "食品类", None, None, "瓶", 0, 0, 0, 6, 10, 60, 0, 0, 0, 0, 0, 0, 0, 0, 0, 6, 10, 60], ["合计"]],
            "物耗类": [["10月"], ["序号", "物料名称", "物料编码", "类别", "购买日期", "存放位置", "单位", "上月结存", None, None, "本月购进", None, None, "本月领出", None, None, "内部转入", None, None, "盘盈", None, None, "本月结存", None, None], [None]*7 + ["数量", "单价", "金额"]*6, [1, "中空纸杯", 20101181, "物耗类", None, None, "个", 0, 0, 0, 100, 0.4, 40, 0, 0, 0, 0, 0, 0, 0, 0, 0, 100, 0.4, 40], ["合计"]],
        }))
        job = {"version": 1, "store": "molly", "year": 2026, "month": 11, "output_dir": str(mo), "export_order_audit": True, "export_brief": True, "inputs": {"orders": [str(zp)], "counts": [str(c1), str(c2)], "revenues": [str(rev)], "prior_finance": str(prior), "bootstrap_baseline": None}, "input_hashes": {str(p): sha256_file(p) for p in (zp, c1, c2, rev, prior)}, "skipped_pdfs": [], "expenses_config": {}}
        res = run_job(job, rules or {})
        verify_manifest(res)
        if active["orderDateBasis"] == "order_date":
            assert res["summary"]["food"]["in_amt"] == 250.0
        fin_p = next(Path(a["path"]) for a in res["artifacts"] if a["role"] == "finance_workbook")
        # Direct uncached roll-forward into Dec
        dec_job = {"version": 1, "store": "molly", "year": 2026, "month": 12, "output_dir": str(root / "dec"), "export_order_audit": False, "export_brief": False, "inputs": {"orders": [], "counts": [], "revenues": [], "prior_finance": str(fin_p), "bootstrap_baseline": None}, "input_hashes": {str(fin_p): sha256_file(fin_p)}, "skipped_pdfs": [], "expenses_config": {}}
        dec_res = run_job(dec_job, rules or {})
        verify_manifest(dec_res)
        assert abs(dec_res["summary"]["food"]["open_amt"] - res["summary"]["food"]["end_amt"]) <= 0.02
        checks.append("molly-full-cycle-split-inbound-and-uncached-rollforward")
    return checks


def main() -> None:
    parser = argparse.ArgumentParser(description="Molly Store Monthly PSI Engine")
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--year", required=True, type=int)
    p.add_argument("--month", required=True, type=int)
    p.add_argument("--input-dir", required=True)
    p.add_argument("--output-dir", required=True)
    p.add_argument("--job", required=True)
    p.add_argument("--period-start"); p.add_argument("--period-end")
    p.add_argument("--prior-finance"); p.add_argument("--bootstrap-baseline")
    p.add_argument("--expenses"); p.add_argument("--preparer")
    p.add_argument("--brief", action="store_true"); p.add_argument("--no-order-audit", action="store_true")
    for op in ("validate", "run", "verify", "test"):
        po = sub.add_parser(op)
        po.add_argument("payload", nargs="?")
        po.add_argument("--rules-json")
    args = parser.parse_args()
    if args.cmd == "prepare":
        emit(prepare_job(args)); return
    rules = json.loads(args.rules_json) if getattr(args, "rules_json", None) else {}
    if args.cmd == "test":
        emit(run_selftest(rules)); return
    raw = Path(args.payload).read_text(encoding="utf-8-sig") if args.payload else sys.stdin.read()
    payload = json.loads(raw)
    if args.cmd == "validate":
        validate_job(payload, rules); emit(payload)
    elif args.cmd == "run":
        emit(run_job(payload, rules))
    elif args.cmd == "verify":
        emit(verify_manifest(payload))


if __name__ == "__main__":
    main()
