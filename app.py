"""Web UI for LightPredict (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8010
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. All
feeder and outage data is fictional DEMO data — this tool does not
use any live grid or Disco data and cannot predict a real outage.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import DEMO_FEEDERS, predict, rank_areas

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>LightPredict — outage risk by area</title>
<style>
body {{ font-family: sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
select, input[type=text] {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
.score {{ font-size: 1.4em; font-weight: bold; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #999; padding: 0.4em 0.6em; text-align: left; }}
th {{ background: #eee; }}
</style></head>
<body>
<h1>LightPredict</h1>
<p>Predict outage risk by area from feeder patterns, so a business can
plan around unplanned outages. Pick an area to see its risk score,
what drives it, and what to do about it — or see every area ranked.</p>
<p class="demo"><b>DEMO DATA:</b> every feeder, area and outage figure
below is fictional, invented for demonstration only. This tool does
<b>not</b> use any live grid or Disco data and <b>cannot</b> predict a
real outage. It only shows how risk would be computed from real data.
Plan from the operator's own published outage notices and
load-shedding schedules.</p>
<form method="post" action="/">
  <label>Area
    <select name="area">
      <option value="all">All areas — ranked</option>
      {options}
    </select></label>
  <label>Or type an area name or feeder code
    <input type="text" name="area_text" value="{area_text}"
           placeholder="e.g. Keffi Town Centre or KEF-01"></label>
  <button type="submit">Check outage risk</button>
</form>
{result}
</body></html>
"""

RESULT_HTML = """<hr>
<p class="score">{area} ({code}) — DEMO data<br>
Outage risk: {score}/100 — {verdict}</p>
<p>Outages in the last 30 days: {outages} &middot; Average duration:
{duration:.1f} hours &middot; Load: {load:.0f}% of capacity &middot;
Maintenance: {maintenance} &middot; Outages cluster: {pattern}</p>
<ul>{findings}</ul>
<h2>What to do</h2>
<ul>{advice}</ul>
"""

RANKED_HTML = """<hr>
<h2>Outage risk by area — ranked highest risk first (DEMO data)</h2>
<table>
<tr><th>#</th><th>Area</th><th>Feeder</th><th>Score</th><th>Verdict</th>
<th>Outages (30d)</th><th>Avg duration</th><th>Load</th></tr>
{rows}
</table>
<p>Click an area below to see its full breakdown.</p>
<ul>{links}</ul>
"""

UNKNOWN_HTML = """<hr>
<p><b>Unknown area:</b> {value}</p>
<p>Pick an area from the list above, or choose "All areas — ranked".</p>
"""


def _area_options(selected: str) -> str:
    rows = []
    for feeder in DEMO_FEEDERS:
        sel = " selected" if feeder.area == selected else ""
        rows.append(
            f'<option value="{html.escape(feeder.area)}"{sel}>'
            f"{html.escape(feeder.area)} ({html.escape(feeder.code)})"
            "</option>"
        )
    return "\n".join(rows)


def _render_report(report) -> str:
    feeder = report.feeder
    findings = "".join(
        f"<li><b>[{f.points} pts] {html.escape(f.factor)}</b> — "
        f"{html.escape(f.detail)}</li>"
        for f in report.findings
    )
    advice = "".join(f"<li>{html.escape(a)}</li>" for a in report.advice)
    return RESULT_HTML.format(
        area=html.escape(feeder.area),
        code=html.escape(feeder.code),
        score=report.score,
        verdict=html.escape(report.verdict),
        outages=feeder.outages_30d,
        duration=feeder.avg_duration_hours,
        load=feeder.load_pct,
        maintenance=html.escape(feeder.maintenance),
        pattern=html.escape(feeder.peak_pattern),
        findings=findings,
        advice=advice,
    )


def _render_ranked() -> str:
    reports = rank_areas()
    rows = "".join(
        f"<tr><td>{i}</td><td>{html.escape(r.feeder.area)}</td>"
        f"<td>{html.escape(r.feeder.code)}</td><td>{r.score}/100</td>"
        f"<td>{html.escape(r.verdict)}</td>"
        f"<td>{r.feeder.outages_30d}</td>"
        f"<td>{r.feeder.avg_duration_hours:.1f} h</td>"
        f"<td>{r.feeder.load_pct:.0f}%</td></tr>"
        for i, r in enumerate(reports, start=1)
    )
    links = "".join(
        f'<li><a href="/?area={urllib.parse.quote(r.feeder.area)}">'
        f"{html.escape(r.feeder.area)} — {r.score}/100 "
        f"{html.escape(r.verdict)}</a></li>"
        for r in reports
    )
    return RANKED_HTML.format(rows=rows, links=links)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, area="", area_text="", result="") -> str:
        return FORM_HTML.format(
            options=_area_options(area),
            area_text=html.escape(area_text),
            result=result,
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        query = urllib.parse.parse_qs(
            urllib.parse.urlparse(self.path).query)
        area = query.get("area", [""])[0].strip()
        if not area:
            self._send(self._page())
            return
        if area.lower() == "all":
            self._send(self._page(result=_render_ranked()))
            return
        report = predict(area)
        if report is None:
            self._send(self._page(
                result=UNKNOWN_HTML.format(value=html.escape(area))))
            return
        self._send(self._page(area=report.feeder.area,
                              result=_render_report(report)))

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        typed = get("area_text")
        chosen = typed or get("area")
        if not chosen or chosen.lower() == "all":
            self._send(self._page(area_text=typed,
                                  result=_render_ranked()))
            return
        report = predict(chosen)
        if report is None:
            self._send(self._page(
                area_text=typed,
                result=UNKNOWN_HTML.format(value=html.escape(chosen))))
            return
        self._send(self._page(area=report.feeder.area, area_text=typed,
                              result=_render_report(report)))


def main() -> None:
    parser = argparse.ArgumentParser(description="LightPredict web UI")
    parser.add_argument("--port", type=int, default=8010)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
