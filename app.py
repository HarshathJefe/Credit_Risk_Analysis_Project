"""
 Streamlit dashboard - Credit Risk Analysis & Loan Repayment Behaviour
Run:  streamlit run app.py

Files needed in the same folder: app.py, sql_queries.py
MySQL must be running with the table `loan_data` loaded (Step 3).
"""
import os

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

from sql_queries import QUERIES

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "root"
DB_NAME = "credit_risk_db"
TABLE = "loan_data"

BAND_ORDER = ["Low (<=50K)", "Medium (50K-150K)", "High (150K-500K)", "Very High (>500K)"]
DAY_ORDER = ["MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY", "SATURDAY", "SUNDAY"]

SEGMENT_DIMENSIONS = {
    "Contract type": "NAME_CONTRACT_TYPE",
    "Client type": "NAME_CLIENT_TYPE",
    "Product portfolio": "NAME_PORTFOLIO",
    "Credit amount band": "CREDIT_AMOUNT_BAND",
    "Cash loan purpose": "NAME_CASH_LOAN_PURPOSE",
    "Seller industry": "NAME_SELLER_INDUSTRY",
    "Payment type": "NAME_PAYMENT_TYPE",
    "Sales channel": "CHANNEL_TYPE",
}

st.set_page_config(page_title="Credit Risk Dashboard", page_icon="💳", layout="wide")


# ----------------------------------------------------------------------
# DATABASE
# ----------------------------------------------------------------------
@st.cache_resource(show_spinner=False)
def get_engine(user, password, host, port, database):
    url = URL.create("mysql+pymysql", username=user, password=password,
                     host=host, port=port, database=database)
    return create_engine(url, pool_pre_ping=True)


@st.cache_data(show_spinner="Loading data from MySQL...", ttl=600)
def load_data(_engine):
    """Reads the whole loan_data table from MySQL using SQL."""
    data = pd.read_sql(text(f"SELECT * FROM {TABLE}"), _engine)
    numeric_cols = ["AMT_ANNUITY", "AMT_APPLICATION", "AMT_CREDIT", "AMT_DOWN_PAYMENT",
                    "AMT_GOODS_PRICE", "AMT_APPLICATION_CAPPED", "AMT_CREDIT_CAPPED",
                    "AMT_ANNUITY_CAPPED", "DECISION_YEARS_AGO", "CREDIT_TO_APPLICATION_RATIO",
                    "RATE_DOWN_PAYMENT"]
    for c in numeric_cols:
        data[c] = pd.to_numeric(data[c], errors="coerce")
    return data


@st.cache_data(show_spinner="Running query...", ttl=600)
def run_sql(_engine, sql):
    return pd.read_sql(text(sql), _engine)


# ----------------------------------------------------------------------
# CONNECT
# ----------------------------------------------------------------------
st.sidebar.title("Credit Risk Dashboard")
password = os.getenv("MYSQL_PASSWORD") or st.sidebar.text_input("MySQL password", type="password")

if not password:
    st.title("Credit Risk Analysis & Loan Repayment Behaviour")
    st.info("Enter your MySQL password in the sidebar to connect to the database.")
    st.stop()

try:
    engine = get_engine(DB_USER, password, DB_HOST, DB_PORT, DB_NAME)
    df_all = load_data(engine)
except Exception as exc:
    st.error(f"Could not load data from MySQL: {exc}")
    st.stop()


# ----------------------------------------------------------------------
# SIDEBAR FILTERS
# ----------------------------------------------------------------------
st.sidebar.header("Filters")


def multi_filter(label, column, order=None):
    options = df_all[column].dropna().unique().tolist()
    options = [o for o in order if o in options] if order else sorted(options)
    return st.sidebar.multiselect(label, options, default=options)


f_contract = multi_filter("Contract type", "NAME_CONTRACT_TYPE")
f_client = multi_filter("Client type", "NAME_CLIENT_TYPE")
f_status = multi_filter("Contract status", "NAME_CONTRACT_STATUS")
f_band = multi_filter("Credit amount band", "CREDIT_AMOUNT_BAND", order=BAND_ORDER)
f_portfolio = multi_filter("Product portfolio", "NAME_PORTFOLIO")
f_purpose = multi_filter("Cash loan purpose", "NAME_CASH_LOAN_PURPOSE")

