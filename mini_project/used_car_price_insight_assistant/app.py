
import streamlit as st
import pandas as pd
import plotly.express as px
import os
from pathlib import Path

try:
    from groq import Groq
except ImportError:
    Groq = None


# ==================================================
# 1. PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Used Car Price Insight Assistant",
    page_icon="🚘",
    layout="wide"
)


# ==================================================
# 2. CUSTOM CSS
# ==================================================

st.markdown("""
<style>

/* Main background */
.stApp {
    background: linear-gradient(135deg, #071426, #102746);
    color: #ffffff;
}

.main .block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Headings */
h1, h2, h3, h4, h5, h6 {
    color: #ffffff !important;
}

/* Normal text */
p, li, label, .stMarkdown {
    color: #eaf2ff;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: #09182c;
}

[data-testid="stSidebar"] * {
    color: #ffffff !important;
}

/* Input boxes */
.stTextInput input,
.stNumberInput input,
.stTextArea textarea {
    background-color: #ffffff !important;
    color: #111111 !important;
    border-radius: 8px !important;
    border: 1px solid #7ca6c9 !important;
}

/* Select boxes */
.stSelectbox div[data-baseweb="select"] {
    background-color: #ffffff !important;
}

.stSelectbox div[data-baseweb="select"] * {
    color: #111111 !important;
}

/* Dropdown menu */
div[data-baseweb="popover"],
div[data-baseweb="menu"] {
    background-color: #ffffff !important;
}

div[data-baseweb="popover"] *,
div[data-baseweb="menu"] * {
    color: #111111 !important;
}

/* Default buttons */
.stButton button {
    background-color: #087ca5 !important;
    color: #ffffff !important;
    border: 1px solid #08a6d8 !important;
    border-radius: 10px !important;
    font-weight: bold !important;
}

/* Primary buttons - green */
.stButton button[kind="primary"] {
    background-color: #16803c !important;
    color: #ffffff !important;
    border: 2px solid #35d66b !important;
}

/* Secondary buttons - blue */
.stButton button[kind="secondary"] {
    background-color: #087ca5 !important;
    color: #ffffff !important;
    border: 1px solid #08a6d8 !important;
}

/* Button hover */
.stButton button:hover {
    filter: brightness(1.15);
    color: #ffffff !important;
}

/* Download buttons */
.stDownloadButton button {
    background-color: #087ca5 !important;
    color: #ffffff !important;
    border-radius: 10px !important;
}

/* Metrics */
[data-testid="stMetric"] {
    background-color: #15385d;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #24618d;
}

[data-testid="stMetricLabel"] {
    color: #d7e5f5 !important;
}

[data-testid="stMetricValue"] {
    color: #ffffff !important;
}

/* Tables - white background and dark text */
[data-testid="stDataFrame"] {
    background-color: #ffffff !important;
    border-radius: 10px !important;
}

/* Table toolbar */
[data-testid="stDataFrame"] button {
    color: #111111 !important;
}

/* Hero section */
.hero {
    padding: 40px;
    border-radius: 20px;
    background: linear-gradient(110deg, #123c67, #087ca5);
    margin-bottom: 25px;
}

.hero h1 {
    font-size: 40px;
    color: #ffffff !important;
}

.hero p {
    color: #ffffff !important;
    font-size: 17px;
}

/* Feature cards */
.feature-card {
    background: linear-gradient(135deg, #15385d, #0c2340);
    border: 1px solid #24618d;
    padding: 22px;
    border-radius: 15px;
    min-height: 140px;
}

.feature-card h3 {
    color: #ffffff !important;
}

.feature-card p {
    color: #d7e5f5 !important;
}

hr {
    border-color: #315579;
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. LOAD DATASET
# ==================================================

possible_files = [
    Path("data/used_cars.csv"),
    Path("used_cars.csv"),
    Path("used_cars_dataset_with_car_id.csv"),
    Path("used_cars_dataset_with_car_id (1).csv")
]

df = None

for file in possible_files:
    if file.exists():
        df = pd.read_csv(file)
        break

if df is None:
    st.error("Dataset not found. Place your CSV file in the project folder.")
    st.stop()

df.columns = df.columns.str.strip().str.lower()

required_columns = [
    "brand",
    "model",
    "year",
    "km_driven",
    "fuel",
    "owners",
    "price_lakhs"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    st.error(f"Missing columns: {missing_columns}")
    st.stop()

if "car_id" not in df.columns:
    df.insert(0, "car_id", range(1, len(df) + 1))

for col in ["year", "km_driven", "owners", "price_lakhs"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=required_columns).copy()
df = df[df["price_lakhs"] > 0]

if df.empty:
    st.error("No valid car records found in the dataset.")
    st.stop()


# ==================================================
# 4. SESSION STATE
# ==================================================

if "history" not in st.session_state:
    st.session_state.history = []

if "favorites" not in st.session_state:
    st.session_state.favorites = []


# ==================================================
# 5. PRICE ANALYSIS FUNCTION
# ==================================================

def analyze_price(brand, model, year, km, fuel, asking_price):

    comparable = df[
        (df["brand"].astype(str).str.lower() == str(brand).lower()) &
        (df["model"].astype(str).str.lower() == str(model).lower()) &
        (df["fuel"].astype(str).str.lower() == str(fuel).lower()) &
        (df["year"].between(year - 2, year + 2)) &
        (df["km_driven"].between(max(0, km - 20000), km + 20000))
    ]

    if len(comparable) < 3:

        comparable = df[
            (df["brand"].astype(str).str.lower() == str(brand).lower()) &
            (df["model"].astype(str).str.lower() == str(model).lower()) &
            (df["fuel"].astype(str).str.lower() == str(fuel).lower())
        ]

    if comparable.empty:

        comparable = df[
            (df["brand"].astype(str).str.lower() == str(brand).lower()) &
            (df["model"].astype(str).str.lower() == str(model).lower())
        ]

    if comparable.empty:
        return None, None, None, comparable

    median = comparable["price_lakhs"].median()

    difference = (
        (asking_price - median) / median
    ) * 100

    if difference > 10:
        status = "HIGH"

    elif difference < -10:
        status = "LOW"

    else:
        status = "FAIR"

    return median, difference, status, comparable


# ==================================================
# 6. GROQ AI FUNCTION
# ==================================================

def get_ai_advice(
    brand, model, year, km, fuel,
    asking_price, status, median
):

    api_key = os.getenv("GROQ_API_KEY")

    try:
        api_key = st.secrets.get("GROQ_API_KEY", api_key)
    except Exception:
        pass

    if not api_key:
        return "AI recommendation unavailable. Add your Groq API key."

    if Groq is None:
        return "Install Groq using: pip install groq"

    try:

        client = Groq(api_key=api_key)

        prompt = f"""
        Act as a professional used car advisor.

        Car Brand: {brand}
        Car Model: {model}
        Manufacturing Year: {year}
        Kilometers Driven: {km}
        Fuel Type: {fuel}
        Asking Price: {asking_price} lakhs
        Dataset Median Price: {median} lakhs
        Price Status: {status}

        Explain:
        1. Price analysis
        2. Whether buying is recommended
        3. Five important inspection points
        4. Negotiation suggestions

        Use simple English.
        Mention that the estimate is based on the available dataset,
        not guaranteed live market prices.
        """

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "user", "content": prompt}
            ],
            temperature=0.5
        )

        return response.choices[0].message.content

    except Exception as e:
        return f"AI service error: {e}"


# ==================================================
# 7. SIDEBAR
# ==================================================

st.sidebar.markdown("# 🚘 CAR INSIGHT")
st.sidebar.caption("Smart Used Car Analysis")

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Home",
        "Price Analyzer",
        "Compare Cars",
        "Dashboard",
        "Explore Cars",
        "Favorites",
        "About"
    ]
)

st.sidebar.markdown("---")

st.sidebar.metric("Cars in Dataset", len(df))
st.sidebar.metric("Available Brands", df["brand"].nunique())
st.sidebar.metric("Favorite Cars", len(st.session_state.favorites))


# ==================================================
# 8. HOME PAGE
# ==================================================

if page == "Home":

    st.markdown("""
    <div class="hero">
        <h1>USED CAR PRICE<br>INSIGHT ASSISTANT</h1>
        <p>Discover the real value before you buy.</p>
        <p>Analyze car prices, compare vehicles and make smarter buying decisions.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Your Smart Car Buying Dashboard")

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Cars", len(df))

    c2.metric(
        "Average Price",
        f"₹{df['price_lakhs'].mean():.2f} Lakhs"
    )

    c3.metric(
        "Available Brands",
        df["brand"].nunique()
    )

    st.markdown("---")

    st.subheader("Explore Our Features")

    c1, c2, c3 = st.columns(3)

    with c1:
        st.markdown("""
        <div class="feature-card">
            <h3>🔍 Price Analyzer</h3>
            <p>Check whether a car price is Fair, High or Low.</p>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown("""
        <div class="feature-card">
            <h3>⚖️ Compare Cars</h3>
            <p>Compare different cars using dataset information.</p>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown("""
        <div class="feature-card">
            <h3>🤖 AI Advisor</h3>
            <p>Get buying suggestions and inspection tips.</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    st.subheader("Popular Brands")

    brand_counts = df["brand"].value_counts().head(5).reset_index()
    brand_counts.columns = ["Brand", "Count"]

    fig = px.bar(
        brand_counts,
        x="Brand",
        y="Count",
        title="Top 5 Brands"
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==================================================
# 9. PRICE ANALYZER
# ==================================================

elif page == "Price Analyzer":

    st.title("🔍 Used Car Price Analyzer")

    st.write("Enter your car details to analyze its asking price.")

    c1, c2 = st.columns(2)

    with c1:

        brand = st.selectbox(
            "Car Brand",
            sorted(df["brand"].dropna().unique())
        )

        models = sorted(
            df[df["brand"] == brand]["model"].dropna().unique()
        )

        model = st.selectbox(
            "Car Model",
            models
        )

        year = st.number_input(
            "Manufacturing Year",
            min_value=1990,
            max_value=2026,
            value=2020
        )

        fuel = st.selectbox(
            "Fuel Type",
            sorted(df["fuel"].dropna().unique())
        )

    with c2:

        km = st.number_input(
            "Kilometers Driven",
            min_value=0,
            value=30000,
            step=1000
        )

        owners = st.selectbox(
            "Number of Owners",
            [1, 2, 3, 4]
        )

        asking_price = st.number_input(
            "Expected Price (Lakhs)",
            min_value=0.1,
            value=5.0,
            step=0.1
        )

    if st.button(
        "🚀 ANALYZE CAR PRICE",
        use_container_width=True
    ):

        median, difference, status, comparable = analyze_price(
            brand, model, year, km, fuel, asking_price
        )

        if median is None:

            st.warning("No comparable cars found.")

        else:

            st.session_state.history.append({
                "Brand": brand,
                "Model": model,
                "Year": year,
                "Asking Price": asking_price,
                "Median Price": round(median, 2),
                "Status": status
            })

            st.markdown("---")
            st.subheader("Analysis Result")

            c1, c2, c3 = st.columns(3)

            c1.metric("Asking Price", f"₹{asking_price:.2f} L")
            c2.metric("Dataset Median", f"₹{median:.2f} L")
            c3.metric("Price Difference", f"{difference:+.2f}%")

            if status == "FAIR":
                st.success("✅ FAIR PRICE - Close to the dataset median.")

            elif status == "HIGH":
                st.error("⚠️ HIGH PRICE - Above the dataset median.")

            else:
                st.success("💰 LOW PRICE - Below the dataset median. Inspect carefully.")

            chart_data = pd.DataFrame({
                "Price Type": ["Asking Price", "Dataset Median"],
                "Price": [asking_price, median]
            })

            fig = px.bar(
                chart_data,
                x="Price Type",
                y="Price",
                color="Price Type",
                text_auto=".2f",
                title="Price Comparison"
            )

            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_color="white"
            )

            st.plotly_chart(fig, use_container_width=True)

            st.subheader("🤖 AI Car Advisor")

            with st.spinner("Generating recommendation..."):

                advice = get_ai_advice(
                    brand, model, year, km, fuel,
                    asking_price, status, median
                )

            st.write(advice)

            st.subheader("Comparable Cars")

            st.dataframe(
                comparable,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇️ Download Comparable Cars",
                comparable.to_csv(index=False),
                file_name="comparable_cars.csv",
                mime="text/csv"
            )


# ==================================================
# 10. COMPARE CARS
# ==================================================

elif page == "Compare Cars":

    st.title("⚖️ Compare Two Cars")

    st.write("Compare the average prices of two selected cars.")

    brands = sorted(df["brand"].dropna().unique())

    c1, c2 = st.columns(2)

    with c1:

        st.subheader("Car 1")

        b1 = st.selectbox(
            "Brand 1",
            brands,
            key="brand1"
        )

        m1 = st.selectbox(
            "Model 1",
            sorted(df[df["brand"] == b1]["model"].dropna().unique()),
            key="model1"
        )

    with c2:

        st.subheader("Car 2")

        b2 = st.selectbox(
            "Brand 2",
            brands,
            key="brand2"
        )

        m2 = st.selectbox(
            "Model 2",
            sorted(df[df["brand"] == b2]["model"].dropna().unique()),
            key="model2"
        )

    if st.button("COMPARE NOW", use_container_width=True):

        car1 = df[(df["brand"] == b1) & (df["model"] == m1)]
        car2 = df[(df["brand"] == b2) & (df["model"] == m2)]

        comparison = pd.DataFrame([
            {
                "Car": f"{b1} {m1}",
                "Average Price": car1["price_lakhs"].mean(),
                "Average KM": car1["km_driven"].mean()
            },
            {
                "Car": f"{b2} {m2}",
                "Average Price": car2["price_lakhs"].mean(),
                "Average KM": car2["km_driven"].mean()
            }
        ])

        st.subheader("Comparison Results")

        st.dataframe(
            comparison.round(2),
            use_container_width=True
        )

        fig = px.bar(
            comparison,
            x="Car",
            y="Average Price",
            color="Car",
            text_auto=".2f",
            title="Average Price Comparison"
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="white"
        )

        st.plotly_chart(fig, use_container_width=True)

        cheaper = comparison.loc[
            comparison["Average Price"].idxmin(),
            "Car"
        ]

        st.success(f"{cheaper} has the lower average price in this dataset.")


# ==================================================
# 11. DASHBOARD
# ==================================================

elif page == "Dashboard":

    st.title("📊 Market Analytics Dashboard")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Total Cars", len(df))

    c2.metric(
        "Average Price",
        f"₹{df['price_lakhs'].mean():.2f} L"
    )

    c3.metric(
        "Highest Price",
        f"₹{df['price_lakhs'].max():.2f} L"
    )

    c4.metric(
        "Lowest Price",
        f"₹{df['price_lakhs'].min():.2f} L"
    )

    st.markdown("---")

    c1, c2 = st.columns(2)

    with c1:

        brand_data = df["brand"].value_counts().reset_index()
        brand_data.columns = ["Brand", "Count"]

        fig = px.bar(
            brand_data,
            x="Brand",
            y="Count",
            title="Cars Available by Brand"
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="white"
        )

        st.plotly_chart(fig, use_container_width=True)

    with c2:

        fig = px.pie(
            df,
            names="fuel",
            title="Fuel Type Distribution",
            hole=0.45
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            font_color="white"
        )

        st.plotly_chart(fig, use_container_width=True)

    c1, c2 = st.columns(2)

    with c1:

        fig = px.histogram(
            df,
            x="price_lakhs",
            nbins=20,
            title="Used Car Price Distribution"
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="white"
        )

        st.plotly_chart(fig, use_container_width=True)

    with c2:

        brand_price = df.groupby(
            "brand", as_index=False
        )["price_lakhs"].mean()

        fig = px.bar(
            brand_price,
            x="brand",
            y="price_lakhs",
            title="Average Price by Brand"
        )

        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font_color="white"
        )

        st.plotly_chart(fig, use_container_width=True)

    year_data = df.groupby(
        "year", as_index=False
    )["price_lakhs"].mean()

    fig = px.line(
        year_data,
        x="year",
        y="price_lakhs",
        markers=True,
        title="Average Price by Manufacturing Year"
    )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font_color="white"
    )

    st.plotly_chart(fig, use_container_width=True)


# ==================================================
# 12. EXPLORE CARS
# ==================================================

elif page == "Explore Cars":

    st.title("🚗 Explore Available Cars")

    search = st.text_input(
        "Search by brand, model, fuel or location",
        placeholder="Enter a car name..."
    )

    c1, c2 = st.columns(2)

    with c1:

        brand_filter = st.selectbox(
            "Filter by Brand",
            ["All"] + sorted(df["brand"].dropna().unique())
        )

    with c2:

        fuel_filter = st.selectbox(
            "Filter by Fuel",
            ["All"] + sorted(df["fuel"].dropna().unique())
        )

    filtered = df.copy()

    if search:

        searchable_columns = [
            col for col in [
                "car_id", "brand", "model",
                "fuel", "transmission", "location"
            ]
            if col in filtered.columns
        ]

        mask = filtered[searchable_columns].astype(str).apply(
            lambda column: column.str.contains(
                search,
                case=False,
                na=False
            )
        ).any(axis=1)

        filtered = filtered[mask]

    if brand_filter != "All":
        filtered = filtered[filtered["brand"] == brand_filter]

    if fuel_filter != "All":
        filtered = filtered[filtered["fuel"] == fuel_filter]

    st.write(f"Found **{len(filtered)} cars**")

    st.dataframe(
        filtered,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "⬇️ Download Car Dataset",
        filtered.to_csv(index=False),
        file_name="filtered_used_cars.csv",
        mime="text/csv"
    )

    # FAVORITES BUTTON

    st.markdown("---")
    st.subheader("❤️ Manage Favorite Cars")

    if not filtered.empty:

        favorite_id = st.selectbox(
            "Select a Car ID",
            filtered["car_id"].astype(str).tolist(),
            key="favorite_car_selection"
        )

        is_favorite = favorite_id in st.session_state.favorites

        if is_favorite:

            st.markdown("""
            <div style="
                background-color:#14532d;
                color:#ffffff;
                padding:14px;
                border-radius:10px;
                text-align:center;
                font-weight:bold;
                margin-bottom:10px;">
                ❤️ THIS CAR IS SAVED IN YOUR FAVORITES
            </div>
            """, unsafe_allow_html=True)

            if st.button(
                "💔 REMOVE FROM FAVORITES",
                key="favorite_toggle",
                type="primary",
                use_container_width=True
            ):
                st.session_state.favorites.remove(favorite_id)
                st.rerun()

        else:

            if st.button(
                "🤍 ADD TO FAVORITES",
                key="favorite_toggle",
                type="secondary",
                use_container_width=True
            ):
                st.session_state.favorites.append(favorite_id)
                st.rerun()

            st.info("This car is not saved in your Favorites yet.")

    else:

        st.warning("No cars available for the selected filters.")


# ==================================================
# 13. FAVORITES PAGE - FIXED VISIBILITY
# ==================================================

elif page == "Favorites":

    st.title("❤️ My Favorite Cars")

    if not st.session_state.favorites:

        st.info("You have not added any favorite cars yet.")

    else:

        favorite_cars = df[
            df["car_id"].astype(str).isin(
                st.session_state.favorites
            )
        ].copy()

        st.success(
            f"You have {len(favorite_cars)} favorite cars."
        )

        st.markdown("""
        <div style="
            background:linear-gradient(90deg,#14532d,#166534);
            padding:18px;
            border-radius:12px;
            margin-bottom:15px;">
            <h3 style="color:white;margin:0;">
                ❤️ Your Saved Collection
            </h3>
            <p style="color:#ffffff;margin:5px 0 0 0;">
                These are the cars you have added to your favorites.
            </p>
        </div>
        """, unsafe_allow_html=True)

        # Display readable car details
        st.dataframe(
            favorite_cars,
            use_container_width=True,
            hide_index=True,
            column_config={
                "car_id": st.column_config.TextColumn("Car ID"),
                "brand": st.column_config.TextColumn("Brand"),
                "model": st.column_config.TextColumn("Model"),
                "variant": st.column_config.TextColumn("Variant"),
                "year": st.column_config.NumberColumn("Year"),
                "km_driven": st.column_config.NumberColumn("KM Driven"),
                "fuel": st.column_config.TextColumn("Fuel"),
                "transmission": st.column_config.TextColumn("Transmission"),
                "owners": st.column_config.NumberColumn("Owners"),
                "price_lakhs": st.column_config.NumberColumn(
                    "Price (Lakhs)",
                    format="₹%.2f"
                ),
                "location": st.column_config.TextColumn("Location")
            }
        )

        st.download_button(
            "⬇️ DOWNLOAD FAVORITE CARS",
            favorite_cars.to_csv(index=False),
            file_name="my_favorite_cars.csv",
            mime="text/csv",
            use_container_width=True
        )

        st.markdown("---")

        st.subheader("Manage Your Favorites")

        favorite_ids = favorite_cars["car_id"].astype(str).tolist()

        remove_id = st.selectbox(
            "Select a car to remove",
            favorite_ids,
            key="remove_favorite_selection"
        )

        if st.button(
            "💔 REMOVE SELECTED CAR",
            use_container_width=True
        ):

            st.session_state.favorites.remove(remove_id)
            st.rerun()

        if st.button(
            "🗑️ CLEAR ALL FAVORITES",
            use_container_width=True
        ):

            st.session_state.favorites = []
            st.rerun()


# ==================================================
# 14. ABOUT PAGE
# ==================================================

elif page == "About":

    st.title("ℹ️ About This Project")

    st.markdown("""
    ## USED CAR PRICE INSIGHT ASSISTANT

    This application helps users understand the estimated value
    of second-hand cars using dataset analysis and AI assistance.

    ### Main Features

    - Used car price analysis
    - Fair, High and Low price classification
    - Car comparison
    - Interactive analytics dashboard
    - Dataset search and filtering
    - Favorite car collection
    - AI-powered buying recommendations

    ### Technologies Used

    - Python
    - Streamlit
    - Pandas
    - Plotly
    - Groq AI

    ### Price Analysis

    The application compares entered car details with similar vehicles
    in the available dataset and calculates the median price.

    ### Important Note

    Results are estimates based on the available dataset.
    They are not guaranteed live market prices.
    Always inspect a vehicle and verify its documents before purchasing.
    """)

    st.markdown("---")

    st.caption("USED CAR PRICE INSIGHT ASSISTANT | Project")
