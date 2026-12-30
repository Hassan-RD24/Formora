import os

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client
from dashboard import show_dashboard
from translations import TEXT
from profile import show_profile
from inbody import show_inbody
from nutrition import show_nutrition
from workout import show_workout
from progress import show_progress
from coach import show_coach
from styles import apply_style
from account import show_delete_account
st.set_page_config(page_title="Formora", page_icon="💪", layout="wide")

load_dotenv()

brand = st.sidebar.container()
nav = st.sidebar.container()
bottom = st.sidebar.container()

brand.markdown('<div class="brand">Form<span>ora</span></div>'
               '<div class="tagline">Dream it. Form it.</div>', unsafe_allow_html=True)
lang = bottom.radio(
    "Language / اللغة", ["ar", "en"],
    format_func=lambda x: "العربية" if x == "ar" else "English",
    key="lang", horizontal=True,
)
t = TEXT[lang]
apply_style(lang)

if "client" not in st.session_state:
    st.session_state.client = create_client(
        os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"]
    )
client = st.session_state.client

if "user_id" not in st.session_state:
    _, middle, _ = st.columns([1, 1.4, 1])
    with middle:
        st.markdown('<div class="brand">Form<span>ora</span></div>'
                    '<div class="tagline">Shape your better self.</div>',
                    unsafe_allow_html=True)
        with st.form("auth"):
            email = st.text_input(t["email"], key="email")
            password = st.text_input(t["password"], type="password", key="password")
            login = st.form_submit_button(t["login"], type="primary", width="stretch")
            signup = st.form_submit_button(t["signup"], width="stretch")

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
    extra = {"dashboard": "لوحة التحكم", "workout": "التمرين", "progress": "المتابعة", "coach": "المدرب"} if lang == "ar" else {"dashboard": "Dashboard", "workout": "Workout", "progress": "Progress", "coach": "Coach"}
    icons = {"dashboard": "home", "profile": "person", "inbody": "monitor_weight", "nutrition": "restaurant",
             "workout": "fitness_center", "progress": "bar_chart", "coach": "auto_awesome"}
    label = lambda x: extra.get(x) or t[x]
    page = nav.radio(
        t["page"], list(icons),
        format_func=lambda x: f":material/{icons[x]}: {label(x)}",
        key="page", label_visibility="collapsed",
    )
    st.header(label(page))
    if page == "dashboard":
        show_dashboard(client, st.session_state.user_id, t)
    elif page == "profile":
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

    if bottom.button(t["logout"]):
        client.auth.sign_out()
        for k in list(st.session_state.keys()):
            if k != "lang":
                del st.session_state[k]
        st.rerun()
    show_delete_account(client)