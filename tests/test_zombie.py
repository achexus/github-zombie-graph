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
            self.assertNotIn("@media (prefers-color-scheme: light)", dark_svg)
            self.assertIn("#f6f8fa", light_svg)
            self.assertNotIn("#0d1117", light_svg)

    def test_aligned_grid_and_distinct_commit_vs_empty_frames(self):
        days = _make_days(14, {2: 3, 5: 0, 13: 5})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "zombie-graph.svg"
            zombie.simulate_zombie_survival(days, output_path=str(out))
            svg = out.read_text(encoding="utf-8")
            # Uniform 19x19 + 1px stroke geometry on every cell
            self.assertIn('width="19" height="19"', svg)
            self.assertIn("cell-active", svg)
            self.assertIn("cell-empty", svg)
            self.assertIn("stroke-dasharray: 3 2;", svg)
            self.assertIn("current-day-ring", svg)
            # Upgraded HUD & Radar elements
            self.assertIn("radarDishGrad", svg)
            self.assertIn("radarSweepGrad", svg)
            self.assertIn("lidarBeamGrad", svg)
            self.assertIn("PPI-SCAN", svg)
            self.assertIn("SAFE ZONE", svg)

    def test_all_three_live_cam_states_render_cleanly(self):
        # en_route (0 commits today)
        d_en = _make_days(10, {4: 3, 9: 0})
        svg_en = zombie.build_pipboy_svg(d_en, 1, 0, 2, 1, 4, 1, 3, d_en[4]["date"], d_en[9]["date"], mode="dark")
        self.assertIn("SQUAD EN ROUTE", svg_en)
        # combat (0 < commits < zombies on nightmare)
        d_cb = _make_days(10, {4: 3, 9: 1})
        svg_cb = zombie.build_pipboy_svg(d_cb, 1, 0, 2, 1, 4, 1, 4, d_cb[4]["date"], d_cb[9]["date"], mode="light", difficulty="nightmare")
        self.assertIn("TARGET LOCK", svg_cb)

    def test_100_commits_keeps_xp_bar_and_english_ui(self):
        days = _make_days(10, {i: 10 for i in range(10)})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "zombie-graph.svg"
            zombie.simulate_zombie_survival(days, output_path=str(out))
            svg = out.read_text(encoding="utf-8")
            self.assertNotIn("ERROR 404", svg)
            self.assertNotIn("KAYBOLMU", svg)
            self.assertIn("SYSTEM UPGRADE PROGRESS", svg)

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