df = df_all[
    df_all["NAME_CONTRACT_TYPE"].isin(f_contract)
    & df_all["NAME_CLIENT_TYPE"].isin(f_client)
    & df_all["NAME_CONTRACT_STATUS"].isin(f_status)
    & df_all["CREDIT_AMOUNT_BAND"].isin(f_band)
    & df_all["NAME_PORTFOLIO"].isin(f_portfolio)
    & df_all["NAME_CASH_LOAN_PURPOSE"].isin(f_purpose)
]

st.sidebar.caption(f"Showing {len(df):,} of {len(df_all):,} applications")
st.sidebar.caption("Note: the dataset has no income, age, education or occupation columns, "
                   "so filters use the loan and application fields.")

page = st.sidebar.radio(
    "Page",
    ["Overview", "Repayment Difficulty & Risk Indicators", "High-Risk Segments",
     "Loan Amount Patterns", "Previous Loan Outcomes", "SQL Query Runner"],
)


# ----------------------------------------------------------------------
# HELPERS
# ----------------------------------------------------------------------
def group_risk(data, cols, min_count=1):
    """Applications, refusal rate, approval rate and averages for any grouping."""
    t = (data.groupby(cols)
             .agg(applications=("IS_REFUSED", "size"),
                  refusal_rate=("IS_REFUSED", lambda s: s.mean() * 100),
                  approval_rate=("IS_APPROVED", lambda s: s.mean() * 100),
                  avg_credit=("AMT_CREDIT", "mean"),
                  avg_annuity=("AMT_ANNUITY", "mean"),
                  avg_installments=("CNT_PAYMENT", "mean"))
             .reset_index())
    t = t[t["applications"] >= min_count].sort_values("refusal_rate", ascending=False)
    return t.round(1)


def refusal_bar(data, column, title, min_count=50):
    t = group_risk(data, column, min_count)
    if t.empty:
        st.info(f"Not enough data for: {title}")
        return
    fig = px.bar(t, x=column, y="refusal_rate", color="refusal_rate",
                 color_continuous_scale="Reds", hover_data=["applications", "approval_rate"],
                 title=title, labels={"refusal_rate": "Refusal rate (%)"})
    st.plotly_chart(fig)


# Stop early if the filters remove everything
if df.empty:
    st.title("Credit Risk Analysis & Loan Repayment Behaviour")
    st.warning("No applications match the current filters. Select at least one option in every filter.")
    st.stop()

overall_refusal = df["IS_REFUSED"].mean() * 100
overall_approval = df["IS_APPROVED"].mean() * 100


# ----------------------------------------------------------------------
# PAGE 1: OVERVIEW
# ----------------------------------------------------------------------
if page == "Overview":
    st.title("Credit Risk Analysis & Loan Repayment Behaviour")
    st.caption("Overall loan applicant statistics and key KPIs (based on the current filters).")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total applications", f"{len(df):,}")
    c2.metric("Unique customers", f"{df['SK_ID_CURR'].nunique():,}")
    c3.metric("Approval rate", f"{overall_approval:.1f}%")
    c4.metric("Refusal rate", f"{overall_refusal:.1f}%")

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Total credit amount", f"{df['AMT_CREDIT'].sum() / 1e9:,.2f} B")
    c6.metric("Average credit (credit > 0)", f"{df.loc[df['AMT_CREDIT'] > 0, 'AMT_CREDIT'].mean():,.0f}")
    c7.metric("Average annuity", f"{df['AMT_ANNUITY'].mean():,.0f}")
    c8.metric("Average installments", f"{df['CNT_PAYMENT'].mean():.1f}")

    left, right = st.columns(2)
    with left:
        status_counts = df["NAME_CONTRACT_STATUS"].value_counts().reset_index()
        status_counts.columns = ["status", "applications"]
        st.plotly_chart(px.pie(status_counts, names="status", values="applications", hole=0.45,
                               title="Application outcomes"))
    with right:
        ct = df["NAME_CONTRACT_TYPE"].value_counts().reset_index()
        ct.columns = ["contract_type", "applications"]
        st.plotly_chart(px.bar(ct, x="contract_type", y="applications", color="contract_type",
                               title="Applications by contract type"))

    left, right = st.columns(2)
    with left:
        st.plotly_chart(px.histogram(df, x="DECISION_YEARS_AGO", nbins=16, color="NAME_CONTRACT_STATUS",
                                     title="When decisions were made (years ago)"))
    with right:
        wk = df["WEEKDAY_APPR_PROCESS_START"].value_counts().reindex(DAY_ORDER).reset_index()
        wk.columns = ["weekday", "applications"]
        st.plotly_chart(px.bar(wk, x="weekday", y="applications", title="Applications by weekday"))


