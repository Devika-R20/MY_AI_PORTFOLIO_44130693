# Test Log

## Offline unit tests
- Command: `python -m unittest discover -s tests -v`
- Run on: 2026-12-15 (sandbox run while preparing this folder; Python 3.12, pandas 3.0.6)
- Result: **21 tests ran, all passed**

| Test class | Test | Result |
|------------|------|--------|
| TestAnalysePrice | test_exactly_ten_percent_is_fair | PASS |
| TestAnalysePrice | test_fair_price | PASS |
| TestAnalysePrice | test_high_price | PASS |
| TestAnalysePrice | test_low_price | PASS |
| TestAnalysePrice | test_no_comparables | PASS |
| TestAnalysePrice | test_not_enough_data_with_two_comparables | PASS |
| TestBuildPrompt | test_prompt_contains_inputs_and_result | PASS |
| TestBuildPrompt | test_prompt_handles_missing_median | PASS |
| TestCleanDataset | test_blank_brand_is_dropped | PASS |
| TestCleanDataset | test_column_names_are_normalised | PASS |
| TestCleanDataset | test_missing_column_raises | PASS |
| TestCleanDataset | test_negative_km_is_dropped | PASS |
| TestCleanDataset | test_non_numeric_price_is_dropped | PASS |
| TestCleanDataset | test_zero_or_negative_price_is_dropped | PASS |
| TestFindComparables | test_km_outside_range_is_excluded | PASS |
| TestFindComparables | test_match_is_case_insensitive | PASS |
| TestFindComparables | test_other_model_is_excluded | PASS |
| TestFindComparables | test_year_outside_range_is_excluded | PASS |
| TestRealDataset | test_car_ids_are_unique | PASS |
| TestRealDataset | test_csv_loads_with_expected_size | PASS |
| TestRealDataset | test_no_invalid_values_remain | PASS |

## What these tests cover
Dataset cleaning, comparable-car matching, price classification (including the exact ±10% boundary), prompt building, and the included CSV file.

## What they do not cover
Streamlit pages in `app.py`, live Groq responses, and the deployed app.

## Live and manual checks
| Check | Status | Notes |
|-------|--------|-------|
| Offline tests on my own computer | [pending] | [add date and result after running] |
| App runs locally with `streamlit run app.py` | [pending] | |
| Live Groq test cases (with my API key) | [pending] | |
| Streamlit Cloud deployment works | [pending] | |
| Prompt v1 vs v2 measured comparison | [pending] | |
