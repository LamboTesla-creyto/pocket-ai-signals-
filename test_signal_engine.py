import unittest

from signal_engine import generate_signal


class TestSignalEngine(unittest.TestCase):

    def test_not_enough_data(self):
        result = generate_signal([1, 2, 3])
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["confidence"], 0)

    def test_result_has_required_fields(self):
        result = generate_signal([100 + i for i in range(60)])
        self.assertIn("signal", result)
        self.assertIn("confidence", result)
        self.assertIn("reason", result)

    def test_signal_is_valid(self):
        result = generate_signal([100 + i for i in range(60)])
        self.assertIn(result["signal"], ["CALL", "PUT", "WAIT"])
        self.assertGreaterEqual(result["confidence"], 0)
        self.assertLessEqual(result["confidence"], 100)

    def test_rising_market(self):
        result = generate_signal([100 + i for i in range(60)])
        self.assertEqual(result["signal"], "CALL")

    def test_falling_market(self):
        result = generate_signal([200 - i for i in range(60)])
        self.assertEqual(result["signal"], "PUT")

    def test_flat_market(self):
        result = generate_signal([100] * 60)
        self.assertEqual(result["signal"], "WAIT")

    def test_invalid_string_data(self):
        result = generate_signal(["abc"] * 60)
        self.assertEqual(result["signal"], "WAIT")

    def test_zero_price(self):
        result = generate_signal([100] * 59 + [0])
        self.assertEqual(result["signal"], "WAIT")

    def test_negative_price(self):
        result = generate_signal([200] * 59 + [-5])
        self.assertEqual(result["signal"], "WAIT")

    def test_nan_price(self):
        result = generate_signal([100] * 59 + [float("nan")])
        self.assertEqual(result["signal"], "WAIT")

    def test_ohlc_candles_supported(self):
        candles = []
        for i in range(60):
            close = 100 + i
            candles.append({
                "open": close - 0.2,
                "high": close + 0.1,
                "low": close - 0.3,
                "close": close,
            })
        result = generate_signal(candles)
        self.assertEqual(result["signal"], "CALL")
        self.assertIn("atr_percent", result)

    def test_conflicting_or_flat_market_waits(self):
        result = generate_signal([100] * 60)
        self.assertEqual(result["signal"], "WAIT")


if __name__ == "__main__":
    unittest.main()
