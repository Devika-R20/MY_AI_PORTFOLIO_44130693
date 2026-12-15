
import os
from pathlib import Path
from dotenv import load_dotenv


load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from dotenv import load_dotenv

from car_utils import (
    OPTIONAL_COLUMNS,
    analyse_price,
    build_prompt,
    load_dataset_csv,
)

# --------------------------------------------------
# 1. APPLICATION CONFIGURATION
# --------------------------------------------------

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "data" / "used_cars.csv"

st.set_page_config(
    page_title="Car Insight | Used Car Price Assistant",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------
# 2. PROFESSIONAL DESIGN SYSTEM
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --navy: #14243D;
    --navy-light: #243F60;
    --red: #C83E52;
    --red-dark: #A92D42;
    --white: #FFFFFF;
    --page: #F3F6FA;
    --ink: #18283F;
    --muted: #65748A;
    --border: #DFE6EF;
    --green: #16794B;
}

/* Main application */
.stApp {
    background-color: var(--page);
    color: var(--ink);
    font-family: 'DM Sans', sans-serif;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.block-container {
    max-width: 1250px;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Headings */
h1, h2, h3, h4 {
    color: var(--navy) !important;
    font-weight: 800 !important;
}

p, label, li {
    color: #34445B;
}

[data-testid="stCaptionContainer"] {
    color: var(--muted) !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #14243D, #1E3858);
}

[data-testid="stSidebar"] > div:first-child {
    background: transparent;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] [data-testid="stMetricLabel"],
[data-testid="stSidebar"] [data-testid="stMetricValue"],
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(255,255,255,0.2);
}

/* Sidebar navigation */
[data-testid="stSidebar"] .stButton > button {
    width: 100%;
    min-height: 48px;
    background: #263F5E !important;
    color: #FFFFFF !important;
    border: 1px solid #49617E !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    transition: 0.2s ease;
}

[data-testid="stSidebar"] .stButton > button p,
[data-testid="stSidebar"] .stButton > button span {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] .stButton > button:hover {
    background: #3B5879 !important;
    border-color: #FFFFFF !important;
}

[data-testid="stSidebar"] .stButton > button[kind="primary"] {
    background: var(--red) !important;
    border-color: var(--red) !important;
}

/* Hero section */
.hero {
    background: linear-gradient(120deg, #14243D, #294D72);
    padding: 45px;
    border-radius: 20px;
    margin-bottom: 28px;
    box-shadow: 0 10px 28px rgba(20,36,61,0.13);
}

.hero h1 {
    color: #FFFFFF !important;
    font-size: 2.5rem;
    line-height: 1.2;
}

.hero p {
    color: #E5ECF5 !important;
    font-size: 1.08rem;
    line-height: 1.7;
    max-width: 760px;
}

/* Section headings */
.section-label {
    color: var(--red);
    font-weight: 800;
    font-size: 0.78rem;
    letter-spacing: 2px;
    text-transform: uppercase;
}

/* Metric cards */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 18px;
    box-shadow: 0 3px 12px rgba(20,36,61,0.04);
}

[data-testid="stMetricLabel"] {
    color: var(--muted) !important;
    font-weight: 600;
}

[data-testid="stMetricValue"] {
    color: var(--navy) !important;
    font-weight: 800;
}

/* Workflow cards */
.step-card {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-top: 4px solid var(--red);
    border-radius: 13px;
    padding: 22px;
    min-height: 155px;
    box-shadow: 0 3px 12px rgba(20,36,61,0.04);
}

.step-card h4 {
    color: var(--navy) !important;
    margin-bottom: 10px;
}

.step-card p {
    color: #596A80 !important;
    line-height: 1.6;
}

/* Forms */
[data-testid="stForm"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 15px;
    padding: 24px;
}

/* Inputs */
.stTextInput input,
.stNumberInput input,
.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {
    background: #FFFFFF !important;
    color: var(--ink) !important;
    border-color: #BCC9D8 !important;
    border-radius: 9px !important;
}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button,
.stDownloadButton > button {
    min-height: 43px;
    border-radius: 9px !important;
    font-weight: 700 !important;
}

.stButton > button[kind="primary"],
.stFormSubmitButton > button[kind="primary"] {
    background: var(--red) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--red) !important;
}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button[kind="primary"]:hover {
    background: var(--red-dark) !important;
    border-color: var(--red-dark) !important;
}

.stDownloadButton > button {
    background: var(--navy) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--navy) !important;
}

