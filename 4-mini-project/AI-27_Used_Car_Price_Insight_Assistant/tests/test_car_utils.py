import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import car_utils as cu  # noqa: E402


def make_df(rows):
    return pd.DataFrame(rows, columns=cu.REQUIRED_COLUMNS)


def three_swifts(price=10.0):
    return make_df([
        ["C1", "Maruti Suzuki", "Swift", 2020, 30000, "Petrol", 1, price],
        ["C2", "Maruti Suzuki", "Swift", 2020, 32000, "Petrol", 1, price],
        ["C3", "Maruti Suzuki", "Swift", 2021, 28000, "Petrol", 1, price],
    ])


class TestCleanDataset(unittest.TestCase):
    def test_missing_column_raises(self):
        df = three_swifts().drop(columns=["price_lakhs"])
        with self.assertRaises(ValueError):
            cu.clean_dataset(df)

    def test_column_names_are_normalised(self):
        df = three_swifts()
        df.columns = [c.upper() for c in df.columns]
        self.assertEqual(len(cu.clean_dataset(df)), 3)

    def test_non_numeric_price_is_dropped(self):
        df = three_swifts()
        df["price_lakhs"] = df["price_lakhs"].astype(object)
        df.loc[0, "price_lakhs"] = "abc"
        self.assertEqual(len(cu.clean_dataset(df)), 2)

    def test_negative_km_is_dropped(self):
        df = three_swifts()
        df.loc[1, "km_driven"] = -5
        self.assertEqual(len(cu.clean_dataset(df)), 2)

    def test_zero_or_negative_price_is_dropped(self):
        df = three_swifts()
        df.loc[0, "price_lakhs"] = 0
        df.loc[1, "price_lakhs"] = -2
        self.assertEqual(len(cu.clean_dataset(df)), 1)

    def test_blank_brand_is_dropped(self):
        df = three_swifts()
        df.loc[2, "brand"] = None
        self.assertEqual(len(cu.clean_dataset(df)), 2)


class TestFindComparables(unittest.TestCase):
    def test_match_is_case_insensitive(self):
        df = cu.clean_dataset(three_swifts())
        found = cu.find_comparables(df, "maruti suzuki", "SWIFT", 2020, 30000)
        self.assertEqual(len(found), 3)

    def test_year_outside_range_is_excluded(self):
        df = three_swifts()
        df.loc[0, "year"] = 2015
        df = cu.clean_dataset(df)
        found = cu.find_comparables(df, "Maruti Suzuki", "Swift", 2020, 30000)
        self.assertEqual(len(found), 2)

    def test_km_outside_range_is_excluded(self):
        df = three_swifts()
        df.loc[0, "km_driven"] = 90000
        df = cu.clean_dataset(df)
        found = cu.find_comparables(df, "Maruti Suzuki", "Swift", 2020, 30000)
        self.assertEqual(len(found), 2)

    def test_other_model_is_excluded(self):
        df = three_swifts()
        df.loc[0, "model"] = "Baleno"
        df = cu.clean_dataset(df)
        found = cu.find_comparables(df, "Maruti Suzuki", "Swift", 2020, 30000)
        self.assertEqual(len(found), 2)


class TestAnalysePrice(unittest.TestCase):
    def setUp(self):
        self.df = cu.clean_dataset(three_swifts(10.0))

    def run_case(self, asking):
        return cu.analyse_price(
            self.df, "Maruti Suzuki", "Swift", 2020, 30000, "Petrol", 1, asking
        )

    def test_not_enough_data_with_two_comparables(self):
        df = cu.clean_dataset(three_swifts().iloc[:2])
        result = cu.analyse_price(
            df, "Maruti Suzuki", "Swift", 2020, 30000, "Petrol", 1, 10.0
        )
        self.assertEqual(result["result"], "NOT ENOUGH DATA")
        self.assertIsNone(result["median"])

    def test_no_comparables(self):
        result = cu.analyse_price(
            self.df, "Tata", "Nexon", 2020, 30000, "Diesel", 1, 10.0
        )
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["result"], "NOT ENOUGH DATA")

    def test_fair_price(self):
        result = self.run_case(10.5)
        self.assertEqual(result["result"], "FAIR PRICE")
        self.assertAlmostEqual(result["median"], 10.0)
        self.assertAlmostEqual(result["difference_percent"], 5.0)

    def test_exactly_ten_percent_is_fair(self):
        self.assertEqual(self.run_case(11.0)["result"], "FAIR PRICE")
        self.assertEqual(self.run_case(9.0)["result"], "FAIR PRICE")

    def test_high_price(self):
        self.assertEqual(self.run_case(11.5)["result"], "HIGH PRICE")

    def test_low_price(self):
        self.assertEqual(self.run_case(8.9)["result"], "LOW PRICE")


class TestBuildPrompt(unittest.TestCase):
    def test_prompt_contains_inputs_and_result(self):
        df = cu.clean_dataset(three_swifts(10.0))
        analysis = cu.analyse_price(
            df, "Maruti Suzuki", "Swift", 2020, 30000, "Petrol", 1, 11.5
        )
        prompt = cu.build_prompt(analysis)
        self.assertIn("Maruti Suzuki", prompt)
        self.assertIn("HIGH PRICE", prompt)
        self.assertIn("10.00 lakhs", prompt)
        self.assertIn("Exactly three negotiation suggestions", prompt)

    def test_prompt_handles_missing_median(self):
        analysis = cu.analyse_price(
            cu.clean_dataset(three_swifts()), "Tata", "Nexon",
            2020, 30000, "Diesel", 1, 10.0,
        )
        self.assertIn("Not available", cu.build_prompt(analysis))


class TestRealDataset(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "data" / "used_cars.csv"

    def test_csv_loads_with_expected_size(self):
        df = cu.load_dataset_csv(self.path)
        self.assertGreater(len(df), 150)

    def test_car_ids_are_unique(self):
        df = cu.load_dataset_csv(self.path)
        self.assertTrue(df["car_id"].is_unique)

    def test_no_invalid_values_remain(self):
        df = cu.load_dataset_csv(self.path)
        self.assertTrue((df["price_lakhs"] > 0).all())
        self.assertTrue((df["km_driven"] >= 0).all())


if __name__ == "__main__":
    unittest.main()
