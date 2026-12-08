"""Small user interface; all intelligence stays behind the FastAPI service."""

from __future__ import annotations

import os

import pandas as pd
import requests
import streamlit as st


API_URL = os.getenv("EIP_API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Enterprise Intelligence Platform", layout="wide")
st.title("Enterprise Intelligence Platform")
st.caption("Ask grounded questions over investor documents and curated financial data.")

examples = [
    "What risks does Microsoft identify for its cloud business?",
    "Show revenue for the last five fiscal years.",
    "Why did revenue change in fiscal year 2025?",
]
selected = st.selectbox("Try an example", ["Write my own question"] + examples)
question = st.text_area("Question", value="" if selected == "Write my own question" else selected)

if st.button("Ask", type="primary", disabled=not question.strip()):
    try:
        response = requests.post(f"{API_URL}/ask", json={"question": question}, timeout=120)
        response.raise_for_status()
        answer = response.json()
    except requests.RequestException as error:
        st.error(f"Could not reach the API at {API_URL}. Start FastAPI first. Details: {error}")
    else:
        st.subheader("Answer")
        st.write(answer["text"])
        st.caption(f"Route selected: {answer['route']}")

        if answer.get("chart"):
            st.plotly_chart(answer["chart"], use_container_width=True)
        if answer.get("table"):
            st.dataframe(pd.DataFrame(answer["table"]), use_container_width=True)

        st.subheader("Sources")
        if answer.get("citations"):
            for index, citation in enumerate(answer["citations"], start=1):
                if citation.get("source_url"):
                    st.markdown(f"- **[Source {index}]** [{citation['label']}]({citation['source_url']})")
                else:
                    st.markdown(f"- **[Source {index}]** {citation['label']}")
        else:
            st.info("No source was found for this answer.")

        with st.expander("Developer details"):
            st.json(answer.get("debug", {}))