/* Result card */
.result-card {
    padding: 24px;
    border-radius: 14px;
    color: #FFFFFF;
    margin: 18px 0;
}

.result-card h2 {
    color: #FFFFFF !important;
    margin: 0;
}

.result-card p {
    color: #FFFFFF !important;
    margin-top: 8px;
}

/* Charts and tables */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border);
    border-radius: 11px;
    overflow: hidden;
}

[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 13px;
    padding: 8px;
}

/* Alerts */
[data-testid="stAlert"] {
    border-radius: 10px;
}

/* Divider */
hr {
    border-color: var(--border) !important;
}

/* Mobile */
@media (max-width: 768px) {
    .block-container {
        padding: 1rem;
    }

    .hero {
        padding: 25px;
    }

    .hero h1 {
        font-size: 1.8rem;
    }

    .step-card {
        min-height: auto;
    }

    [data-testid="stForm"] {
        padding: 14px;
    }
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# 3. SESSION STATE
# --------------------------------------------------

if "page" not in st.session_state:
    st.session_state.page = "Home"

if "analysis" not in st.session_state:
    st.session_state.analysis = None

if "history" not in st.session_state:
    st.session_state.history = []

if "ai_result" not in st.session_state:
    st.session_state.ai_result = None


def navigate(page):
    st.session_state.page = page


# --------------------------------------------------
# 4. DATASET
# --------------------------------------------------

@st.cache_data(show_spinner="Loading vehicle dataset...")
def get_dataset(csv_path):
    return load_dataset_csv(csv_path)


def get_groq_key():
    key = os.getenv("GROQ_API_KEY")

    if key:
        return key

    try:
        return st.secrets.get("GROQ_API_KEY")
    except Exception:
        return None


# --------------------------------------------------
# 5. OPTIONAL AI INSIGHTS
# --------------------------------------------------

def generate_ai_insights(analysis):

    api_key = get_groq_key()

    if not api_key:
        return (
            "AI insights are not enabled. Add GROQ_API_KEY "
            "to your environment or Streamlit secrets to enable them. "
            "The price analysis works without AI."
        )

    try:
        from groq import Groq

        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a careful used-car price assistant. "
                        "Give practical, honest advice. Do not claim "
                        "that the dataset represents live market prices."
                    ),
                },
                {
                    "role": "user",
                    "content": build_prompt(analysis),
                },
            ],
            temperature=0.5,
            max_tokens=1800,
        )

        return (
            response.choices[0].message.content
            or "The AI returned an empty response."
        )

    except ImportError:
        return "Groq is not installed. Run: pip install groq"

    except Exception as exc:
        return (
            "The AI service could not complete the request. "
            "Check your API key and internet connection. "
            f"Details: {exc}"
        )


# --------------------------------------------------
# 6. LOAD DATA
# --------------------------------------------------

df = pd.DataFrame()
dataset_error = None

try:
    df = get_dataset(str(DATA_FILE))
except Exception as exc:
    dataset_error = str(exc)


# --------------------------------------------------
# 7. SIDEBAR NAVIGATION
# --------------------------------------------------

