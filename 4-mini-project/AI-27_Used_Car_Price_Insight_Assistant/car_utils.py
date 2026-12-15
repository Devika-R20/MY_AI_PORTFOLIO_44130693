"""Reusable data and price-analysis functions for the Used Car Price Insight Assistant."""

from pathlib import Path
import pandas as pd

REQUIRED_COLUMNS = [
    "car_id", "brand", "model", "year",
    "km_driven", "fuel", "owners", "price_lakhs",
]
OPTIONAL_COLUMNS = [
    "variant", "transmission", "location",
    "condition", "insurance_status",
]
YEAR_RANGE = 2
KM_RANGE = 20_000
MIN_COMPARABLES = 3
FAIR_THRESHOLD = 10.0


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Standardise columns and remove unusable dataset rows."""
    df = df.copy()
    df.columns = (
        df.columns.astype(str).str.strip().str.lower().str.replace(r"\s+", "_", regex=True)
    )

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError("Missing required CSV columns: " + ", ".join(missing))

    for column in ["year", "km_driven", "owners", "price_lakhs"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    for column in ["car_id", "brand", "model", "fuel"]:
        df[column] = df[column].astype("string").str.strip()

    df = df.dropna(subset=REQUIRED_COLUMNS)
    df = df[
        (df["car_id"] != "")
        & (df["brand"] != "")
        & (df["model"] != "")
        & (df["fuel"] != "")
        & (df["year"] >= 1901)
        & (df["km_driven"] >= 0)
        & (df["owners"] >= 0)
        & (df["price_lakhs"] > 0)
    ].copy()

    df["year"] = df["year"].astype(int)
    df["km_driven"] = df["km_driven"].astype(int)
    df["owners"] = df["owners"].astype(int)
    return df.reset_index(drop=True)


def load_dataset_csv(file_path) -> pd.DataFrame:
    """Read and validate the project's CSV dataset."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset file was not found: {path}")
    return clean_dataset(pd.read_csv(path))


def find_comparables(
    df: pd.DataFrame, brand: str, model: str, year: int, km_driven: int
) -> pd.DataFrame:
    """Find same-brand/model cars within the configured year and km ranges."""
    return df[
        (df["brand"].str.casefold() == str(brand).strip().casefold())
        & (df["model"].str.casefold() == str(model).strip().casefold())
        & (df["year"].between(int(year) - YEAR_RANGE, int(year) + YEAR_RANGE))
        & (df["km_driven"].between(
            max(0, int(km_driven) - KM_RANGE), int(km_driven) + KM_RANGE
        ))
    ].copy()


def analyse_price(
    df: pd.DataFrame, brand: str, model: str, year: int,
    km_driven: int, fuel: str, owners: int, asking_price: float
) -> dict:
    """Compare the asking price with the median price of comparable records."""
    asking_price = float(asking_price)
    if asking_price <= 0:
        raise ValueError("Asking price must be greater than zero.")

    similar = find_comparables(df, brand, model, year, km_driven)
    result = {
        "brand": brand, "model": model, "year": int(year),
        "km_driven": int(km_driven), "fuel": fuel, "owners": int(owners),
        "asking_price": asking_price, "similar": similar,
        "count": len(similar), "median": None,
        "result": "NOT ENOUGH DATA", "difference": None,
        "difference_percent": None,
    }

    if len(similar) < MIN_COMPARABLES:
        return result

    median = float(similar["price_lakhs"].median())
    difference = asking_price - median
    difference_percent = (difference / median) * 100

    if abs(difference_percent) <= FAIR_THRESHOLD:
        label = "FAIR PRICE"
    elif difference_percent > FAIR_THRESHOLD:
        label = "HIGH PRICE"
    else:
        label = "LOW PRICE"

    result.update({
        "median": median,
        "result": label,
        "difference": difference,
        "difference_percent": difference_percent,
    })
    return result


def build_prompt(analysis: dict) -> str:
    """Create the prompt used for optional Groq-generated guidance."""
    if analysis["median"] is None:
        median_text = "Not available"
        difference_text = "Not available"
    else:
        median_text = f'{analysis["median"]:.2f} lakhs'
        difference_text = f'{analysis["difference_percent"]:.2f}%'

    return f"""You are a used-car buying assistant.

Analyse the following information.

Brand: {analysis['brand']}
Model: {analysis['model']}
Manufacturing year: {analysis['year']}
Kilometres driven: {analysis['km_driven']}
Fuel: {analysis['fuel']}
Previous owners: {analysis['owners']}
Asking price: {analysis['asking_price']:.2f} lakhs
Comparable cars: {analysis['count']}
Median price: {median_text}
Price result: {analysis['result']}
Price difference: {difference_text}

Provide:
1. A simple explanation of the price result.
2. A used car inspection checklist.
3. Exactly three negotiation suggestions.
4. A buying recommendation.

Do not invent vehicle inspection results or claim that you have verified
the car's actual condition. Clearly explain that the dataset is sample data.
"""
