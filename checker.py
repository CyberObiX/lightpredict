"""LightPredict — core outage-risk scoring by area.

What this tool does:
  1. Looks an area up in a built-in DEMO list of fictional feeders.
  2. Scores five risk factors from the feeder's recent pattern:
     outage frequency, average outage duration, load vs capacity,
     maintenance status, and a combined pattern (high load meeting
     the evening demand peak, or frequent long outages together).
  3. Returns a risk score (0-100) with a verdict band (LOW / MEDIUM /
     HIGH / VERY HIGH), an explained finding for every factor, and
     practical advice for planning around outages.

What it does NOT do: it never contacts a grid operator, a Disco, or
any live data source — no such public source exists for this — and
every feeder, area and outage figure below is fictional DEMO data.
A score here cannot predict a real outage. It only shows how risk
*would* be computed from real feeder data, if that data were
available. Real outage planning needs the operator's own published
outage notices and load-shedding schedules.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    """One risk factor's result (points and a plain-English explanation)."""

    factor: str
    points: int
    detail: str


@dataclass
class Feeder:
    """One fictional feeder / area in the DEMO data set.

    All fields are invented for demonstration only. The feeder codes
    (e.g. "KEF-01") and area names are fictional and do not refer to
    any real feeder, substation, Disco or organisation.
    """

    code: str  # fictional feeder code, e.g. "KEF-01" (DEMO)
    area: str  # fictional area name (DEMO)
    outages_30d: int  # outages in the last 30 days (DEMO)
    avg_duration_hours: float  # average outage duration, hours (DEMO)
    load_pct: float  # load as a percentage of feeder capacity (DEMO)
    maintenance: str  # "recent" | "scheduled" | "overdue" (DEMO)
    peak_pattern: str  # when outages cluster: "evening peak" | "morning peak" | "night" | "random" (DEMO)


@dataclass
class Report:
    """The full risk result for one area."""

    score: int  # 0-100, higher = higher outage risk
    verdict: str  # LOW / MEDIUM / HIGH / VERY HIGH
    feeder: Feeder
    findings: list[Finding] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# DEMO feeders (fictional data)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional feeders and outage figures for
# demonstration only. ***
# These feeders, areas and numbers do not exist. They were invented
# so the scoring and ranking logic can be demonstrated and tested
# without claiming access to any real grid or Disco data. No real
# Disco, feeder, substation or organisation is named anywhere.

DEMO_FEEDERS: list[Feeder] = [
    Feeder(
        code="KEF-01",
        area="Keffi Town Centre",
        outages_30d=12,
        avg_duration_hours=5.5,
        load_pct=97.0,
        maintenance="overdue",
        peak_pattern="evening peak",
    ),
    Feeder(
        code="KEF-02",
        area="Keffi New Layout",
        outages_30d=3,
        avg_duration_hours=1.5,
        load_pct=68.0,
        maintenance="recent",
        peak_pattern="random",
    ),
    Feeder(
        code="KEF-03",
        area="Keffi GRA",
        outages_30d=6,
        avg_duration_hours=2.8,
        load_pct=82.0,
        maintenance="scheduled",
        peak_pattern="evening peak",
    ),
    Feeder(
        code="LAF-03",
        area="Lafia Road",
        outages_30d=9,
        avg_duration_hours=4.2,
        load_pct=91.0,
        maintenance="overdue",
        peak_pattern="night",
    ),
    Feeder(
        code="ABJ-07",
        area="Abuja Road",
        outages_30d=2,
        avg_duration_hours=0.8,
        load_pct=55.0,
        maintenance="recent",
        peak_pattern="random",
    ),
    Feeder(
        code="NSK-02",
        area="Nasarawa Market",
        outages_30d=14,
        avg_duration_hours=7.1,
        load_pct=104.0,
        maintenance="overdue",
        peak_pattern="evening peak",
    ),
    Feeder(
        code="KEF-05",
        area="Keffi University Road",
        outages_30d=5,
        avg_duration_hours=2.2,
        load_pct=79.0,
        maintenance="scheduled",
        peak_pattern="morning peak",
    ),
    Feeder(
        code="LAF-01",
        area="Lafia Township",
        outages_30d=0,
        avg_duration_hours=0.0,
        load_pct=62.0,
        maintenance="recent",
        peak_pattern="random",
    ),
]


def list_areas() -> list[str]:
    """Return the area names in the DEMO data set."""
    return [feeder.area for feeder in DEMO_FEEDERS]


