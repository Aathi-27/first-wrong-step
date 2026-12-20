"""The demo: a local page that reads a student's working and names the first
wrong step.

    python3 server.py       # http://127.0.0.1:8766/
"""

from __future__ import annotations

import html
import json
import os
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cases
import diagnose as D

HERE = os.path.dirname(os.path.abspath(__file__))

CSS = """
:root{--bg:#0d1017;--panel:#151a23;--line:#232a36;--ink:#e8edf5;--dim:#8b97a8;
--red:#e5484d;--green:#3fb950;--amber:#e0a03a;--accent:#8b7cf6}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}
a{color:var(--accent);text-decoration:none}a:hover{text-decoration:underline}
header{padding:26px 32px 16px;border-bottom:1px solid var(--line)}
h1{margin:0;font-size:23px;letter-spacing:-.2px}
h1 span{color:var(--accent)}
.sub{color:var(--dim);margin-top:6px;font-size:14px;max-width:820px}
main{padding:22px 32px 60px;max-width:1120px}
.grid{display:grid;grid-template-columns:1.15fr .85fr;gap:22px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:18px 20px}
.card h2{margin:0 0 12px;font-size:13px;text-transform:uppercase;letter-spacing:.09em;color:var(--dim)}
table{width:100%;border-collapse:collapse;font-size:14px}
th{text-align:left;color:var(--dim);font-size:12px;text-transform:uppercase;letter-spacing:.06em;
padding:8px 10px;border-bottom:1px solid var(--line);font-weight:600}
td{padding:9px 10px;border-bottom:1px solid #1b212b;vertical-align:top}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13.5px}
.step{display:grid;grid-template-columns:26px 1fr 120px;gap:10px;align-items:baseline;
padding:8px 0;border-bottom:1px solid #1b212b}
.step:last-child{border-bottom:none}
.num{color:var(--dim);font-size:12.5px;text-align:right}
.mark{font-size:12.5px;font-weight:600;text-align:right}
.mark.ok{color:var(--green)}.mark.bad{color:var(--red)}
.badline{background:rgba(229,72,77,.08);border-left:2px solid var(--red);padding-left:8px;border-radius:3px}
.chip{display:inline-block;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600;
background:rgba(139,124,246,.15);color:#b9aefc;border:1px solid rgba(139,124,246,.4)}
.chip.ok{background:rgba(63,185,80,.12);color:#6fd07a;border-color:rgba(63,185,80,.35)}
.kv{display:grid;grid-template-columns:120px 1fr;gap:6px 12px;font-size:13.5px;margin:10px 0}
.kv b{color:var(--dim);font-weight:600}
.repair{background:#131a15;border-left:3px solid var(--green);padding:10px 12px;border-radius:4px;margin-top:10px}
textarea{width:100%;min-height:110px;background:#0f131a;color:var(--ink);border:1px solid var(--line);
border-radius:8px;padding:12px;font-family:ui-monospace,Menlo,monospace;font-size:13.5px}
button{background:var(--accent);color:#0d1017;border:none;border-radius:7px;padding:9px 16px;
font-weight:700;font-size:14px;cursor:pointer;margin-top:10px}
.note{color:var(--dim);font-size:13px}
.stats{display:flex;gap:28px;margin:4px 0 20px;flex-wrap:wrap}
.stat b{display:block;font-size:25px;letter-spacing:-.4px}
.stat span{color:var(--dim);font-size:12.5px;text-transform:uppercase;letter-spacing:.06em}
"""


def _step_rows(d: D.Diagnosis) -> str:
    rows = []
    for step in d.steps:
        if step.error:
            rows.append(f"""<div class="step"><div class="num">{step.number}</div>
<div class="mono badline">{html.escape(step.raw)}<div class="note">cannot read: {html.escape(step.error)}</div></div>
<div class="mark bad">unreadable</div></div>""")
            continue
        is_first_bad = d.first_error == step.number
        mark = '<span class="mark ok">same solutions</span>'
        if step.equivalent is False:
            label = D.RULES.get(step.rule, D.RULES["unclassified"]).name
            mark = f'<span class="mark bad">{html.escape(label)}</span>'
        elif step.equivalent is None:
            mark = '<span class="mark note">start</span>'
        cls = "mono badline" if is_first_bad else "mono"
        rows.append(f"""<div class="step"><div class="num">{step.number}</div>
<div class="{cls}">{html.escape(step.raw)}
<div class="note">x: {html.escape(step.previous_solutions or '-')} &#8594; {html.escape(step.solutions)}</div></div>
{mark}</div>""")
    return "".join(rows)


