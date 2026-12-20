import base64
import io
import json
import msvcrt
import os
import secrets
import shutil
import sqlite3
import sys
import threading
import time
import uuid
from contextlib import closing, contextmanager
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote

root = Path(os.environ["PSI_RUNTIME"]) if __name__ == "store_core" else Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / x) for x in ("app", "suite", "lib")]
import assistant
import ledger
from ledger import KINDS, require, sha256_file


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def dump(a):
    return json.dumps(a, ensure_ascii=False, allow_nan=False)


product = read(root / "product.json")
app = product["appId"]
home = Path(sys.argv[1]).resolve()
home.mkdir(exist_ok=True, parents=True)
owner = home / "owner"
if owner.exists():
    require(owner.read_text() == app, "目录归属不同")
lockfile = open(home / "service.lock", "a+b")
try:
    msvcrt.locking(lockfile.fileno(), msvcrt.LK_NBLCK, 1)
except OSError:
    sys.exit(3)
owner.write_text(app)
manifest = root / "config/asc-suites-manifest.json"
require(sha256_file(manifest) == sys.argv[2], "套件清单不匹配")
resources = read(manifest)["files"]
require(len(resources) > 0, "未找到运行资源")
# Source distribution. Python packages are installed separately with hash pins.
for key in ("app/service.py", "app/ledger.py", "suite/" + product["engine"]):
    require(key in resources, "套件清单缺项")
for key, expected in resources.items():
    require(sha256_file(root / key) == expected, "源码校验失败 " + key)
db = sqlite3.connect(home / "store.db", check_same_thread=False)
db.execute("PRAGMA synchronous=FULL")
db.executescript(
    "CREATE TABLE IF NOT EXISTS records(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,period TEXT,kind TEXT,payload TEXT,stamp TEXT DEFAULT CURRENT_TIMESTAMP);CREATE TABLE IF NOT EXISTS requests(id TEXT PRIMARY KEY);"
)
lock = threading.RLock()


def get(k, d=None):
    row = db.execute("SELECT v FROM records WHERE k=?", (k,)).fetchone()
    return json.loads(row[0]) if row else d


def put(k, v):
    db.execute("INSERT OR REPLACE INTO records VALUES(?,?)", (k, dump(v)))


