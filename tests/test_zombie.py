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
        # 5 consecutive days with 1 commit each on nightmare (5-10 zombies/day):
        # All past days are invaded, yet survival_day MUST still be 5 (hit-and-run rule #6).
        days = _make_days(10, {5: 1, 6: 1, 7: 1, 8: 1, 9: 1})
        stats = zombie.compute_survival_stats(days, difficulty="nightmare", tz_name="UTC")
        self.assertEqual(stats["survival_day"], 5)
        self.assertEqual(stats["total_invaded"], 4)
        self.assertEqual(stats["total_survived"], 0)

    def test_zero_commit_past_day_resets_streak(self):
        days = _make_days(10, {5: 3, 6: 3, 7: 0, 8: 2, 9: 0})
        stats = zombie.compute_survival_stats(days, difficulty="normal", tz_name="UTC")
        # Day 8 has 2 commits; today (day 9) has 0 commits so streak stays 1 until day ends
        self.assertEqual(stats["survival_day"], 1)

    def test_full_year_xp_not_wiped_after_30_days(self):
        # Commit 60 days ago MUST remain counted in total_commits / XP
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

    def test_deterministic_svg_and_single_theme_output(self):
        days = _make_days(40, {i: (i % 5) for i in range(40)})
        with tempfile.TemporaryDirectory() as tmp:
            out1 = Path(tmp) / "a" / "zombie-graph.svg"
            out2 = Path(tmp) / "b" / "zombie-graph.svg"
            files1 = zombie.simulate_zombie_survival(days, theme_name="classic", output_path=str(out1), generate_all_themes=False)
            files2 = zombie.simulate_zombie_survival(days, theme_name="classic", output_path=str(out2), generate_all_themes=False)
            self.assertEqual(len(files1), 1)
            self.assertEqual(len(files2), 1)
            svg1 = out1.read_text(encoding="utf-8")
            svg2 = out2.read_text(encoding="utf-8")
            self.assertEqual(svg1, svg2)
            self.assertIn('viewBox="0 0 980 740"', svg1)
            self.assertIn('width="100%"', svg1)
            self.assertIn("prefers-reduced-motion: reduce", svg1)

    def test_100_commits_keeps_xp_bar_and_english_ui(self):
        days = _make_days(10, {i: 10 for i in range(10)})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "zombie-graph.svg"
            zombie.simulate_zombie_survival(days, theme_name="classic", output_path=str(out))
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
