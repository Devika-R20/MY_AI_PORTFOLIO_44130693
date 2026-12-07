
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from groq import Groq


# =====================================================
# 1. PAGE CONFIGURATION
# =====================================================

APP_DIR = Path(__file__).parent
DATA_PATH = APP_DIR / "data" / "used_cars.csv"

st.set_page_config(
    page_title="Used Car Price Insight Assistant",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)


# =====================================================
# 2. CUSTOM CSS
# =====================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background: linear-gradient(180deg,#f5f8fc,#eaf1f8);
    font-family: 'Inter', sans-serif;
    color: #172b4d;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#10243a,#174d78);
}

section[data-testid="stSidebar"] * {
    color: white !important;
}

.hero {
    padding: 42px;
    border-radius: 22px;
    color: white;
    background: linear-gradient(120deg,#10243a,#1769aa,#3d8bc8);
    box-shadow: 0 12px 35px rgba(16,36,58,.16);
    margin-bottom: 25px;
}

.hero h1 {
    font-size: 38px;
    line-height: 1.15;
    color: white;
    font-weight: 800;
}

.hero p {
    font-size: 16px;
    color: #e6f2ff;
    max-width: 750px;
}

.kpi {
    background: white;
    border: 1px solid #e0e9f1;
    padding: 20px;
    border-radius: 16px;
    box-shadow: 0 5px 18px rgba(16,36,58,.05);
    min-height: 105px;
}

.kpi-label {
    color: #64748b;
    font-size: 13px;
}

.kpi-value {
    color: #10243a;
    font-size: 25px;
    font-weight: 800;
    margin-top: 8px;
}

.feature-card {
    background: white;
    border: 1px solid #e0e9f1;
    padding: 22px;
    border-radius: 17px;
    min-height: 150px;
    box-shadow: 0 5px 18px rgba(16,36,58,.04);
}

.feature-card h3 {
    color: #1769aa;
}

div.stButton > button {
    border-radius: 10px;
    font-weight: 650;
}

div.stButton > button[kind="primary"] {
    background: #1769aa;
    color: white;
    border: none;
}

div.stButton > button[kind="primary"]:hover {
    background: #10578f;
    color: white;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 13px;
    border: 1px solid #e4eaf2;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# 3. SESSION STATE
# =====================================================

defaults = {
    "analysis_result": None,
    "analysis_car": None,
    "ai_insights": None,
    "ai_error": None,
    "history": [],
    "favorites": [],
    "go_to_analysis": False
}

for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# 4. DATASET
# =====================================================

REQUIRED_COLUMNS = {
    "car_id", "brand", "model", "year",
    "km_driven", "fuel", "owners", "price_lakhs"
}


@st.cache_data
def load_dataset():

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH)

    missing = REQUIRED_COLUMNS - set(df.columns)

    if missing:
        raise ValueError(
            "CSV is missing required columns: "
            + ", ".join(sorted(missing))
        )

    for col in [
        "year", "km_driven", "owners", "price_lakhs"
    ]:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    df = df.dropna(
        subset=list(REQUIRED_COLUMNS)
    ).copy()

    df["brand"] = df["brand"].astype(str).str.strip()
    df["model"] = df["model"].astype(str).str.strip()
    df["fuel"] = df["fuel"].astype(str).str.strip()

    df = df[
        (df["price_lakhs"] > 0) &
        (df["km_driven"] >= 0)
    ]

    return df


try:
    cars_df = load_dataset()

except Exception as exc:
    st.error(f"Unable to load dataset: {exc}")
    st.stop()


# =====================================================
# 5. PRICE ANALYSIS FUNCTIONS
# =====================================================

def find_comparables(
    df, brand, model, year,
    km_driven, fuel, owners
):

    similar = df[
        (df["brand"].str.casefold() == brand.casefold()) &
        (df["model"].str.casefold() == model.casefold()) &
        (df["year"].between(year - 2, year + 2)) &
        ((df["km_driven"] - km_driven).abs() <= 20000)
    ].copy()

    similar["km_difference"] = (
        similar["km_driven"] - km_driven
    ).abs()

    similar["year_difference"] = (
        similar["year"] - year
    ).abs()

    return similar.sort_values(
        ["year_difference", "km_difference"]
    )


def analyse_price(
    df, brand, model, year,
    km_driven, fuel, owners, asking_price
):

    similar = find_comparables(
        df, brand, model, year,
        km_driven, fuel, owners
    )

    count = len(similar)

    if count < 3:
        return {
            "status": "NOT ENOUGH DATA",
            "median": None,
            "count": count,
            "comparables": similar,
            "difference_pct": None
        }

    median = float(
        similar["price_lakhs"].median()
    )

    difference_pct = (
        (asking_price - median) / median
    ) * 100 if median else 0

    if abs(difference_pct) <= 10:
        status = "FAIR PRICE"

    elif difference_pct > 10:
        status = "HIGH PRICE"

    else:
        status = "LOW PRICE"

    return {
        "status": status,
        "median": median,
        "count": count,
        "comparables": similar,
        "difference_pct": difference_pct
    }


def money(value):

    if value is None:
        return "Unavailable"

    return f"₹{value:.2f} lakh"


# =====================================================
# 6. BUYING SCORE
# =====================================================

def calculate_score(result):

    if result["median"] is None:
        return None

    difference = abs(result["difference_pct"])

    price_score = max(
        0, 100 - difference * 3
    )

    data_score = min(
        100, result["count"] * 10
    )

    score = (
        price_score * 0.7 +
        data_score * 0.3
    )

    return round(score)


# =====================================================
# 7. GROQ AI ASSISTANT
# =====================================================

def get_ai_insights(car, result):

    api_key = os.getenv("GROQ_API_KEY", "")

    try:
        api_key = api_key or st.secrets.get(
            "GROQ_API_KEY", ""
        )
    except Exception:
        pass

    if not api_key:
        return None, (
            "Groq API key is not configured. "
            "Add GROQ_API_KEY to .streamlit/secrets.toml."
        )

    if result["median"] is None:

        summary = (
            f"Only {result['count']} comparable cars found. "
            "There is insufficient data for a reliable estimate."
        )

    else:

        summary = (
            f"Comparable cars: {result['count']}; "
            f"median: ₹{result['median']:.2f} lakh; "
            f"asking price: ₹{car['asking_price']:.2f} lakh; "
            f"difference: {result['difference_pct']:.1f}%; "
            f"status: {result['status']}."
        )

    prompt = f"""
You are a professional used-car buying assistant.

Use only the supplied facts. Never invent vehicle history,
inspection results, or market statistics.

Vehicle: {car['brand']} {car['model']}
Year: {car['year']}
Kilometres: {car['km_driven']}
Fuel: {car['fuel']}
Previous owners: {car['owners']}
Asking price: ₹{car['asking_price']:.2f} lakh

Data analysis:
{summary}

Write these sections in simple English:

1. Price explanation
2. Five-point inspection checklist
3. Three negotiation suggestions
4. Final buying recommendation
5. Important limitations

Mention that this is an estimate from the supplied CSV.
If data is insufficient, do not classify the price.
"""

    try:

        client = Groq(api_key=api_key)

        response = client.chat.completions.create(
            model="openai/gpt-oss-20b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Be factual, cautious and concise. "
                        "Never fabricate information."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.35,
            max_tokens=1000
        )

        return response.choices[0].message.content, None

    except Exception as exc:

        return None, f"Could not contact Groq: {exc}"


# =====================================================
# 8. NAVIGATION - IMPORTANT ERROR FIX
# =====================================================

# Update the radio value BEFORE creating the radio widget.
# Never modify navigation after st.radio has been created.

if st.session_state.get("go_to_analysis", False):

    st.session_state["navigation"] = "Analyse a Car"

    st.session_state["go_to_analysis"] = False


with st.sidebar:

    st.markdown("# 🚗 UCPIA")

    st.caption("USED CAR PRICE INSIGHT ASSISTANT")

    st.markdown("---")

    page = st.radio(
        "NAVIGATION",
        [
            "Home",
            "Analyse a Car",
            "Market Insights",
            "Explore Cars",
            "Favorites",
            "History",
            "About & Data"
        ],
        key="navigation"
    )

    st.markdown("---")

    st.markdown("### 💡 Smart Buying")

    st.caption(
        "Compare prices. Understand value. "
        "Make better decisions."
    )

    st.markdown("---")

    st.caption(
        "Python • Pandas • Plotly • Groq AI"
    )


# =====================================================
# 9. HOME PAGE
# =====================================================

if page == "Home":

    st.markdown("""
    <div class="hero">

        <h1>🚗 USED CAR PRICE<br>
        INSIGHT ASSISTANT</h1>

        <p>
        Discover the value of a second-hand car.
        Compare prices, explore vehicle data and
        make smarter buying decisions with AI assistance.
        </p>

        <h3>SMARTER BUYING STARTS HERE.</h3>

    </div>
    """, unsafe_allow_html=True)

    st.markdown("## 📊 Dashboard Overview")

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        st.markdown(
            f"""<div class="kpi">
            <div class="kpi-label">TOTAL CAR RECORDS</div>
            <div class="kpi-value">{len(cars_df):,}</div>
            </div>""",
            unsafe_allow_html=True
        )

    with c2:
        st.markdown(
            f"""<div class="kpi">
            <div class="kpi-label">CAR BRANDS</div>
            <div class="kpi-value">{cars_df['brand'].nunique()}</div>
            </div>""",
            unsafe_allow_html=True
        )

    with c3:
        st.markdown(
            f"""<div class="kpi">
            <div class="kpi-label">AVERAGE PRICE</div>
            <div class="kpi-value">₹{cars_df['price_lakhs'].mean():.2f} L</div>
            </div>""",
            unsafe_allow_html=True
        )

    with c4:
        st.markdown(
            f"""<div class="kpi">
            <div class="kpi-label">FUEL TYPES</div>
            <div class="kpi-value">{cars_df['fuel'].nunique()}</div>
            </div>""",
            unsafe_allow_html=True
        )

    st.markdown("## ✨ Explore the Assistant")

    left, right = st.columns([1.3, 1])

    with left:

        st.markdown("""
        <div class="feature-card">
            <h3>🔍 Smart Price Analysis</h3>
            <p>Check whether a used-car asking price is
            fair, high or low using comparable listings.</p>
            <p><b>Get data-driven buying insights.</b></p>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "🚀 Start Price Analysis",
            type="primary",
            use_container_width=True
        ):

            # Set a separate flag.
            # The navigation key will be changed on the next run,
            # before the radio widget is created.

            st.session_state["go_to_analysis"] = True
            st.rerun()

    with right:

        featured = cars_df.sample(1).iloc[0]

        st.markdown(f"""
        <div class="feature-card">
            <h3>⭐ Car of the Day</h3>
            <h2>{featured['brand']} {featured['model']}</h2>
            <p>📅 Year: {int(featured['year'])}</p>
            <p>🛣️ Kilometres: {int(featured['km_driven']):,}</p>
            <p>⛽ Fuel: {featured['fuel']}</p>
            <h3>₹{featured['price_lakhs']:.2f} Lakh</h3>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("## 💎 Why Use This Assistant?")

    f1, f2, f3 = st.columns(3)

    with f1:
        st.info(
            "📊 **Data Analysis**\n\n"
            "Compare similar cars using median prices."
        )

    with f2:
        st.info(
            "🤖 **AI Assistant**\n\n"
            "Get inspection and negotiation suggestions."
        )

    with f3:
        st.info(
            "💰 **Smart Buying**\n\n"
            "Understand price differences before buying."
        )

    st.markdown("## 📈 Quick Market Snapshot")

    brand_summary = (
        cars_df.groupby("brand")["price_lakhs"]
        .mean()
        .sort_values(ascending=False)
        .head(8)
        .reset_index()
    )

    fig = px.bar(
        brand_summary,
        x="brand",
        y="price_lakhs",
        title="Average Price by Brand",
        color="price_lakhs",
        text_auto=".2f"
    )

    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# =====================================================
# 10. ANALYSE A CAR
# =====================================================

elif page == "Analyse a Car":

    st.markdown("# 🔍 Used Car Price Analyzer")

    st.write(
        "Enter the seller's vehicle details below."
    )

    brands = sorted(
        cars_df["brand"].dropna().unique().tolist()
    )

    with st.form("car_analysis_form"):

        col1, col2 = st.columns(2)

        with col1:

            brand = st.selectbox(
                "Car Brand",
                brands
            )

            models = sorted(
                cars_df.loc[
                    cars_df["brand"] == brand,
                    "model"
                ].dropna().unique().tolist()
            )

            model = st.selectbox(
                "Car Model",
                models
            )

            year = st.number_input(
                "Manufacturing Year",
                min_value=2000,
                max_value=2026,
                value=2020,
                step=1
            )

            km_driven = st.number_input(
                "Kilometres Driven",
                min_value=0,
                max_value=500000,
                value=45000,
                step=1000
            )

        with col2:

            fuel = st.selectbox(
                "Fuel Type",
                ["Petrol", "Diesel", "CNG", "Electric"]
            )

            owners = st.selectbox(
                "Previous Owners",
                [0, 1, 2, 3, 4],
                index=1,
                format_func=lambda x: (
                    "First owner" if x == 0
                    else f"{x} previous owner(s)"
                )
            )

            asking_price = st.number_input(
                "Asking Price (₹ Lakh)",
                min_value=0.1,
                max_value=500.0,
                value=6.0,
                step=0.1
            )

        submitted = st.form_submit_button(
            "🚀 Analyse Price",
            type="primary",
            use_container_width=True
        )

    if submitted:

        result = analyse_price(
            cars_df,
            brand,
            model,
            int(year),
            int(km_driven),
            fuel,
            int(owners),
            float(asking_price)
        )

        car = {
            "brand": brand,
            "model": model,
            "year": int(year),
            "km_driven": int(km_driven),
            "fuel": fuel,
            "owners": int(owners),
            "asking_price": float(asking_price)
        }

        st.session_state["analysis_result"] = result
        st.session_state["analysis_car"] = car
        st.session_state["ai_insights"] = None
        st.session_state["ai_error"] = None

        history_item = {
            **car,
            "status": result["status"],
            "median": result["median"]
        }

        st.session_state["history"].insert(
            0, history_item
        )

        st.session_state["history"] = (
            st.session_state["history"][:20]
        )

    result = st.session_state["analysis_result"]
    car = st.session_state["analysis_car"]

    if result and car:

        st.markdown("---")

        st.markdown("## 📈 Price Analysis Result")

        status = result["status"]

        colors = {
            "FAIR PRICE": "#15965c",
            "HIGH PRICE": "#d94343",
            "LOW PRICE": "#1769aa",
            "NOT ENOUGH DATA": "#64748b"
        }

        color = colors[status]

        st.markdown(f"""
        <div style="
            background:white;
            border-left:8px solid {color};
            border-radius:15px;
            padding:25px;
            box-shadow:0 5px 20px rgba(0,0,0,.06);
        ">

        <div style="color:#64748b;font-size:13px;">
        PRICE ASSESSMENT
        </div>

        <div style="font-size:32px;font-weight:800;color:{color};">
        {status}
        </div>

        <div style="color:#475569;">
        {car['brand']} {car['model']} |
        {car['year']} |
        {car['km_driven']:,} km
        </div>

        </div>
        """, unsafe_allow_html=True)

        st.write("")

        k1, k2, k3, k4 = st.columns(4)

        k1.metric(
            "Asking Price",
            money(car["asking_price"])
        )

        k2.metric(
            "Comparable Median",
            money(result["median"])
        )

        k3.metric(
            "Similar Cars",
            result["count"]
        )

        score = calculate_score(result)

        k4.metric(
            "Buying Score",
            f"{score}/100" if score is not None else "N/A"
        )

        if score is not None:

            st.markdown("### 🎯 Buying Score Meter")

            st.progress(score / 100)

            if score >= 80:
                st.success("Strong price match based on the available dataset.")

            elif score >= 60:
                st.info("Moderate price match. Check the vehicle condition carefully.")

            else:
                st.warning("Low price match. Compare more listings before deciding.")

            st.caption(
                "This is an illustrative score based on price difference "
                "and the number of comparable records. It is not a vehicle "
                "quality or reliability rating."
            )

        if result["median"] is not None:

            difference = result["difference_pct"]

            st.markdown("### 💰 Price Comparison")

            if difference > 0:

                st.warning(
                    f"Asking price is {difference:.1f}% "
                    "above the comparable median."
                )

            elif difference < 0:

                st.success(
                    f"Asking price is {abs(difference):.1f}% "
                    "below the comparable median."
                )

            else:

                st.success(
                    "Asking price equals the comparable median."
                )

            chart_df = pd.DataFrame({
                "Price Type": [
                    "Asking Price",
                    "Comparable Median"
                ],
                "Price": [
                    car["asking_price"],
                    result["median"]
                ]
            })

            fig = px.bar(
                chart_df,
                x="Price Type",
                y="Price",
                color="Price Type",
                text_auto=".2f",
                title="Asking Price vs Comparable Median",
                color_discrete_sequence=[
                    "#1769aa",
                    "#21a179"
                ]
            )

            fig.update_layout(
                plot_bgcolor="white",
                paper_bgcolor="white",
                showlegend=False
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            st.markdown("### 🤝 Smart Negotiation Calculator")

            suggested_price = result["median"] * 0.95

            n1, n2 = st.columns(2)

            n1.metric(
                "Comparable Median",
                money(result["median"])
            )

            n2.metric(
                "Illustrative Opening Offer",
                money(suggested_price)
            )

            st.caption(
                "Opening offer is calculated at 5% below the comparable "
                "median. It is only a negotiation starting point, not "
                "a guaranteed fair price."
            )

        else:

            st.warning(
                "Fewer than 3 comparable cars were found. "
                "A reliable price classification is not available."
            )

        # Comparable cars

        st.markdown("### 🚘 Comparable Cars")

        if result["count"] > 0:

            display = result["comparables"][
                [
                    "car_id", "brand", "model",
                    "year", "km_driven", "fuel",
                    "owners", "price_lakhs"
                ]
            ].copy()

            display = display.rename(columns={
                "car_id": "Car ID",
                "brand": "Brand",
                "model": "Model",
                "year": "Year",
                "km_driven": "Kilometres",
                "fuel": "Fuel",
                "owners": "Owners",
                "price_lakhs": "Price (₹ Lakh)"
            })

            display["Price (₹ Lakh)"] = (
                display["Price (₹ Lakh)"].round(2)
            )

            st.dataframe(
                display,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "📥 Download Comparable Cars",
                data=display.to_csv(index=False).encode("utf-8"),
                file_name="comparable_cars.csv",
                mime="text/csv"
            )

        else:

            st.info("No matching cars were found.")

        # AI Assistant

        st.markdown("## 🤖 AI Buying Assistant")

        if st.button(
            "✨ Generate AI Buying Insights",
            type="primary",
            use_container_width=True
        ):

            with st.spinner(
                "AI is preparing your buying report..."
            ):

                ai_text, ai_error = get_ai_insights(
                    car, result
                )

                st.session_state["ai_insights"] = ai_text
                st.session_state["ai_error"] = ai_error

        if st.session_state["ai_error"]:

            st.warning(
                st.session_state["ai_error"]
            )

        if st.session_state["ai_insights"]:

            st.markdown(
                st.session_state["ai_insights"]
            )

        # Add analysed car to favorites

        favorite_id = (
            f"{car['brand']}|{car['model']}|"
            f"{car['year']}|{car['km_driven']}"
        )

        is_favorite = any(
            item["favorite_id"] == favorite_id
            for item in st.session_state["favorites"]
        )

        if not is_favorite:

            if st.button("❤️ Add Analysed Car to Favorites"):

                st.session_state["favorites"].append({
                    "favorite_id": favorite_id,
                    **car
                })

                st.success("Car added to your favourites!")

                st.rerun()

        else:

            st.success("❤️ This car is already in your favourites.")


# =====================================================
# 11. MARKET INSIGHTS
# =====================================================

elif page == "Market Insights":

    st.markdown("# 📊 Market Insights Dashboard")

    st.write(
        "Explore the patterns in your used-car sample dataset."
    )

    m1, m2, m3 = st.columns(3)

    m1.metric(
        "Average Price",
        money(cars_df["price_lakhs"].mean())
    )

    m2.metric(
        "Highest Price",
        money(cars_df["price_lakhs"].max())
    )

    m3.metric(
        "Average Kilometres",
        f"{cars_df['km_driven'].mean():,.0f} km"
    )

    left, right = st.columns(2)

    with left:

        brand_counts = (
            cars_df["brand"]
            .value_counts()
            .reset_index()
        )

        brand_counts.columns = ["Brand", "Count"]

        fig = px.bar(
            brand_counts.head(10),
            x="Brand",
            y="Count",
            title="🏆 Top 10 Car Brands",
            text="Count"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    with right:

        fuel_counts = (
            cars_df["fuel"]
            .value_counts()
            .reset_index()
        )

        fuel_counts.columns = ["Fuel", "Count"]

        fig = px.pie(
            fuel_counts,
            names="Fuel",
            values="Count",
            hole=0.45,
            title="⛽ Fuel Type Distribution"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    price_year = (
        cars_df.groupby("year", as_index=False)["price_lakhs"]
        .mean()
    )

    fig = px.line(
        price_year,
        x="year",
        y="price_lakhs",
        markers=True,
        title="📈 Average Price by Manufacturing Year"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

    fig = px.histogram(
        cars_df,
        x="price_lakhs",
        nbins=20,
        title="💰 Used Car Price Distribution"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# =====================================================
# 12. EXPLORE CARS
# =====================================================

elif page == "Explore Cars":

    st.markdown("# 🚘 Explore Available Cars")

    st.write(
        "Search and filter the cars available in your dataset."
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        selected_brand = st.selectbox(
            "Select Brand",
            ["All"] + sorted(cars_df["brand"].unique())
        )

    with col2:

        selected_fuel = st.selectbox(
            "Select Fuel",
            ["All"] + sorted(cars_df["fuel"].unique())
        )

    with col3:

        max_price = st.slider(
            "Maximum Price (₹ Lakh)",
            1.0,
            float(max(1, cars_df["price_lakhs"].max())),
            float(cars_df["price_lakhs"].max())
        )

    filtered = cars_df.copy()

    if selected_brand != "All":

        filtered = filtered[
            filtered["brand"] == selected_brand
        ]

    if selected_fuel != "All":

        filtered = filtered[
            filtered["fuel"] == selected_fuel
        ]

    filtered = filtered[
        filtered["price_lakhs"] <= max_price
    ]

    st.success(
        f"Found {len(filtered)} matching cars."
    )

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    if not filtered.empty:

        st.markdown("### ❤️ Add a Car to Favorites")

        favorite_options = {
            (
                f"{row['car_id']} - {row['brand']} "
                f"{row['model']} ({int(row['year'])})"
            ): row
            for _, row in filtered.iterrows()
        }

        selected_car_label = st.selectbox(
            "Choose a car",
            list(favorite_options.keys())
        )

        if st.button(
            "❤️ Add Selected Car",
            type="primary"
        ):

            selected = favorite_options[selected_car_label]

            favorite_id = str(selected["car_id"])

            already_added = any(
                str(item["favorite_id"]) == favorite_id
                for item in st.session_state["favorites"]
            )

            if already_added:

                st.warning("This car is already in your favourites.")

            else:

                st.session_state["favorites"].append({
                    "favorite_id": favorite_id,
                    "car_id": selected["car_id"],
                    "brand": selected["brand"],
                    "model": selected["model"],
                    "year": int(selected["year"]),
                    "km_driven": int(selected["km_driven"]),
                    "fuel": selected["fuel"],
                    "owners": int(selected["owners"]),
                    "price_lakhs": float(selected["price_lakhs"])
                })

                st.success("Car added to favourites!")

                st.rerun()

    st.download_button(
        "📥 Download Filtered Cars",
        data=filtered.to_csv(index=False).encode("utf-8"),
        file_name="explored_cars.csv",
        mime="text/csv"
    )


# =====================================================
# 13. FAVORITES
# =====================================================

elif page == "Favorites":

    st.markdown("# ❤️ My Favourite Cars")

    favorites = st.session_state["favorites"]

    if not favorites:

        st.info(
            "No favourite cars yet. Add cars from Explore Cars "
            "or the Analyse a Car page."
        )

    else:

        fav_df = pd.DataFrame(favorites)

        st.success(
            f"You have {len(favorites)} favourite car(s)."
        )

        st.dataframe(
            fav_df,
            use_container_width=True,
            hide_index=True
        )

        labels = [
            (
                f"{item.get('favorite_id')} - "
                f"{item.get('brand')} {item.get('model')}"
            )
            for item in favorites
        ]

        selected_favorite = st.selectbox(
            "Choose a favourite to remove",
            labels
        )

        if st.button(
            "🗑️ Remove Selected Favorite"
        ):

            index = labels.index(selected_favorite)

            st.session_state["favorites"].pop(index)

            st.success("Favorite removed.")

            st.rerun()

        st.download_button(
            "📥 Download Favorites",
            data=fav_df.to_csv(index=False).encode("utf-8"),
            file_name="favorite_cars.csv",
            mime="text/csv"
        )


# =====================================================
# 14. ANALYSIS HISTORY
# =====================================================

elif page == "History":

    st.markdown("# 🕘 Recently Analysed Cars")

    history = st.session_state["history"]

    if not history:

        st.info(
            "Your analysis history will appear here "
            "after analysing a car."
        )

    else:

        history_df = pd.DataFrame(history)

        st.success(
            f"{len(history)} recent analysis record(s)."
        )

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "📥 Download Analysis History",
            data=history_df.to_csv(index=False).encode("utf-8"),
            file_name="analysis_history.csv",
            mime="text/csv"
        )

        if st.button("🗑️ Clear History"):

            st.session_state["history"] = []

            st.rerun()


# =====================================================
# 15. ABOUT AND DATA
# =====================================================

elif page == "About & Data":

    st.markdown("# ℹ️ About This Project")

    st.markdown("""
    ## USED CAR PRICE INSIGHT ASSISTANT

    This application helps users understand whether a used-car
    asking price is fair, high or low using comparable records
    from a supplied CSV dataset.

    ### Technologies Used

    - Python
    - Streamlit
    - Pandas
    - Plotly
    - Groq AI

    ### Price Matching Rules

    - Same car brand and model
    - Manufacturing year within ±2 years
    - Kilometres driven within ±20,000 km
    - At least 3 comparable listings required

    ### Price Classification

    - Within ±10% of median: Fair Price
    - More than 10% above median: High Price
    - More than 10% below median: Low Price
    """)

    st.markdown("### 📁 Dataset Preview")

    st.dataframe(
        cars_df.head(20),
        use_container_width=True,
        hide_index=True
    )

    st.caption(
        f"{len(cars_df)} records loaded from {DATA_PATH.name}. "
        "The included data is sample data for demonstration, "
        "not verified live market listings."
    )

    st.download_button(
        "📥 Download Complete Dataset",
        data=cars_df.to_csv(index=False).encode("utf-8"),
        file_name="used_cars_dataset.csv",
        mime="text/csv"
    )


# =====================================================
# 16. FOOTER
# =====================================================

st.markdown("---")

st.markdown("""
<div style="
    text-align:center;
    color:#64748b;
    padding:20px;
">
    🚗 <b>USED CAR PRICE INSIGHT ASSISTANT</b><br>
    Smart Analysis • Better Decisions • Smarter Buying<br>
    <small>
    Estimates are based on the supplied dataset and are
    not a professional vehicle valuation.
    </small>
</div>
""", unsafe_allow_html=True)
