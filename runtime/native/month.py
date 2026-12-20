"""Single-operation bridge to the store's transaction engine. No legacy HTTP/UI."""

import importlib.util
import json
import os
import re
import shutil
import sys
import uuid
from datetime import date
from pathlib import Path

root = Path(os.environ["PSI_RUNTIME"]).resolve(strict=True)
sys.path[:0] = [str(root / name) for name in ["app", "suite", "lib"]]
import ledger
from ledger import require, sha256_file


def safe(p):
    require(
        not p.is_symlink() and not p.is_junction() and p.resolve() == p,
        "请使用本店工作目录内的普通文件夹",
    )
    return p


def engine(home):
    if home.exists():
        for f in home.rglob("*"):
            require(
                not f.is_symlink()
                and not f.is_junction()
                and (not f.is_file() or f.stat().st_nlink == 1),
                "账库含异常链接",
            )
    core = Path(__file__).resolve().parents[1] / "app/service.py"
    if not core.exists():
        core = root / "app/service.py"
    spec = importlib.util.spec_from_file_location("store_core", core)
    svc = importlib.util.module_from_spec(spec)
    sys.argv = [
        str(core),
        str(home),
        sha256_file(root / "config/asc-suites-manifest.json"),
    ]
    spec.loader.exec_module(svc)
    return svc


def collect(svc, work, period, uploads):
    folder = safe(work / period)
    if uploads:
        folder.mkdir(exist_ok=True)
    for item in uploads:
        f = safe(Path(item["path"]))
        require(f.is_file() and f.stat().st_size <= 48 * 1024**2, "请核对附件大小")
        name = Path(item["name"]).name
        require(
            re.fullmatch(r'[^:<>*?"/\|\x00-\x1f]+\.(xlsx|zip)', name, re.I),
            "请提交原始工作簿或订货压缩包",
        )
        dest = safe(folder / (sha256_file(f)[:12] + "-" + name))
        if not dest.exists():
            with dest.open("xb") as out:
                with f.open("rb") as src:
                    shutil.copyfileobj(src, out)
        require(sha256_file(f) == sha256_file(dest), "附件内容已变化")
    if not folder.is_dir():
        return [], 0
    records = []
    for f in sorted(folder.iterdir(), key=lambda f: f.stat().st_mtime_ns):
        if f.name.startswith("~$") or f.suffix.lower() not in (".xlsx", ".zip"):
            continue
        require(
            safe(f).is_file()
            and f.stat().st_nlink == 1
            and f.stat().st_size <= 48 * 1024**2,
            "请核对文件",
        )
        records.append((f, sha256_file(f)))
    return records, len(uploads)


def publish(svc, work, p, v, final):
    folder = safe(work / (p + ("-定稿-" if final else "-草稿-") + v["id"][:8]))
    folder.mkdir(exist_ok=True)
    result = []
    for a in v["artifacts"]:
        src = svc.artifact(v, a)
        require(src.name == a["name"], "产物校验失败")
        target = safe(folder / src.name)
        if not target.exists():
            with target.open("xb") as dst, src.open("rb") as f:
                shutil.copyfileobj(f, dst)
        require(sha256_file(target) == a["sha"], "导出的报表被修改，请移开修改件后重试")
        result.append(target.relative_to(work).as_posix())
    return result


