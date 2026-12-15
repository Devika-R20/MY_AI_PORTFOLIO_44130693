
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
    .stApp {
        background-color: #f3f6fa;
    }

    .main-title {
        background: linear-gradient(110deg, #102f50, #2785c5);
        padding: 35px;
        border-radius: 18px;
        color: white;
        margin-bottom: 20px;
    }

    .main-title h1 {
        color: white;
        font-size: 34px;
    }

    .main-title p {
        color: #e8f2ff;
        font-size: 16px;
    }

    .metric-card {
        background: white;
        padding: 20px;
        border-radius: 14px;
        border: 1px solid #e1e8f0;
        text-align: center;
    }

    .result-card {
        background: white;
        padding: 25px;
        border-radius: 15px;
        border: 1px solid #dce5ef;
        margin: 12px 0;
    }

    div.stButton > button {
        background-color: #1769aa;
        color: white;
        border-radius: 9px;
        border: none;
        padding: 10px 20px;
        font-weight: 600;
    }

    div.stButton > button:hover {
        background-color: #104b7c;
        color: white;
    }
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

DATA_FILE = next(
    (file for file in possible_files if file.exists()),
    None
)

REQUIRED_COLUMNS = [
    "car_id",
    "brand",
    "model",
    "year",
    "km_driven",
    "fuel",
    "owners",
    "price_lakhs"
]

OPTIONAL_COLUMNS = [
    "variant",
    "transmission",
    "location",
    "condition",
    "insurance_status"
]


@st.cache_data
def load_dataset(file_path):
    df = pd.read_csv(file_path)

    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    missing = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            "Missing required CSV columns: "
            + ", ".join(missing)
        )

    # Convert numeric columns
    for col in ["year", "km_driven", "owners", "price_lakhs"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Clean text columns
    for col in ["car_id", "brand", "model", "fuel"]:
        df[col] = df[col].astype("string").str.strip()

    # Remove invalid rows
    df = df.dropna(subset=REQUIRED_COLUMNS)

    df = df[
        (df["year"] > 1900)
        & (df["km_driven"] >= 0)
        & (df["owners"] >= 0)
        & (df["price_lakhs"] > 0)
    ]

    # Create Car ID if missing values exist
    df["car_id"] = df["car_id"].fillna("Unknown")

    return df


df = pd.DataFrame()
dataset_error = None

if DATA_FILE is None:
    dataset_error = (
        "Dataset not found. Place used_cars.csv "
        "inside the data folder."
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
            "Add GROQ_API_KEY to .streamlit/secrets.toml "
            "to enable AI recommendations."
        )

    if Groq is None:
        return "Groq package is not installed. Run: pip install groq"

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
    Median price: {analysis['median']} lakhs
    Price result: {analysis['result']}
    Price difference: {analysis['difference_percent']:.2f}%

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
            model="llama-3.3-70b-versatile",
            messages=[
                {
                    "role": "system",
                    "content": "You are a helpful used-car price assistant."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.5,
            max_tokens=1200
        )

        return response.choices[0].message.content

    except Exception as error:
        return f"AI service is temporarily unavailable: {error}"


# --------------------------------------------------
# 5. PRICE ANALYSIS FUNCTION
# --------------------------------------------------

def analyse_car(
    brand,
    model,
    year,
    km_driven,
    fuel,
    owners,
    asking_price
):

    similar = df[
        (df["brand"].str.lower() == brand.lower())
        & (df["model"].str.lower() == model.lower())
        & (df["year"].between(year - 2, year + 2))
        & (
            df["km_driven"].between(
                max(0, km_driven - 20000),
                km_driven + 20000
            )
        )
    ].copy()

    count = len(similar)

    result_data = {
        "brand": brand,
        "model": model,
        "year": year,
        "km_driven": km_driven,
        "fuel": fuel,
        "owners": owners,
        "asking_price": asking_price,
        "similar": similar,
        "count": count,
        "median": None,
        "result": "NOT ENOUGH DATA",
        "difference": None,
        "difference_percent": None
    }

    if count < 3:
        return result_data

    median_price = float(similar["price_lakhs"].median())

    difference = asking_price - median_price

    difference_percent = (
        (difference / median_price) * 100
        if median_price > 0 else 0
    )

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
    st.title("🚗 Car Insight")
    st.caption("Used Car Price Assistant")
    st.divider()

    if st.button("🏠 Home", use_container_width=True):
        navigate("Home")

    if st.button("🚘 Car Details", use_container_width=True):
        navigate("Car Details")

    if st.button("📊 Dashboard", use_container_width=True):
        navigate("Dashboard")

    if st.button("ℹ️ About", use_container_width=True):
        navigate("About")

    st.divider()

    if not dataset_error:
        st.metric("Dataset Records", len(df))
        st.metric("Brands Covered", df["brand"].nunique())


# --------------------------------------------------
# 7. HOME PAGE
# --------------------------------------------------

if st.session_state.page == "Home":

    st.markdown("""
    <div class="main-title">
        <h1>🚗 USED CAR PRICE INSIGHT ASSISTANT</h1>
        <p>
        Make a more informed second-hand car decision.
        Compare an asking price with similar listings
        and get practical AI-assisted guidance.
        </p>
    </div>
    """, unsafe_allow_html=True)

    if dataset_error:
        st.error(dataset_error)
    else:
        col1, col2, col3 = st.columns(3)

        col1.metric("📊 Dataset Records", len(df))
        col2.metric("🚘 Brands Covered", df["brand"].nunique())
        col3.metric("📈 Price Method", "Median")

    st.subheader("How it works")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("### 1. Enter details")
        st.write(
            "Choose the car, year, kilometres, fuel, "
            "owners and asking price."
        )

    with c2:
        st.markdown("### 2. Compare listings")
        st.write(
            "Pandas finds same-model listings within "
            "the selected year and kilometre ranges."
        )

    with c3:
        st.markdown("### 3. Understand the result")
        st.write(
            "See the median comparison and optional AI "
            "explanations and suggestions."
        )

    st.divider()

    st.subheader("Ready to check a price?")

    if st.button("Start Analysis →", type="primary"):
        navigate("Car Details")
        st.rerun()


# --------------------------------------------------
# 8. CAR DETAILS PAGE
# --------------------------------------------------

elif st.session_state.page == "Car Details":

    st.title("🚘 Enter Car Details")
    st.write("Enter the second-hand car information below.")

    if dataset_error:
        st.error(dataset_error)
        st.stop()

    brand_list = sorted(df["brand"].dropna().unique().tolist())

    if not brand_list:
        st.error("No valid car brands found in the dataset.")
        st.stop()

    with st.form("car_details_form"):

        col1, col2 = st.columns(2)

        with col1:
            brand = st.selectbox(
                "Car Brand",
                brand_list
            )

            model_list = sorted(
                df.loc[df["brand"] == brand, "model"]
                .dropna().unique().tolist()
            )

            model = st.selectbox(
                "Car Model",
                model_list
            )

            year = st.number_input(
                "Manufacturing Year",
                min_value=1990,
                max_value=2035,
                value=2020,
                step=1
            )

            km_driven = st.number_input(
                "Kilometres Driven",
                min_value=0,
                max_value=1000000,
                value=40000,
                step=1000
            )

        with col2:
            fuel_options = sorted(
                df["fuel"].dropna().unique().tolist()
            )

            fuel = st.selectbox(
                "Fuel Type",
                fuel_options
            )

            owners = st.selectbox(
                "Number of Previous Owners",
                [0, 1, 2, 3, 4, 5]
            )

            asking_price = st.number_input(
                "Asking Price (in lakhs)",
                min_value=0.1,
                max_value=500.0,
                value=5.0,
                step=0.1
            )

        submitted = st.form_submit_button(
            "Analyse Price",
            type="primary",
            use_container_width=True
        )

    if submitted:

        if asking_price <= 0:
            st.error("Please enter a valid asking price.")
        else:
            result = analyse_car(
                brand,
                model,
                int(year),
                int(km_driven),
                fuel,
                int(owners),
                float(asking_price)
            )

            st.session_state.analysis = result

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

    st.title("📊 Price Analysis Dashboard")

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

        col1.metric(
            "Asking Price",
            f"₹{analysis['asking_price']:.2f} L"
        )

        col2.metric(
            "Comparable Cars",
            analysis["count"]
        )

        if analysis["median"] is not None:
            col3.metric(
                "Median Price",
                f"₹{analysis['median']:.2f} L"
            )
        else:
            col3.metric("Median Price", "Unavailable")

        st.divider()

        if analysis["result"] == "FAIR PRICE":
            st.success("✅ FAIR PRICE")

        elif analysis["result"] == "HIGH PRICE":
            st.error("⚠️ HIGH PRICE")

        elif analysis["result"] == "LOW PRICE":
            st.info("📉 LOW PRICE")

        else:
            st.warning("⚠️ NOT ENOUGH DATA")

        if analysis["median"] is not None:

            st.markdown("### Price Comparison")

            col1, col2 = st.columns(2)

            col1.metric(
                "Price Difference",
                f"₹{analysis['difference']:.2f} L"
            )

            col2.metric(
                "Difference Percentage",
                f"{analysis['difference_percent']:.2f}%"
            )

            chart = go.Figure()

            chart.add_trace(
                go.Bar(
                    x=["Asking Price", "Median Price"],
                    y=[
                        analysis["asking_price"],
                        analysis["median"]
                    ],
                    text=[
                        f"₹{analysis['asking_price']:.2f} L",
                        f"₹{analysis['median']:.2f} L"
                    ],
                    textposition="auto"
                )
            )

            chart.update_layout(
                title="Asking Price vs Comparable Car Median",
                yaxis_title="Price (in lakhs)",
                showlegend=False
            )

            st.plotly_chart(chart, use_container_width=True)

        st.divider()

        st.subheader("🚘 Comparable Cars")

        similar = analysis["similar"]

        if not similar.empty:
            display_columns = [
                col for col in (
                    REQUIRED_COLUMNS + OPTIONAL_COLUMNS
                )
                if col in similar.columns
            ]

            st.dataframe(
                similar[display_columns],
                use_container_width=True,
                hide_index=True
            )
        else:
            st.info("No comparable cars found.")

        st.divider()

        st.subheader("🤖 AI Assistant")

        if st.button("Generate AI Insights", type="primary"):
            with st.spinner("Generating AI recommendations..."):
                ai_result = generate_ai_insights(analysis)

            st.session_state.ai_result = ai_result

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

            history_df = pd.DataFrame(st.session_state.history)

            st.dataframe(
                history_df,
                use_container_width=True,
                hide_index=True
            )


# --------------------------------------------------
# 10. ABOUT PAGE
# --------------------------------------------------

elif st.session_state.page == "About":

    st.title("ℹAbout the Project")

    st.write("""
    The Used Car Price Insight Assistant helps users
    understand whether a second-hand car's asking price
    is fair compared with similar cars in a sample dataset.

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
