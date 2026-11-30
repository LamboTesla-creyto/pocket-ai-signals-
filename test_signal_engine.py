import unittest

from signal_engine import generate_signal


class TestSignalEngine(unittest.TestCase):

    def test_not_enough_data(self):
        result = generate_signal([1, 2, 3])
        self.assertEqual(result["signal"], "WAIT")
        self.assertEqual(result["confidence"], 0)

    def test_result_has_required_fields(self):
        prices = [100 + i for i in range(60)]
        result = generate_signal(prices)

        self.assertIn("signal", result)
        self.assertIn("confidence", result)
        self.assertIn("reason", result)

    def test_signal_is_valid(self):
        prices = [100 + i for i in range(60)]
        result = generate_signal(prices)

        self.assertIn(result["signal"], ["CALL", "PUT", "WAIT"])
        self.assertGreaterEqual(result["confidence"], 0)
        self.assertLessEqual(result["confidence"], 100)


if __name__ == "__main__":
    unittest.main()
