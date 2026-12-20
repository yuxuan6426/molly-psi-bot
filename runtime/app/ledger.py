import os
import hashlib
import io
import json
import re
import shutil
import subprocess
import tempfile
import zipfile
from decimal import Decimal
from pathlib import Path

import molly_engine as engine
import psi_catering as psi
from openpyxl import load_workbook
from psi_common import parse_date, sha256_file

ROOT = Path(__file__).resolve().parents[1]
KINDS = {
    "orders": "订货单",
    "counts": "盘点单",
    "revenues": "营收表",
    "opening": "期初底稿",
}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def check_archive(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files = z.infolist()
        require(
            len(files) <= 1500 and sum(m.file_size for m in files) <= 128 * 1024**2,
            "压缩包展开过大",
        )
        for m in files:
            p = Path(m.filename)
            require(
                not p.is_absolute() and not p.drive and ".." not in p.parts,
                "压缩包路径无效",
            )
        return [
            (psi._decode_zip_name(m.filename, m.flag_bits), z.read(m))
            for m in files
            if m.filename.lower().endswith(".xlsx")
            and not Path(m.filename).name.startswith("~$")
        ]


def revenue_days(book, period):
    y, m = map(int, period.split("-"))
    title = f"{m}月"
    sheets = [book[title]] if title in book.sheetnames else list(book)
    result = {}
    for sheet in sheets:
        rows = list(sheet.values)
        idx = next(
            (
                i
                for i, row in enumerate(rows[:25])
                if "日期" in row and "营业收入" in row
            ),
            None,
        )
        if idx is None:
            continue
        current = None
        date_index = rows[idx].index("日期")
        rev_index = rows[idx].index("营业收入")
        for n, row in enumerate(rows[idx + 1 :], idx + 2):
            first = next(
                (str(v).strip() for v in row if v is not None and str(v).strip()), ""
            )
            if first in psi.TOTAL_LABELS:
                break
            if row[date_index] not in (None, ""):
                current = parse_date(row[date_index])
            amount = psi.parse_decimal(row[rev_index], None)
            if (
                current is None
                or amount is None
                or (current.year, current.month) != (y, m)
            ):
                continue
            day = current.isoformat()
            entry = result.setdefault(day, dict(amount="0", rows=[]))
            entry["amount"] = str(Decimal(entry["amount"]) + amount)
            entry["rows"].append([sheet.title, n])
    require(result, "本账期未识别到有效营收明细")
    return result


def combine_revenue(home, state, record):
    key = record["key"]
    previous = state["files"].get(key)
    existing = dict(previous.get("days", {})) if previous else {}
    conflicts = []
    for day, row in record["days"].items():
        if day in existing:
            if Decimal(row["amount"]) == Decimal(existing[day]["amount"]):
                continue
            conflicts.append(day)
        existing[day] = {**row, "sha": record["sha"]}
    if previous and existing == previous.get("days"):
        return
    candidate = dict(
        record,
        days=existing,
        lines=len(existing),
        amount=str(sum(Decimal(r["amount"]) for r in existing.values())),
    )
    if conflicts:
        candidate["overlap"] = conflicts
        state["conflicts"][key] = candidate
    else:
        state["files"][key] = candidate


def revenue_complete(state):
    import calendar

    y, m = map(int, state["period"].split("-"))
    file = state["files"].get("revenues")
    return bool(file) and len(file.get("days", {})) == calendar.monthrange(y, m)[1]


def write_daily(file, rows):
    import datetime

    from openpyxl import Workbook

    book = Workbook()
    sheet = book.active
    sheet.append(["日期", "营业收入"])
    for day, r in sorted(rows.items()):
        sheet.append([datetime.date.fromisoformat(day), Decimal(r["amount"])])
    book.save(file)


def classify(data, period):
    check_archive(data)
    y, m = map(int, period.split("-"))
    book = load_workbook(
        io.BytesIO(data), read_only=True, data_only=True, keep_links=False
    )
    try:
        if {"食品类", "物耗类"} <= set(book.sheetnames):
            title = str(
                book["月报表"]["A1"].value
                if "月报表" in book
                else book["食品类"]["A1"].value
            )
            require("巴黎贝甜" not in title and "樊登" not in title, "非本店底稿")
            match = re.search(r"(\d{4})年(\d+)月", title)
            if match:
                require(
                    tuple(map(int, match.groups())) == (y, m),
                    "底稿账期不同，请切换账期",
                )
            return "opening", "opening", {}
        for ws in book:
            rows = list(ws.iter_rows(max_row=24, values_only=True))
            txt = " ".join(str(c) for row in rows for c in row if c is not None)
            require(
                "巴黎贝甜" not in txt and "樊登书店" not in txt, "该资料属于其他门店"
            )
            if "物品编码" in txt and "实盘合计数" in txt:
                meta = {
                    str(r[i]): r[i + 1] for r in rows for i in range(0, len(r) - 1, 2)
                }
                dt = parse_date(meta.get("盘点日期"))
                if dt:
                    require(dt.strftime("%Y-%m") == period, "盘点单月份不符")
                values = list(ws.values)
                start = next(i for i, r in enumerate(values) if "实盘合计数" in r)
                columns = values[start]
                details = [
                    r for r in values[start + 1 :] if r[columns.index("物品编码")]
                ]
                serials = (
                    [int(r[columns.index("序号")]) for r in details]
                    if "序号" in columns
                    else []
                )
                total = (
                    sum(
                        (
                            psi.parse_decimal(r[columns.index("实盘金额")], Decimal(0))
                            for r in details
                        ),
                        Decimal(0),
                    )
                    if "实盘金额" in columns
                    else None
                )
                declared = psi.parse_decimal(meta.get("实盘金额"), None)
                complete = (
                    meta.get("盘点类型") == "全部盘点"
                    and bool(details)
                    and (not serials or serials == list(range(1, len(details) + 1)))
                    and all(
                        psi.parse_decimal(r[columns.index("实盘合计数")], None)
                        is not None
                        for r in details
                    )
                    and (
                        declared is None
                        or total is None
                        or abs(total - declared) <= Decimal(".01")
                    )
                )
                normalized = json.dumps(
                    values[start:], default=str, ensure_ascii=False
                ).encode()
                return (
                    "counts",
                    "count/" + str(meta.get("单据编号") or "盘点"),
                    {
                        "body": hashlib.sha256(normalized).hexdigest(),
                        "complete": complete,
                        "lines": len(details),
                        "amount": str(total),
                    },
                )
            if "订单日期" in txt and "订货" in txt:
                parsed = psi.parse_order_sheet(ws, "导入", "molly")
                if parsed["orders"]:
                    o = parsed["orders"][0]
                    require(
                        o["order_date"] and parsed["lines"],
                        "订货单缺少单据日期或有效明细",
                    )
                    return (
                        "orders",
                        "order/" + o["order_id"],
                        {
                            "date": o["order_date"],
                            "amount": str(o["detail_amount"]),
                            "lines": len(parsed["lines"]),
                            "items": {x["code"]: x["name"] for x in parsed["lines"]},
                        },
                    )
            if "日期" in txt and "营业收入" in txt:
                return "revenues", "revenues", {"days": revenue_days(book, period)}
        raise ValueError("无法识别表头，请核对文件")
    finally:
        book.close()


def ingest(home, state, name, data, source="聊天"):
    require(len(data) <= 48 * 1024**2, "文件超过 48 MB")
    if name.lower().endswith(".zip"):
        members = check_archive(data)
        require(members and len(members) <= 500, "未找到有效 Excel 或文件过多")
        parent = save_blob(home, data)
        for child, body in members:
            ingest(
                home,
                state,
                Path(child).name,
                body,
                source + " / " + name + " / " + parent,
            )
        return
    require(name.lower().endswith(".xlsx"), "请提交 xlsx 或含 xlsx 的 zip")
    kind, key, meta = classify(data, state["period"])
    if kind == "orders" and meta["date"][:7] != state["period"]:
        state.setdefault("excluded", {})[key] = {
            "name": name,
            "date": meta["date"],
            "sha": save_blob(home, data),
        }
        return
    digest = save_blob(home, data)
    record = {
        "sha": digest,
        "name": name,
        "kind": kind,
        "key": key,
        "source": source,
        **meta,
    }
    state["arrivals"].append(record)
    if kind == "revenues":
        combine_revenue(home, state, record)
        return
    old = state["files"].get(key)
    if (
        kind == "counts"
        and not old
        and any(x["kind"] == "counts" for x in state["files"].values())
    ):
        old = next(x for x in state["files"].values() if x["kind"] == "counts")
        key = old["key"]
        record["key"] = key
    if old and old["sha"] != digest:
        if (
            kind == "counts"
            and meta.get("complete")
            and not old.get("complete")
            and meta["lines"] >= old["lines"]
        ):
            state["files"][key] = record
            state["conflicts"].pop(key, None)
        elif not meta.get("body") or old.get("body") != meta["body"]:
            state["conflicts"][key] = record
    elif not old:
        state["files"][key] = record


def save_blob(home, data):
    digest = hashlib.sha256(data).hexdigest()
    p = home / "blobs" / digest
    p.parent.mkdir(exist_ok=True)
    if not p.exists():
        t = p.with_suffix(".tmp")
        t.write_bytes(data)
        t.replace(p)
    require(sha256_file(p) == digest, "原件哈希不符")
    return digest


def inventory(home, state):
    out = {k: [] for k in KINDS}
    for f in state["files"].values():
        p = home / "blobs" / f["sha"]
        require(sha256_file(p) == f["sha"], "原件已变化，请重新交件")
        if f["kind"] == "counts":
            require(f.get("complete"), "实盘资料待补，请提交完整盘点表")
        if f["kind"] == "revenues":
            require(revenue_complete(state), "尚缺营业日明细，请补齐或注明零营收日期")
            for sha in {v["sha"] for v in f["days"].values()}:
                require(sha256_file(home / "blobs" / sha) == sha, "历史营收原件已变化")
        out[f["kind"]].append((p, f))
    return out


def recalc(files, dest):
    out = dest / "复算"
    out.mkdir()
    with tempfile.TemporaryDirectory(dir=dest) as d:
        args = [
            Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "LibreOffice/program/soffice.com",
            "-env:UserInstallation=" + Path(d).resolve().as_uri(),
            "--headless",
            "--norestore",
            "--convert-to",
            "xlsx",
            "--outdir",
            out,
            *files,
        ]
        subprocess.run(
            args,
            check=True,
            timeout=160,
            capture_output=True,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    checks = []
    for src in files:
        copy = out / src.name
        calc = load_workbook(copy, data_only=True)
        form = load_workbook(src)
        n = 0
        for ws in form:
            for row in ws:
                for c in row:
                    if c.data_type == "f":
                        n += 1
                        value = calc[ws.title][c.coordinate]
                        require(
                            value.data_type != "e",
                            f"公式错误 {ws.title} {c.coordinate}",
                        )
        audit = {"file": src.name, "formulas": n, "sha": sha256_file(copy)}
        if "发财务" in src.name:
            verified = 0
            for role in ("食品类", "物耗类"):
                ws = calc[role]
                for row in list(ws.values)[3:]:
                    if not row[2]:
                        continue
                    require(isinstance(row[2], str), "物料编码未保留文本格式")
                    for a, b, c, d in [(7, 10, 13, 22), (9, 12, 15, 24)]:
                        x = [Decimal(str(row[k])) for k in (a, b, c, d)]
                        require(
                            abs(x[0] + x[1] - x[2] - x[3]) <= Decimal(".01"),
                            "收发存不平衡",
                        )
                    verified += 1
            audit["balanced"] = verified
        require(n > 0, "活公式丢失")
        checks.append(audit)
        calc.close()
        form.close()
    return checks


def calculate(home, state, dest, opening=None):
    y, m = map(int, state["period"].split("-"))
    require(not state["conflicts"], "有待核对的冲突")
    groups = inventory(home, state)
    inputs = {k: [] for k in ["counts", "orders", "revenues"]}
    dest.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=dest) as work:
        for k, items in groups.items():
            if not items and not (opening and k == "opening"):
                raise ValueError("待补" + KINDS[k])
            for p, f in items:
                path = Path(work) / (p.name + ".xlsx")
                if k == "revenues" and len({r["sha"] for r in f["days"].values()}) > 1:
                    write_daily(path, f["days"])
                else:
                    shutil.copyfile(p, path)
                if k == "opening":
                    if not opening:
                        inputs["bootstrap_baseline"] = str(path)
                else:
                    inputs[k].append(str(path))
        if opening:
            inputs["prior_finance"] = str(opening)
        counts = psi.ingest_inventory_counts(
            list(map(Path, inputs["counts"])), "molly"
        )["items"]
        require(counts, "未识别到实盘数据")
        job = dict(
            version=1,
            store="molly",
            year=y,
            month=m,
            inputs=inputs,
            output_dir=str(dest),
            export_brief=True,
            export_order_audit=True,
            expenses_config={"expenses": {}},
        )
        rules = dict(state.get("rules", {}))
        for _, source in groups["orders"]:
            for code, name in source.get("items", {}).items():
                for suffix, category in state.get("patterns", {}).items():
                    if name.endswith(suffix) and code not in state.get("blocked", []):
                        rules.setdefault(code, category)
        overrides = {}
        for edit in state["edits"]:
            field, key, v = edit["field"], edit["key"], edit["value"]
            if field == "分类":
                rules[key] = v
            elif field == "费用":
                job["expenses_config"]["expenses"][key] = v
            elif field == "运费":
                job["expenses_config"]["freight_override"] = v
            else:
                overrides[(field, key)] = Decimal(str(v))
        job["changes"] = overrides
        manifest = engine.run_job(
            job, {"shop": {"customCategoryOverrides": rules}} if rules else {}
        )
        engine.verify_manifest(manifest)
    summary = manifest["summary"]
    require(
        summary["orders_included"]
        and summary["count_skus"]
        and summary["revenue_days"],
        "有资料未能读取，请核对月份和表头",
    )
    arts = manifest["artifacts"]
    require(len(arts) == 4, "月结产物不全")
    checks = recalc(
        [Path(a["path"]) for a in arts if a["path"].endswith(".xlsx")], dest
    )
    report = dict(
        summary=summary,
        anomalies=manifest["anomalies"],
        baseline=manifest["baseline_diff"],
        checks=checks,
        unknown=manifest["unknown_category_items"],
        cross=manifest["cross_month_shipping"],
        warnings=manifest["warnings"],
        artifacts=[
            dict(name=Path(a["path"]).name, sha=a["sha256"], role=a["role"])
            for a in arts
        ],
    )
    (dest / "audit.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8"
    )
    return report
