import os

import streamlit as st
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()
st.title("Formora")

if "client" not in st.session_state:
    st.session_state.client = create_client(
        os.environ["SUPABASE_URL"], os.environ["SUPABASE_KEY"]
    )
client = st.session_state.client

if "user_id" not in st.session_state:
    email = st.text_input("Email")
    password = st.text_input("Password", type="password")
    login = st.button("Log in")
    signup = st.button("Sign up")

    if login or signup:
        try:
            data = {"email": email.strip(), "password": password}
            if signup:
                res = client.auth.sign_up(data)
            else:
                res = client.auth.sign_in_with_password(data)

            if res.session is None:
                st.warning("لازم تأكد الإيميل قبل الدخول")
            else:
                st.session_state.user_id = res.user.id
                st.rerun()
        except Exception as e:
            st.error(str(e))
else:
    name = st.text_input("Full name")
    if st.button("Save") and name:
        client.table("profiles").upsert(
            {"id": st.session_state.user_id, "full_name": name}
        ).execute()

    st.write("البيانات اللي تقدر تشوفها:")
    st.write(client.table("profiles").select("full_name").execute().data)

    if st.button("Log out"):
        client.auth.sign_out()
        st.session_state.clear()
        st.rerun()