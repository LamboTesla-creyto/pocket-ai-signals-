
import unittest
from unittest.mock import patch

from scanner import scan_assets, format_scan_results


class TestScanner(unittest.TestCase):

    @patch("scanner.generate_signal")
    def test_confidence_filter(self, mock_signal):
        mock_signal.side_effect = [
            {"signal": "CALL", "confidence": 80, "reason": "Bullish"},
            {"signal": "PUT", "confidence": 70, "reason": "Bearish"},
            {"signal": "CALL", "confidence": 95, "reason": "Strong bullish"},
        ]

        market_data = {
            "NORMAL": {
                "M1": {
                    "EURUSD": [100] * 50,
                    "GBPUSD": [101] * 50,
                    "USDJPY": [102] * 50,
                }
            }
        }

        results = scan_assets(market_data)

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["asset"], "USDJPY")
        self.assertEqual(results[1]["asset"], "EURUSD")

    def test_empty_market_data(self):
        results = scan_assets({})
        self.assertEqual(results, [])

    def test_invalid_market_data(self):
        results = scan_assets(None)
        self.assertEqual(results, [])

    def test_no_signal_message(self):
        message = format_scan_results([])

        self.assertIn("POCKET AI SCANNER", message)
        self.assertIn("չեն գտնվել", message)

    def test_scan_real_rising_prices(self):
        prices = [100 + i for i in range(60)]

        market_data = {
            "NORMAL": {
                "M1": {
                    "EURUSD": prices
                }
            }
        }

        results = scan_assets(market_data)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["signal"], "CALL")

    def test_scan_real_falling_prices(self):
        prices = [200 - i for i in range(60)]

        market_data = {
            "OTC": {
                "M3": {
                    "GBPUSD": prices
                }
            }
        }

        results = scan_assets(market_data)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["signal"], "PUT")


if __name__ == "__main__":
    unittest.main()
