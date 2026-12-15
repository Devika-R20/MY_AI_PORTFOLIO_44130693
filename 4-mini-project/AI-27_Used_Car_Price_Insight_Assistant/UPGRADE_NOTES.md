# Upgrade Notes

## What changed in this version
- Project files organised into `data/`, `prompts/`, `tests/` with `START_HERE.txt`, `UPGRADE_NOTES.md` and `test-log.md`.
- Added `car_utils.py`: the dataset cleaning, comparable-car matching, price classification and prompt building as plain Python functions, so they can be tested without Streamlit.
- Added `tests/test_car_utils.py` (21 offline unit tests).
- Saved the Groq prompt as `prompts/price_insight_prompt_v1.md`.
- Merged the old `about.md` and the one-line `README.md` into a full `README.md`.

## Not changed
- `app.py` is unchanged from the version in `mini_project1.zip`.
- `car_utils.py` repeats the same logic as `app.py`; the tests check `car_utils.py`, not the Streamlit pages.

## Known limits
- The dataset is synthetic sample data, not real market prices.
- The AI explanation can be plausible but wrong; the price result comes from Pandas, not from the model.
- Live Groq responses and the Streamlit UI have not been covered by automated tests.

## Next steps
- Make `app.py` import from `car_utils.py` to remove the duplicate logic, then re-run the tests and the app.
- Run live Groq test cases and record measured results in `test-log.md`.
- Try a prompt v2 and compare it with v1 using the same inputs.
