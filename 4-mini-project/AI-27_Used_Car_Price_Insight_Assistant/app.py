import os
from pathlib import Path

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from dotenv import load_dotenv

load_dotenv()

# Optional Groq integration
try:
    from groq import Groq
except ImportError:
    Groq = None


# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Used Car Price Insight Assistant",
    page_icon="🚗",
    layout="wide"
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;600;800&display=swap');
.stApp, .stApp h1, .stApp h2, .stApp h3, .stApp p, .stApp label, .stApp button p {
    font-family: 'Manrope', sans-serif;
}
.stApp { background: #f5f6f8; color: #14213d; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1150px; padding-top: 3.5rem; }
h1, h2, h3 { color: #14213d !important; letter-spacing: -0.02em; }

[data-testid="stSidebar"] { background: #14213d; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] p,
[data-testid="stSidebar"] [data-testid="stMetricValue"] { color: #ffffff !important; }
[data-testid="stSidebar"] button {
    justify-content: flex-start; background: transparent !important;
    border: 0 !important; border-radius: 8px;
}
[data-testid="stSidebar"] button:hover { background: #243559 !important; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"],
[data-testid="stSidebar"] button[kind="primary"] { background: #f2b705 !important; }
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] *,
[data-testid="stSidebar"] button[kind="primary"] * { color: #14213d !important; }

[data-testid="stMain"] div.stButton > button,
[data-testid="stMain"] div.stFormSubmitButton > button,
[data-testid="stMain"] div.stDownloadButton > button {
    background: #f2b705 !important; border: 0 !important;
    border-radius: 8px; padding: 0.65rem 1.4rem;
}
[data-testid="stMain"] button * { color: #14213d !important; font-weight: 800; }

[data-testid="stMain"] [data-testid="stMetric"], [data-testid="stForm"], .step-card {
    background: #ffffff; border: 1px solid #e3e6ec; border-radius: 12px;
    padding: 20px; box-shadow: 0 2px 8px rgba(20,33,61,0.06);
}
[data-testid="stMain"] [data-testid="stMetricValue"] {
    color: #14213d !important; font-weight: 800;
}
.step-card { min-height: 160px; color: #14213d; }
.hero { background: #14213d; border-radius: 16px; padding: 48px 40px; margin-bottom: 24px; }
.hero h1 { color: #ffffff !important; font-size: 2.5rem; max-width: 640px; }
.hero p { color: #c9d1e3 !important; font-size: 1.05rem; max-width: 560px; }
.band { display: flex; margin-top: 28px; max-width: 560px; text-align: center; font-weight: 800; }
.band span { padding: 8px; color: #14213d; }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# 2. SESSION STATE
# --------------------------------------------------

if "page" not in st.session_state:
    st.session_state.page = "Home"

if "analysis" not in st.session_state:
    st.session_state.analysis = None

if "history" not in st.session_state:
    st.session_state.history = []


def navigate(page):
    st.session_state.page = page


# --------------------------------------------------
# 3. LOAD CSV DATASET
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

possible_files = [
    BASE_DIR / "data" / "used_cars.csv",
    BASE_DIR / "used_cars.csv"
]

DATA_FILE = next((f for f in possible_files if f.exists()), None)

REQUIRED_COLUMNS = [
    "car_id", "brand", "model", "year",
    "km_driven", "fuel", "owners", "price_lakhs"
]

OPTIONAL_COLUMNS = [
    "variant", "transmission", "location",
    "condition", "insurance_status"
]


@st.cache_data
def load_dataset(file_path):
    df = pd.read_csv(file_path)

    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]

    if missing:
        raise ValueError(
            "Missing required CSV columns: " + ", ".join(missing)
        )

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


df = pd.DataFrame()
dataset_error = None

if DATA_FILE is None:
    dataset_error = (
        "Dataset not found. Place used_cars.csv inside the data folder."
    )
else:
    try:
        df = load_dataset(str(DATA_FILE))
    except Exception as error:
        dataset_error = str(error)


# --------------------------------------------------
# 4. GROQ AI FUNCTION
# --------------------------------------------------

def get_groq_key():
    key = os.getenv("GROQ_API_KEY")

    try:
        if not key:
            key = st.secrets.get("GROQ_API_KEY", None)
    except Exception:
        pass

    return key


def generate_ai_insights(analysis):
    api_key = get_groq_key()

    if not api_key:
        return (
            "Groq API key is not configured. "
            "The price analysis is still available. "
            "Add GROQ_API_KEY to your Streamlit secrets "
            "to enable AI recommendations."
        )

    if Groq is None:
        return "Groq package is not installed. Run: pip install groq"

    if analysis["median"] is None:
        median_text = "Not available"
        difference_text = "Not available"
    else:
        median_text = f"{analysis['median']:.2f} lakhs"
        difference_text = f"{analysis['difference_percent']:.2f}%"

    prompt = f"""
    You are a used-car buying assistant.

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

    try:
        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful used-car price assistant."
                },
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            max_tokens=3000
        )

        return response.choices[0].message.content

    except Exception as error:
        return f"AI service is temporarily unavailable: {error}"


# --------------------------------------------------
# 5. PRICE ANALYSIS FUNCTION
# --------------------------------------------------

def analyse_car(brand, model, year, km_driven, fuel, owners, asking_price):

    similar = df[
        (df["brand"].str.lower() == brand.lower())
        & (df["model"].str.lower() == model.lower())
        & (df["year"].between(year - 2, year + 2))
        & (df["km_driven"].between(
            max(0, km_driven - 20000), km_driven + 20000
        ))
    ].copy()

    result_data = {
        "brand": brand,
        "model": model,
        "year": year,
        "km_driven": km_driven,
        "fuel": fuel,
        "owners": owners,
        "asking_price": asking_price,
        "similar": similar,
        "count": len(similar),
        "median": None,
        "result": "NOT ENOUGH DATA",
        "difference": None,
        "difference_percent": None
    }

    if len(similar) < 3:
        return result_data

    median_price = float(similar["price_lakhs"].median())
    difference = asking_price - median_price
    difference_percent = (difference / median_price) * 100

    if abs(difference_percent) <= 10:
        result = "FAIR PRICE"
    elif difference_percent > 10:
        result = "HIGH PRICE"
    else:
        result = "LOW PRICE"

    result_data.update({
        "median": median_price,
        "result": result,
        "difference": difference,
        "difference_percent": difference_percent
    })

    return result_data


# --------------------------------------------------
# 6. SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:
    st.title("Car Insight")
    st.caption("Used Car Price Assistant")
    st.divider()

    for label, page in [
        (":material/home: Home", "Home"),
        (":material/directions_car: Car Details", "Car Details"),
        (":material/monitoring: Dashboard", "Dashboard"),
        (":material/info: About", "About")
    ]:
        st.button(
            label,
            key=f"nav_{page}",
            type="primary" if st.session_state.page == page else "secondary",
            on_click=navigate,
            args=(page,),
            use_container_width=True
        )

    st.divider()

    if not dataset_error:
        st.metric("Dataset Records", len(df))
        st.metric("Brands Covered", df["brand"].nunique())


# --------------------------------------------------
# 7. HOME PAGE
# --------------------------------------------------

if st.session_state.page == "Home":

    st.markdown("""
    <div class="hero">
        <h1>Know if a used car is fairly priced</h1>
        <p>Compare an asking price with similar listings and get
        AI-assisted advice before you negotiate.</p>
        <div class="band">
            <span style="flex:1;background:#8ec5ff">Low price</span>
            <span style="flex:1;background:#8fe0b0">Fair: within 10%</span>
            <span style="flex:1;background:#ffab9f">High price</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    if dataset_error:
        st.error(dataset_error)
    else:
        col1, col2, col3 = st.columns(3)
        col1.metric("Dataset Records", len(df))
        col2.metric("Brands Covered", df["brand"].nunique())
        col3.metric("Price Method", "Median")

    st.subheader("How it works")

    steps = [
        ("1. Enter details",
         "Choose the car, year, kilometres, fuel, owners and asking price."),
        ("2. Compare listings",
         "Pandas finds same-model listings within the selected year "
         "and kilometre ranges."),
        ("3. Understand the result",
         "See the median comparison and optional AI explanations "
         "and suggestions.")
    ]

    for column, (heading, text) in zip(st.columns(3), steps):
        column.markdown(
            f'<div class="step-card"><h4 style="color:#0b1f3a">{heading}</h4>'
            f'<p>{text}</p></div>',
            unsafe_allow_html=True
        )

    st.divider()
    st.subheader("Ready to check a price?")

    if st.button("Check a car price", type="primary"):
        navigate("Car Details")
        st.rerun()


# --------------------------------------------------
# 8. CAR DETAILS PAGE
# --------------------------------------------------

elif st.session_state.page == "Car Details":

    st.title("Enter Car Details")
    st.write("Enter the second-hand car information below.")

    if dataset_error:
        st.error(dataset_error)
        st.stop()

    brand_list = sorted(df["brand"].dropna().unique().tolist())

    if not brand_list:
        st.error("No valid car brands found in the dataset.")
        st.stop()

    # Brand and model sit outside the form so that
    # the model list updates as soon as the brand changes
    pick1, pick2 = st.columns(2)

    brand = pick1.selectbox("Car Brand", brand_list)

    model_list = sorted(
        df.loc[df["brand"] == brand, "model"].dropna().unique().tolist()
    )

    model = pick2.selectbox("Car Model", model_list)

    with st.form("car_details_form"):

        col1, col2 = st.columns(2)

        with col1:
            year = st.number_input(
                "Manufacturing Year",
                min_value=1990, max_value=2026, value=2020, step=1
            )

            km_driven = st.number_input(
                "Kilometres Driven",
                min_value=0, max_value=1000000, value=40000, step=1000
            )

            fuel = st.selectbox(
                "Fuel Type",
                sorted(df["fuel"].dropna().unique().tolist())
            )

        with col2:
            owners = st.selectbox(
                "Number of Previous Owners", [0, 1, 2, 3, 4, 5]
            )

            asking_price = st.number_input(
                "Asking Price (in lakhs)",
                min_value=0.1, max_value=500.0, value=5.0, step=0.1
            )

        submitted = st.form_submit_button(
            "Analyse Price", type="primary", use_container_width=True
        )

    if submitted:
        result = analyse_car(
            brand, model, int(year), int(km_driven),
            fuel, int(owners), float(asking_price)
        )

        st.session_state.analysis = result
        st.session_state.pop("ai_result", None)

        st.session_state.history.append({
            "Brand": brand,
            "Model": model,
            "Year": int(year),
            "Asking Price": float(asking_price),
            "Result": result["result"]
        })

        navigate("Dashboard")
        st.rerun()


# --------------------------------------------------
# 9. DASHBOARD PAGE
# --------------------------------------------------

elif st.session_state.page == "Dashboard":

    st.title("Price Analysis Dashboard")

    analysis = st.session_state.analysis

    if analysis is None:
        st.info("Please enter car details to view the analysis.")

        if st.button("Start Analysis"):
            navigate("Car Details")
            st.rerun()

    else:
        st.subheader(
            f"{analysis['brand']} {analysis['model']} "
            f"({analysis['year']})"
        )

        col1, col2, col3 = st.columns(3)

        col1.metric("Asking Price", f"₹{analysis['asking_price']:.2f} L")
        col2.metric("Comparable Cars", analysis["count"])

        if analysis["median"] is not None:
            col3.metric("Median Price", f"₹{analysis['median']:.2f} L")
        else:
            col3.metric("Median Price", "Unavailable")

        st.divider()

        banners = {
            "FAIR PRICE": ("#146c43", "✅", "Close to similar listings."),
            "HIGH PRICE": ("#b42318", "⚠️", "Above similar listings. Negotiate."),
            "LOW PRICE": ("#1769aa", "📉", "Below similar listings. Check why."),
            "NOT ENOUGH DATA": (
                "#8a5300", "❔", "Fewer than 3 comparable cars."
            )
        }
        colour, icon, note = banners[analysis["result"]]

        st.markdown(
            f'<div style="background:{colour};color:#ffffff;padding:22px;'
            f'border-radius:14px;font-size:18px;margin-bottom:16px">'
            f'<b style="font-size:28px">{icon} {analysis["result"]}</b>'
            f'<br>{note}</div>',
            unsafe_allow_html=True
        )

        if analysis["median"] is not None:

            st.markdown("### Price Comparison")

            col1, col2 = st.columns(2)

            col1.metric(
                "Price Difference", f"₹{analysis['difference']:.2f} L"
            )
            col2.metric(
                "Difference Percentage",
                f"{analysis['difference_percent']:.2f}%"
            )

            median = analysis["median"]
            asking = analysis["asking_price"]
            top = max(median * 1.5, asking * 1.1)

            chart = go.Figure(go.Indicator(
                mode="gauge+number",
                value=asking,
                number={"prefix": "₹", "suffix": " L"},
                title={"text": "Asking price against the fair range"},
                gauge={
                    "axis": {"range": [0, top]},
                    "bar": {"color": "#14213d", "thickness": 0.3},
                    "steps": [
                        {"range": [0, median * 0.9], "color": "#8ec5ff"},
                        {"range": [median * 0.9, median * 1.1], "color": "#8fe0b0"},
                        {"range": [median * 1.1, top], "color": "#ffab9f"}
                    ]
                }
            ))
            chart.update_layout(height=330, font_color="#14213d",
                                paper_bgcolor="#ffffff")
            st.plotly_chart(chart, use_container_width=True, theme=None)

        if not analysis["similar"].empty:
            listings = analysis["similar"]

            st.markdown("### Market Range")

            r1, r2, r3 = st.columns(3)
            r1.metric("Lowest", f"₹{listings['price_lakhs'].min():.2f} L")
            r2.metric("Highest", f"₹{listings['price_lakhs'].max():.2f} L")
            cheaper = (listings["price_lakhs"] < analysis["asking_price"]).sum()
            r3.metric("Cheaper Listings", f"{cheaper} of {len(listings)}")

            scatter = go.Figure()
            scatter.add_trace(go.Scatter(
                x=listings["km_driven"],
                y=listings["price_lakhs"],
                mode="markers",
                name="Comparable cars",
                marker=dict(size=11, color="#1769aa")
            ))
            scatter.add_trace(go.Scatter(
                x=[analysis["km_driven"]],
                y=[analysis["asking_price"]],
                mode="markers",
                name="Your car",
                marker=dict(size=20, color="#ff8a1f", symbol="star")
            ))
            scatter.update_layout(
                title="Price vs Kilometres Driven",
                xaxis_title="Kilometres driven",
                yaxis_title="Price (in lakhs)",
                template="plotly_white",
                font_color="#0b1f3a"
            )
            st.plotly_chart(scatter, use_container_width=True, theme=None)

        st.divider()
        st.subheader("Comparable Cars")

        similar = analysis["similar"]

        if not similar.empty:
            display_columns = [
                c for c in REQUIRED_COLUMNS + OPTIONAL_COLUMNS
                if c in similar.columns
            ]

            st.dataframe(
                similar[display_columns],
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "Download Comparable Cars",
                similar[display_columns].to_csv(index=False),
                file_name="comparable_cars.csv",
                mime="text/csv"
            )
        else:
            st.info("No comparable cars found.")

        st.divider()
        st.subheader("AI Assistant")

        if st.button("Generate AI Insights", type="primary"):
            with st.spinner("Generating AI recommendations..."):
                st.session_state.ai_result = generate_ai_insights(analysis)

        if "ai_result" in st.session_state:
            st.markdown(st.session_state.ai_result)

        st.divider()

        if st.button("Analyse Another Car"):
            st.session_state.analysis = None
            st.session_state.pop("ai_result", None)
            navigate("Car Details")
            st.rerun()

        if st.session_state.history:
            st.subheader("Previous Analyses")

            st.dataframe(
                pd.DataFrame(st.session_state.history),
                use_container_width=True,
                hide_index=True
            )


# --------------------------------------------------
# 10. ABOUT PAGE
# --------------------------------------------------

elif st.session_state.page == "About":

    st.title("About the Project")

    st.markdown("""
The Used Car Price Insight Assistant helps users understand
whether a second-hand car's asking price is fair compared with
similar cars in a sample dataset.

**Technologies used:**
- Python
- Streamlit
- Pandas
- Groq API
- Plotly
- CSV Dataset

**Price analysis:**
- Same brand and model
- Manufacturing year within ±2 years
- Kilometres within ±20,000 km
- Median price comparison
- Minimum 3 comparable cars
""")

    st.warning(
        "This application uses the available CSV dataset. "
        "Its results are estimates, not verified market valuations."
    )