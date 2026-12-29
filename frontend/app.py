import os

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

from translations import TEXT
from profile import show_profile
from inbody import show_inbody
from nutrition import show_nutrition

load_dotenv()

lang = st.sidebar.radio(
    "Language / اللغة",
    ["ar", "en"],
    format_func=lambda x: "العربية" if x == "ar" else "English",
    key="lang",
)
t = TEXT[lang]

if lang == "ar":
    st.markdown(
        """<style>
        .stMain, [data-testid="stSidebarContent"] {direction: rtl; text-align: right;}
        input {direction: ltr;}
        </style>""",
        unsafe_allow_html=True,
    )

st.title("Formora")

if "client" not in st.session_state:
    st.session_state.client = create_client(
        os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"]
    )
client = st.session_state.client

if "user_id" not in st.session_state:
    email = st.text_input(t["email"], key="email")
    password = st.text_input(t["password"], type="password", key="password")
    login = st.button(t["login"])
    signup = st.button(t["signup"])

    if login or signup:
        try:
            data = {"email": email.strip(), "password": password}
            if signup:
                res = client.auth.sign_up(data)
            else:
                res = client.auth.sign_in_with_password(data)

            if res.session is None:
                st.warning(t["confirm"])
            else:
                st.session_state.user_id = res.user.id
                st.rerun()
        except Exception as e:
            print(e)
            st.error(t["auth_error"])
else:
    page = st.sidebar.radio(
        t["page"], ["profile", "inbody", "nutrition"],
        format_func=lambda x: t[x], key="page"
    )
    if page == "profile":
        show_profile(client, st.session_state.user_id, t)
    elif page == "inbody":
        show_inbody(client, t)
    else:
        show_nutrition(client, t)

    if st.button(t["logout"]):
        client.auth.sign_out()
        for k in list(st.session_state.keys()):
            if k != "lang":
                del st.session_state[k]
        st.rerun()