def shift(p, n):
    y, m = map(int, p.split("-"))
    i = y * 12 + m - 1 + n
    return "%04d-%02d" % (i // 12, i % 12 + 1)


def load(p):
    require(datetime.strptime(p, "%Y-%m").strftime("%Y-%m") == p, "账期错误")
    return get(
        p,
        dict(
            period=p,
            files={},
            arrivals=[],
            conflicts={},
            edits=[],
            history=[],
            chat=[],
            rev=0,
            task="",
            draft=None,
            final=None,
        ),
    )


def msg(s, text, who="bot"):
    s["chat"].append(dict(who=who, text=text, at=datetime.now().strftime("%H:%M")))


def save(s, event, detail=None):
    s["rev"] += 1
    db.execute(
        "INSERT INTO events(period,kind,payload) VALUES(?,?,?)",
        (s["period"], event, dump(detail or {})),
    )
    put(s["period"], s)


def missing(s):
    kinds = {r["kind"] for r in s["files"].values()}
    if load(shift(s["period"], -1))["final"]:
        kinds.add("opening")
    if any(
        f["kind"] == "counts" and not f.get("complete") for f in s["files"].values()
    ):
        kinds.discard("counts")
    if not ledger.revenue_complete(s):
        kinds.discard("revenues")
    return [v for k, v in KINDS.items() if k not in kinds]


def preview(s):
    orders = [x for x in s["files"].values() if x["kind"] == "orders"]
    counts = [x for x in s["files"].values() if x["kind"] == "counts"]
    return {
        "已核实营收": s["files"].get("revenues", {}).get("amount", "待补"),
        "已收订货金额": str(
            sum((ledger.Decimal(o["amount"]) for o in orders), ledger.Decimal(0))
        )
        if orders
        else "待补",
        "已收订货行数": sum(x["lines"] for x in orders) if orders else "待补",
        "已盘明细": sum(x["lines"] for x in counts) if counts else "待补",
        "领用和结存": "见本期报表"
        if s["draft"] or (s["final"] and not s.get("auto"))
        else "待补"
        if missing(s)
        else "待核算",
    }


def view(s):
    # Desktop owns model settings. Its transaction bridge only needs ledger state.
    if __name__ == "store_core":
        return s
    models = assistant.load(home)
    return dict(
        **s,
        preview=preview(s),
        learned=get("patterns", {}),
        models=[{k: v for k, v in m.items() if k != "key"} for m in models],
        name=product["name"],
        missing=missing(s),
        watch=get("watch", ""),
        preferences=get("rules", {}),
        presets=[],
        previous=bool(load(shift(s["period"], -1))["final"]),
    )


def artifact(v, item):
    f = home / "reports" / v["id"] / item["name"]
    require(sha256_file(f) == item["sha"], "文件校验失败，请重算")
    return f


def prior(p):
    v = load(shift(p, -1))["final"]
    if not v:
        return None
    return artifact(
        v, next(i for i in v["artifacts"] if i["role"] == "finance_workbook")
    )


def ready(s):
    return not missing(s) and not s["conflicts"]


def changed(s):
    s["draft"] = None
    s["pending"] = None
    s["error"] = ""
    s["auto"] = True


def receive(s, items, source):
    old = dump(s["files"])
    for name, b in items:
        ledger.ingest(home, s, name, b, source)
    if old != dump(s["files"]) or s["conflicts"]:
        changed(s)
    msg(
        s,
        "已登记 "
        + str(len(items))
        + " 份资料，现有 "
        + str(len(s["files"]))
        + " 份有效原件。"
        + ("待补 " + "、".join(missing(s)) if missing(s) else ""),
    )


def display(s):
    return dict(
        period=s["period"],
        missing=missing(s),
        conflicts=list(s["conflicts"]),
        sources=list(s["files"]),
        edits=s["edits"],
        summary=(s["draft"] or s["final"] or {}).get("summary"),
    )


def read_source(s, args):
    f = s["files"][args["key"]]
    blob = home / "blobs" / f["sha"]
    require(sha256_file(blob) == f["sha"], "原件校验失败")
    with closing(
        ledger.load_workbook(
            io.BytesIO(blob.read_bytes()), read_only=True, data_only=True
        )
    ) as w:
        ws = w[args.get("sheet") or w.sheetnames[0]]
        i = max(1, int(args.get("row", 1)))
        return (
            f["name"]
            + " · "
            + ws.title
            + "\n"
            + "\n".join(
                str(k) + "  " + " | ".join(str(v) for v in row if v is not None)
                for k, row in enumerate(
                    ws.iter_rows(
                        min_row=i, max_row=i + 19, max_col=40, values_only=True
                    ),
                    i,
                )
            )[:5000]
        )


def learn(s, k, v):
    names = {
        code: name
        for x in s["files"].values()
        for code, name in x.get("items", {}).items()
    }
    name = names.get(k, "").strip()
    if len(name) < 3:
        return
    from re import fullmatch

    tail = name[-2:]
    if not fullmatch("[一-龥]{2}", tail):
        return
    evidence = get("evidence", {})
    group = evidence.setdefault(tail, {})
    group[k] = [s["period"], v]
    put("evidence", evidence)
    active = get("patterns", {})
    if len({x[1] for x in group.values()}) != 1:
        if tail in active:
            active.pop(tail)
            put("patterns", active)
            msg(s, "发现例外，已停用“" + tail + "”的自动归类。")
    elif (
        len(group) >= 3
        and len({x[0] for x in group.values()}) >= 2
        and tail not in get("revoked", [])
        and tail not in active
    ):
        active[tail] = v
        put("patterns", active)
        msg(
            s,
            "已经记住，名称以“"
            + tail
            + "”结尾的本店新品按"
            + v
            + "处理。依据为跨期同类 "
            + str(len(group))
            + " 个商品的一致纠正。",
        )


def edit(s, a, text):
    k = str(a["key"]).strip()
    f = a["field"]
    require(f in assistant.fields and k, "请指定业务字段与对象")
    v = str(a["value"]).strip()
    rules = get("rules", {})
    prev = next(
        (r["value"] for r in reversed(s["edits"]) if r["field"] == f and r["key"] == k),
        None,
    )
    if f == "分类":
        require(
            k.isdigit() and k in text and v in ["食品类", "物耗类"],
            "请提供明确编码和分类",
        )
        if not a.get("once") and "仅本次" not in text:
            old = rules.get(k)
            if old != v:
                rules[k] = v
                put("rules", rules)
                learn(s, k, v)
                msg(
                    s,
                    "已经记住，"
                    + k
                    + (" 从" + old + "改为" if old else " 以后按")
                    + v
                    + "处理。仅限本店。",
                )
    else:
        number = ledger.Decimal(v)
        if f in ("采购数量", "采购金额"):
            require("/" in k, "请明确单号和物品编码")
            order, code = k.split("/", 1)
            require(order in text and code in text, "请明确单号和物品编码")
            record = s["files"].get("order/" + order, {})
            require(code in record.get("items", {}), "未找到对应采购明细")
        require(
            number.is_finite()
            and abs(number) < 10**12
            and (v in text.replace(",", "") or str(number.normalize()) in text),
            "请明确填写数字",
        )
        if f == "实盘":
            require(k in text, "请确认要更正的物料名称或编码")
            items = ledger.inventory(home, s)["counts"]
            with tempfile_paths(items) as paths:
                counts = ledger.psi.ingest_inventory_counts(paths, "molly")["items"]
            matches = [i for i, r in counts.items() if k == i or k == r["name"]]
            require(len(matches) == 1, "请提供唯一的实盘编码")
            k = matches[0]
            if prev is None:
                prev = str(counts[k]["qty"])
        if f == "费用":
            require(
                k
                in [
                    item["name"]
                    for item in read(root / "suite/category_rules.json")["molly"][
                        "expense_items"
                    ]
                ],
                "请核对费用科目",
            )
    s["edits"].append(dict(field=f, key=k, value=v, source=text, previous=prev))
    msg(
        s,
        f
        + " "
        + k
        + "  "
        + str(prev if prev is not None else "原单")
        + " → "
        + v
        + "。已登记更正，可撤销。",
    )
    changed(s)


@contextmanager
def tempfile_paths(files):
    with ledger.tempfile.TemporaryDirectory(dir=home) as d:
        paths = []
        for blob, _ in files:
            p = Path(d) / (blob.name + ".xlsx")
            shutil.copyfile(blob, p)
            paths.append(p)
        yield paths


def validate_candidate(s, version):
    require(ready(s) and not s["task"], "资料或任务状态发生变化")
    require(not version["unknown"], "请先处理待分类物料")
    require(date.today().strftime("%Y-%m") > s["period"], "尚未到结账日")
    for a in version["artifacts"]:
        artifact(version, a)
    ledger.inventory(home, s)
    frozen = read(home / "reports" / version["id"] / "inputs.json")
    require(
        s["files"] == frozen["files"] and s["edits"] == frozen["edits"], "资料已经更新"
    )


def finance_path(v):
    return artifact(
        v, next(a for a in v["artifacts"] if a["role"] == "finance_workbook")
    )


def simulate_chain(period, result):
    chain = []
    previous = result
    while True:
        period = shift(period, 1)
        with lock:
            downstream = load(period)
            active = downstream["final"]
            if not active:
                break
            require(
                not downstream["draft"]
                and not downstream["task"]
                and ready(downstream),
                "下游月份已有待办，请先核对 " + period,
            )
            frozen = read(home / "reports" / active["id"] / "inputs.json")
            require(
                frozen["edits"] == downstream["edits"]
                and frozen["files"] == downstream["files"],
                "下游有未结更正 " + period,
            )
        task = uuid.uuid4().hex
        dest = home / "reports" / task
        snapshot = dict(downstream, **frozen)
        proposal = ledger.calculate(home, snapshot, dest, finance_path(previous))
        (dest / "inputs.json").write_text(dump(frozen), encoding="utf8")
        proposal.update(id=task, prior=previous["id"])
        chain.append(
            dict(
                period=period,
                rev=downstream["rev"],
                before=active["id"],
                candidate=proposal,
                delta=changes(active["summary"], proposal["summary"]),
            )
        )
        previous = proposal
    return chain


def changes(old, new):
    labels = {
        "food": "食品",
        "consumable": "物耗",
        "open_amt": "期初",
        "in_amt": "购入",
        "out_amt": "领用",
        "end_amt": "结存",
        "revenue": "营业收入",
        "freight": "运费",
        "orders_included": "单数",
        "count_skus": "实盘项数",
        "anomaly_count": "异常数",
    }
    lines = []
    for key, v in new.items():
        if v == old.get(key):
            continue
        name = labels.get(key, key)
        if isinstance(v, dict):
            lines.append(name + " " + changes(old[key], v))
        else:
            lines.append(f"{name} {old.get(key)} → {v}")
    return "，".join(lines) or "无汇总差额"


def confirm(s, version):
    v = s["draft"]
    require(v and v["id"] == version, "版本已变化，请刷新")
    require(
        v["prior"] == (load(shift(s["period"], -1))["final"] or {}).get("id"),
        "期初版本已变化",
    )
    chain = v.get("chain", [])
    pending = [(s, v)]
    for link in chain:
        nxt = load(link["period"])
        require(
            nxt["rev"] == link["rev"] and nxt["final"]["id"] == link["before"],
            "下游已变化，请重算",
        )
        pending.append((nxt, link["candidate"]))
    nxt = load(shift(pending[-1][0]["period"], 1))
    require(
        not nxt["final"] and not nxt["task"], "下一账期已有新的定稿或核算，请刷新重算"
    )
    for state, candidate in pending:
        validate_candidate(state, candidate)
    for state, candidate in pending:
        state["final"] = {k: x for k, x in candidate.items() if k != "chain"}
        state["draft"] = None
        state["history"].append(state["final"])
        msg(state, "已归档 " + candidate["id"][:8] + "，下月期初已关联本次结存。")
        if state is not s:
            save(state, "chain", version)
    changed(nxt)
    msg(
        nxt,
        "期初已关联 " + pending[-1][0]["period"] + " 定稿 " + pending[-1][1]["id"][:8],
    )
    save(nxt, "carry", version)


def run_task(period, task, text):
    try:
        with lock:
            s = load(period)
            models = assistant.load(home)
        op, args, model = assistant.choose(
            models,
            text,
            {} if text == "请调用 calculate 工具计算当前月结草稿" else display(s),
        )
        with lock, db:
            s = load(period)
            if s["task"] != task:
                return
            s["model"] = model
            s["step"] = op
            label = {
                "inspect_period": "核对资料",
                "calculate": "核算本月",
                "apply_change": "记录更正",
                "undo_change": "撤销更正",
                "read_source": "查看原件",
                "ask": "待确认",
            }[op]
            msg(s, label + "  ·  " + model, "step")
            if op == "ask":
                msg(s, args["message"])
            if op == "inspect_period":
                msg(
                    s,
                    "当前账期 "
                    + period
                    + "，有效原件 "
                    + str(len(s["files"]))
                    + " 份。"
                    + (
                        "待补 " + "、".join(missing(s))
                        if missing(s)
                        else "资料已收齐，请核对明细。"
                    ),
                )
            if op == "read_source":
                msg(s, read_source(s, args))
            if op == "apply_change":
                require(
                    text != "请调用 calculate 工具计算当前月结草稿",
                    "自动任务不能直接改账",
                )
                edit(s, args, text)
            if op == "undo_change":
                require("撤销" in text or "还原" in text, "请明确撤销目标")
                require(s["edits"], "暂无可撤销更正")
                rec = s["edits"].pop()
                changed(s)
                msg(s, "已撤销 " + rec["field"] + " " + rec["key"])
            if op == "calculate" and not ready(s):
                msg(s, "暂不能出完整报表，请先核对缺件与冲突。")
            if op not in ["calculate", "apply_change", "undo_change"] or not ready(s):
                s.update(task="", pending=None)
                save(s, "reply", op)
                return
            opening = prior(period)
            snapshot = dict(
                s,
                rules=get("rules", {}),
                patterns=get("patterns", {}),
                blocked=get("blocked", []),
            )
            prior_id = (load(shift(period, -1))["final"] or {}).get("id")
            s["step"] = "正在校验原件、核算和复算公式"
            save(s, "calculate", task)
        dest = home / "reports" / task
        result = ledger.calculate(home, snapshot, dest, opening)
        (dest / "inputs.json").write_text(
            dump(
                {
                    k: snapshot[k]
                    for k in [
                        "files",
                        "edits",
                        "rules",
                        "period",
                        "patterns",
                        "blocked",
                    ]
                }
            ),
            encoding="utf8",
        )
        result["id"] = task
        result["chain"] = simulate_chain(period, result) if s["final"] else []
        with lock, db:
            s = load(period)
            if s["task"] != task:
                return
            require(
                prior_id == (load(shift(period, -1))["final"] or {}).get("id"),
                "上月定稿已变化，请重算",
            )
            result.update(id=task, prior=prior_id)
            s.update(task="", draft=result, pending=None, auto=False)
            summary = result["summary"]
            msg(
                s,
                ("修订草稿" if s["final"] else "月结草稿")
                + "已生成。共 "
                + str(summary["orders_included"])
                + " 单，实盘 "
                + str(summary["count_skus"])
                + " 项。已复算 "
                + str(sum(i["formulas"] for i in result["checks"]))
                + " 条公式，待归类 "
                + str(len(result["unknown"]))
                + " 项。",
            )
            if s["final"]:
                before = s["final"]["summary"]
                msg(
                    s,
                    "原定稿差异 "
                    + changes(before, summary)
                    + "。将影响 "
                    + shift(period, 1)
                    + " 的期初。",
                )
            save(s, "draft", task)
    except Exception as e:
        with lock, db:
            s = load(period)
            if s["task"] != task:
                return
            retry = isinstance(e, assistant.Unavailable)
            s.update(
                task="",
                auto=False,
                pending=text if retry else None,
                retry=time.time() + 90,
            )
            error = (
                str(e)
                if isinstance(e, (ValueError, assistant.Unavailable))
                else "未完成，请检查文件与模型配置。" + type(e).__name__
            )
            if error != s.get("error"):
                msg(s, error)
            s["error"] = error
            save(s, "failure", error)


def enqueue(s, text):
    require(not s["task"], "正在执行，请稍候")
    task = uuid.uuid4().hex
    s.update(task=task, step="正在匹配业务工具", pending=text, error="")
    threading.Thread(
        target=run_task, args=(s["period"], task, text), daemon=True
    ).start()


def mutate(a):
    p = a["period"]
    s = load(p)
    action = a["action"]
    if action == "view":
        return view(s)
    if db.execute("SELECT 1 FROM requests WHERE id=?", (a["id"],)).fetchone():
        return view(s)
    require(s["rev"] == a["rev"], "账期已更新，请刷新")
    require(not s["task"], "当前任务执行中")
    if action == "backup":
        folder = home / "backups" / uuid.uuid4().hex
        folder.mkdir(parents=True)
        with closing(sqlite3.connect(folder / "store.db")) as dest:
            db.backup(dest)
        for part in ["blobs", "reports"]:
            if (home / part).exists():
                shutil.copytree(home / part, folder / part)
        hashes = {
            str(x.relative_to(folder)): sha256_file(x)
            for x in folder.rglob("*")
            if x.is_file()
        }
        (folder / "checks.json").write_text(dump(hashes), encoding="utf8")
        msg(s, "本店备份已保存到 " + str(folder))
    elif action == "upload":
        receive(
            s,
            [
                (f["name"], base64.b64decode(f["body"], validate=True))
                for f in a["files"]
            ],
            "聊天",
        )
    elif action == "chat":
        text = a["text"].strip()
        require(0 < len(text) <= 5000, "请简述需要办理的业务")
        msg(s, text, "me")
        enqueue(s, text)
    elif action == "configure":
        assistant.configure(home, a["models"])
        msg(s, "连接与工具调用测试通过。")
    elif action == "watch":
        d = Path(a["folder"]).resolve()
        require(
            not a["folder"]
            or (
                d.is_dir() and not d.is_relative_to(home) and not home.is_relative_to(d)
            ),
            "请选择独立收件目录",
        )
        put("watch", str(d) if a["folder"] else "")
        put("watchPeriod", p)
    elif action == "resolve":
        item = s["conflicts"].pop(a["key"])
        if a["useNew"]:
            s["files"][item["key"]] = item
        elif item["kind"] == "revenues":
            old = s["files"]["revenues"]
            merged = {**item["days"], **old["days"]}
            old.update(
                days=merged,
                lines=len(merged),
                amount=str(sum(ledger.Decimal(x["amount"]) for x in merged.values())),
            )
        changed(s)
    elif action == "forget":
        rules = get("rules", {})
        if a["key"] in get("patterns", {}):
            active = get("patterns", {})
            active.pop(a["key"])
            put("patterns", active)
            put("revoked", get("revoked", []) + [a["key"]])
        else:
            put("blocked", get("blocked", []) + [a["key"]])
        rules.pop(a["key"], None)
        put("rules", rules)
        msg(s, "已移除本店长期经验，当前更正仍保留。")
    elif action == "confirm":
        confirm(s, a["version"])
    else:
        raise ValueError("不支持的操作")
    save(s, action, {k: v for k, v in a.items() if k not in ("models", "files")})
    db.execute("INSERT INTO requests VALUES(?)", (a["id"],))
    return view(s)


def scan():
    while True:
        time.sleep(5)
        try:
            with lock, db:
                watch = get("watch")
                if watch and Path(watch).is_dir():
                    s = load(get("watchPeriod"))
                    if not s["task"]:
                        for p in Path(watch).iterdir():
                            if (
                                p.is_symlink()
                                or not p.is_file()
                                or p.name.startswith("~$")
                                or p.suffix.lower() not in (".xlsx", ".zip")
                            ):
                                continue
                            if (
                                time.time() - p.stat().st_mtime < 3
                                or p.stat().st_size > 48 * 1024**2
                            ):
                                continue
                            marker = (
                                "seen/"
                                + s["period"]
                                + "/"
                                + str(p)
                                + "/"
                                + sha256_file(p)
                            )
                            if get(marker):
                                continue
                            try:
                                receive(s, [(p.name, p.read_bytes())], "文件夹")
                            except Exception as e:
                                s = load(s["period"])
                                msg(s, "请核对 " + p.name + "，" + str(e)[:100])
                            put(marker, True)
                            save(s, "watch", p.name)
                            break
                if not assistant.load(home):
                    continue
                for (p,) in db.execute(
                    "SELECT k FROM records WHERE k GLOB '????-??'"
                ).fetchall():
                    s = load(p)
                    if s["task"]:
                        continue
                    if s.get("pending") and time.time() > s.get("retry", 0):
                        enqueue(s, s["pending"])
                    elif (
                        s.get("auto")
                        and ready(s)
                        and p < date.today().strftime("%Y-%m")
                    ):
                        enqueue(s, "请调用 calculate 工具计算当前月结草稿")
                    else:
                        continue
                    save(s, "resume")
        except Exception:
            time.sleep(10)


secret = secrets.token_urlsafe(32)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, status, content, typ="application/json", name=None):
        data = content if isinstance(content, bytes) else dump(content).encode()
        self.send_response(status)
        self.send_header("Content-type", typ)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        if name:
            self.send_header(
                "Content-Disposition", "attachment; filename*=UTF-8''" + quote(name)
            )
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers.get("Host") != address:
            return self.reply(403, {})
        if self.path == "/api/edition":
            return self.reply(200, {"edition": "oss"})
        files = {
            "/": ("index.html", "text/html"),
            "/style.css": ("style.css", "text/css"),
            "/client.js": ("client.js", "application/javascript"),
        }
        if self.path not in files:
            return self.reply(404, {})
        f, m = files[self.path]
        self.reply(200, (root / "app" / f).read_bytes(), m + "; charset=utf-8")

    def do_POST(self):
        if (
            self.headers.get("Host") != address
            or self.headers.get("Origin", origin) != origin
            or not secrets.compare_digest(self.headers.get("X-Local", ""), secret)
        ):
            return self.reply(403, {})
        try:
            length = int(self.headers["Content-Length"])
            require(0 < length < 96 * 1024**2, "请分批上传")
            data = json.loads(self.rfile.read(length))
            with lock, db:
                if data["action"] == "download":
                    s = load(data["period"])
                    version = next(
                        v
                        for v in s["history"] + [s["draft"]]
                        if v and v["id"] == data["version"]
                    )
                    item = next(
                        i for i in version["artifacts"] if i["name"] == data["name"]
                    )
                    return self.reply(
                        200,
                        artifact(version, item).read_bytes(),
                        "application/octet-stream",
                        item["name"],
                    )
                result = mutate(data)
            self.reply(200, result)
        except ConnectionError:
            return
        except Exception as e:
            self.reply(
                400,
                {
                    "error": str(e)
                    if isinstance(e, (ValueError, assistant.Unavailable))
                    else "操作未完成 " + type(e).__name__
                },
            )


if __name__ != "store_core":
    with db:
        for (p,) in db.execute("SELECT k FROM records WHERE k GLOB '????-??'").fetchall():
            s = load(p)
            if s["task"]:
                s.update(
                    task="",
                    error="上次任务中断，检查已保存的结果后请重新发起。",
                    pending=None,
                    auto=False,
                )
                msg(s, s["error"])
                save(s, "interrupted")
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    address = "127.0.0.1:" + str(server.server_port)
    origin = "http://" + address
    tmp = home / "session.tmp"
    tmp.write_text(
        dump(dict(url=origin + "/#" + secret, pid=os.getpid(), app=app)), encoding="utf8"
    )
    tmp.replace(home / "session.json")
    threading.Thread(target=scan, daemon=True).start()
    server.serve_forever()
