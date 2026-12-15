from pathlib import Path
import sqlite3
from datetime import date, datetime

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ---------------------------------------------------------
# PATHS & PAGE CONFIG
# ---------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "expense_tracker.db"

st.set_page_config(
    page_title="Personal Expense Tracker",
    page_icon="✿",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------
# THEME: SOFT LAVENDER, BLUSH & WARM WHITE
# Explicit text/background colours keep the sidebar readable
# in both Streamlit light and dark browser themes.
# ---------------------------------------------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');

:root {
    --ink: #263746;
    --muted: #586B78;
    --sky: #A9D9EC;
    --sky-light: #EAF7FC;
    --pink: #F2B7CA;
    --pink-light: #FFF0F5;
    --card: #FFFFFF;
    --line: #DCEAF0;
}
html, body, [class*="css"] {font-family:'DM Sans',sans-serif;font-weight:600;}
.stApp, [data-testid="stAppViewContainer"] {
    background:#F8FBFD !important;color:#263746 !important;
}
[data-testid="stHeader"] {background:rgba(248,251,253,.98) !important;}
/* Keep all ordinary text readable even when the user's Streamlit preference is dark. */
[data-testid="stAppViewContainer"] p,
[data-testid="stAppViewContainer"] label,
[data-testid="stAppViewContainer"] span,
[data-testid="stAppViewContainer"] li,
[data-testid="stAppViewContainer"] small,
[data-testid="stAppViewContainer"] [data-testid="stMarkdownContainer"] {
    color:#263746 !important;font-weight:600 !important;
}
[data-testid="stAppViewContainer"] [data-testid="stCaptionContainer"] p {
    color:#586B78 !important;font-weight:600 !important;
}
[data-testid="stAppViewContainer"] input,
[data-testid="stAppViewContainer"] textarea {
    color:#263746 !important;background:#FFFFFF !important;
    -webkit-text-fill-color:#263746 !important;font-weight:600 !important;
}
[data-baseweb="select"] * {color:#263746 !important;font-weight:600 !important;}
[data-baseweb="tag"] {
    background:#F5C7D7 !important;border:1px solid #ECAFC4 !important;
}
[data-baseweb="tag"] * {color:#263746 !important;}
.block-container {padding-top:1.35rem;padding-bottom:2.5rem;max-width:1580px;}
h1,h2,h3,h4,p,label,.stMarkdown,[data-testid="stCaptionContainer"] {
    color:var(--ink) !important;font-weight:700;
}
h1,h2,h3,h4 {font-family:'Manrope',sans-serif;font-weight:800 !important;}
[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#EAF7FC 0%,#FFF0F5 58%,#F8FBFD 100%) !important;
    border-right:1px solid #DCEAF0;
}
[data-testid="stSidebar"] * {
    color:#263746 !important;font-weight:650 !important;
}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background:#FFFFFF !important;color:#263746 !important;
    -webkit-text-fill-color:#263746 !important;
}
[data-testid="stSidebar"] button {color:#263746 !important;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
    font-size:15px !important;font-weight:800 !important;
}
.sidebar-brand {
    background:linear-gradient(135deg,#CDECF7 0%,#F9D8E4 100%);
    border:1px solid #DCEAF0;border-radius:20px;
    padding:20px 17px 18px;margin:4px 0 18px;
    box-shadow:0 8px 20px rgba(110,160,180,.10);
}
.sidebar-brand .brand-kicker {
    font-size:10px;letter-spacing:1.6px;font-weight:800;
    color:#486575 !important;margin-bottom:10px;
}
.sidebar-brand .brand-title {
    font-family:'Manrope',sans-serif;font-size:23px;
    line-height:1.18;font-weight:800;color:#263746 !important;
    margin:0 0 9px;
}
.sidebar-brand .brand-subtitle {
    font-family:'Manrope',sans-serif;font-size:15px;
    font-weight:800;color:#385D70 !important;margin:0;
}
.sidebar-note {
    background:rgba(255,255,255,.72);border:1px solid #DCEAF0;
    border-radius:13px;padding:11px 12px;margin:14px 0;
    color:#486575 !important;font-size:11px;font-weight:700;
}
.hero {
    background:linear-gradient(110deg,#DDF3FA 0%,#EAF7FC 48%,#FCE5ED 100%);
    padding:29px 34px 27px;border-radius:22px;color:#263746;
    margin-bottom:23px;box-shadow:0 10px 28px rgba(130,177,195,.13);
    border:1px solid #DCEAF0;position:relative;overflow:hidden;
}
.hero:after {
    content:"";position:absolute;width:190px;height:190px;border-radius:50%;
    right:5%;top:-105px;background:rgba(255,255,255,.38);
}
.hero .eyebrow {
    display:inline-block;background:rgba(255,255,255,.72);
    color:#385D70 !important;font-size:10px;font-weight:800;
    letter-spacing:1.5px;padding:6px 10px;border-radius:20px;
    margin:0 0 12px;text-transform:uppercase;
}
.hero h1 {color:#203747 !important;font-size:32px;font-weight:800 !important;margin:0 0 8px;}
.hero p {color:#385466 !important;margin:0;font-size:14px;font-weight:700;}
.hero .hero-period {
    display:inline-block;margin-top:15px;padding:7px 12px;border-radius:20px;
    background:#FFFFFF;color:#385466 !important;font-size:11px;font-weight:800;
    border:1px solid #DCEAF0;
}
.brand-title {
    font-family:'Manrope',sans-serif !important;
    font-size:25px !important;font-weight:800 !important;
    line-height:1.25;color:#39344D !important;margin:0 0 4px 0;
}
.brand-subtitle {
    font-family:'Manrope',sans-serif !important;
    font-size:17px !important;font-weight:700 !important;
    letter-spacing:.2px;color:#8876A8 !important;margin:0;
}
.kpi {
    background:#FFFFFF;border:1px solid #DCEAF0;border-radius:17px;
    padding:17px 17px;min-height:128px;height:100%;
    box-shadow:0 5px 18px rgba(58,45,83,.045);
}
.kpi-label {font-size:11px;color:#486575;font-weight:800;text-transform:uppercase;letter-spacing:.65px;}
.kpi-value {
    font-family:'Manrope',sans-serif;font-size:clamp(17px,1.55vw,24px);
    font-weight:800;color:#263746;margin-top:10px;
    white-space:normal;overflow-wrap:anywhere;line-height:1.25;
}
.kpi-note {font-size:11px;color:#898398;margin-top:7px;line-height:1.4;}
.section-title {
    font-family:'Manrope',sans-serif;font-weight:800;font-size:20px;
    color:#263746 !important;margin:25px 0 13px;
}
.chart-card {
    background:linear-gradient(135deg,#EAF7FC 0%,#FFF0F5 100%);
    border:1px solid #DCEAF0;border-radius:19px;
    padding:16px 17px 10px;margin:5px 0 18px;
}
.chart-card .chart-heading {
    font-family:'Manrope',sans-serif;font-size:16px;font-weight:800;
    color:#263746 !important;padding:2px 8px 0;margin-bottom:0;
}
div[data-testid="stMetric"] {
    background:#FFFFFF !important;border:1px solid #DCEAF0;
    padding:14px 16px;border-radius:14px;
}
div[data-testid="stMetric"] label,
div[data-testid="stMetric"] [data-testid="stMetricValue"],
div[data-testid="stMetric"] [data-testid="stMetricDelta"] {
    color:#263746 !important;font-weight:800 !important;
}
div[data-testid="stTabs"] button {font-weight:700;color:#51476E;}
.stButton>button, .stDownloadButton>button, [data-testid="stFormSubmitButton"] button {
    border-radius:11px;font-weight:700;border:1px solid #DCD3E9;
}
.stButton>button[kind="primary"], [data-testid="stFormSubmitButton"] button {
    background:#75C4DE;color:#203747;border:0;
}
[data-testid="stVerticalBlockBorderWrapper"] {
    background:linear-gradient(135deg,#F0FAFD 0%,#FFF4F7 100%) !important;
    border:1px solid #DCEAF0 !important;border-radius:19px !important;
    padding:7px 9px 3px !important;
}
[data-testid="stDataFrame"] {border:1px solid #DCEAF0;border-radius:12px;}
hr {border-color:#DCEAF0;}
@media (max-width: 900px) {
    .hero {padding:23px 22px;}
    .hero h1 {font-size:25px;}
}
</style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# DATA
# ---------------------------------------------------------
def load_data():
    if not DB_PATH.exists():
        st.error(f"Database not found: {DB_PATH}")
        st.stop()

    with sqlite3.connect(DB_PATH) as conn:
        transactions = pd.read_sql_query("""
            SELECT T.Transaction_ID, T.Date, T.Description, T.Income, T.Expense,
                   C.Category_Name AS Category, C.Category_Type, T.Category_ID,
                   T.Payment_Method
            FROM Transactions T
            LEFT JOIN Categories C ON T.Category_ID=C.Category_ID
            WHERE T.Date IS NOT NULL
        """, conn)

        budgets = pd.read_sql_query("""
            SELECT B.Budget_ID, B.Month, C.Category_Name AS Category,
                   B.Category_ID, B.Planned_Budget
            FROM Budgets B
            LEFT JOIN Categories C ON B.Category_ID=C.Category_ID
        """, conn)

        categories = pd.read_sql_query("""
            SELECT Category_ID, Category_Name, Category_Type
            FROM Categories ORDER BY Category_Name
        """, conn)

    transactions["Date"] = pd.to_datetime(transactions["Date"], errors="coerce")
    transactions = transactions.dropna(subset=["Date"]).copy()

    for col in ["Income", "Expense"]:
        transactions[col] = pd.to_numeric(
            transactions[col], errors="coerce"
        ).fillna(0)

    budgets["Month"] = budgets["Month"].astype(str).str[:7]
    budgets["Planned_Budget"] = pd.to_numeric(
        budgets["Planned_Budget"], errors="coerce"
    ).fillna(0)

    transactions["Month"] = transactions["Date"].dt.to_period("M").astype(str)
    return transactions, budgets, categories


def money(value):
    """Readable Indian-rupee formatting."""
    value = float(value or 0)
    absolute = abs(value)
    if absolute >= 10000000:
        return f"₹{absolute / 10000000:.2f} Cr"
    if absolute >= 100000:
        return f"₹{absolute / 100000:.2f} L"
    if absolute >= 1000:
        return f"₹{absolute:,.0f}"
    return f"₹{absolute:,.2f}"


def chart_layout(fig, height=390, legend="bottom"):
    if legend == "right":
        legend_cfg = dict(
            orientation="v", x=1.02, xanchor="left",
            y=1, yanchor="top", font=dict(size=10, color="#263746"),
            bgcolor="rgba(255,255,255,0.82)"
        )
        margins = dict(l=18, r=145, t=82, b=35)
    elif legend == "top":
        legend_cfg = dict(
            orientation="h", y=1.16, x=0.5, xanchor="center",
            yanchor="bottom", font=dict(size=10, color="#263746")
        )
        margins = dict(l=18, r=18, t=92, b=38)
    else:
        legend_cfg = dict(
            orientation="h", y=-0.25, x=0.5, xanchor="center",
            yanchor="top", font=dict(size=10, color="#263746")
        )
        margins = dict(l=18, r=18, t=82, b=82)

    fig.update_layout(
        height=height,
        margin=margins,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.90)",
        font=dict(family="DM Sans", color="#263746", size=12),
        legend=legend_cfg,
        hoverlabel=dict(bgcolor="white", font_color="#203747"),
        title=dict(
            font=dict(family="Manrope", size=17, color="#203747"),
            x=0.02, xanchor="left", y=0.98, yanchor="top"
        ),
    )
    fig.update_xaxes(
        showgrid=False, linecolor="#D7E6EC", automargin=True,
        tickfont=dict(color="#263746", size=11),
        title_font=dict(color="#263746", size=12)
    )
    fig.update_yaxes(
        gridcolor="#E4EDF1", zeroline=False, automargin=True,
        tickfont=dict(color="#263746", size=11),
        title_font=dict(color="#263746", size=12)
    )
    return fig


def show_chart(fig, height=390, legend="bottom"):
    st.plotly_chart(
        chart_layout(fig, height, legend),
        use_container_width=True,
        config={
            "displayModeBar": False,
            "responsive": True,
            "scrollZoom": False,
        },
    )


def add_transaction(categories):
    st.markdown('<div class="section-title">Add a transaction</div>', unsafe_allow_html=True)

    expense_categories = categories[
        categories["Category_Type"].str.lower() == "expense"
    ]
    income_categories = categories[
        categories["Category_Type"].str.lower() == "income"
    ]

    with st.form("add_transaction_form", clear_on_submit=True):
        c1, c2, c3 = st.columns(3)
        kind = c1.selectbox("Transaction type", ["Expense", "Income"])
        date_value = c2.date_input("Date", value=date.today())
        amount = c3.number_input("Amount (₹)", min_value=1.0, step=100.0)

        selected = income_categories if kind == "Income" else expense_categories
        if selected.empty:
            st.warning(f"No {kind.lower()} categories are available in your Categories table.")
            return

        category_name = st.selectbox("Category", selected["Category_Name"].tolist())
        description = st.text_input("Description", placeholder="e.g. Monthly groceries")
        payment = st.selectbox(
            "Payment method",
            ["UPI", "Cash", "Debit Card", "Credit Card", "Bank Transfer", "Other"]
        )
        submitted = st.form_submit_button("Save transaction", use_container_width=True)

        if submitted:
            if not description.strip():
                st.warning("Please enter a description.")
            else:
                row = selected[selected["Category_Name"] == category_name].iloc[0]
                with sqlite3.connect(DB_PATH) as conn:
                    conn.execute("PRAGMA foreign_keys=ON")
                    next_id = conn.execute(
                        "SELECT COALESCE(MAX(Transaction_ID), 0) + 1 FROM Transactions"
                    ).fetchone()[0]

                    conn.execute("""
                        INSERT INTO Transactions
                        (Transaction_ID, Date, Description, Income, Expense, Category_ID, Payment_Method)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        int(next_id),
                        date_value.isoformat(),
                        description.strip(),
                        amount if kind == "Income" else 0,
                        amount if kind == "Expense" else 0,
                        int(row["Category_ID"]),
                        payment,
                    ))
                    conn.commit()

                st.success("Transaction saved successfully. The dashboard is updating.")
                st.rerun()


# ---------------------------------------------------------
# LOAD DATA - NO CACHE, SO REFRESH READS THE DATABASE AGAIN
# ---------------------------------------------------------
try:
    df, budgets, categories = load_data()
except Exception as error:
    st.error(f"Could not load dashboard data: {error}")
    st.stop()

if df.empty:
    st.warning("No dated transactions found in the database.")
    st.stop()

min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

# ---------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------
with st.sidebar:
    st.markdown(
        '<div class="sidebar-brand">'
        '<div class="brand-kicker">YOUR PERSONAL FINANCE SPACE</div>'
        '<div class="brand-title">Personal Expense Tracker</div>'
        '<div class="brand-subtitle">Cash Flow Telemetry</div>'
        '</div>',
        unsafe_allow_html=True
    )
    st.markdown("### Dashboard filters")

    date_range = st.date_input(
        "Date range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    all_categories = sorted(df["Category"].dropna().unique().tolist())
    chosen_categories = st.multiselect(
        "Categories", all_categories, default=all_categories
    )
    st.markdown(
        '<div class="sidebar-note">✦ Your selected filters update the overview, '
        'charts, budget health and transaction details together.</div>',
        unsafe_allow_html=True
    )
    st.divider()

    if st.button("↻  Refresh dashboard", use_container_width=True):
        st.session_state["last_refresh"] = datetime.now().strftime("%d %b %Y, %I:%M:%S %p")
        st.rerun()

    if st.session_state.get("last_refresh"):
        st.caption(f"Last refreshed: {st.session_state['last_refresh']}")

# ---------------------------------------------------------
# FILTERS & FINANCIAL CALCULATIONS
# ---------------------------------------------------------
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date, end_date = min_date, max_date

filtered = df[
    (df["Date"].dt.date >= start_date)
    & (df["Date"].dt.date <= end_date)
    & (df["Category"].isin(chosen_categories))
].copy()

income = float(filtered["Income"].sum())
expense = float(filtered["Expense"].sum())
net_position = income - expense

if income > 0 and net_position >= 0:
    savings_rate_text = f"{net_position / income * 100:.1f}%"
    savings_note = "Share of income remaining after expenses"
elif income > 0:
    savings_rate_text = f"Deficit {abs(net_position) / income * 100:.1f}%"
    savings_note = "Expenses are higher than income"
else:
    savings_rate_text = "Not available"
    savings_note = "No income recorded in this period"

budget_filtered = budgets[
    budgets["Month"].isin(filtered["Month"].unique())
    & budgets["Category"].isin(chosen_categories)
].copy()

actual_by_budget = (
    filtered.groupby(["Month", "Category"], as_index=False)["Expense"].sum()
)
budget_filtered = budget_filtered.merge(
    actual_by_budget, on=["Month", "Category"], how="left"
)
budget_filtered["Expense"] = budget_filtered["Expense"].fillna(0)

budget_total = float(budget_filtered["Planned_Budget"].sum())
budget_actual = float(budget_filtered["Expense"].sum())
budget_used = budget_actual / budget_total * 100 if budget_total > 0 else 0

# ---------------------------------------------------------
# HEADER & KPI CARDS
# ---------------------------------------------------------
period_label = f"{start_date.strftime('%d %b %Y')} — {end_date.strftime('%d %b %Y')}"
st.markdown(f"""
<div class="hero">
    <div class="eyebrow">YOUR MONEY AT A GLANCE</div>
    <h1>Personal Expense Dashboard</h1>
    <p>A clear, interactive view of your cash flow, spending behaviour and budget performance.</p>
    <div class="hero-period">Viewing period&nbsp;&nbsp;•&nbsp;&nbsp;{period_label}</div>
</div>
""", unsafe_allow_html=True)

k1, k2, k3, k4, k5 = st.columns(5)

if net_position >= 0:
    net_label = "NET SAVINGS"
    net_value = money(net_position)
    net_note = "Income remaining after expenses"
else:
    net_label = "CASH DEFICIT"
    net_value = money(abs(net_position))
    net_note = "Amount by which expenses exceed income"

kpis = [
    ("TOTAL INCOME", money(income), "Income received in selected period"),
    ("TOTAL EXPENSES", money(expense), "Money spent in selected period"),
    (net_label, net_value, net_note),
    ("SAVINGS RATE", savings_rate_text, savings_note),
    ("BUDGET UTILISATION", f"{budget_used:.1f}%" if budget_total else "No budget", "Actual spending against planned budget"),
]

for col, (label, value, note) in zip([k1, k2, k3, k4, k5], kpis):
    col.markdown(
        f'<div class="kpi"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div><div class="kpi-note">{note}</div></div>',
        unsafe_allow_html=True,
    )

# ---------------------------------------------------------
# CHARTS & ANALYSIS
# ---------------------------------------------------------
if filtered.empty:
    st.info("No transactions match the selected filters. Change the date range or categories.")
else:
    monthly = (
        filtered.groupby("Month", as_index=False)
        .agg(Income=("Income", "sum"), Expenses=("Expense", "sum"))
        .sort_values("Month")
    )
    monthly["Net position"] = monthly["Income"] - monthly["Expenses"]

    expense_rows = filtered[filtered["Expense"] > 0].copy()
    category = (
        expense_rows.groupby("Category", as_index=False)["Expense"]
        .sum().sort_values("Expense", ascending=False)
    )
    monthly_cat = (
        expense_rows.groupby(["Month", "Category"], as_index=False)["Expense"].sum()
    )

    st.markdown('<div class="section-title">Cash flow & spending patterns</div>', unsafe_allow_html=True)

    left, right = st.columns([1.25, 1], gap="large")
    with left:
        with st.container(border=True):
            fig = go.Figure()
            fig.add_trace(go.Bar(
                x=monthly["Month"], y=monthly["Income"], name="Income",
                marker_color="#8CCFE5"
            ))
            fig.add_trace(go.Bar(
                x=monthly["Month"], y=monthly["Expenses"], name="Expenses",
                marker_color="#EBAFC4"
            ))
            fig.update_layout(
                barmode="group", title="Monthly income vs expenses",
                yaxis_title="Amount (₹)", bargap=0.28
            )
            show_chart(fig, 390)

    with right:
        with st.container(border=True):
            if not category.empty:
                fig = px.pie(
                    category, names="Category", values="Expense", hole=.62,
                    title="Expense distribution by category",
                    color_discrete_sequence=[
                        "#8CCFE5", "#EBAFC4", "#B7E0EF", "#F5C9D8",
                        "#73BBD4", "#D98EAB", "#A7D8E8", "#F0B9CC"
                    ],
                )
                fig.update_traces(
                    textposition="inside", textinfo="percent",
                    marker=dict(line=dict(color="#FFFFFF", width=2))
                )
                show_chart(fig, 390)

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            fig = px.line(
                monthly, x="Month", y="Expenses", markers=True,
                title="Monthly spending trend"
            )
            fig.update_traces(
                line_color="#6DBDD8", line_width=3, marker_size=8,
                fill="tozeroy", fillcolor="rgba(140,207,229,0.22)"
            )
            show_chart(fig, 365)

    with right:
        with st.container(border=True):
            if not budget_filtered.empty:
                budget_plot = budget_filtered.groupby(
                    "Category", as_index=False
                ).agg(
                    Planned=("Planned_Budget", "sum"),
                    Actual=("Expense", "sum")
                )
                budget_long = budget_plot.melt(
                    id_vars="Category", var_name="Measure", value_name="Amount"
                )
                # Horizontal grouped bars keep long category names readable.
                # Put the legend above the plot so it never collides with axis labels.
                fig = px.bar(
                    budget_long, y="Category", x="Amount", color="Measure",
                    orientation="h", barmode="group",
                    title="Planned budget vs actual expenses",
                    color_discrete_map={
                        "Planned": "#8CCFE5", "Actual": "#EBAFC4"
                    },
                    category_orders={
                        "Category": budget_plot.sort_values(
                            "Actual", ascending=True
                        )["Category"].tolist()
                    }
                )
                fig.update_layout(
                    xaxis_title="Amount (₹)",
                    yaxis_title=None,
                    legend_title_text=None,
                    bargap=0.28,
                    bargroupgap=0.12,
                )
                show_chart(fig, 430, legend="top")
            else:
                st.info("No budget records for the selected period and categories.")

    left, right = st.columns(2, gap="large")
    with left:
        with st.container(border=True):
            if not monthly_cat.empty:
                fig = px.area(
                    monthly_cat, x="Month", y="Expense", color="Category",
                    title="Category spending over time",
                    color_discrete_sequence=[
                        "#8CCFE5", "#EBAFC4", "#B7E0EF", "#F5C9D8",
                        "#73BBD4", "#D98EAB", "#A7D8E8", "#F0B9CC",
                        "#9BD6E8", "#E6A0BA"
                    ]
                )
                fig.update_traces(line=dict(width=1.5))
                show_chart(fig, 455, legend="right")
            else:
                st.info("No expense transactions available for this chart.")

    with right:
        with st.container(border=True):
            payment = (
                expense_rows.groupby("Payment_Method", as_index=False)["Expense"]
                .sum().sort_values("Expense")
            )
            if not payment.empty:
                fig = px.bar(
                    payment, x="Expense", y="Payment_Method", orientation="h",
                    title="Spending by payment method",
                    color="Expense",
                    color_continuous_scale=["#DDF2F8", "#78C5DF"]
                )
                fig.update_layout(coloraxis_showscale=False, xaxis_title="Amount (₹)")
                show_chart(fig, 365)
            else:
                st.info("No payment-method expense data available.")

    # -----------------------------------------------------
    # BUDGET HEALTH
    # -----------------------------------------------------
    st.markdown('<div class="section-title">Budget health & recurring commitments</div>', unsafe_allow_html=True)

    if not budget_filtered.empty:
        budget_filtered["Deviation"] = (
            budget_filtered["Expense"] - budget_filtered["Planned_Budget"]
        )
        budget_filtered["Used_Percent"] = budget_filtered.apply(
            lambda row: row["Expense"] / row["Planned_Budget"] * 100
            if row["Planned_Budget"] > 0 else 0,
            axis=1,
        )
        over_budget = budget_filtered[budget_filtered["Deviation"] > 0]

        b1, b2, b3 = st.columns(3)
        b1.metric("Budgeted category-months", len(budget_filtered))
        b2.metric("Over-budget category-months", len(over_budget))
        total_deviation = float(budget_filtered["Deviation"].sum())
        b3.metric(
            "Net budget deviation",
            money(abs(total_deviation)),
            delta="Over budget" if total_deviation > 0 else (
                "Under budget" if total_deviation < 0 else "On budget"
            ),
            delta_color="inverse" if total_deviation > 0 else "normal",
        )

        budget_display = budget_filtered[
            ["Month", "Category", "Planned_Budget", "Expense", "Deviation", "Used_Percent"]
        ].rename(columns={
            "Expense": "Actual Expense",
            "Used_Percent": "Budget Used (%)",
            "Deviation": "Difference (Actual - Planned)",
        })
        st.dataframe(
            budget_display, use_container_width=True, hide_index=True
        )
    else:
        st.caption("Budget comparison is unavailable for this filtered period.")

    # -----------------------------------------------------
    # POTENTIAL RECURRING EXPENSES
    # -----------------------------------------------------
    recurring = expense_rows.copy()
    recurring["Description_Key"] = (
        recurring["Description"].fillna("").str.strip().str.lower()
    )
    recurring = recurring[recurring["Description_Key"] != ""]

    recurring_summary = recurring.groupby(
        ["Category", "Description_Key"], as_index=False
    ).agg(
        Months_Appeared=("Month", "nunique"),
        Transactions=("Transaction_ID", "count"),
        Total_Spent=("Expense", "sum"),
        Average_Expense=("Expense", "mean"),
    )
    recurring_summary = recurring_summary[
        recurring_summary["Months_Appeared"] >= 3
    ].sort_values(
        ["Months_Appeared", "Total_Spent"], ascending=False
    )

    if not recurring_summary.empty:
        st.caption(
            "Potential recurring expenses are descriptions appearing in at least "
            "three different months. This is an indicator, not proof of a subscription."
        )
        st.dataframe(
            recurring_summary.rename(columns={
                "Description_Key": "Description",
                "Months_Appeared": "Months appeared",
                "Total_Spent": "Total spent",
                "Average_Expense": "Average transaction",
            }),
            use_container_width=True, hide_index=True
        )
    else:
        st.info("No potential recurring expense candidates found in this date range.")

    # -----------------------------------------------------
    # DETAIL TABS
    # -----------------------------------------------------
    tab1, tab2, tab3 = st.tabs([
        "Transactions", "Category insights", "Add transaction"
    ])

    with tab1:
        show = filtered.sort_values("Date", ascending=False)[
            ["Date", "Description", "Category", "Income", "Expense", "Payment_Method"]
        ].copy()
        show["Date"] = show["Date"].dt.strftime("%d %b %Y")
        st.dataframe(show, use_container_width=True, hide_index=True)
        st.download_button(
            "Download filtered transactions (CSV)",
            filtered.to_csv(index=False).encode("utf-8-sig"),
            file_name="filtered_transactions.csv",
            mime="text/csv",
        )

    with tab2:
        if not category.empty:
            category_table = category.copy()
            category_table["Share (%)"] = (
                category_table["Expense"] / category_table["Expense"].sum() * 100
            ).round(2)
            st.dataframe(
                category_table.rename(columns={"Expense": "Total expense"}),
                use_container_width=True, hide_index=True
            )
            st.download_button(
                "Download category analysis (CSV)",
                category_table.to_csv(index=False).encode("utf-8-sig"),
                file_name="category_analysis.csv",
                mime="text/csv",
            )

    with tab3:
        add_transaction(categories)

st.caption(
    "Personal Expense Tracker • Python + SQLite + Streamlit + Plotly "
    "| Descriptive analysis only."
)
