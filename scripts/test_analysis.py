#!/usr/bin/env python3
"""Small offline tests for deterministic analysis helpers."""

import unittest

from analyze_market import candidates, pct_change, weighted_average


class AnalysisHelpersTest(unittest.TestCase):
    def test_percent_change(self):
        self.assertAlmostEqual(pct_change(110, 100), 10)
        self.assertIsNone(pct_change(10, 0))

    def test_weighted_average(self):
        self.assertEqual(weighted_average([(1, 1), (3, 3)]), 2.5)

    def test_candidate_ordering_and_fill(self):
        levels = candidates({
            "current_price": 100.0,
            "atr_14": 5.0,
            "recent_swing_highs": [90.0, 103.0, 115.0],
            "recent_swing_lows": [80.0, 97.0, 92.0],
        })
        self.assertEqual(levels["long_targets"], [103.0, 105.0, 115.0])
        self.assertEqual(levels["short_targets"], [97.0, 95.0, 92.0])


if __name__ == "__main__":
    unittest.main()
