# AI-27 — Used Car Price Insight Assistant

A Streamlit application that compares a used car's asking price with similar
records in a CSV dataset. Pandas performs the calculations. Groq AI is optional.

## Features
- Home, Car Details, Dashboard and About pages
- Brand/model/year/kilometres/fuel/owners/asking-price inputs
- Similar-car matching: same brand and model, year ±2, kilometres ±20,000
- Median-based result: FAIR PRICE, HIGH PRICE, LOW PRICE or NOT ENOUGH DATA
- Comparable-car table, charts and CSV download
- Optional Groq-generated explanation and buying checklist

## Folder structure
```text
AI-27_Used_Car_Price_Insight_Assistant/
├── app.py
├── car_utils.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── .streamlit/
│   └── secrets.toml.example
├── data/
│   └── used_cars.csv
├── prompts/
│   └── price_insight_prompt_v1.md
└── tests/
    └── test_car_utils.py
```

## Windows / VS Code setup

1. Extract the ZIP file.
2. Open VS Code.
3. Select **File → Open Folder** and open
   `AI-27_Used_Car_Price_Insight_Assistant` (the folder containing `app.py`).
4. Select **Terminal → New Terminal**.
5. Run these commands one by one:

```powershell
py --version
py -m venv .venv
```

If `py` is not recognised, use `python` instead of `py`.

Install dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run tests:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Start the application:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

The terminal will show a local URL, normally `http://localhost:8501`.
Open that URL in your browser. Keep the terminal open while using the app.
To stop the app, click the terminal and press `Ctrl+C`.

**Important:** These commands use the Python executable inside `.venv` directly.
You do not need to activate the virtual environment, and you do not need to
run `streamlit.exe` directly.

## If Windows blocks PyArrow or another package

If the terminal shows `An Application Control policy has blocked this file`,
or `DLL load failed while importing pyarrow._compute`, this is a Windows
security-policy block on a compiled dependency. It is not a Python syntax error
in this project.

1. Do not download replacement DLL files or disable Windows security.
2. Open Event Viewer (`Win + R`, enter `eventvwr.msc`).
3. Go to **Applications and Services Logs → Microsoft → Windows →
   CodeIntegrity → Operational**.
4. Find the event recorded at the time the app failed. Share its full message
   with your college IT administrator or the person who manages the laptop.
5. Ask them to review/allow the legitimate Python environment/package according
   to the device's application-control policy.

The project cannot override an organisation's Windows application-control policy.
Once the approved Python packages can load, run the Streamlit command again.

## Optional Groq AI setup

The app works without Groq. To enable AI advice:

1. Create a Groq API key from your Groq account.
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`.
3. Put your own key in the new file:

```toml
GROQ_API_KEY = "paste_your_key_here"
```

4. Restart the app.

Never commit `.streamlit/secrets.toml` or share your API key. The repository
contains only the example file.

## Price rules
- Fewer than 3 comparable records: `NOT ENOUGH DATA`
- Asking price within ±10% of median: `FAIR PRICE`
- More than 10% above median: `HIGH PRICE`
- More than 10% below median: `LOW PRICE`

`difference_percent = ((asking_price - median_price) / median_price) * 100`

## Dataset note
The supplied CSV contains synthetic sample records, not live listings or verified
market valuations. The app does not inspect a car or verify its condition.
