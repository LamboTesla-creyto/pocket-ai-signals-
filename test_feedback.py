import os
import tempfile
import unittest
from unittest.mock import patch

import feedback


class TestFeedback(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.temp.name, "signals.db")
        self.patch = patch.object(feedback, "DB_PATH", self.db)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.temp.cleanup()

    def test_record_and_stats(self):
        feedback.record_signals(123, [{
            "asset": "EURUSD_otc", "timeframe": "M1",
            "signal": "CALL", "confidence": 90,
        }])
        self.assertTrue(feedback.record_result(123, "WIN"))
        stats = feedback.get_stats(123)
        self.assertEqual(stats["wins"], 1)
        self.assertEqual(stats["win_rate"], 100.0)

    def test_no_pending_result(self):
        self.assertFalse(feedback.record_result(123, "LOSS"))

    def test_pair_filter_waits_for_sample(self):
        self.assertTrue(feedback.performance_filter_allows("EURUSD_otc", "M1"))

    def test_pair_filter_learns_from_twenty_losses(self):
        signal = [{
            "asset": "GBPUSD_otc", "timeframe": "M3",
            "signal": "PUT", "confidence": 90,
        }]
        for _ in range(20):
            feedback.record_signals(456, signal)
            self.assertTrue(feedback.record_result(456, "LOSS"))
        self.assertFalse(feedback.performance_filter_allows("GBPUSD_otc", "M3"))


if __name__ == "__main__":
    unittest.main()
