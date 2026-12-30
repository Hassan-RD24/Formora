import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;800&display=swap');

.stApp, h1, h2, h3, p, label, input, textarea, button {font-family: 'Cairo', sans-serif;}

[data-testid="stSidebar"] {background: #111116; border-inline-end: 1px solid #24242C;}
.brand {font-size: 2rem; font-weight: 800; text-align: center; color: #F4F4F6;}
.brand span {color: #9BE29B;}
.tagline {text-align: center; color: #A0A0AB; margin-bottom: 1.5rem;}

/* قائمة الصفحات */
.st-key-page, .st-key-page [role="radiogroup"] {width: 100%;}
.st-key-page [role="radiogroup"] label {
    width: 100%; padding: 10px 16px; margin-bottom: 6px; border-radius: 14px;}
.st-key-page [role="radiogroup"] label > div:first-child {display: none;}
.st-key-page [role="radiogroup"] label:hover {background: #1D1D25;}
.st-key-page [role="radiogroup"] label:has(input:checked) {background: #7A1232;}

/* الكروت */
[data-testid="stMetric"], [data-testid="stExpander"] {
    background: #17171D; border: 1px solid #2A2A33; border-radius: 18px;}
[data-testid="stMetric"] {padding: 16px;}
[data-testid="stMetricValue"] {color: #9BE29B;}
.stButton button {border-radius: 999px; padding-inline: 1.5rem;}

/* ترتيب العربي في الشات */
[data-testid="stChatMessage"] p {unicode-bidi: plaintext; text-align: start;}
"""

RTL = """
.stMain, [data-testid="stSidebarContent"] {direction: rtl; text-align: right;}
input {direction: ltr;}
[data-testid="stForm"] {
    background: #17171D; border: 1px solid #2A2A33;
    border-radius: 20px; padding: 24px;}
"""


def apply_style(lang):
    css = CSS + (RTL if lang == "ar" else "")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)