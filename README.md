# LightPredict

A small tool that predicts power-outage risk by area from feeder
patterns, so a business can plan around unplanned outages — charge
devices tonight, keep backup power ready, or shift power-dependent
work to a safer time of day.

## The problem

In many Nigerian towns, power goes without warning, and an outage
can last most of a working day. A shop loses cold storage, a
cybercafe loses customers, a student loses a study evening. The
risk is not the same everywhere: one feeder may fail twice a week
for hours at a time while the next street over rarely loses power.

The pattern is usually visible in the feeder's own history: how
often it has failed recently, how long outages last, how close its
load is to capacity, whether maintenance is overdue, and whether
failures cluster at the evening demand peak. This tool scores those
five factors and explains each one it finds.

## What it checks

| Factor | Why it matters |
| --- | --- |
| Outage frequency (last 30 days) | A feeder that failed 12 times this month is likely to fail again soon |
| Average outage duration | A 6-hour outage costs far more than a 30-minute one |
| Load vs capacity | A feeder running at 97% of capacity has almost no headroom for a demand spike |
| Maintenance status | Overdue maintenance means unmaintained equipment, which fails more often |
| Combined pattern | High load meeting the evening peak, or frequent outages that are also long |

Scores run 0–100: **LOW** (0–19), **MEDIUM** (20–39), **HIGH**
(40–59), **VERY HIGH** (60+). A high score means "plan as if the
power will go — charge devices tonight and keep backup power ready".
It is not a prediction that the power *will* go out, and a low score
is not a guarantee it will stay on.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/lightpredict.git
cd lightpredict
```

## Run

**Command line — the built-in example (full ranked list plus one
single-area detail):**

```bash
python cli.py --example
```

**Command line — one area, by name or feeder code:**

```bash
python cli.py --area "Keffi Town Centre"
python cli.py --area KEF-01
```

**Command line — all areas, ranked highest risk first:**

```bash
python cli.py --area all
```

**Command line — interactive (prompts for an area):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --area KEF-01 --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8010
```

## Example

```bash
$ python cli.py --example

Outage risk by area — ranked highest risk first (DEMO data)
====================================================
1. Nasarawa Market (NSK-02) — 100/100 VERY HIGH
2. Keffi Town Centre (KEF-01) — 88/100 VERY HIGH
3. Lafia Road (LAF-03) — 83/100 VERY HIGH
4. Keffi GRA (KEF-03) — 38/100 MEDIUM
5. Keffi University Road (KEF-05) — 38/100 MEDIUM
6. Keffi New Layout (KEF-02) — 16/100 LOW
7. Abuja Road (ABJ-07) — 8/100 LOW
8. Lafia Township (LAF-01) — 0/100 LOW

This ranking comes from fictional DEMO data. It cannot predict a
real outage.

--- Single-area detail (highest-risk area) ---

Nasarawa Market (NSK-02) — DEMO data
Outage risk: 100/100 — VERY HIGH
====================================================
Feeder (DEMO):
  Outages in the last 30 days: 14
  Average outage duration: 7.1 hours
  Load: 104% of capacity
  Maintenance: overdue
  Outages cluster: evening peak
[30 pts] frequency
         14 outages in the last 30 days — more than one every two
         days. This feeder is failing frequently (DEMO data).
[24 pts] duration
         Outages average 7.1 hours — power can be gone most of the
         day when it fails (DEMO data).
[25 pts] load
         Load is 104% of capacity — OVER capacity. An overloaded
         feeder trips more often and recovers more slowly (DEMO data).
[20 pts] maintenance
         Maintenance is OVERDUE — servicing that should have happened
         has not, and unmaintained equipment fails more often (DEMO
         data).
[10 pts] combined_pattern
         Combined pattern: load is at or above 85% of capacity AND
         outages cluster at the evening peak, when demand is highest
         — the worst time to be near the limit (DEMO data).

What to do:
  - Keep backup power ready — a generator, inverter or power bank,
    fuelled and charged.
  - Charge devices tonight; do not leave charging to the morning.
  - Do power-dependent work early in the day and save often — an
    outage here can last most of the day.
  - If you run a business, plan opening hours and cold storage
    around the risk of a long evening outage.
  - Outages cluster at the evening peak — plan evening work and
    lighting around that.
  - This score comes from fictional DEMO data — it cannot predict a
    real outage. Plan from the operator's own published outage
    notices and load-shedding schedules.
```

A low-risk area looks very different:

```bash
$ python cli.py --area "Lafia Township"

Lafia Township (LAF-01) — DEMO data
Outage risk: 0/100 — LOW
====================================================
Feeder (DEMO):
  Outages in the last 30 days: 0
  Average outage duration: 0.0 hours
  Load: 62% of capacity
  Maintenance: recent
  Outages cluster: random
[ 0 pts] frequency
         No outages recorded in the last 30 days (DEMO data).
[ 0 pts] duration
         No outages, so no outage duration to score (DEMO data).
[ 0 pts] load
         Load is 62% of capacity — comfortable headroom, the feeder
         is not stressed (DEMO data).
[ 0 pts] maintenance
         Maintenance was done recently — the feeder has been serviced
         (DEMO data).
[ 0 pts] combined_pattern
         No risky combined pattern: outages do not cluster at a
         demand peak and are not both frequent and long (DEMO data).

What to do:
  - Outages are rare here, but keep a power bank charged — even a
    reliable feeder can fail.
  - This score comes from fictional DEMO data — it cannot predict a
    real outage. Plan from the operator's own published outage
    notices and load-shedding schedules.
```

All feeder codes, area names and outage figures in the examples are
fictional DEMO data. No real Disco, feeder, substation or
organisation is named.

## Project structure

```
lightpredict/
├── checker.py             # risk engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8010)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## What this cannot do

- **There is no live grid or Disco data source.** No public feed
  publishes real-time feeder load, outage history or maintenance
  status, so this tool cannot look up a real area. Every feeder,
  area name, outage count, duration, load figure and maintenance
  status in this project was invented for demonstration.
- **All feeder and outage data is fictional DEMO data.** The eight
  feeders (KEF-01, KEF-02, KEF-03, KEF-05, LAF-01, LAF-03, ABJ-07,
  NSK-02) and their areas do not exist. No real Disco, feeder,
  substation or organisation is named anywhere in this project.
- **It cannot predict a real outage.** A score of 100/100 does not
  mean the power will go out tonight, and a score of 0/100 does not
  mean it will stay on. The tool only shows how risk *would* be
  computed from real feeder data, if that data were available.
- **It cannot tell you when an outage will happen or how long it
  will last.** The scoring uses 30-day averages, not live
  conditions, weather, or the operator's switching plan.
- Real outage planning needs the operator's own published outage
  notices and load-shedding schedules, and a backup-power plan of
  your own.

## Notes and limits

- The scoring bands are fixed: frequency 0–30 points, duration
  0–24, load 0–25, maintenance 0–20, combined pattern 0–10, with
  the total capped at 100. They are a demonstration of how such a
  score could be built, not a calibrated model.
- Area lookup is by exact name, feeder code, or a partial name that
  matches exactly one area. An ambiguous partial name (for example
  "Keffi", which matches several areas) is rejected rather than
  guessed.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
