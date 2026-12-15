# 2. AI Coding

## Goal
Use an AI assistant (Claude) to write, understand and improve code for my mini-project:
**AI-27 Used Car Price Insight Assistant** (Streamlit + Groq + Pandas).

## Files
| File | Description |
|------|-------------|
| `code_sample.py` | Validates one used-car record: required fields, numeric values and valid ranges |

## Prompt used
> Write a Python function that validates a used-car record with the columns car_id, brand, model,
> year, km_driven, fuel, owners, price_lakhs. Return (is_valid, error_message).

## What the code does
1. Checks that no required field is empty.
2. Checks that `year`, `km_driven`, `owners` and `price_lakhs` are numbers.
3. Checks ranges: year 1990–2026, km_driven >= 0, owners >= 0, price_lakhs > 0.
4. Returns an error message so the problem can be shown to the user.

## How to run
```bash
python code_sample.py
```

## Expected output
```
Valid car: (True, '')
Invalid car: (False, 'Missing field: car_id')
```

## What I checked in the AI's code
My first version used column names (`fuel_type`, `price`) that did not match my dataset (`fuel`, `price_lakhs`). I corrected them after comparing with `data/used_cars.csv`.

## What I learned
- Always compare AI-written code with the real dataset and column names.
- Return an error message, not just True/False, so the app can explain the problem.
- Test with both valid and invalid input.
