import tempfile
import unittest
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

    def test_start_date_override(self):
        days = _make_days(60, {5: 50, 50: 4, 59: 3})
        override = days[50]["date"]
        stats = zombie.compute_survival_stats(days, start_date_override=override, tz_name="UTC")
        self.assertEqual(stats["first_active_date"], override)
        self.assertEqual(stats["total_commits"], 7)

    def test_classic_auto_dark_light_variants_and_determinism(self):
        days = _make_days(40, {i: (i % 5) for i in range(40)})
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "a" / "zombie-graph.svg"
            out2 = Path(tmp) / "b" / "zombie-graph.svg"
            files1 = zombie.simulate_zombie_survival(days, output_path=str(out1))
            files2 = zombie.simulate_zombie_survival(days, output_path=str(out2))
            self.assertEqual([p.name for p in files1], ["zombie-graph.svg", "zombie-graph-dark.svg", "zombie-graph-light.svg"])
            self.assertEqual([p.name for p in files2], ["zombie-graph.svg", "zombie-graph-dark.svg", "zombie-graph-light.svg"])

            auto_svg = out1.read_text(encoding="utf-8")
            dark_svg = out1.with_name("zombie-graph-dark.svg").read_text(encoding="utf-8")
            light_svg = out1.with_name("zombie-graph-light.svg").read_text(encoding="utf-8")

            self.assertEqual(auto_svg, out2.read_text(encoding="utf-8"))
            self.assertIn("@media (prefers-color-scheme: light)", auto_svg)
            self.assertIn("#0d1117", dark_svg)
            self.assertIn("#f6f8fa", light_svg)

    def test_exact_25_to_955_alignment_and_distinct_cell_frames(self):
        days = _make_days(14, {2: 3, 5: 0, 13: 3})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "zombie-graph.svg"
            zombie.simulate_zombie_survival(days, output_path=str(out))
            svg = out.read_text(encoding="utf-8")
            # Grid cells exact 19x19 + 1px stroke
            self.assertIn('width="19" height="19"', svg)
            self.assertIn("cell-active", svg)
            self.assertIn("cell-empty", svg)
            # 4 rank cards of width 222px spanning 25..955 (last card at x=733, 733+222=955)
            self.assertIn('x="733" y="526" width="222"', svg)
            # XP bar & Radio Log bar exact width 930 at x=25
            self.assertIn('x="25" y="628" width="930"', svg)
            self.assertIn('x="25" y="670" width="930"', svg)
            self.assertIn("RADIO LOG", svg)
            self.assertIn("RANK PROGRESSION [10-TIER SYSTEM]", svg)

    def test_all_six_live_cam_states_render_cleanly(self):
        days = _make_days(10, {4: 2, 9: 0})
        # 1. standby
        s_st, _, _ = zombie.resolve_live_state("2026-12-10", "2026-12-15", 0, 0)
        self.assertEqual(s_st, "standby")
        self.assertIn("UPLINK READY", zombie.get_live_cam_svg("standby", 690, 158, 265, 160))
        # 2. en_route
        s_en, _, _ = zombie.resolve_live_state("2026-12-17", "2026-12-10", 0, 2)
        self.assertEqual(s_en, "en_route")
        self.assertIn("SQUAD EN ROUTE", zombie.get_live_cam_svg("en_route", 690, 158, 265, 160))
        # 3. overrun
        s_ov, _, _ = zombie.resolve_live_state("2026-12-17", "2026-12-10", 0, 5)
        self.assertEqual(s_ov, "overrun")
        self.assertIn("HORDE BREACH", zombie.get_live_cam_svg("overrun", 690, 158, 265, 160))
        # 4. combat
        s_cb, _, _ = zombie.resolve_live_state("2026-12-17", "2026-12-10", 2, 5)
        self.assertEqual(s_cb, "combat")
        self.assertIn("TARGET LOCK", zombie.get_live_cam_svg("combat", 690, 158, 265, 160))
        # 5. secure
        s_sc, _, _ = zombie.resolve_live_state("2026-12-17", "2026-12-10", 3, 2)
        self.assertEqual(s_sc, "secure")
        self.assertIn("SAFE ZONE", zombie.get_live_cam_svg("secure", 690, 158, 265, 160))
        # 6. overkill
        s_ok, _, _ = zombie.resolve_live_state("2026-12-17", "2026-12-10", 12, 2)
        self.assertEqual(s_ok, "overkill")
        self.assertIn("UAV OVERWATCH", zombie.get_live_cam_svg("overkill", 690, 158, 265, 160))

    def test_svg_escapes_username_and_graphql_uses_variables(self):
        self.assertIn("$login: String!", zombie.GRAPHQL_QUERY)
        days = _make_days(5, {4: 2})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "zombie-graph.svg"
            zombie.simulate_zombie_survival(days, username='<script>alert("x")</script>', output_path=str(out))
            svg = out.read_text(encoding="utf-8")
            self.assertNotIn("<script>", svg)
            self.assertIn("&lt;SCRIPT&gt;", svg)

    def test_missing_token_returns_nonzero(self):
        with self.assertRaises(RuntimeError):
            zombie.get_contribution_data(username="achexus", token="")


if __name__ == "__main__":
    unittest.main()