def lookup_area(value: str | None) -> Feeder | None:
    """Find a DEMO feeder by area name or feeder code.

    Matching is case-insensitive and ignores surrounding whitespace.
    A partial area name matches only if it matches exactly one area
    (e.g. "Keffi Town" is ambiguous and returns None). Returns None
    for empty input or no match — a miss means "not in this small
    DEMO list", not "this area has no outages".
    """
    cleaned = str(value or "").strip().lower()
    if not cleaned:
        return None
    for feeder in DEMO_FEEDERS:
        if feeder.area.lower() == cleaned or feeder.code.lower() == cleaned:
            return feeder
    matches = [f for f in DEMO_FEEDERS if cleaned in f.area.lower()]
    if len(matches) == 1:
        return matches[0]
    return None


# ---------------------------------------------------------------------------
# Risk factors — each scores points and explains itself
# ---------------------------------------------------------------------------
# Points are capped so the total never exceeds 100:
#   frequency 0-30, duration 0-24, load 0-25, maintenance 0-20,
#   combined pattern 0-10  =>  max 109, capped to 100.

def score_frequency(outages_30d: int) -> tuple[int, str]:
    """Score recent outage frequency (last 30 days)."""
    n = max(0, int(outages_30d))
    if n == 0:
        return 0, "No outages recorded in the last 30 days (DEMO data)."
    if n <= 3:
        return 8, (
            f"{n} outage(s) in the last 30 days — occasional, not a "
            "pattern yet (DEMO data)."
        )
    if n <= 7:
        return 16, (
            f"{n} outages in the last 30 days — about one or two a week. "
            "Outages are a regular occurrence here (DEMO data)."
        )
    if n <= 12:
        return 24, (
            f"{n} outages in the last 30 days — roughly every other day. "
            "This feeder loses power often (DEMO data)."
        )
    return 30, (
        f"{n} outages in the last 30 days — more than one every two "
        "days. This feeder is failing frequently (DEMO data)."
    )


def score_duration(avg_hours: float) -> tuple[int, str]:
    """Score average outage duration."""
    hours = max(0.0, float(avg_hours))
    if hours == 0:
        return 0, "No outages, so no outage duration to score (DEMO data)."
    if hours < 1:
        return 0, (
            f"Outages average {hours:.1f} hours — short interruptions "
            "that clear quickly (DEMO data)."
        )
    if hours < 3:
        return 8, (
            f"Outages average {hours:.1f} hours — long enough to "
            "interrupt work, but usually back the same morning or "
            "afternoon (DEMO data)."
        )
    if hours <= 6:
        return 16, (
            f"Outages average {hours:.1f} hours — most of a working "
            "day lost when power goes (DEMO data)."
        )
    return 24, (
        f"Outages average {hours:.1f} hours — power can be gone most "
        "of the day when it fails (DEMO data)."
    )


def score_load(load_pct: float) -> tuple[int, str]:
    """Score load as a percentage of feeder capacity."""
    pct = float(load_pct)
    if pct < 70:
        return 0, (
            f"Load is {pct:.0f}% of capacity — comfortable headroom, "
            "the feeder is not stressed (DEMO data)."
        )
    if pct < 85:
        return 10, (
            f"Load is {pct:.0f}% of capacity — getting busy; a hot "
            "evening or a small fault could tip it over (DEMO data)."
        )
    if pct <= 100:
        return 18, (
            f"Load is {pct:.0f}% of capacity — running near its limit, "
            "with almost no headroom for demand spikes (DEMO data)."
        )
    return 25, (
        f"Load is {pct:.0f}% of capacity — OVER capacity. An overloaded "
        "feeder trips more often and recovers more slowly (DEMO data)."
    )


def score_maintenance(status: str) -> tuple[int, str]:
    """Score maintenance status."""
    status = str(status or "").strip().lower()
    if status == "recent":
        return 0, (
            "Maintenance was done recently — the feeder has been "
            "serviced (DEMO data)."
        )
    if status == "scheduled":
        return 4, (
            "Maintenance is scheduled but not yet done — known work "
            "is still outstanding (DEMO data)."
        )
    if status == "overdue":
        return 20, (
            "Maintenance is OVERDUE — servicing that should have "
            "happened has not, and unmaintained equipment fails more "
            "often (DEMO data)."
        )
    return 10, (
        f"Maintenance status is '{status or 'unknown'}' — unclear, so "
        "it is treated as a moderate risk rather than assumed safe "
        "(DEMO data)."
    )