# ----------------------------------------------------------------------
# PAGE 2: REPAYMENT DIFFICULTY & RISK INDICATORS
# ----------------------------------------------------------------------
elif page == "Repayment Difficulty & Risk Indicators":
    st.title("Repayment Difficulty & Credit Risk Indicators")
    st.caption("The dataset has previous loan applications and no default flag, so the refusal rate "
               "is used as the main credit risk indicator.")

    c1, c2, c3 = st.columns(3)
    c1.metric("Refusal rate", f"{overall_refusal:.1f}%")
    c2.metric("Refused applications", f"{int(df['IS_REFUSED'].sum()):,}")
    big = df[df["AMT_CREDIT"] > 500000]
    c3.metric("Refusal rate for credit above 500K",
              f"{big['IS_REFUSED'].mean() * 100:.1f}%" if len(big) else "n/a")

    left, right = st.columns(2)
    with left:
        refusal_bar(df, "NAME_CONTRACT_TYPE", "Refusal rate by contract type", min_count=50)
    with right:
        refusal_bar(df, "NAME_CLIENT_TYPE", "Refusal rate by client type", min_count=50)

    left, right = st.columns(2)
    with left:
        refusal_bar(df, "NAME_PORTFOLIO", "Refusal rate by product portfolio", min_count=50)
    with right:
        refused = df[df["IS_REFUSED"] == 1]
        if refused.empty:
            st.info("No refused applications in the current selection.")
        else:
            reasons = refused["CODE_REJECT_REASON"].value_counts(normalize=True).mul(100).round(1).reset_index()
            reasons.columns = ["reject_reason", "share_of_refusals"]
            st.plotly_chart(px.bar(reasons, x="reject_reason", y="share_of_refusals",
                                   title="Reject reasons (% of refused applications)"))

    st.subheader("Credit risk indicator summary")
    worst_type = group_risk(df, "NAME_CONTRACT_TYPE", 50)
    worst_band = group_risk(df, "CREDIT_AMOUNT_BAND", 50)
    indicators = [("Overall refusal rate", f"{overall_refusal:.1f}%")]
    if not worst_type.empty:
        r = worst_type.iloc[0]
        indicators.append(("Highest-risk contract type", f"{r['NAME_CONTRACT_TYPE']} ({r['refusal_rate']:.1f}% refused)"))
    if not worst_band.empty:
        r = worst_band.iloc[0]
        indicators.append(("Highest-risk credit band", f"{r['CREDIT_AMOUNT_BAND']} ({r['refusal_rate']:.1f}% refused)"))
    refused = df[df["IS_REFUSED"] == 1]
    if not refused.empty:
        top = refused["CODE_REJECT_REASON"].value_counts(normalize=True)
        indicators.append(("Most common reject reason", f"{top.index[0]} ({top.iloc[0] * 100:.1f}% of refusals)"))
    cash_rev_share = df["NAME_CONTRACT_TYPE"].isin(["Cash loans", "Revolving loans"]).mean() * 100
    indicators.append(("Share of cash + revolving loans", f"{cash_rev_share:.1f}%"))
    st.dataframe(pd.DataFrame(indicators, columns=["Indicator", "Value"]), hide_index=True)

    with st.expander("Correlation heatmap (numeric columns)"):
        corr_cols = ["AMT_APPLICATION", "AMT_CREDIT", "AMT_ANNUITY", "AMT_GOODS_PRICE", "AMT_DOWN_PAYMENT",
                     "CNT_PAYMENT", "DAYS_DECISION", "HOUR_APPR_PROCESS_START", "IS_APPROVED", "IS_REFUSED"]
        corr = df[corr_cols].corr().round(2)
        st.plotly_chart(px.imshow(corr, text_auto=True, color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                                  title="Correlation heatmap"))


