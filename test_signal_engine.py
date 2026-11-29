
import unittest

from main import calculate_rsi, calculate_ema
from macd import calculate_macd
from signal_engine import generate_signal


class SignalEngineTests(unittest.TestCase):

    def test_ema(self):
        prices = list(range(1, 51))
        result = calculate_ema(prices, 9)
        self.assertIsNotNone(result)

    def test_rsi(self):
        prices = list(range(1, 51))
        result = calculate_rsi(prices)
        self.assertIsNotNone(result)
        self.assertGreaterEqual(result, 0)
        self.assertLessEqual(result, 100)

    def test_macd(self):
        prices = list(range(1, 51))
        result = calculate_macd(prices)
        self.assertIsNotNone(result)
        self.assertIn("macd", result)

    def test_short_data(self):
        result = generate_signal([1, 2, 3])
        self.assertEqual(result["signal"], "WAIT")

    def test_bullish_market(self):
        prices = list(range(1, 101))
        result = generate_signal(prices)
        self.assertEqual(result["signal"], "CALL")


if __name__ == "__main__":
    unittest.main()
