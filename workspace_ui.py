"""Presentation and record import for a standalone business workspace."""
import json
from datetime import date, timedelta, datetime, timezone
from html import escape
from urllib.parse import urlencode
from project_config import PROJECTS

PID = next(iter(PROJECTS))
PROJECT = PROJECTS[PID]

def e(value):
    return escape(str(value), quote=True)

CSS = """
:root{font-family:Inter,'Segoe UI',system-ui,sans-serif;color:#182d43;background:#f1f5f8;line-height:1.5;--ink:#182d43;--muted:#51677a;--line:#d9e3ea;--accent:#087e83;--navy:#102b46}
*{box-sizing:border-box}body{margin:0}a{color:#086d76;text-underline-offset:3px}a:hover{color:#094d59}button,input,select,textarea{font:inherit}button,.button{display:inline-flex;align-items:center;justify-content:center;border:0;border-radius:8px;padding:10px 15px;background:#087e83;color:white;font-weight:650;text-decoration:none;cursor:pointer}button:hover,.button:hover{background:#06676c;color:white}.secondary{background:#e7eff3;color:#21445c}.secondary:hover{background:#d8e7ee;color:#17364e}
header{background:#102b46;color:white;border-bottom:1px solid #29475f}.top{max-width:1320px;margin:auto;padding:13px 4%;display:flex;align-items:center;gap:26px;flex-wrap:wrap}.brand{display:flex;gap:11px;align-items:center;color:white;text-decoration:none;font-weight:750;letter-spacing:-.02em}.brand:hover,nav a:hover{color:white}.mark{width:37px;height:37px;border-radius:10px;background:#12a6a0;display:grid;place-items:center}.mark svg{width:23px;height:23px}nav{display:flex;gap:5px;margin-left:auto;flex-wrap:wrap}nav a{color:#d3e3ed;text-decoration:none;padding:8px 12px;border-radius:7px;font-size:.92rem}nav a:hover{background:#28465e}main{max-width:1320px;margin:auto;padding:26px 4% 48px}footer{max-width:1320px;margin:auto;padding:16px 4% 28px;color:var(--muted);font-size:.8rem}
.hero{background:linear-gradient(112deg,#102b46,#174660 72%,#12616a);color:white;border-radius:17px;position:relative;overflow:hidden;padding:26px 30px;display:flex;gap:18px;justify-content:space-between;align-items:center;min-height:146px}.hero:after{content:'';position:absolute;right:-45px;top:-140px;width:320px;height:320px;border:1px solid #ffffff25;border-radius:50%;box-shadow:0 0 0 28px #ffffff0b,0 0 0 58px #ffffff0b,0 0 0 88px #ffffff0b;pointer-events:none}.hero>*{position:relative;z-index:1}.hero h1{color:white;margin:5px 0 7px;font-size:clamp(1.65rem,3vw,2.6rem);line-height:1.13;letter-spacing:-.045em}.hero p{margin:0;color:#d5e7ed;max-width:760px}.hero .eyebrow{color:#81ddd2}.hero .button{background:#f1fffc;color:#124750;white-space:nowrap}.eyebrow{font-size:.72rem;font-weight:750;letter-spacing:.12em;text-transform:uppercase;color:#487287}.muted{color:var(--muted)}h1,h2,h3{line-height:1.2;letter-spacing:-.025em}h1{margin:8px 0 12px;font-size:2rem}h2{font-size:1.18rem;margin:0 0 12px}h3{font-size:1rem;margin:0}p{margin:6px 0 12px}.stats{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:13px;margin:16px 0}.stat,.panel,.card{background:white;border:1px solid var(--line);border-radius:12px;box-shadow:0 2px 5px #15395108}.stat{padding:14px 17px;border-top:3px solid #0b8e8e}.stat:nth-child(2){border-top-color:#3174aa}.stat:nth-child(3){border-top-color:#c17e23}.stat:nth-child(4){border-top-color:#59885d}.stat b{display:block;font-size:1.85rem;line-height:1.15;letter-spacing:-.04em}.stat span{font-size:.83rem;color:var(--muted)}.columns{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:16px 0}.panel,.card{padding:18px}.section{margin-top:20px}.section-head{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px}.section-head h2{margin:0}.bar-row{display:grid;grid-template-columns:95px 1fr 26px;align-items:center;gap:10px;font-size:.83rem;margin:9px 0}.track{height:8px;background:#e7eef3;border-radius:10px;overflow:hidden}.fill{height:100%;background:#0b8e8e;border-radius:10px}.bar-row:nth-child(3) .fill{background:#3174aa}.bar-row:nth-child(4) .fill{background:#59885d}.due-row{display:flex;justify-content:space-between;gap:10px;padding:7px 0;border-bottom:1px solid #e5edf2;font-size:.85rem}.due-row:last-child{border-bottom:0}.badge{display:inline-block;border-radius:20px;padding:3px 9px;font-size:.74rem;font-weight:650;background:#e7eff4;color:#32546b;white-space:nowrap}.badge.complete{background:#e1f2e7;color:#28613d}.badge.progress{background:#dceefc;color:#245b87}.badge.late{background:#fff0d6;color:#855310}.table-wrap{overflow:auto;border:1px solid var(--line);border-radius:12px;background:white}table{border-collapse:collapse;width:100%;font-size:.88rem}th{text-align:left;background:#e8eff4;color:#425c71;font-size:.72rem;text-transform:uppercase;letter-spacing:.06em;padding:10px 14px}td{border-top:1px solid #e3ebf0;padding:11px 14px;vertical-align:top}td a{font-weight:650;text-decoration:none}td small{display:block;color:var(--muted)}.actions{display:flex;gap:9px;align-items:center;flex-wrap:wrap;margin:12px 0}.inline{display:inline}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}.row{margin:12px 0}label{display:block;font-size:.9rem;font-weight:650;margin:10px 0 5px}input,select,textarea{width:100%;max-width:680px;border:1px solid #b9cbd7;border-radius:7px;padding:9px 11px;color:var(--ink);background:white}textarea{min-height:85px}.filters{display:flex;gap:10px;align-items:end;flex-wrap:wrap;margin:12px 0}.filters input,.filters select{width:auto;min-width:160px}.error{padding:12px;background:#fff0ed;color:#8a3028;border-radius:8px}.record{margin:12px 0}.pill{font-size:.8rem;background:#e6eff3;padding:3px 9px;border-radius:18px}.empty{padding:15px;color:var(--muted)}
@media(max-width:760px){.stats{grid-template-columns:repeat(2,1fr)}.columns{grid-template-columns:1fr}.hero{display:block;padding:20px}.hero .button{margin-top:12px}nav{margin-left:0}.top{gap:10px}main{padding-top:15px}}
"""