# ----------------------------------------------------------------------
# PAGE 3: HIGH-RISK SEGMENTS
# ----------------------------------------------------------------------
elif page == "High-Risk Segments":
    st.title("High-Risk Customer Segments")
    tab_rank, tab_heat, tab_compare = st.tabs(["Segment ranking", "Risk heatmap", "Segment comparison"])

    with tab_rank:
        dims = st.multiselect("Build a segment from these fields", list(SEGMENT_DIMENSIONS.keys()),
                              default=["Contract type", "Client type"])
        c1, c2 = st.columns(2)
        min_apps = c1.slider("Minimum applications per segment", 20, 1000, 100, step=10)
        top_n = c2.slider("Number of segments to show", 5, 30, 10)

        if not dims:
            st.warning("Select at least one field.")
        else:
            cols = [SEGMENT_DIMENSIONS[d] for d in dims]
            seg = group_risk(df, cols, min_apps)
            if seg.empty:
                st.info("No segment has enough applications. Lower the minimum.")
            else:
                seg = seg.head(top_n).copy()
                seg["segment"] = seg[cols].astype(str).agg(" | ".join, axis=1)
                seg["vs_overall"] = (seg["refusal_rate"] - overall_refusal).round(1)
                fig = px.bar(seg.sort_values("refusal_rate"), x="refusal_rate", y="segment", orientation="h",
                             color="refusal_rate", color_continuous_scale="Reds",
                             hover_data=["applications"], title="Highest refusal-rate segments",
                             labels={"refusal_rate": "Refusal rate (%)"})
                st.plotly_chart(fig)
                st.dataframe(seg[["segment", "applications", "refusal_rate", "vs_overall",
                                  "approval_rate", "avg_credit"]], hide_index=True)
                st.caption(f"Overall refusal rate for the current filters: {overall_refusal:.1f}%. "
                           "'vs_overall' shows how many points a segment is above or below it.")

    with tab_heat:
        pivot = df.pivot_table(index="NAME_CONTRACT_TYPE", columns="CREDIT_AMOUNT_BAND",
                               values="IS_REFUSED", aggfunc="mean") * 100
        pivot = pivot[[b for b in BAND_ORDER if b in pivot.columns]].round(1)
        st.plotly_chart(px.imshow(pivot, text_auto=True, color_continuous_scale="Reds",
                                  title="Refusal rate (%): contract type vs credit amount band"))
        st.caption("Cells with very few applications can look extreme. Check the counts before drawing conclusions.")

    with tab_compare:
        dim_label = st.selectbox("Compare segments by", list(SEGMENT_DIMENSIONS.keys()))
        col = SEGMENT_DIMENSIONS[dim_label]
        comp = group_risk(df, col, 1).rename(columns={col: dim_label})
        st.dataframe(comp, hide_index=True)
        st.download_button("Download comparison as CSV", comp.to_csv(index=False).encode("utf-8"),
                           file_name="segment_comparison.csv", mime="text/csv")


# ----------------------------------------------------------------------
# PAGE 4: LOAN AMOUNT PATTERNS
# ----------------------------------------------------------------------
elif page == "Loan Amount Patterns":
    st.title("Loan Amount Patterns")
    st.caption("Income and employment are not in this dataset, so patterns are shown by loan amount, "
               "annuity and installments.")

    left, right = st.columns(2)
    with left:
        band = group_risk(df, "CREDIT_AMOUNT_BAND", 1)
        band["CREDIT_AMOUNT_BAND"] = pd.Categorical(band["CREDIT_AMOUNT_BAND"], categories=BAND_ORDER, ordered=True)
        band = band.sort_values("CREDIT_AMOUNT_BAND")
        st.plotly_chart(px.bar(band, x="CREDIT_AMOUNT_BAND", y="refusal_rate", text="refusal_rate",
                               hover_data=["applications"], title="Refusal rate by credit amount band",
                               labels={"refusal_rate": "Refusal rate (%)"}))
    with right:
        sub = df[df["NAME_CONTRACT_STATUS"].isin(["Approved", "Refused", "Canceled"])]
        st.plotly_chart(px.box(sub, x="NAME_CONTRACT_STATUS", y="AMT_APPLICATION_CAPPED",
                               color="NAME_CONTRACT_STATUS",
                               title="Application amount (capped) by status"))

    left, right = st.columns(2)
    with left:
        avg = df.groupby(["NAME_CONTRACT_TYPE", "NAME_CLIENT_TYPE"])["AMT_CREDIT"].mean().round(0).reset_index()
        st.plotly_chart(px.bar(avg, x="NAME_CONTRACT_TYPE", y="AMT_CREDIT", color="NAME_CLIENT_TYPE",
                               barmode="group", title="Average credit by contract type and client type"))
    with right:
        pay = df.groupby("NAME_PAYMENT_TYPE")["AMT_APPLICATION"].sum().reset_index()
        st.plotly_chart(px.bar(pay, x="NAME_PAYMENT_TYPE", y="AMT_APPLICATION",
                               title="Total application amount by payment type"))

    scatter_data = df[df["AMT_CREDIT"] > 0]
    scatter_data = scatter_data.sample(min(3000, len(scatter_data)), random_state=1)
    st.plotly_chart(px.scatter(scatter_data, x="AMT_CREDIT_CAPPED", y="AMT_ANNUITY_CAPPED",
                               color="NAME_CONTRACT_STATUS", opacity=0.5,
                               title="Credit amount vs annuity (random sample of up to 3,000 applications)"))


