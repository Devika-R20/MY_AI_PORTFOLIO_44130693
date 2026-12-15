"""Streamlit-free core logic of the Used Car Price Insight Assistant.

These functions mirror the dataset cleaning, comparable-car matching and
price classification used in app.py, so they can be tested without Streamlit.
"""

import pandas as pd

REQUIRED_COLUMNS = [
    "car_id", "brand", "model", "year",
    "km_driven", "fuel", "owners", "price_lakhs",
]

YEAR_RANGE = 2          # comparable cars: model year within +/- 2
KM_RANGE = 20000        # comparable cars: km driven within +/- 20,000
MIN_COMPARABLES = 3     # fewer than this -> NOT ENOUGH DATA
FAIR_THRESHOLD = 10.0   # +/- 10% of the median is FAIR PRICE


def clean_dataset(df):
    """Normalise column names, check required columns and drop invalid rows."""
    df = df.copy()
    df.columns = (
        df.columns.str.strip().str.lower().str.replace(" ", "_")
    )

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("Missing required CSV columns: " + ", ".join(missing))

    for col in ["year", "km_driven", "owners", "price_lakhs"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    for col in ["car_id", "brand", "model", "fuel"]:
        df[col] = df[col].astype("string").str.strip()

    df["car_id"] = df["car_id"].fillna("Unknown")
    df = df.dropna(subset=REQUIRED_COLUMNS)

    return df[
        (df["year"] > 1900)
        & (df["km_driven"] >= 0)
        & (df["owners"] >= 0)
        & (df["price_lakhs"] > 0)
    ]


def load_dataset_csv(file_path):
    return clean_dataset(pd.read_csv(file_path))


def find_comparables(df, brand, model, year, km_driven):
    """Same brand/model, year within +/-2, km within +/-20,000."""
    return df[
        (df["brand"].str.lower() == brand.lower())
        & (df["model"].str.lower() == model.lower())
        & (df["year"].between(year - YEAR_RANGE, year + YEAR_RANGE))
        & (df["km_driven"].between(
            max(0, km_driven - KM_RANGE), km_driven + KM_RANGE
        ))
    ].copy()


def analyse_price(df, brand, model, year, km_driven, fuel, owners, asking_price):
    """Compare the asking price with the median of comparable cars."""
    similar = find_comparables(df, brand, model, year, km_driven)

    result_data = {
        "brand": brand, "model": model, "year": year,
        "km_driven": km_driven, "fuel": fuel, "owners": owners,
        "asking_price": asking_price, "similar": similar,
        "count": len(similar), "median": None,
        "result": "NOT ENOUGH DATA",
        "difference": None, "difference_percent": None,
    }

    if len(similar) < MIN_COMPARABLES:
        return result_data

    median_price = float(similar["price_lakhs"].median())
    difference = asking_price - median_price
    difference_percent = (difference / median_price) * 100

    if abs(difference_percent) <= FAIR_THRESHOLD:
        result = "FAIR PRICE"
    elif difference_percent > FAIR_THRESHOLD:
        result = "HIGH PRICE"
    else:
        result = "LOW PRICE"

    result_data.update({
        "median": median_price, "result": result,
        "difference": difference, "difference_percent": difference_percent,
    })
    return result_data


def build_prompt(analysis):
    """Build the user prompt sent to Groq (prompt v1)."""
    if analysis["median"] is None:
        median_text = "Not available"
        difference_text = "Not available"
    else:
        median_text = f"{analysis['median']:.2f} lakhs"
        difference_text = f"{analysis['difference_percent']:.2f}%"

    return f"""You are a used-car buying assistant.

Analyse the following information.

Brand: {analysis['brand']}
Model: {analysis['model']}
Manufacturing year: {analysis['year']}
Kilometres driven: {analysis['km_driven']}
Fuel: {analysis['fuel']}
Previous owners: {analysis['owners']}
Asking price: {analysis['asking_price']} lakhs
Comparable cars: {analysis['count']}
Median price: {median_text}
Price result: {analysis['result']}
Price difference: {difference_text}

Provide:
1. A simple explanation of the price result.
2. A used car inspection checklist.
3. Exactly three negotiation suggestions.
4. A buying recommendation.

Do not invent vehicle inspection results or claim that
you have verified the car's actual condition.
Clearly explain that the dataset is sample data if applicable.
"""