with st.sidebar:

    st.markdown(
        """
        <div style="padding:10px 0 15px 0;">
            <h1 style="color:white !important;font-size:28px;">
                🚗 Car Insight
            </h1>
            <p style="color:#D9E4F1 !important;">
                Used Car Price Intelligence
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    st.caption("MAIN MENU")

    pages = [
        ("⌂   Home", "Home"),
        ("🚘   Vehicle Assessment", "Car Details"),
        ("▥   Price Dashboard", "Dashboard"),
        ("ⓘ   About Project", "About"),
    ]

    for label, page in pages:
        st.button(
            label,
            key=f"nav_{page}",
            type=(
                "primary"
                if st.session_state.page == page
                else "secondary"
            ),
            on_click=navigate,
            args=(page,),
            use_container_width=True,
        )

    st.divider()

    st.caption("DATASET OVERVIEW")

    if dataset_error:
        st.error("Dataset could not be loaded.")
    else:
        st.metric("Total vehicles", len(df))
        st.metric("Available brands", df["brand"].nunique())

    st.divider()

    st.caption("CAR INSIGHT")
    st.markdown(
        "<p style='color:#D9E4F1 !important;font-size:12px;'>"
        "Data-driven decisions for smarter used-car purchases."
        "</p>",
        unsafe_allow_html=True,
    )


# --------------------------------------------------
# 8. HOME PAGE
# --------------------------------------------------

if st.session_state.page == "Home":

    st.markdown(
        """
        <div class="hero">
            <div class="section-label" style="color:#F5A6B2;">
                SMARTER VEHICLE DECISIONS
            </div>
            <h1>Buy smarter. Know the price. Drive with confidence.</h1>
            <p>
                Evaluate a used car's asking price using comparable
                vehicle records, understand the price difference,
                and make a more informed purchasing decision.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if dataset_error:
        st.error(f"Dataset error: {dataset_error}")
    else:
        st.markdown(
            '<div class="section-label">DATA AT A GLANCE</div>',
            unsafe_allow_html=True,
        )

        a, b, c = st.columns(3)

        a.metric("Vehicles analysed", f"{len(df):,}")
        b.metric("Brands available", df["brand"].nunique())
        c.metric("Analysis method", "Median")

    st.write("")

    st.markdown(
        '<div class="section-label">OUR PROCESS</div>',
        unsafe_allow_html=True,
    )

    st.header("A simpler way to evaluate a used car")

    columns = st.columns(3)

    cards = [
        (
            "01",
            "Enter vehicle details",
            "Provide the brand, model, manufacturing year, "
            "kilometres, fuel type, owners and asking price.",
        ),
        (
            "02",
            "Compare similar vehicles",
            "Find matching vehicles using the same brand and model, "
            "with year and kilometre ranges.",
        ),
        (
            "03",
            "Understand the result",
            "Review the median price, price difference, "
            "comparable vehicles and visual analysis.",
        ),
    ]

    for col, (number, heading, body) in zip(columns, cards):

        col.markdown(
            f"""
            <div class="step-card">
                <div style="color:#C83E52;font-size:13px;
                            font-weight:800;letter-spacing:2px;">
                    STEP {number}
                </div>
                <h4>{heading}</h4>
                <p>{body}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")
    st.write("")

    left, right = st.columns([3, 1])

    with left:
        st.subheader("Ready to evaluate a vehicle?")
        st.caption(
            "Start an assessment and compare its asking price "
            "with similar vehicles in the dataset."
        )

    with right:
        if st.button(
            "Start Assessment →",
            type="primary",
            use_container_width=True,
        ):
            navigate("Car Details")
            st.rerun()


# --------------------------------------------------
# 9. VEHICLE ASSESSMENT PAGE
# --------------------------------------------------

elif st.session_state.page == "Car Details":

    st.title("Vehicle Assessment")

    st.caption(
        "Enter vehicle information to evaluate its asking price "
        "against comparable records."
    )

    if dataset_error:
        st.error(f"Cannot open the dataset: {dataset_error}")
        st.stop()

    brands = sorted(df["brand"].dropna().unique().tolist())

    if not brands:
        st.error("No brands are available in the dataset.")
        st.stop()

    left, right = st.columns(2)

    brand = left.selectbox("Car Brand", brands)

    models = sorted(
        df.loc[df["brand"] == brand, "model"]
        .dropna()
        .unique()
        .tolist()
    )

    if not models:
        st.error("No models are available for this brand.")
        st.stop()

    model = right.selectbox("Car Model", models)

    st.write("")

    st.markdown(
        '<div class="section-label">VEHICLE INFORMATION</div>',
        unsafe_allow_html=True,
    )

    with st.form("car_details_form"):

        c1, c2 = st.columns(2)

        with c1:

            year = st.number_input(
                "Manufacturing Year",
                min_value=1990,
                max_value=2026,
                value=2020,
                step=1,
            )

            km_driven = st.number_input(
                "Kilometres Driven",
                min_value=0,
                max_value=1_000_000,
                value=40_000,
                step=1_000,
            )

            fuel_types = sorted(
                df["fuel"].dropna().unique().tolist()
            )

            if not fuel_types:
                st.error("No fuel types are available.")
                st.stop()

            fuel = st.selectbox("Fuel Type", fuel_types)

        with c2:

            owners = st.selectbox(
                "Number of Previous Owners",
                [0, 1, 2, 3, 4, 5],
            )

            asking_price = st.number_input(
                "Asking Price (₹ lakhs)",
                min_value=0.1,
                max_value=500.0,
                value=5.0,
                step=0.1,
            )

        st.write("")

        submitted = st.form_submit_button(
            "Analyse Vehicle Price",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        try:

            result = analyse_price(
                df,
                brand,
                model,
                int(year),
                int(km_driven),
                fuel,
                int(owners),
                float(asking_price),
            )

            st.session_state.analysis = result
            st.session_state.ai_result = None

            st.session_state.history.append({
                "Brand": brand,
                "Model": model,
                "Year": int(year),
                "Asking Price (₹ L)": float(asking_price),
                "Result": result["result"],
            })

            navigate("Dashboard")
            st.rerun()

        except Exception as exc:
            st.error(f"Could not analyse this vehicle: {exc}")


# --------------------------------------------------
# 10. PRICE ANALYSIS DASHBOARD
# --------------------------------------------------

elif st.session_state.page == "Dashboard":

    st.title("Vehicle Price Intelligence")

    st.caption(
        "Review the estimated price position and comparable vehicle data."
    )

    analysis = st.session_state.analysis

    if analysis is None:

        st.info(
            "No vehicle analysis is available yet. "
            "Start an assessment to view the dashboard."
        )

        if st.button("Start Vehicle Assessment", type="primary"):
            navigate("Car Details")
            st.rerun()

    else:

        st.markdown(
            '<div class="section-label">ASSESSMENT SUMMARY</div>',
            unsafe_allow_html=True,
        )

        st.header(
            f"{analysis['brand']} {analysis['model']} "
            f"({analysis['year']})"
        )

        a, b, c = st.columns(3)

        a.metric(
            "Asking price",
            f"₹{analysis['asking_price']:.2f} L",
        )

        b.metric(
            "Comparable vehicles",
            analysis["count"],
        )

        c.metric(
            "Median comparable price",
            (
                f"₹{analysis['median']:.2f} L"
                if analysis["median"] is not None
                else "Unavailable"
            ),
        )

        # Result classification
        result_styles = {
            "FAIR PRICE": (
                "#16794B",
                "The asking price is within 10% of the comparable median.",
            ),
            "HIGH PRICE": (
                "#B42318",
                "The asking price is more than 10% above the median.",
            ),
            "LOW PRICE": (
                "#1769AA",
                "The asking price is more than 10% below the median.",
            ),
            "NOT ENOUGH DATA": (
                "#8A5300",
                "At least 3 comparable vehicle records are required.",
            ),
        }

        colour, message = result_styles.get(
            analysis["result"],
            ("#52627A", "Review the analysis details below."),
        )

        st.markdown(
            f"""
            <div class="result-card"
                 style="background:{colour};">
                <div style="font-size:12px;font-weight:800;
                            letter-spacing:2px;opacity:.9;">
                    PRICE ASSESSMENT RESULT
                </div>
                <h2>{analysis['result']}</h2>
                <p>{message}</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        similar = analysis["similar"]

        if analysis["median"] is not None:

            st.markdown(
                '<div class="section-label">PRICE COMPARISON</div>',
                unsafe_allow_html=True,
            )

            p1, p2 = st.columns(2)

            p1.metric(
                "Price difference",
                f"₹{analysis['difference']:.2f} L",
            )

            p2.metric(
                "Difference from median",
                f"{analysis['difference_percent']:.2f}%",
            )

            median = analysis["median"]
            asking = analysis["asking_price"]

            upper = max(median * 1.5, asking * 1.15, 1)

            gauge = go.Figure(
                go.Indicator(
                    mode="gauge+number",
                    value=asking,
                    number={
                        "prefix": "₹",
                        "suffix": " L",
                        "font": {"color": "#14243D"},
                    },
                    title={
                        "text": "Asking Price Compared with Median",
                        "font": {"color": "#14243D"},
                    },
                    gauge={
                        "axis": {
                            "range": [0, upper],
                            "tickcolor": "#65748A",
                        },
                        "bar": {"color": "#C83E52"},
                        "bgcolor": "#FFFFFF",
                        "borderwidth": 1,
                        "bordercolor": "#DFE6EF",
                        "steps": [
                            {
                                "range": [0, median * 0.9],
                                "color": "#E6EDF5",
                            },
                            {
                                "range": [
                                    median * 0.9,
                                    median * 1.1,
                                ],
                                "color": "#D6F0E1",
                            },
                            {
                                "range": [median * 1.1, upper],
                                "color": "#F9DFE2",
                            },
                        ],
                    },
                )
            )

            gauge.update_layout(
                height=330,
                paper_bgcolor="#FFFFFF",
                font={"color": "#14243D"},
                margin=dict(l=30, r=30, t=65, b=25),
            )

            st.plotly_chart(
                gauge,
                use_container_width=True,
            )

        # Comparable vehicles
        st.divider()

        st.markdown(
            '<div class="section-label">MARKET COMPARISON DATA</div>',
            unsafe_allow_html=True,
        )

        st.header("Comparable Vehicles")

        if not similar.empty:

            display_columns = [
                column
                for column in OPTIONAL_COLUMNS + [
                    "car_id",
                    "brand",
                    "model",
                    "year",
                    "km_driven",
                    "fuel",
                    "owners",
                    "price_lakhs",
                ]
                if column in similar.columns
            ]

            st.dataframe(
                similar[display_columns],
                use_container_width=True,
                hide_index=True,
            )

            st.download_button(
                "Download Comparable Vehicle Data",
                data=similar[display_columns]
                .to_csv(index=False)
                .encode("utf-8"),
                file_name="comparable_cars.csv",
                mime="text/csv",
            )

            # Scatter chart
            chart = go.Figure()

            chart.add_trace(
                go.Scatter(
                    x=similar["km_driven"],
                    y=similar["price_lakhs"],
                    mode="markers",
                    name="Comparable Vehicles",
                    marker={
                        "size": 10,
                        "color": "#52769E",
                        "opacity": 0.75,
                    },
                )
            )

            chart.add_trace(
                go.Scatter(
                    x=[analysis["km_driven"]],
                    y=[analysis["asking_price"]],
                    mode="markers",
                    name="Your Vehicle",
                    marker={
                        "size": 17,
                        "color": "#C83E52",
                        "symbol": "star",
                    },
                )
            )

            chart.update_layout(
                title="Vehicle Price vs Kilometres Driven",
                xaxis_title="Kilometres Driven",
                yaxis_title="Price (₹ lakhs)",
                template="plotly_white",
                height=430,
                font={"color": "#14243D"},
                legend=dict(orientation="h", y=-0.2),
            )

            st.plotly_chart(
                chart,
                use_container_width=True,
            )

        else:
            st.warning(
                "No comparable vehicles were found for these details."
            )

        # AI assistant
        st.divider()

        st.markdown(
            '<div class="section-label">OPTIONAL AI SUPPORT</div>',
            unsafe_allow_html=True,
        )

        st.header("AI Price Insights")

        st.caption(
            "AI assistance is optional. The main price analysis "
            "does not require an API key."
        )

        if st.button("Generate AI Insights", type="primary"):

            with st.spinner("Preparing AI insights..."):

                st.session_state.ai_result = generate_ai_insights(
                    analysis
                )

        if st.session_state.ai_result:
            st.markdown(st.session_state.ai_result)

        # New assessment
        st.divider()

        if st.button(
            "＋ Analyse Another Vehicle",
            use_container_width=True,
        ):

            st.session_state.analysis = None
            st.session_state.ai_result = None

            navigate("Car Details")
            st.rerun()

        # History
        if st.session_state.history:

            st.divider()

            st.header("Previous Assessments")

            st.dataframe(
                pd.DataFrame(st.session_state.history),
                use_container_width=True,
                hide_index=True,
            )


# --------------------------------------------------
# 11. ABOUT PAGE
# --------------------------------------------------

elif st.session_state.page == "About":

    st.title("About Car Insight")

    st.caption(
        "Project overview, technology stack and assessment methodology."
    )

    st.markdown(
        """
        <div class="hero">
            <h1>Used Car Price Insight Assistant</h1>
            <p>
                A data-driven application designed to help users
                understand used-car asking prices by comparing
                vehicle details with similar dataset records.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.header("Project Objective")

    st.write(
        "The objective of this project is to analyse a used car's "
        "asking price and classify it as fair, high or low based "
        "on comparable vehicles in the supplied dataset."
    )

    st.divider()

    st.header("Technology Stack")

    t1, t2, t3, t4 = st.columns(4)

    t1.metric("Language", "Python")
    t2.metric("Framework", "Streamlit")
    t3.metric("Data Analysis", "Pandas")
    t4.metric("Visualisation", "Plotly")

    st.divider()

    st.header("Comparison Methodology")

    st.markdown(
        """
        - Same vehicle brand and model.
        - Manufacturing year within ±2 years.
        - Kilometres driven within ±20,000 km.
        - Median price calculated from comparable records.
        - At least 3 comparable records are required.
        - Within ±10% of the median is classified as FAIR PRICE.
        - More than 10% above the median is HIGH PRICE.
        - More than 10% below the median is LOW PRICE.
        """
    )

    st.divider()

    st.header("Project Limitations")

    st.warning(
        "The included dataset is synthetic sample data. "
        "It is not a live market feed and cannot verify vehicle "
        "condition, accident history, ownership documents or "
        "the actual market value of a vehicle."
    )

    st.caption(
        "Car Insight | Used Car Price Insight Assistant"
    )