# ----------------------------------------------------------------------
# PAGE 5: PREVIOUS LOAN OUTCOMES
# ----------------------------------------------------------------------
elif page == "Previous Loan Outcomes":
    st.title("Previous Loan Application Outcomes")

    group_label = st.selectbox("Show outcome split by", ["Contract type", "Client type", "Product portfolio",
                                                         "Cash loan purpose", "Seller industry", "Payment type"])
    col = SEGMENT_DIMENSIONS[group_label]
    if col == "NAME_CASH_LOAN_PURPOSE":
        keep = df[col].value_counts().head(10).index
        plot_df = df[df[col].isin(keep)]
    else:
        plot_df = df
    st.plotly_chart(px.histogram(plot_df, x=col, color="NAME_CONTRACT_STATUS", barnorm="percent",
                                 title=f"Outcome share (%) by {group_label.lower()}"))

    tab_day, tab_hour = st.tabs(["By weekday", "By hour of day"])
    with tab_day:
        wk = group_risk(df, "WEEKDAY_APPR_PROCESS_START", 1)
        wk["WEEKDAY_APPR_PROCESS_START"] = pd.Categorical(wk["WEEKDAY_APPR_PROCESS_START"],
                                                          categories=DAY_ORDER, ordered=True)
        wk = wk.sort_values("WEEKDAY_APPR_PROCESS_START")
        st.plotly_chart(px.bar(wk, x="WEEKDAY_APPR_PROCESS_START", y="refusal_rate",
                               title="Refusal rate by weekday", labels={"refusal_rate": "Refusal rate (%)"}))
    with tab_hour:
        hr = group_risk(df, "HOUR_APPR_PROCESS_START", 30).sort_values("HOUR_APPR_PROCESS_START")
        st.plotly_chart(px.line(hr, x="HOUR_APPR_PROCESS_START", y="refusal_rate", markers=True,
                                title="Refusal rate by hour of day (hours with 30+ applications)"))

    st.subheader("Status counts")
    summary = pd.crosstab(df[col], df["NAME_CONTRACT_STATUS"]).reset_index()
    st.dataframe(summary, hide_index=True)


# ----------------------------------------------------------------------
# PAGE 6: SQL QUERY RUNNER
# ----------------------------------------------------------------------
else:
    st.title("SQL Query Runner")
    st.caption("Runs the 20 predefined queries directly on the MySQL table. These ignore the sidebar filters.")

    labels = [f"Q{q['id']}. {q['title']}" for q in QUERIES]
    choice = st.selectbox("Choose a query", labels)
    query = QUERIES[labels.index(choice)]
    st.caption(f"Category: {query['category']}")
    st.code(query["sql"], language="sql")

    if st.button("Run query", type="primary"):
        try:
            st.session_state["last_result"] = (query["id"], run_sql(engine, query["sql"]))
        except Exception as exc:
            st.error(f"Query failed: {exc}")

    saved = st.session_state.get("last_result")
    if saved and saved[0] == query["id"]:
        result = saved[1]
        st.success(f"{len(result):,} rows returned")
        st.dataframe(result.head(1000), hide_index=True)
        if len(result) > 1000:
            st.caption("Showing the first 1,000 rows. Use the download button for all rows.")
        st.download_button("Download result as CSV", result.to_csv(index=False).encode("utf-8"),
                           file_name=f"query_{query['id']}.csv", mime="text/csv")
        if (len(result.columns) == 2 and 1 < len(result) <= 20
                and pd.api.types.is_numeric_dtype(result.iloc[:, 1])):
            x_col, y_col = result.columns
            st.plotly_chart(px.bar(result, x=x_col, y=y_col, title=query["title"]))
