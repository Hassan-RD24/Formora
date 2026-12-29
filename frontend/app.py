import httpx
import streamlit as st

st.title("Formora")
try:
    httpx.get("http://127.0.0.1:8000/health").raise_for_status()
    st.success("Backend is running")
except httpx.HTTPError:
    st.error("Backend is not running")