def run(folder, p, op):
    require(
        op in ("draft_month", "check_month")
        and re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", p),
        "请指定有效账期",
    )
    req = json.loads(sys.stdin.read() or "{}")
    text = req.get("text", "").strip()
    work = Path(folder).resolve(strict=True)
    svc = engine(safe(work / ".molly"))
    state = svc.load(p)
    last = svc.load(svc.shift(p, -1))["final"]
    prev = last and last["id"]
    cmd = re.fullmatch(
        r"(确认定稿|确认修订)\s+" + p + r"\s+([a-f0-9]{8})[。！!]?", text
    )
    edit = re.fullmatch(
        r"(?:请)?"
        + p
        + r"\s*(?:将|把)?\s*(.*?)\s*(实盘|营收|运费|费用|分类|采购数量|采购金额)\s*(?:改为|更正为|调整为|按)\s*(-?\d+(?:\.\d+)?|食品类|物耗类)(?:元)?(仅本次)?[。！!]?",
        text,
    )
    resolve = re.fullmatch(p + r"\s*(采用新版|保留原版)\s+(\S+)", text)
    undo = text == p + " 撤销更正"
    forget = re.fullmatch(p + r"\s+忘记分类\s+(\S+)", text)
    with svc.db:
        files, received = collect(svc, work, p, req.get("uploads", []))
        seen = state.setdefault("seen", [])
        before = svc.dump([state["files"], state["conflicts"]])
        new = 0
        for f, digest in files:
            if digest in seen:
                continue
            data = f.read_bytes()
            ledger.ingest(svc.home, state, f.name, data, "门店收件")
            seen.append(digest)
            new += 1
        updated = before != svc.dump([state["files"], state["conflicts"]])
        if updated:
            svc.changed(state)
        log = len(state["chat"])
        if (edit or resolve or undo or forget or cmd) and op == "draft_month":
            require(req.get("period") == p, "请在本轮消息中明确账期")
            if edit:
                key, field, value, once = edit.groups()
                if field in ("实盘", "分类", "费用", "采购数量", "采购金额"):
                    require(key.strip(), "请提供物料编码或费用科目")
                else:
                    require(not key.strip(), "请使用账期、字段和更正金额")
                svc.edit(
                    state,
                    dict(
                        field=field,
                        key=key.strip() or field,
                        value=value,
                        once=bool(once),
                    ),
                    text,
                )
            if undo:
                require(state["edits"], "没有待撤销的更正")
                state["edits"].pop()
                svc.changed(state)
            if resolve or forget:
                key = resolve[2] if resolve else forget[1]
                if resolve:
                    key = {
                        "营收表": "revenues",
                        "期初底稿": "opening",
                        "盘点单": "counts",
                    }.get(key, key)
                    if key.startswith("订单号"):
                        key = "order/" + key[3:]
                require(
                    not resolve or key in state["conflicts"], "请指定待核对的冲突编号"
                )
                svc.save(state, "received")
                svc.mutate(
                    dict(
                        period=p,
                        rev=state["rev"],
                        id=uuid.uuid4().hex,
                        action="resolve" if resolve else "forget",
                        key=key,
                        useNew=bool(resolve and resolve[1] == "采用新版"),
                    )
                )
                state = svc.load(p)
            if cmd:
                v = state["draft"]
                require(
                    v
                    and v["id"][:8] == cmd[2]
                    and bool(state["final"]) == (cmd[1] == "确认修订"),
                    "版本不匹配，请先核对最新草稿",
                )
                svc.confirm(state, v["id"])
                state["auto"] = False
        gaps = svc.missing(state)
        result = {
            "账期": p,
            "已收": [v for v in ledger.KINDS.values() if v not in gaps]
            or "尚未收到有效单据",
            "部分核算": svc.preview(state),
            "新增": new,
            "已登记": len(state["files"]),
        }
        if received:
            result["附件"] = received
        if gaps:
            result["待补"] = gaps
        if last:
            result["期初来自"] = last["id"][:8]
        if state["conflicts"]:
            result["待核对"] = {
                k: re.sub(r"^[a-f0-9]{12}-", "", f["name"])
                for k, f in state["conflicts"].items()
            }
        if state.get("excluded"):
            result["跨期排除"] = len(state["excluded"])
        if len(state["chat"]) > log:
            result["提醒"] = [
                m["text"].replace("运费 运费", "运费").replace("营收 营收", "营收")
                for m in state["chat"][log:]
            ]
        if not gaps and not state["conflicts"]:
            draft = state["draft"]
            final = state["final"]
            if (
                (
                    op == "draft_month"
                    or (updated and final)
                    or (received and p < date.today().strftime("%Y-%m"))
                )
                and not cmd
                and not draft
                and (not final or state.get("auto"))
            ):
                task = uuid.uuid4().hex
                dest = svc.home / "reports" / task
                snap = dict(
                    state,
                    rules=svc.get("rules", {}),
                    patterns=svc.get("patterns", {}),
                    blocked=svc.get("blocked", []),
                )
                v = ledger.calculate(svc.home, snap, dest, svc.prior(p))
                (dest / "inputs.json").write_text(
                    svc.dump(
                        {
                            k: snap[k]
                            for k in (
                                "files",
                                "edits",
                                "rules",
                                "period",
                                "patterns",
                                "blocked",
                            )
                        }
                    ),
                    encoding="utf8",
                )
                v.update(
                    id=task, prior=prev, chain=svc.simulate_chain(p, v) if final else []
                )
                state.update(draft=v, auto=False)
                draft = v
            v = draft or final
            if v:
                result.update(
                    版本=v["id"][:8],
                    汇总=v["summary"],
                    待分类=len(v["unknown"]),
                    复算公式=sum(x["formulas"] for x in v["checks"]),
                )
                if draft:
                    result.update(
                        状态="修订待确认，原定稿仍生效"
                        if final
                        else "待负责人核对，未定稿",
                        草稿=publish(svc, work, p, v, False),
                    )
                    if final:
                        result.update(
                            差额=svc.changes(final["summary"], v["summary"]),
                            原定稿=final["id"][:8],
                            关联修订=[x["period"] for x in v["chain"]],
                        )
                    if not v["unknown"] and p < date.today().strftime("%Y-%m"):
                        result["确认口令"] = (
                            ("确认修订 " if final else "确认定稿 ")
                            + p
                            + " "
                            + v["id"][:8]
                        )
                elif not state.get("auto"):
                    result.update(状态="已定稿", 定稿=publish(svc, work, p, v, True))
        if new or state != svc.load(p):
            svc.save(state, op)
        return result


try:
    print(json.dumps(run(*sys.argv[1:]), ensure_ascii=False))
except Exception as e:
    print(
        str(e)[:200]
        if isinstance(e, ValueError)
        else "请检查工作文件夹中的原单和运行时 " + type(e).__name__
    )
    sys.exit(1)