def _diagnosis_card(d: D.Diagnosis) -> str:
    if d.correct:
        return """<div class="card"><h2>diagnosis</h2>
<div class="chip ok">no wrong step</div>
<p>Every line keeps the same solution set. Nothing to repair here.</p></div>"""
    step = d.steps[d.first_error - 1]
    info = D.RULES.get(step.rule or "unclassified", D.RULES["unclassified"])
    return f"""<div class="card"><h2>diagnosis</h2>
<div class="chip">step {d.first_error}: {html.escape(info.name)}</div>
<p>{html.escape(info.explanation)}</p>
<div class="kv">
<b>before this step</b><span class="mono">{html.escape(step.previous_solutions)}</span>
<b>after this step</b><span class="mono">{html.escape(step.solutions)}</span>
</div>
<p class="note">{html.escape(info.why)}</p>
<div class="repair"><b>repair item</b><br>{html.escape(info.repair)}</div>
</div>"""


def trace_page(title: str, lines: list[str], back: bool = True) -> str:
    d = D.diagnose(lines)
    rows = []
    for t in cases.TRACES:
        dd = D.diagnose(t["lines"])
        label = "correct" if dd.correct else D.RULES[dd.rule].name
        cls = "ok" if dd.correct else ""
        rows.append(f"""<tr><td class="mono"><a href="/trace/{t['id']}">{html.escape(t['lines'][0])}</a></td>
<td>{html.escape(t['label'])}</td>
<td><span class="chip {cls}">{html.escape(label)}</span></td></tr>""")
    table = "".join(rows)
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title>
<style>{CSS}</style></head><body>
<header><h1><a href="/">first wrong step</a><span>.</span>
<span style="font-size:14px;color:var(--dim)"> {html.escape(title)}</span></h1>
<div class="sub">A mark says a student is wrong. This says which move was wrong, why the
move is wrong, and what to give them next.</div></header>
<main>
<div class="grid">
<div class="card"><h2>the working</h2>{_step_rows(d)}</div>
{_diagnosis_card(d)}
</div>
<div class="card" style="margin-top:22px"><h2>check your own working</h2>
<form method="post" action="/check">
<textarea name="lines" placeholder="one line per step, for example:&#10;2(x + 3) = 10&#10;2x + 3 = 10&#10;2x = 7">{html.escape(chr(10).join(lines))}</textarea>
<button type="submit">read it</button></form></div>
<div class="card" style="margin-top:22px"><h2>the labelled set</h2>
<table><tr><th>first line</th><th>labelled</th><th>named</th></tr>{table}</table></div>
</main></body></html>"""


def index_page() -> str:
    m = {}
    path = os.path.join(HERE, "metrics.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            m = json.load(fh)["metrics"]
    example = ["2(x + 3) = 10", "2x + 3 = 10", "2x = 7", "x = 7/2"]
    return trace_page("a worked example", example).replace(
        '<div class="stats"></div>', "")


def metrics_page() -> str:
    path = os.path.join(HERE, "metrics.json")
    if not os.path.exists(path):
        return "<html><body style='background:#0d1017;color:#e8edf5;padding:30px;font-family:sans-serif'>" \
               "Run <code>python3 eval.py</code> first.</body></html>"
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    m = data["metrics"]
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{v['n']}</td><td>{v['hit']}</td></tr>"
        for k, v in sorted(m["per_misconception"].items()))
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>measured</title>
<style>{CSS}</style></head><body>
<header><h1><a href="/">first wrong step</a><span>.</span> measured</h1>
<div class="sub">A hand-built labelled set of {m['traces']} traces, each with the misconception
that caused the first wrong step. Small on purpose: it makes every rule answerable, and it is
not a claim about real classrooms.</div></header>
<main>
<div class="stats">
<div class="stat"><b>{m['first_error_line_accuracy']*100:.0f}%</b><span>first wrong line found ({m['traces_with_a_misconception']} traces)</span></div>
<div class="stat"><b>{m['misconception_top1_accuracy']*100:.0f}%</b><span>misconception named</span></div>
<div class="stat"><b>{m['correct_traces_flagged']}</b><span>correct traces flagged (of {m['correct_traces']})</span></div>
</div>
<table><tr><th>misconception</th><th>traces</th><th>named right</th></tr>{rows}</table>
</main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body: bytes, ctype="text/html; charset=utf-8"):
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        if path == "/":
            return self._send(index_page().encode())
        if path == "/metrics":
            return self._send(metrics_page().encode())
        if path.startswith("/trace/"):
            tid = path[7:]
            for t in cases.TRACES:
                if t["id"] == tid:
                    return self._send(trace_page(f"trace {tid}", t["lines"]).encode())
            return self._send(b"not found", "text/plain")
        return self._send(b"not found", "text/plain")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length).decode("utf-8", "replace")
        form = urllib.parse.parse_qs(body)
        lines = [ln for ln in form.get("lines", [""])[0].splitlines() if ln.strip()]
        return self._send(trace_page("your working", lines).encode())


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8766"))
    print(f"first wrong step demo on http://127.0.0.1:{port}/")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
