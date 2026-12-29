"""
app.py
------
Streamlit web app: upload a CSV/Excel file, and the pipeline
automatically detects column types and cleans the data — no config
file, no setup. Shows a before/after report and lets you download
the cleaned file or push it straight into a database.

Run with:
    streamlit run app.py
"""

import io
import os

import pandas as pd
import streamlit as st

from src.auto_clean import auto_clean
from src.load import load_to_database

st.set_page_config(page_title="Automated Data Cleaning Pipeline", page_icon="🧹", layout="wide")

st.title("🧹 Automated Data Cleaning Pipeline")
st.caption(
    "Upload a messy CSV or Excel file. The pipeline automatically detects each "
    "column's type, fixes missing values, removes duplicates, and gives you a "
    "clean file back — no configuration needed."
)

uploaded_file = st.file_uploader("Upload a CSV or Excel file", type=["csv", "xlsx", "xls"])

if uploaded_file is not None:
    # --- Load raw file ---
    file_ext = os.path.splitext(uploaded_file.name)[1].lower()
    try:
        if file_ext == ".csv":
            raw_df = pd.read_csv(uploaded_file)
        else:
            raw_df = pd.read_excel(uploaded_file)
    except Exception as e:
        st.error(f"Couldn't read that file: {e}")
        st.stop()

    st.subheader("1. Raw data preview")
    st.dataframe(raw_df.head(10), use_container_width=True)

    col1, col2, col3 = st.columns(3)
    col1.metric("Rows", f"{len(raw_df):,}")
    col2.metric("Columns", raw_df.shape[1])
    col3.metric("Missing values", f"{int(raw_df.isnull().sum().sum()):,}")

    st.divider()

    # --- Clean automatically ---
    with st.spinner("Cleaning data..."):
        cleaned_df, report = auto_clean(raw_df)

    st.subheader("2. Cleaning report")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows before", report["rows_before"])
    c2.metric("Rows after", report["rows_after"], delta=report["rows_after"] - report["rows_before"])
    c3.metric("Duplicates removed", report["duplicates_removed"])
    c4.metric(
        "Missing values fixed",
        sum(report["missing_values_filled"].values()) if report["missing_values_filled"] else 0,
    )

    with st.expander("See detected column types"):
        for col, kind in report["column_types_detected"].items():
            st.write(f"**{col}** → detected as `{kind}`")

    with st.expander("See every fix applied", expanded=True):
        if report["actions"]:
            for action in report["actions"]:
                st.write(f"✅ {action}")
        else:
            st.write("No issues found — data was already clean.")

    st.divider()

    st.subheader("3. Cleaned data preview")
    st.dataframe(cleaned_df.head(10), use_container_width=True)

    st.divider()

    st.subheader("4. Export")
    col_a, col_b = st.columns(2)

    with col_a:
        csv_buffer = io.StringIO()
        cleaned_df.to_csv(csv_buffer, index=False)
        st.download_button(
            "⬇️ Download cleaned CSV",
            data=csv_buffer.getvalue(),
            file_name=f"cleaned_{os.path.splitext(uploaded_file.name)[0]}.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col_b:
        table_name = st.text_input("Table name for database", value="cleaned_data")
        if st.button("💾 Save to database (SQLite by default)", use_container_width=True):
            n_rows = load_to_database(cleaned_df, table_name)
            st.success(f"Saved {n_rows} rows to table '{table_name}'")
            if not os.environ.get("DATABASE_URL"):
                st.info("Using local SQLite (data/pipeline.db). Set DATABASE_URL env var to use PostgreSQL instead.")

else:
    st.info("👆 Upload a file to get started. Don't have one? Run `python generate_sample_data.py` first "
            "to create `data/raw_sales.csv`, then upload that.")
