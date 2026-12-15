# Used Car Price Insight Assistant

A functional Streamlit application that compares a second-hand car's asking price with similar records in a CSV dataset. Pandas performs the filtering and calculations. Groq AI is optional and is used only for explanations, inspection checklists, negotiation suggestions, and buying recommendations.

## Features

- Home page and navigation
- Car detail form
- Similar-car filtering: same brand/model, year within ±2, kilometres within ±20,000
- Median-based price analysis
- FAIR PRICE / HIGH PRICE / LOW PRICE / NOT ENOUGH DATA classification
- Comparable cars table and Plotly bar chart
- Optional Groq-powered AI insights
- Included synthetic CSV dataset with more than 150 records
- API key read from Streamlit secrets or an environment variable

## Project structure

```text
used_car_price_insight_assistant/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   └── used_cars.csv
└── .streamlit/
    └── secrets.toml.example
```

## Run locally (Windows)

1. Install Python 3.10 or newer.
2. Extract this project ZIP.
3. Open Command Prompt or PowerShell in the project folder.
4. Create a virtual environment:

   ```bash
   python -m venv .venv
   ```

5. Activate it:

   ```bash
   .venv\Scripts\activate
   ```

6. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

7. Start the app:

   ```bash
   streamlit run app.py
   ```

8. Streamlit opens the app in your browser, usually at `http://localhost:8501`.

## Enable Groq AI (optional)

1. Create an API key in your Groq account.
2. Create the file `.streamlit/secrets.toml` in the project folder.
3. Add:

   ```toml
   GROQ_API_KEY = "your_actual_api_key_here"
   ```

   Alternatively, set an environment variable named `GROQ_API_KEY`.

4. Restart Streamlit and select **Analyse a Car → Generate AI insights**.

**Security:** Do not paste API keys into `app.py`, commit them to GitHub, or share `secrets.toml`. The example secrets file is safe to commit because it contains only a placeholder.

## Price classification logic

- Fewer than 3 comparable cars: `NOT ENOUGH DATA`
- Asking price within ±10% of the comparable median: `FAIR PRICE`
- Asking price more than 10% above the median: `HIGH PRICE`
- Asking price more than 10% below the median: `LOW PRICE`

Formula:

`difference_percent = ((asking_price - median_price) / median_price) * 100`

All matching, median and percentage calculations are performed using Pandas.

## Dataset note

`data/used_cars.csv` contains 252 synthetic sample records, each with a unique ID from CAR001 to CAR252 for demonstration. These are not live listings and should not be treated as verified market prices. Replace the file with a trusted dataset using the same column names to perform real-world analysis.

Required columns:

`car_id, brand, model, year, km_driven, fuel, owners, price_lakhs`

## Matching note

The application matches the same brand and model, model year within ±2 years, and odometer reading within ±20,000 km. Fuel type and owner count are shown as context but are not hard filters; this preserves a larger comparable sample. If you want stricter matching, add those filters inside `find_comparables()` in `app.py`.

## Troubleshooting

- **`streamlit` is not recognized:** activate the virtual environment and run `python -m streamlit run app.py`.
- **Dataset missing:** ensure `data/used_cars.csv` is inside the project folder.
- **Groq not configured:** the price analysis still works; only AI insights are disabled.
- **Groq request failed:** check the API key, internet connection, account access and model availability.
- **No comparable cars:** try a model/year/km combination with more records, or add more genuine records to the CSV.