MARK = '<span class="mark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 19V12l5 3V8l5 3V5l6 4v10H4z"/><path d="M7 19v-3m5 3v-5m5 5v-7"/></svg></span>'

def page(title, body):
    return f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{e(title)} | {e(PROJECT['title'])}</title><style>{CSS}</style></head><body><header><div class="top"><a class="brand" href="/">{MARK}<span>Business Governance</span></a><nav aria-label="Workspace navigation"><a href="/">Overview</a><a href="/p/{PID}">Records</a><a href="/export">Export</a><a href="/import">Import</a></nav></div></header><main>{body}</main><footer>Business Governance · Local workspace · Project {PID}</footer></body></html>'''

def badge(status):
    cls = {"Complete":"complete", "Approved":"complete", "In progress":"progress", "Review":"progress"}.get(status, "")
    return f'<span class="badge {cls}">{e(status)}</span>'

def state(data):
    return data.get("status") or data.get("stage") or "Recorded"

def stat_cards(items):
    return '<div class="stats">' + ''.join(f'<div class="stat"><b>{e(v)}</b><span>{e(label)}</span></div>' for label,v in items) + '</div>'

def table(rows, core):
    if not rows:
        return '<div class="table-wrap"><div class="empty">No matching records.</div></div>'
    lines = []
    for row in rows:
        d, rid = row['data'], row['id']
        lines.append(f'<tr><td><a href="/p/{PID}/edit/{rid}">{e(d["name"])}</a><small>Record {rid}</small></td><td>{e(d["owner"])}</td><td>{badge(state(d))}</td><td>{e(d.get("due") or "—")}</td><td>{e(core.metric(PID,d))}</td></tr>')
    return '<div class="table-wrap"><table><thead><tr><th>Record</th><th>Owner</th><th>Status</th><th>Review date</th><th>Assessment</th></tr></thead><tbody>' + ''.join(lines) + '</tbody></table></div>'

def overview(store, core):
    rows = store.list(PID)
    today = date.today()
    complete = sum(state(r['data']) in ('Complete','Approved','Retired') for r in rows)
    due = sorted((r for r in rows if r['data'].get('due') and state(r['data']) not in ('Complete','Approved','Retired')), key=lambda r:r['data']['due'])
    soon = sum(today.isoformat() <= r['data']['due'] <= (today+timedelta(days=30)).isoformat() for r in due)
    late = sum(r['data']['due'] < today.isoformat() for r in due)
    body = f'<section class="hero"><div><div class="eyebrow">Business governance · Workspace {PID}</div><h1>{e(PROJECT["title"])}</h1><p>{e(PROJECT["description"])}</p></div><a class="button" href="/p/{PID}/new">+ Add record</a></section>'
    body += stat_cards([('Active records',len(rows)),('Completed / approved',complete),('Due in 30 days',soon),('Past due',late)])
    counts = {}
    for r in rows:
        label = state(r['data']); counts[label] = counts.get(label,0)+1
    bars = ''.join(f'<div class="bar-row"><span>{e(label)}</span><div class="track"><div class="fill" style="width:{100*n/max(1,len(rows)):.1f}%"></div></div><b>{n}</b></div>' for label,n in sorted(counts.items()))
    next_rows = ''.join(f'<div class="due-row"><a href="/p/{PID}/edit/{r["id"]}">{e(r["data"]["name"])}</a><span>{e(r["data"]["due"])}</span></div>' for r in due[:4])
    body += '<div class="columns"><section class="panel"><h2>Record status</h2>' + (bars or '<p class="muted">No records yet.</p>') + '</section><section class="panel"><h2>Review queue</h2>' + (next_rows or '<p class="muted">No open reviews scheduled.</p>') + '</section></div>'
    if PID == 75:
        snapshots = core.snapshot_rows(store)
        groups = {}
        for row in snapshots:
            groups.setdefault(row['project'], []).append(row['data'])
        cards = ''
        for pid, items in sorted(groups.items()):
            done = sum(state(item) == 'Complete' for item in items)
            cards += f'<article class="card"><div class="eyebrow">Workspace {pid}</div><h3>{e(core.PORTFOLIO_NAMES[pid])}</h3><p class="muted">{len(items)} records · {done} complete</p><div class="track"><div class="fill" style="width:{100*done/max(1,len(items)):.1f}%"></div></div></article>'
        body += f'<section class="section"><div class="section-head"><h2>Portfolio snapshots</h2><a href="/portfolio">Manage snapshots</a></div><div class="grid">{cards or "<p>No snapshots imported.</p>"}</div></section>'
    body += f'<section class="section"><div class="section-head"><h2>Recent records</h2><a href="/p/{PID}">View all records →</a></div>{table(rows[:6],core)}</section>'
    return page('Overview',body)

def records(store, core, query=None):
    query = query or {}; archived = query.get('archived',[''])[0] == '1'
    term = query.get('q',[''])[0].strip(); selected = query.get('status',[''])[0]
    rows = store.list(PID,archived); statuses = sorted(set(state(r['data']) for r in rows))
    filtered = [r for r in rows if (not selected or state(r['data']) == selected) and (not term or term.casefold() in ' '.join(str(v) for v in r['data'].values()).casefold())]
    opts = '<option value="">All statuses</option>' + ''.join(f'<option value="{e(s)}"{" selected" if s==selected else ""}>{e(s)}</option>' for s in statuses)
    switch = f'/p/{PID}' if archived else f'/p/{PID}?archived=1'
    body = f'<div class="eyebrow">Workspace {PID}</div><div class="section-head"><h1>{"Archived records" if archived else "Record register"}</h1><a class="button" href="/p/{PID}/new">+ Add record</a></div><p class="muted">{e(PROJECT["title"])}</p>'
    body += f'<form class="filters" method="get"><div><label for="q">Search records</label><input id="q" name="q" value="{e(term)}" placeholder="Name, owner or notes"></div><div><label for="status">Status</label><select id="status" name="status">{opts}</select></div>{"<input type=hidden name=archived value=1>" if archived else ""}<button>Apply filters</button><a href="{switch}">{"Active records" if archived else "Archived records"}</a></form><p class="muted">{len(filtered)} of {len(rows)} records</p>'
    body += table(filtered,core)
    for r in filtered:
        rid = r['id']; action = 'restore' if archived else 'archive'
        body += f'<form class="actions" method="post" action="/p/{PID}/{action}/{rid}"><span>{e(r["data"]["name"])}</span><button class="secondary">{action.title()}</button>'
        if PID == 45 and not archived and state(r['data']) == 'Complete':
            body += f'<button formaction="/p/45/advance/{rid}">Start next review</button>'
        body += '</form>'
    return page('Record register',body)

def import_page(error=''):
    msg = f'<p class="error">{e(error)}</p>' if error else ''
    return page('Import records',f'<div class="eyebrow">Workspace {PID}</div><h1>Import records</h1><p class="muted">Paste a JSON export from this workspace. Import appends records after validating the entire file.</p>{msg}<form class="panel" method="post" action="/import"><label for="payload">JSON export</label><textarea id="payload" name="payload" required></textarea><div class="actions"><button>Import records</button><a href="/">Cancel</a></div></form>')

def import_records(store, core, payload):
    try:
        rows = json.loads(payload)
    except (ValueError, TypeError):
        raise ValueError('Enter a valid JSON array.') from None
    if not isinstance(rows,list) or not rows:
        raise ValueError('The export must contain at least one record.')
    values = []
    for row in rows:
        if not isinstance(row,dict) or row.get('project') != PID or not isinstance(row.get('data'),dict):
            raise ValueError('Every record must belong to this workspace.')
        values.append(core.parse_record(PID,row['data']))
    stamp = datetime.now(timezone.utc).isoformat()
    with store.connect() as db:
        db.executemany('INSERT INTO records(project,data,updated) VALUES(?,?,?)', [(PID,json.dumps(v),stamp) for v in values])
    return len(values)
