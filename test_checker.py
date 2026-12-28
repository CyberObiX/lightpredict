"""Tests for LightPredict."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_FEEDERS,
    Feeder,
    list_areas,
    lookup_area,
    predict,
    rank_areas,
    score_duration,
    score_frequency,
    score_load,
    score_maintenance,
    score_pattern,
)

HERE = Path(__file__).parent.parent


class TestFrequencyScoring(unittest.TestCase):
    def test_no_outages_scores_zero(self):
        points, _detail = score_frequency(0)
        self.assertEqual(points, 0)

    def test_few_outages_scores_low(self):
        points, _detail = score_frequency(3)
        self.assertEqual(points, 8)

    def test_weekly_outages_scores_mid(self):
        points, _detail = score_frequency(6)
        self.assertEqual(points, 16)

    def test_frequent_outages_scores_high(self):
        points, _detail = score_frequency(10)
        self.assertEqual(points, 24)

    def test_very_frequent_outages_scores_max(self):
        points, _detail = score_frequency(14)
        self.assertEqual(points, 30)

    def test_negative_outages_treated_as_zero(self):
        points, _detail = score_frequency(-2)
        self.assertEqual(points, 0)


class TestDurationScoring(unittest.TestCase):
    def test_no_duration_scores_zero(self):
        points, _detail = score_duration(0.0)
        self.assertEqual(points, 0)

    def test_short_outages_score_zero(self):
        points, _detail = score_duration(0.8)
        self.assertEqual(points, 0)

    def test_medium_outages_score_eight(self):
        points, _detail = score_duration(2.0)
        self.assertEqual(points, 8)

    def test_long_outages_score_sixteen(self):
        points, _detail = score_duration(5.5)
        self.assertEqual(points, 16)

    def test_very_long_outages_score_max(self):
        points, _detail = score_duration(7.1)
        self.assertEqual(points, 24)


class TestLoadScoring(unittest.TestCase):
    def test_comfortable_load_scores_zero(self):
        points, _detail = score_load(55.0)
        self.assertEqual(points, 0)

    def test_busy_load_scores_ten(self):
        points, _detail = score_load(79.0)
        self.assertEqual(points, 10)

    def test_near_capacity_load_scores_eighteen(self):
        points, _detail = score_load(97.0)
        self.assertEqual(points, 18)

    def test_over_capacity_load_scores_max(self):
        points, _detail = score_load(104.0)
        self.assertEqual(points, 25)


class TestMaintenanceScoring(unittest.TestCase):
    def test_recent_maintenance_scores_zero(self):
        points, _detail = score_maintenance("recent")
        self.assertEqual(points, 0)

    def test_scheduled_maintenance_scores_four(self):
        points, _detail = score_maintenance("scheduled")
        self.assertEqual(points, 4)

    def test_overdue_maintenance_scores_twenty(self):
        points, _detail = score_maintenance("overdue")
        self.assertEqual(points, 20)

    def test_unknown_status_scores_ten(self):
        points, _detail = score_maintenance("mystery")
        self.assertEqual(points, 10)


class TestCombinedPattern(unittest.TestCase):
    def test_evening_peak_with_high_load_adds_ten(self):
        feeder = Feeder("TST-01", "Test Area", 2, 1.0, 90.0,
                        "recent", "evening peak")
        points, _detail = score_pattern(feeder)
        self.assertEqual(points, 10)

    def test_evening_peak_with_low_load_adds_nothing(self):
        feeder = Feeder("TST-01", "Test Area", 2, 1.0, 60.0,
                        "recent", "evening peak")
        points, _detail = score_pattern(feeder)
        self.assertEqual(points, 0)

    def test_frequent_and_long_adds_five(self):
        feeder = Feeder("TST-01", "Test Area", 9, 4.0, 60.0,
                        "recent", "night")
        points, _detail = score_pattern(feeder)
        self.assertEqual(points, 5)

    def test_random_pattern_adds_nothing(self):
        feeder = Feeder("TST-01", "Test Area", 1, 0.5, 50.0,
                        "recent", "random")
        points, _detail = score_pattern(feeder)
        self.assertEqual(points, 0)


class TestLookup(unittest.TestCase):
    def test_lookup_by_area_name(self):
        feeder = lookup_area("Keffi Town Centre")
        self.assertIsNotNone(feeder)
        self.assertEqual(feeder.code, "KEF-01")

    def test_lookup_by_feeder_code(self):
        feeder = lookup_area("NSK-02")
        self.assertIsNotNone(feeder)
        self.assertEqual(feeder.area, "Nasarawa Market")

    def test_lookup_case_insensitive(self):
        feeder = lookup_area("kef-01")
        self.assertIsNotNone(feeder)
        self.assertEqual(feeder.area, "Keffi Town Centre")

    def test_lookup_unique_partial_name(self):
        feeder = lookup_area("Lafia Township")
        self.assertIsNotNone(feeder)
        self.assertEqual(feeder.code, "LAF-01")

    def test_lookup_ambiguous_partial_returns_none(self):
        # "Keffi" matches several areas, so it must not guess one.
        self.assertIsNone(lookup_area("Keffi"))

    def test_lookup_unknown_area_returns_none(self):
        self.assertIsNone(lookup_area("Nowhere Town"))

    def test_lookup_empty_input_returns_none(self):
        self.assertIsNone(lookup_area(""))
        self.assertIsNone(lookup_area("   "))
        self.assertIsNone(lookup_area(None))

    def test_demo_feeders_count(self):
        self.assertEqual(len(DEMO_FEEDERS), 8)
        self.assertEqual(len(list_areas()), 8)


class TestPredictEndToEnd(unittest.TestCase):
    def test_worst_area_scores_very_high(self):
        report = predict("Nasarawa Market")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 100)
        self.assertEqual(report.verdict, "VERY HIGH")

    def test_high_risk_area(self):
        report = predict("KEF-01")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 88)
        self.assertEqual(report.verdict, "VERY HIGH")

    def test_medium_risk_area(self):
        report = predict("Keffi GRA")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 38)
        self.assertEqual(report.verdict, "MEDIUM")

    def test_low_risk_area(self):
        report = predict("Abuja Road")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 8)
        self.assertEqual(report.verdict, "LOW")

    def test_area_with_no_outages_scores_zero(self):
        report = predict("Lafia Township")
        self.assertIsNotNone(report)
        self.assertEqual(report.score, 0)
        self.assertEqual(report.verdict, "LOW")
        factors = {f.factor: f.points for f in report.findings}
        self.assertEqual(factors["frequency"], 0)
        self.assertEqual(factors["duration"], 0)

    def test_unknown_area_returns_none(self):
        self.assertIsNone(predict("Not A Real Place"))

    def test_empty_input_returns_none(self):
        self.assertIsNone(predict(""))
        self.assertIsNone(predict(None))

    def test_every_factor_has_a_finding(self):
        report = predict("Keffi Town Centre")
        self.assertIsNotNone(report)
        factors = {f.factor for f in report.findings}
        self.assertEqual(
            factors,
            {"frequency", "duration", "load", "maintenance",
             "combined_pattern"},
        )
        for finding in report.findings:
            self.assertIn("DEMO", finding.detail)

    def test_score_is_capped_at_100(self):
        for feeder in DEMO_FEEDERS:
            report = predict(feeder.area)
            self.assertIsNotNone(report)
            self.assertLessEqual(report.score, 100)
            self.assertGreaterEqual(report.score, 0)

    def test_score_matches_sum_of_findings_capped(self):
        report = predict("Nasarawa Market")
        self.assertIsNotNone(report)
        raw = sum(f.points for f in report.findings)
        self.assertGreater(raw, 100)  # raw total exceeds the cap
        self.assertEqual(report.score, 100)

    def test_very_high_advice_mentions_backup_power(self):
        report = predict("Nasarawa Market")
        self.assertIsNotNone(report)
        joined = " ".join(report.advice).lower()
        self.assertIn("backup power", joined)
        self.assertIn("charge devices tonight", joined)

    def test_advice_always_states_demo_limit(self):
        for feeder in DEMO_FEEDERS:
            report = predict(feeder.area)
            self.assertIsNotNone(report)
            joined = " ".join(report.advice)
            self.assertIn("DEMO", joined)


class TestRanking(unittest.TestCase):
    def test_ranking_covers_all_areas(self):
        ranked = rank_areas()
        self.assertEqual(len(ranked), 8)

    def test_ranking_is_highest_first(self):
        ranked = rank_areas()
        scores = [r.score for r in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_ranking_order(self):
        ranked = rank_areas()
        areas = [r.feeder.area for r in ranked]
        self.assertEqual(areas[0], "Nasarawa Market")
        self.assertEqual(areas[1], "Keffi Town Centre")
        self.assertEqual(areas[2], "Lafia Road")
        self.assertEqual(areas[-1], "Lafia Township")


class TestCliSmoke(unittest.TestCase):
    def test_cli_example_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--example"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Nasarawa Market", result.stdout)
        self.assertIn("100/100", result.stdout)
        self.assertIn("VERY HIGH", result.stdout)

    def test_cli_single_area_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--area", "Keffi GRA"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("38/100", result.stdout)
        self.assertIn("MEDIUM", result.stdout)

    def test_cli_all_areas_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"), "--area", "all"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("Lafia Township", result.stdout)

    def test_cli_unknown_area_exits_nonzero(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--area", "Nowhere Town"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Unknown area", result.stdout)

    def test_cli_json_runs(self):
        result = subprocess.run(
            [sys.executable, str(HERE / "cli.py"),
             "--area", "KEF-01", "--json"],
            capture_output=True, text=True, cwd=HERE,
        )
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["score"], 88)
        self.assertEqual(data["verdict"], "VERY HIGH")
        self.assertTrue(data["feeder"]["demo"])


if __name__ == "__main__":
    unittest.main()
