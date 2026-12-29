import os

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

from translations import TEXT
from profile import show_profile
from inbody import show_inbody
from nutrition import show_nutrition
from workout import show_workout
from progress import show_progress
from coach import show_coach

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
    extra = {"workout": "التمرين", "progress": "المتابعة", "coach": "المدرب"} if lang == "ar" else {"workout": "Workout", "progress": "Progress", "coach": "Coach"}
    page = st.sidebar.radio(
        t["page"], ["profile", "inbody", "nutrition", "workout", "progress", "coach"],
        format_func=lambda x: extra.get(x) or t[x], key="page"
    )
    if page == "profile":
        show_profile(client, st.session_state.user_id, t)
    elif page == "inbody":
        show_inbody(client, t)
    elif page == "nutrition":
        show_nutrition(client, t)
    elif page == "coach":
        show_coach(client, t)
    elif page == "progress":
        show_progress(client, t)
    else:
        rows = client.table("profiles").select("health_notes").execute().data
        show_workout(client, rows[0] if rows else {}, t)

    if st.button(t["logout"]):
        client.auth.sign_out()
        for k in list(st.session_state.keys()):
            if k != "lang":
                del st.session_state[k]
        st.rerun()