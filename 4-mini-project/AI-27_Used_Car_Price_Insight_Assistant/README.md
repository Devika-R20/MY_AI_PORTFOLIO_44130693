# AI-27: Used Car Price Insight Assistant

A Streamlit app that compares a second-hand car's asking price with similar records in a CSV dataset. Pandas does the filtering and calculations. Groq AI is optional and is used only for explanations, inspection checklists, negotiation suggestions and a buying recommendation.

**Live app:** https://myaiportfolio44130693-fqzsyxxffanr7rrmuep8qy.streamlit.app/

## Features
- Home page and sidebar navigation
- Car detail form (brand, model, year, km, fuel, owners, asking price)
- Similar-car filtering: same brand/model, year within ±2, km within ±20,000
- Median-based price analysis with FAIR PRICE / HIGH PRICE / LOW PRICE / NOT ENOUGH DATA
- Comparable cars table and Plotly bar chart
- Optional Groq-powered AI insights
- Synthetic dataset with 252 records
- API key read from Streamlit secrets or an environment variable

## Project structure
```text
AI-27_Used_Car_Price_Insight_Assistant/
├── data/
│   └── used_cars.csv
├── prompts/
│   └── price_insight_prompt_v1.md
├── tests/
│   └── test_car_utils.py
├── .streamlit/
│   └── secrets.toml.example
├── README.md
├── START_HERE.txt
├── UPGRADE_NOTES.md
├── app.py
├── car_utils.py
├── requirements.txt
└── test-log.md
```

## Run locally (Windows)
```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Enable Groq AI (optional)
1. Create an API key in your Groq account.
2. Create `.streamlit/secrets.toml` and add: `GROQ_API_KEY = "your_actual_api_key_here"`
   (or set an environment variable named `GROQ_API_KEY`).
3. Restart Streamlit and use **Car Details → Generate AI insights**.

**Security:** never paste API keys into `app.py`, commit `secrets.toml`, or share it. Only `secrets.toml.example` (placeholder) belongs on GitHub.

## Price classification logic
- Fewer than 3 comparable cars → `NOT ENOUGH DATA`
- Asking price within ±10% of the comparable median → `FAIR PRICE`
- More than 10% above the median → `HIGH PRICE`
- More than 10% below the median → `LOW PRICE`

`difference_percent = ((asking_price - median_price) / median_price) * 100`

## Run the tests
```bash
python -m unittest discover -s tests -v
```
See `test-log.md` for results.

## Dataset note
`data/used_cars.csv` contains 252 synthetic sample records (CAR001–CAR252). They are not live listings and must not be treated as verified market prices. Required columns:
`car_id, brand, model, year, km_driven, fuel, owners, price_lakhs`

## Troubleshooting
- **`streamlit` is not recognized:** activate the virtual environment and run `python -m streamlit run app.py`.
- **Dataset missing:** make sure `data/used_cars.csv` exists.
- **Groq not configured:** price analysis still works; only AI insights are disabled.
- **Groq request failed:** check the API key, internet connection and model availability.
- **No comparable cars:** try a model/year/km combination with more records.
