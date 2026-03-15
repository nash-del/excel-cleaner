import streamlit as st
import pandas as pd
import io
import os
from groq import Groq

st.set_page_config(page_title="Excel Data Cleaner", page_icon="📊", layout="wide")

st.title("📊 Excel Data Cleaner")
st.markdown("Upload a messy Excel or CSV file — get a clean file + AI summary report.")

with st.sidebar:
    st.header("Cleaning Options")
    remove_dupes = st.checkbox("Remove duplicates", value=True)
    trim_whitespace = st.checkbox("Trim whitespace", value=True)
    drop_empty_rows = st.checkbox("Drop fully empty rows", value=True)
    ai_report = st.checkbox("Generate AI report", value=True)
    st.markdown("---")
    st.caption("Built with Python + Streamlit")

uploaded_file = st.file_uploader("Upload your file", type=["xlsx", "xls", "csv"])

if uploaded_file:
    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    original_rows = len(df)

    st.subheader("Raw Data Preview")
    st.dataframe(df.head(10), use_container_width=True)

    if st.button("🧹 Clean & Analyze", type="primary"):
        with st.spinner("Cleaning data..."):

            df_clean = df.copy()

            if trim_whitespace:
                df_clean = df_clean.applymap(lambda x: x.strip() if isinstance(x, str) else x)

            if drop_empty_rows:
                df_clean = df_clean.dropna(how="all")

            dupes_removed = 0
            if remove_dupes:
                before = len(df_clean)
                df_clean = df_clean.drop_duplicates()
                dupes_removed = before - len(df_clean)

            blank_cells = df_clean.isna().sum().sum()
            clean_rows = len(df_clean)

        st.subheader("Cleaning Summary")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Original rows", original_rows)
        col2.metric("Clean rows", clean_rows, delta=f"-{original_rows - clean_rows}" if original_rows != clean_rows else "0")
        col3.metric("Duplicates removed", dupes_removed)
        col4.metric("Blank cells remaining", int(blank_cells))

        st.subheader("Cleaned Data Preview")
        st.dataframe(df_clean.head(10), use_container_width=True)

        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df_clean.to_excel(writer, index=False, sheet_name="Cleaned")
        buffer.seek(0)

        st.download_button(
            label="⬇️ Download Clean File (.xlsx)",
            data=buffer,
            file_name="cleaned_data.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

        if ai_report:
            st.subheader("AI Analysis Report")
            with st.spinner("Generating AI report..."):
                try:
                    client = Groq(api_key=st.secrets["GROQ_API_KEY"])
                    sample = df_clean.head(20).to_string(index=False)
                    prompt = f"""You are a data analyst. Analyze this dataset and give a professional report covering:
- Data quality assessment
- Key column descriptions
- Patterns or anomalies noticed
- Missing data concerns
- 2-3 actionable recommendations

Dataset info:
- Columns: {list(df_clean.columns)}
- Total rows: {clean_rows}
- Duplicates removed: {dupes_removed}
- Blank cells: {int(blank_cells)}
- Sample data:
{sample}

Keep it concise and use bullet points."""

                    response = client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=1024
                    )
                    report = response.choices[0].message.content
                    st.markdown(report)

                except Exception as e:
                    st.error(f"AI report unavailable: {e}")