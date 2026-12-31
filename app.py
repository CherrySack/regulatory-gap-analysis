"""Local business governance portfolio. Run with Python 3.11 or later."""
import argparse
import calendar
import json
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timezone
from html import escape
from pathlib import Path
from urllib.parse import parse_qs
from wsgiref.simple_server import make_server


from project_config import PROJECTS
import workspace_ui
from workspace_ui import page


def parse_record(pid, raw):
    result = {}
    for f in PROJECTS[pid]["fields"]:
        key, kind = f["key"], f["kind"]
        value = str(raw.get(key, f["default"])).strip()
        if key in ("name", "owner") and not value:
            raise ValueError(f'{f["label"]} is required.')
        if kind in ("number", "integer", "scale", "level"):
            try:
                value = float(value) if kind == "number" else int(value)
                if not 0 <= value <= 1e15:
                    raise ValueError
                if kind == "scale" and not 1 <= value <= 5:
                    raise ValueError
                if kind == "level" and not 0 <= value <= 5:
                    raise ValueError
            except (ValueError, OverflowError):
                raise ValueError(f'Invalid value for {f["label"]}.') from None
        elif kind == "select" and value not in f["choices"]:
            raise ValueError(f'Choose a valid {f["label"]}.')
        elif kind == "date" and value:
            try:
                date.fromisoformat(value)
            except ValueError:
                raise ValueError(f'Invalid date for {f["label"]}.') from None
        result[key] = value
    if pid == 54 and result["target"] > result["maximum"]:
        raise ValueError("Recovery target must not exceed the maximum tolerable outage.")
    if pid == 57 and result["residual"] > 25:
        raise ValueError("Residual risk must be between 1 and 25.")
    if pid == 57 and result["residual"] < 1:
        raise ValueError("Residual risk must be between 1 and 25.")
    return result


