"""AI-assisted code sample: validate one used-car record (AI-27 project)."""

REQUIRED_FIELDS = [
    "car_id", "brand", "model", "year",
    "km_driven", "fuel", "owners", "price_lakhs",
]


def validate_car_row(row):
    """Returns (is_valid, error_message) for one car record."""
    # 1. Required fields must not be empty
    for field in REQUIRED_FIELDS:
        if not str(row.get(field, "")).strip():
            return False, f"Missing field: {field}"

    # 2. Numeric checks
    try:
        year = int(row["year"])
        km = float(row["km_driven"])
        owners = int(row["owners"])
        price = float(row["price_lakhs"])
    except (ValueError, TypeError):
        return False, "year, km_driven, owners and price_lakhs must be numbers"

    # 3. Range checks
    if not (1990 <= year <= 2026):
        return False, f"Invalid year: {year}"
    if km < 0:
        return False, "km_driven cannot be negative"
    if owners < 0:
        return False, "owners cannot be negative"
    if price <= 0:
        return False, "price_lakhs must be greater than 0"

    return True, ""


# Valid input
valid_car = {
    "car_id": "CAR001", "brand": "Maruti Suzuki", "model": "Swift",
    "year": 2017, "km_driven": 18000, "fuel": "CNG",
    "owners": 0, "price_lakhs": 3.1,
}

# Invalid input: missing car_id
invalid_car = dict(valid_car, car_id="")

print("Valid car:", validate_car_row(valid_car))
print("Invalid car:", validate_car_row(invalid_car))