def score_pattern(feeder: Feeder) -> tuple[int, str]:
    """Score the combined pattern: load and timing together.

    Two combinations add risk beyond what the single factors say:
    high load meeting the evening demand peak, and frequent outages
    that are also long.
    """
    pattern = feeder.peak_pattern.strip().lower()
    if feeder.load_pct >= 85 and pattern == "evening peak":
        return 10, (
            "Combined pattern: load is at or above 85% of capacity AND "
            "outages cluster at the evening peak, when demand is "
            "highest — the worst time to be near the limit (DEMO data)."
        )
    if feeder.outages_30d >= 8 and feeder.avg_duration_hours >= 3:
        return 5, (
            "Combined pattern: outages are both frequent (8+ in 30 "
            "days) and long (3+ hours on average) — the area loses "
            "power often and stays dark a long time (DEMO data)."
        )
    if pattern in ("evening peak", "morning peak"):
        return 0, (
            f"Outages cluster at the {pattern}, but load and frequency "
            "are not high enough together to add extra risk (DEMO data)."
        )
    return 0, (
        "No risky combined pattern: outages do not cluster at a "
        "demand peak and are not both frequent and long (DEMO data)."
    )


# ---------------------------------------------------------------------------
# Combined prediction
# ---------------------------------------------------------------------------


def predict(area: str | None) -> Report | None:
    """Predict outage risk for one area (name or feeder code).

    Returns a Report, or None if the area is not in the DEMO data
    set (empty input also returns None).
    """
    feeder = lookup_area(area)
    if feeder is None:
        return None

    findings: list[Finding] = []
    score = 0

    points, detail = score_frequency(feeder.outages_30d)
    score += points
    findings.append(Finding("frequency", points, detail))

    points, detail = score_duration(feeder.avg_duration_hours)
    score += points
    findings.append(Finding("duration", points, detail))

    points, detail = score_load(feeder.load_pct)
    score += points
    findings.append(Finding("load", points, detail))

    points, detail = score_maintenance(feeder.maintenance)
    score += points
    findings.append(Finding("maintenance", points, detail))

    points, detail = score_pattern(feeder)
    score += points
    findings.append(Finding("combined_pattern", points, detail))

    score = min(100, score)
    verdict = _verdict(score)
    return Report(
        score=score,
        verdict=verdict,
        feeder=feeder,
        findings=findings,
        advice=_advice(verdict, feeder),
    )


def rank_areas() -> list[Report]:
    """Predict risk for every DEMO area, highest risk first.

    Ties are broken by area name so the order is stable.
    """
    reports = [predict(feeder.area) for feeder in DEMO_FEEDERS]
    reports = [r for r in reports if r is not None]
    return sorted(reports, key=lambda r: (-r.score, r.feeder.area))


def _verdict(score: int) -> str:
    if score >= 60:
        return "VERY HIGH"
    if score >= 40:
        return "HIGH"
    if score >= 20:
        return "MEDIUM"
    return "LOW"


def _advice(verdict: str, feeder: Feeder) -> list[str]:
    """Practical planning advice for the verdict and the feeder."""
    base = [
        "This score comes from fictional DEMO data — it cannot predict "
        "a real outage. Plan from the operator's own published outage "
        "notices and load-shedding schedules.",
    ]
    if verdict == "VERY HIGH":
        advice = [
            "Keep backup power ready — a generator, inverter or power "
            "bank, fuelled and charged.",
            "Charge devices tonight; do not leave charging to the morning.",
            "Do power-dependent work early in the day and save often — "
            "an outage here can last most of the day.",
            "If you run a business, plan opening hours and cold storage "
            "around the risk of a long evening outage.",
        ]
    elif verdict == "HIGH":
        advice = [
            "Keep a charged power bank and a torch handy.",
            "Charge devices tonight so a morning outage does not catch "
            "you flat.",
            "Save work often and keep a backup of anything you cannot "
            "afford to lose to a sudden shutdown.",
        ]
    elif verdict == "MEDIUM":
        advice = [
            "Outages happen here, but they are usually short — keep a "
            "power bank charged as a habit.",
            "Save work often during the hours outages usually cluster.",
        ]
    else:
        advice = [
            "Outages are rare here, but keep a power bank charged — "
            "even a reliable feeder can fail.",
        ]
    if feeder.peak_pattern == "evening peak":
        advice.append(
            "Outages cluster at the evening peak — plan evening work "
            "and lighting around that."
        )
    elif feeder.peak_pattern == "night":
        advice.append(
            "Outages cluster at night — charge everything before bed "
            "and keep a torch by the bed."
        )
    return advice + base
