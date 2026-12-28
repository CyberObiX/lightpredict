"""Command-line interface for LightPredict.

Usage:
    python cli.py --example
    python cli.py --area "Keffi Town Centre"
    python cli.py --area KEF-01
    python cli.py --area all
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

All feeder and outage data is fictional DEMO data. This tool does
not use any live grid or Disco data and cannot predict a real outage.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    DEMO_FEEDERS,
    Report,
    list_areas,
    lookup_area,
    predict,
    rank_areas,
)


def _print_report(report: Report) -> None:
    feeder = report.feeder
    print(f"\n{feeder.area} ({feeder.code}) — DEMO data")
    print(f"Outage risk: {report.score}/100 — {report.verdict}")
    print("=" * 52)
    print("Feeder (DEMO):")
    print(f"  Outages in the last 30 days: {feeder.outages_30d}")
    print(f"  Average outage duration: {feeder.avg_duration_hours:.1f} hours")
    print(f"  Load: {feeder.load_pct:.0f}% of capacity")
    print(f"  Maintenance: {feeder.maintenance}")
    print(f"  Outages cluster: {feeder.peak_pattern}")
    for finding in report.findings:
        print(f"[{finding.points:>2} pts] {finding.factor}")
        print(f"         {finding.detail}")
    print("\nWhat to do:")
    for tip in report.advice:
        print(f"  - {tip}")


def _print_ranked(reports: list[Report]) -> None:
    print("\nOutage risk by area — ranked highest risk first (DEMO data)")
    print("=" * 52)
    for i, report in enumerate(reports, start=1):
        feeder = report.feeder
        print(f"{i}. {feeder.area} ({feeder.code}) — "
              f"{report.score}/100 {report.verdict}")
    print("\nThis ranking comes from fictional DEMO data. It cannot "
          "predict a real outage.")


def _report_json(report: Report) -> dict:
    return {
        "area": report.feeder.area,
        "code": report.feeder.code,
        "score": report.score,
        "verdict": report.verdict,
        "feeder": {
            "outages_30d": report.feeder.outages_30d,
            "avg_duration_hours": report.feeder.avg_duration_hours,
            "load_pct": report.feeder.load_pct,
            "maintenance": report.feeder.maintenance,
            "peak_pattern": report.feeder.peak_pattern,
            "demo": True,
        },
        "findings": [
            {"factor": f.factor, "points": f.points, "detail": f.detail}
            for f in report.findings
        ],
        "advice": report.advice,
    }


def _unknown_area(value: str) -> None:
    print(f"\nUnknown area: '{value}'")
    print("Known DEMO areas:")
    for feeder in DEMO_FEEDERS:
        print(f"  {feeder.area} ({feeder.code})")
    print("Or use 'all' to see every area ranked.")


def _interactive() -> int:
    print("LightPredict — outage risk by area (DEMO data).\n")
    print("Areas:")
    for area in list_areas():
        print(f"  {area}")
    value = input("\nArea name or feeder code (or 'all' for every area): "
                  ).strip()
    return _handle_area(value)


def _handle_area(value: str) -> int:
    if not value:
        print("\nNo area entered.")
        _unknown_area(value)
        return 1
    if value.strip().lower() == "all":
        _print_ranked(rank_areas())
        return 0
    report = predict(value)
    if report is None:
        _unknown_area(value)
        return 1
    _print_report(report)
    return 0


def _example() -> None:
    """Show the full ranked list plus one single-area detail."""
    _print_ranked(rank_areas())
    print("\n--- Single-area detail (highest-risk area) ---")
    top = rank_areas()[0]
    _print_report(top)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Predict outage risk by area from DEMO feeder data. "
                    "This tool uses fictional demo data only and cannot "
                    "predict a real outage."
    )
    parser.add_argument("--area",
                        help="Area name or feeder code, e.g. "
                             "'Keffi Town Centre', 'KEF-01', or 'all'")
    parser.add_argument("--example", action="store_true",
                        help="Show the full ranked list of areas plus one "
                             "single-area detail")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the area interactively")
    parser.add_argument("--json", action="store_true",
                        help="Print the report as JSON")
    args = parser.parse_args(argv)

    if args.json and args.area and args.area.strip().lower() == "all":
        print(json.dumps(
            [_report_json(r) for r in rank_areas()], indent=2))
        return 0

    if args.example:
        _example()
        return 0

    if args.area:
        if args.json:
            report = predict(args.area)
            if report is None:
                _unknown_area(args.area)
                return 1
            print(json.dumps(_report_json(report), indent=2))
            return 0
        return _handle_area(args.area)

    if args.json:
        # --json with no area: JSON for the ranked list.
        print(json.dumps(
            [_report_json(r) for r in rank_areas()], indent=2))
        return 0

    if args.interactive or len(sys.argv) == 1:
        return _interactive()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