def number(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def metric(pid, r, today=None):
    today = today or date.today()
    mode = PROJECTS[pid]["metric"]
    due = date.fromisoformat(r["due"]) if r.get("due") else None
    days = (due - today).days if due else None
    timing = "No review date" if days is None else (f"Overdue by {-days} days" if days < 0 else f"Due in {days} days")
    if mode == "risk":
        score = r["likelihood"] * r["impact"]
        return f"Risk {score}/25 · {risk_band(score)}"
    if mode == "quant":
        loss = r["frequency"] * r["loss"]
        return f"Annual exposure {number(loss)} · {'Above appetite' if loss > r['appetite'] else 'Within appetite'}"
    if mode == "completion":
        return f"{'Complete' if r['status'] == 'Complete' else 'Open'} · {timing}"
    if mode == "review":
        return f"{r['stage']} · {timing}"
    if mode == "bia":
        return f"Target outage cost {number(r['target'] * r['hourly'])} · Headroom {number(r['maximum'] - r['target'])} h"
    if mode == "continuity":
        delta = r["actual"] - r["target"]
        return f"{'Target met' if delta <= 0 else 'Target missed'} · {number(abs(delta))} h difference"
    if mode == "privacy":
        score = r["likelihood"] * r["impact"]
        return f"Inherent {score}/25 · Residual {r['residual']}/25 ({risk_band(r['residual'])})"
    if mode == "treatment":
        benefit = r["before"] - r["after"] - r["cost"]
        return f"Net annual benefit {number(benefit)}"
    if mode == "gap":
        return f"Maturity gap {max(0, r['target'] - r['current'])} levels · {timing}"
    if mode == "asset":
        return f"Criticality {r['criticality']}/5 · Replacement {number(r['replacement'])}"
    if mode == "ai":
        values = [r[k] for k in ("fairness", "transparency", "oversight")]
        return f"Mean concern {sum(values) / 3:.1f}/5 · Highest {max(values)}/5"
    raise ValueError("Unknown metric")


def risk_band(score):
    return "High" if score >= 15 else "Moderate" if score >= 6 else "Low"


class Store:
    def __init__(self, path):
        self.path = str(path)
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS records (id INTEGER PRIMARY KEY, project INTEGER NOT NULL, data TEXT NOT NULL, archived INTEGER NOT NULL DEFAULT 0, updated TEXT NOT NULL)")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def list(self, pid=None, archived=False):
        with self.connect() as db:
            if pid is None:
                rows = db.execute("SELECT * FROM records WHERE archived=? ORDER BY id DESC", (int(archived),)).fetchall()
            else:
                rows = db.execute("SELECT * FROM records WHERE project=? AND archived=? ORDER BY id DESC", (pid, int(archived))).fetchall()
        return [{**dict(row), "data": json.loads(row["data"])} for row in rows]

    def get(self, pid, rid):
        with self.connect() as db:
            row = db.execute("SELECT * FROM records WHERE project=? AND id=?", (pid, rid)).fetchone()
        return {**dict(row), "data": json.loads(row["data"])} if row else None

    def save(self, pid, data, rid=None):
        stamp = datetime.now(timezone.utc).isoformat()
        with self.connect() as db:
            if rid is None:
                return db.execute("INSERT INTO records(project,data,updated) VALUES(?,?,?)", (pid, json.dumps(data), stamp)).lastrowid
            db.execute("UPDATE records SET data=?, updated=? WHERE project=? AND id=?", (json.dumps(data), stamp, pid, rid))
        return rid

    def archive(self, pid, rid, archived):
        with self.connect() as db:
            db.execute("UPDATE records SET archived=? WHERE project=? AND id=?", (int(archived), pid, rid))

    def seed(self):
        from sample_data import examples
        for pid, project in PROJECTS.items():
            if not self.list(pid) and not self.list(pid, True):
                for raw in reversed(list(examples(project["fields"]))):
                    self.save(pid, parse_record(pid, raw))


def next_review_date(value, cadence):
    base = date.fromisoformat(value) if value else date.today()
    months = {"Monthly": 1, "Quarterly": 3, "Annual": 12}[cadence]
    year, month = divmod(base.year * 12 + base.month - 1 + months, 12)
    month += 1
    return date(year, month, min(base.day, calendar.monthrange(year, month)[1])).isoformat()


def start_next_review(store, row):
    if row["project"] != 45 or row["archived"] or row["data"]["status"] != "Complete":
        raise ValueError("Only an active completed review can be advanced.")
    data = dict(row["data"])
    data.update(due=next_review_date(data["due"], data["cadence"]), status="Planned", notes=f"Next review following record {row['id']}.")
    store.save(45, data)
    store.archive(45, row["id"], True)


CSS = """
:root{font-family:system-ui,Segoe UI,sans-serif;color:#172b40;background:#f3f6fa;line-height:1.5}
*{box-sizing:border-box}body{margin:0}a{color:#185b91}header{background:#17324d;color:white;padding:18px 5%}
header a{color:white;text-decoration:none;font-weight:700;font-size:1.2rem}main{max-width:1200px;margin:auto;padding:28px 5% 60px}
h1{font-size:clamp(1.7rem,4vw,2.6rem);line-height:1.15;margin:8px 0 12px}h2{font-size:1.35rem;margin-top:28px}
p{margin:8px 0 16px}.muted{color:#52677b}.eyebrow{font-size:.8rem;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:#436079}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:15px}.card,form.panel{background:white;border:1px solid #d8e1eb;border-radius:12px;padding:18px}
.card h3{margin:5px 0;font-size:1.1rem}.card p{font-size:.92rem}.card a{text-decoration:none}.pill{display:inline-block;background:#e6eef7;color:#244968;border-radius:20px;padding:3px 10px;font-size:.82rem}
.stats{display:flex;flex-wrap:wrap;gap:12px;margin:18px 0}.stat{background:white;border:1px solid #d8e1eb;border-radius:10px;padding:12px 18px;min-width:135px}.stat b{display:block;font-size:1.65rem}
button,.button{display:inline-block;border:0;border-radius:7px;background:#185b91;color:white;padding:9px 15px;font:inherit;font-weight:600;text-decoration:none;cursor:pointer}
.secondary{background:#e5edf5;color:#17324d}.actions{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:12px 0}
label{display:block;font-weight:600;margin:12px 0 4px}input,select,textarea{width:100%;max-width:640px;border:1px solid #b8c8d8;border-radius:6px;padding:9px;font:inherit;background:white;color:#172b40}textarea{min-height:85px}
.row{margin:12px 0}.record{margin:12px 0}.record h3{margin:0}.record p{margin:5px 0}.inline{display:inline}.error{background:#fff0ef;border:1px solid #e2a09b;padding:12px;border-radius:8px;color:#852b26}
footer{padding:20px 5%;color:#52677b;border-top:1px solid #d8e1eb;font-size:.85rem}
"""


def esc(value):
    return escape(str(value), quote=True)


def stats(items):
    return '<div class="stats">' + ''.join(f'<div class="stat"><b>{esc(value)}</b><span>{esc(label)}</span></div>' for label, value in items) + '</div>'


def dashboard(store):
    records = store.list()
    complete = sum(r["data"].get("status") == "Complete" for r in records)
    overdue = sum(bool(r["data"].get("due")) and r["data"]["due"] < date.today().isoformat() and r["data"].get("status") != "Complete" and r["data"].get("stage") != "Retired" for r in records)
    counts = {pid: 0 for pid in PROJECTS}
    for r in records:
        counts[r["project"]] += 1
    cards = ''.join(f'<article class="card"><span class="pill">Project {pid}</span><h3><a href="/p/{pid}">{esc(p["title"])}</a></h3><p class="muted">{esc(p["description"])}</p><span>{counts[pid]} active records</span></article>' for pid, p in PROJECTS.items())
    return page("Portfolio", '<div class="eyebrow">Business governance portfolio</div><h1>Integrated GRC dashboard</h1><p class="muted">Review activity across the available business governance tools.</p>' + stats([("Tools", len(PROJECTS)), ("Active records", len(records)), ("Completed records", complete), ("Past due", overdue)]) + '<div class="actions"><a class="button secondary" href="/export">Export active records as JSON</a></div><h2>Project workspace</h2><div class="grid">' + cards + '</div>')


def project_page(store, pid, archived=False):
    p = PROJECTS[pid]
    rows = store.list(pid, archived)
    cards = []
    for row in rows:
        r, rid = row["data"], row["id"]
        action = "restore" if archived else "archive"
        advance = f'<form class="inline" method="post" action="/p/45/advance/{rid}"><button>Start next review</button></form>' if pid == 45 and not archived and r["status"] == "Complete" else ''
        cards.append(f'<article class="card record"><span class="pill">Record {rid}</span><h3>{esc(r["name"])}</h3><p class="muted">Owner · {esc(r["owner"])}</p><p>{esc(metric(pid, r))}</p><p>{esc(r.get("notes", ""))}</p><div class="actions"><a class="button secondary" href="/p/{pid}/edit/{rid}">Edit</a><form class="inline" method="post" action="/p/{pid}/{action}/{rid}"><button class="secondary">{action.title()}</button></form>{advance}</div></article>')
    switch = f'<a href="/p/{pid}">Active records</a>' if archived else f'<a href="/p/{pid}?archived=1">Archived records</a>'
    body = f'<div class="eyebrow">Project {pid}</div><h1>{esc(p["title"])}</h1><p class="muted">{esc(p["description"])}</p><div class="actions"><a class="button" href="/p/{pid}/new">Add record</a>{switch}</div><h2>{"Archived" if archived else "Active"} records ({len(rows)})</h2>' + (''.join(cards) or '<p class="muted">No records yet.</p>')
    return page(p["title"], body)


def record_form(pid, data=None, rid=None, error=""):
    p = PROJECTS[pid]
    data = data or {}
    elements = []
    for f in p["fields"]:
        key, kind = f["key"], f["kind"]
        value = data.get(key, f["default"])
        required = ' required' if key in ("name", "owner") else ''
        if kind == "select":
            options = ''.join(f'<option value="{esc(c)}"{" selected" if c == value else ""}>{esc(c)}</option>' for c in f["choices"])
            control = f'<select id="{key}" name="{key}">{options}</select>'
        elif kind == "long":
            control = f'<textarea id="{key}" name="{key}">{esc(value)}</textarea>'
        else:
            typ = "date" if kind == "date" else "number" if kind in ("number", "integer", "scale", "level") else "text"
            bounds = ' min="1" max="5" step="1"' if kind == "scale" else ' min="0" max="5" step="1"' if kind == "level" else ' min="0" step="1"' if kind == "integer" else ' min="0" step="any"' if kind == "number" else ''
            control = f'<input id="{key}" name="{key}" type="{typ}" value="{esc(value)}"{bounds}{required}>'
        elements.append(f'<div class="row"><label for="{key}">{esc(f["label"])}</label>{control}</div>')
    action = f'/p/{pid}/edit/{rid}' if rid else f'/p/{pid}/new'
    message = f'<p class="error">{esc(error)}</p>' if error else ''
    return page("Record form", f'<div class="eyebrow">Project {pid}</div><h1>{"Edit" if rid else "Add"} record</h1><p>{esc(p["title"])}</p>{message}<form class="panel" method="post" action="{action}">' + ''.join(elements) + f'<div class="actions"><button>Save record</button><a href="/p/{pid}">Cancel</a></div></form>')


def application(store):
    def app(env, start_response):
        method = env.get("REQUEST_METHOD", "GET")
        path = env.get("PATH_INFO", "/")
        parts = [p for p in path.split("/") if p]
        status = "200 OK"
        headers = [("Content-Type", "text/html; charset=utf-8")]
        body = ""
        if not parts and method == "GET":
            body = workspace_ui.overview(store, __import__(__name__))
        elif parts == ["import"] and method in ("GET", "POST"):
            if method == "GET":
                body = workspace_ui.import_page()
            else:
                length = int(env.get("CONTENT_LENGTH") or 0)
                raw = parse_qs(env["wsgi.input"].read(length).decode("utf-8"), keep_blank_values=True)
                try:
                    workspace_ui.import_records(store, __import__(__name__), raw.get("payload", [""])[0])
                    status, headers = "303 See Other", [("Location", "/p/" + str(next(iter(PROJECTS))))]
                except ValueError as exc:
                    status, body = "400 Bad Request", workspace_ui.import_page(str(exc))
        elif parts == ["export"] and method == "GET":
            body = json.dumps(store.list(), indent=2, ensure_ascii=False)
            headers = [("Content-Type", "application/json; charset=utf-8"), ("Content-Disposition", 'attachment; filename="business-grc-records.json"')]
        elif len(parts) >= 2 and parts[0] == "p" and parts[1].isdigit() and int(parts[1]) in PROJECTS:
            pid = int(parts[1])
            tail = parts[2:]
            rid = int(tail[1]) if len(tail) == 2 and tail[1].isdigit() else None
            existing = store.get(pid, rid) if rid else None
            if not tail and method == "GET":
                body = workspace_ui.records(store, __import__(__name__), parse_qs(env.get("QUERY_STRING", "")))
            elif (tail == ["new"] or (len(tail) == 2 and tail[0] == "edit" and existing)) and method in ("GET", "POST"):
                if method == "GET":
                    body = record_form(pid, existing["data"] if existing else None, rid)
                else:
                    length = int(env.get("CONTENT_LENGTH") or 0)
                    raw = {k: v[-1] for k, v in parse_qs(env["wsgi.input"].read(length).decode("utf-8"), keep_blank_values=True).items()}
                    try:
                        store.save(pid, parse_record(pid, raw), rid)
                        status, headers = "303 See Other", [("Location", f"/p/{pid}")]
                    except ValueError as exc:
                        status, body = "400 Bad Request", record_form(pid, raw, rid, str(exc))
            elif len(tail) == 2 and tail[0] == "advance" and pid == 45 and existing and method == "POST":
                try:
                    start_next_review(store, existing)
                    status, headers = "303 See Other", [("Location", "/p/45")]
                except ValueError as exc:
                    status, body = "400 Bad Request", page("Review", f'<h1>Review could not be advanced</h1><p>{esc(exc)}</p>')
            elif len(tail) == 2 and tail[0] in ("archive", "restore") and existing and method == "POST":
                store.archive(pid, rid, tail[0] == "archive")
                status, headers = "303 See Other", [("Location", f"/p/{pid}")]
            else:
                status, body = "404 Not Found", page("Not found", "<h1>Page not found</h1>")
        else:
            status, body = "404 Not Found", page("Not found", "<h1>Page not found</h1>")
        start_response(status, headers)
        return [body.encode("utf-8")]
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--database", default="business-grc.sqlite3")
    parser.add_argument("--seed", action="store_true", help="Add examples to empty project workspaces")
    args = parser.parse_args()
    store = Store(Path(args.database))
    if args.seed:
        store.seed()
    with make_server("127.0.0.1", args.port, application(store)) as server:
        print(f"Regulatory Gap Analysis is running at http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
