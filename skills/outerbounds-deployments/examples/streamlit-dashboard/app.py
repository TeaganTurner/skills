"""Small Streamlit dashboard for an Outerbounds Deployment (Browser auth).

Run locally: streamlit run app.py --server.address 0.0.0.0 --server.port 8501
"""
import numpy as np
import pandas as pd
import streamlit as st

st.title("My dashboard")

n = st.slider("Points", 10, 500, 100)
df = pd.DataFrame(np.random.randn(n, 2), columns=["a", "b"]).cumsum()
st.line_chart(df)
st.dataframe(df.tail(10))
