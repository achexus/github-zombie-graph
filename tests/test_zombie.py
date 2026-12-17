import tempfile
import unittest
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import zombie  # noqa: E402


def _make_days(num_days: int, counts_by_offset: dict[int, int] | None = None, end_date: date = date(2026, 12, 17)) -> list[dict]:
    counts = counts_by_offset or {}
    start = end_date - timedelta(days=num_days - 1)
    days = []
    for i in range(num_days):
        d = start + timedelta(days=i)
        days.append({"date": d.isoformat(), "contributionCount": counts.get(i, 0)})
    return days


class ZombieGraphTests(unittest.TestCase):
    def test_level_calculation(self):
        self.assertEqual(zombie.calculate_level_info(0), (0, 0, 1))
        self.assertEqual(zombie.calculate_level_info(1), (1, 0, 2))
        self.assertEqual(zombie.calculate_level_info(55), (10, 0, 11))
        self.assertEqual(zombie.calculate_level_info(100), (13, 9, 14))

    def test_expanded_radio_log_archive_size_and_uniqueness(self):
        pools = [
            zombie.MSG_OVERKILL,
            zombie.MSG_CLEARED,
            zombie.MSG_FAILED,
            zombie.MSG_ZERO,
            zombie.MSG_GENERIC,
            *[v for v in zombie.MSG_BY_STATE.values()],
        ]
        all_msgs = [m for p in pools for m in p]
        self.assertGreaterEqual(len(all_msgs), 130)
        self.assertEqual(len(all_msgs), len(set(all_msgs)))

    def test_10_tier_rank_progression(self):
        r0 = zombie.resolve_rank_info(0)
        self.assertEqual(r0["name"], "RECRUIT")
        self.assertEqual(r0["tier"], "I")
        self.assertEqual(r0["next_name"], "SCAVENGER")
        self.assertEqual(r0["lvls_left"], 5)

        r25 = zombie.resolve_rank_info(25)
        self.assertEqual(r25["name"], "SURVIVOR")
        self.assertEqual(r25["tier"], "IV")
        self.assertEqual(r25["next_name"], "VANGUARD")
        self.assertEqual(r25["lvls_left"], 5)
        self.assertAlmostEqual(r25["progress_pct"], 0.5)

        r_max = zombie.resolve_rank_info(200)
        self.assertEqual(r_max["name"], "LIVING LEGEND")
        self.assertEqual(r_max["tier"], "X")
        self.assertEqual(r_max["lvls_left"], 0)
        self.assertEqual(r_max["progress_pct"], 1.0)

    def test_hit_and_run_streak_survives_invaded_days(self):
        days = _make_days(10, {5: 1, 6: 1, 7: 1, 8: 1, 9: 1})
        stats = zombie.compute_survival_stats(days, difficulty="nightmare", tz_name="UTC")
        self.assertEqual(stats["survival_day"], 5)
        self.assertEqual(stats["total_invaded"], 4)
        self.assertEqual(stats["total_survived"], 0)

    def test_zero_commit_past_day_resets_streak(self):
        days = _make_days(10, {5: 3, 6: 3, 7: 0, 8: 2, 9: 0})
        stats = zombie.compute_survival_stats(days, difficulty="normal", tz_name="UTC")
        self.assertEqual(stats["survival_day"], 1)

    def test_full_year_xp_not_wiped_after_30_days(self):
        days = _make_days(90, {10: 20, 88: 5, 89: 2})
        stats = zombie.compute_survival_stats(days, difficulty="normal", tz_name="UTC")
        self.assertEqual(stats["total_commits"], 27)
        self.assertEqual(stats["first_active_date"], days[10]["date"])

    def test_telemetry_monthly_avg_all_time_and_repos(self):
        # 17 elapsed days in Dec 2026: total 51 commits -> avg = 3.00/day
        days = _make_days(40, {40 - 17 + i: 3 for i in range(17)}, end_date=date(2026, 12, 17))
        stats = zombie.compute_survival_stats(
            days,
            all_time_commits=1420,
            total_repos=14,
            total_stars=9,
            active_years=3,
            tz_name="UTC",
        )
        t = stats["telemetry"]
        self.assertEqual(t["month_label"], "DEC 2026")
        self.assertEqual(t["month_total"], 51)
        self.assertAlmostEqual(t["month_avg"], 3.0)
        self.assertEqual(t["all_time_commits"], 1420)
        self.assertEqual(t["total_repos"], 14)
        self.assertEqual(t["total_stars"], 9)
        self.assertEqual(t["best_streak"], 17)

    def test_all_six_live_states_and_both_modes_produce_valid_xml(self):
        # Test EVERY SINGLE ONE of the 6 LIVE CAM states in dark, light, and auto modes and strictly parse XML!
        scenarios = [
            ("standby",  "2026-12-10", "2026-12-15", 0, "normal",    "UPLINK READY"),
            ("en_route", "2026-12-17", "2026-12-01", 0, "easy",      "SQUAD EN ROUTE"),
            ("overrun",  "2026-12-17", "2026-12-01", 0, "nightmare", "HORDE BREACH"),
            ("combat",   "2026-12-17", "2026-12-01", 2, "nightmare", "TARGET LOCK"),
            ("secure",   "2026-12-17", "2026-12-01", 2, "easy",      "SAFE ZONE"),
            ("overkill", "2026-12-17", "2026-12-01", 15, "normal",   "UAV OVERWATCH"),
        ]
        for expected_state, today_s, first_s, today_cnt, diff, marker in scenarios:
            days = _make_days(30, {10: 4, 20: 6, 29: today_cnt}, end_date=date.fromisoformat(today_s))
            t_z = zombie.get_zombie_count_for_date(today_s, difficulty=diff) if today_s >= first_s else 0
            st, _, _ = zombie.resolve_live_state(today_s, first_s, today_cnt, t_z)
            self.assertEqual(st, expected_state)
            for mode in ("dark", "light", "auto"):
                svg = zombie.build_pipboy_svg(
                    days, 25, 19, 26, 40, 12, 18, 344, first_s, today_s,
                    mode=mode, difficulty=diff,
                    telemetry=zombie.compute_telemetry_summary(
                        days, today_s, 40, 12, 344, all_time_commits=980, total_repos=14, total_stars=7, active_years=2
                    ),
                )
                # Strict XML parser validation — fails immediately on any syntax/escaping error!
                root = ET.fromstring(svg)
                self.assertTrue(root.tag.endswith("svg"))
                self.assertEqual(root.attrib.get("viewBox"), "0 0 980 978")
                self.assertIn(marker, svg)
                self.assertIn("COMMAND TELEMETRY [LIVE GITHUB ANALYTICS]", svg)
                self.assertIn("MONTHLY COMMIT TELEMETRY", svg)
                self.assertIn("GLOBAL GITHUB COMMAND METRICS", svg)
                self.assertIn("TOTAL COMMITS", svg)
                self.assertIn("TOTAL REPOS", svg)
                self.assertIn("MONTH AVG", svg)

    def test_classic_auto_dark_light_determinism_and_alignment(self):
        days = _make_days(40, {i: (i % 5) for i in range(40)})
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "a" / "zombie-graph.svg"
            out2 = Path(tmp) / "b" / "zombie-graph.svg"
            files1 = zombie.simulate_zombie_survival(days, output_path=str(out1), all_time_commits=600, total_repos=14)
            files2 = zombie.simulate_zombie_survival(days, output_path=str(out2), all_time_commits=600, total_repos=14)
            self.assertEqual([p.name for p in files1], ["zombie-graph.svg", "zombie-graph-dark.svg", "zombie-graph-light.svg"])
            self.assertEqual(out1.read_text(encoding="utf-8"), out2.read_text(encoding="utf-8"))
            svg = out1.read_text(encoding="utf-8")
            self.assertIn('x="25" y="736" width="454"', svg)
            self.assertIn('x="493" y="736" width="462"', svg)
            self.assertIn('x="733" y="526" width="222"', svg)
            self.assertIn('x="25" y="628" width="930"', svg)
            self.assertIn('x="25" y="670" width="930"', svg)

    def test_svg_escapes_username_and_graphql_uses_variables(self):
        self.assertIn("$login: String!", zombie.GRAPHQL_MAIN_QUERY)
        days = _make_days(5, {4: 2})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "zombie-graph.svg"
            zombie.simulate_zombie_survival(days, username='<script>alert("x")</script>', output_path=str(out))
            svg = out.read_text(encoding="utf-8")
            ET.fromstring(svg)
            self.assertNotIn("<script>", svg)
            self.assertIn("&lt;SCRIPT&gt;", svg)

    def test_missing_token_returns_nonzero(self):
        with self.assertRaises(RuntimeError):
            zombie.get_github_profile_data(username="achexus", token="")


if __name__ == "__main__":
    unittest.main()
