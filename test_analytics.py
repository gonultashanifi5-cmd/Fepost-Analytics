import unittest
from pathlib import Path

from analytics import analyze, clean_csv


class AnalyticsTest(unittest.TestCase):
    def test_demo_cleaning_and_forecast(self):
        data = Path(__file__).with_name("data") / "demo_sales.csv"
        result = analyze(data.read_text(encoding="utf-8"))
        self.assertEqual(result["quality"], {"raw": 1092, "valid": 1086, "invalid": 3, "duplicates": 1, "conflicts": 2})
        self.assertEqual(result["metrics"]["quantity"], 29428)
        prediction = result["forecast"]
        self.assertEqual(len(prediction["future"]), 7)
        self.assertEqual(len(prediction["holdout"]), 14)
        self.assertLess(prediction["holdout"][-1]["date"], prediction["future"][0]["date"])

    def test_too_short_for_forecast(self):
        result = analyze("satis_id,tarih,urun,adet,birim_fiyat\nA,2026-01-01,Latte,2,100")
        self.assertFalse(result["forecast"]["available"])
        self.assertEqual(result["metrics"]["revenue"], 200)

    def test_invalid_columns(self):
        with self.assertRaises(ValueError):
            clean_csv("wrong,header\n1,2")


if __name__ == "__main__":
    unittest.main()
