from datetime import date

import streamlit as st

from ocr import FIELDS, read_report


def show_inbody(client, t):
    method = st.radio(
        t["method"], ["manual", "file"], format_func=lambda x: t[x], horizontal=True
    )

    if method == "file":
        file = st.file_uploader(t["upload"], type=["pdf", "png", "jpg", "jpeg"])
        if file and st.button(t["read"]):
            try:
                values, raw = read_report(file.getvalue(), file.name)
                for key in FIELDS:
                    st.session_state[key] = values.get(key)
                st.info(t["review"])
                with st.expander("OCR"):
                    st.text(raw)
            except Exception as e:
                print(e)
                st.error(t["read_error"])

    a, b = st.columns(2)
    measured = a.date_input(t["measured"], max_value=date.today(), key="ib_date")
    weight = b.number_input(t["weight"], 30.0, 300.0, value=None, key="ib_weight")
    muscle = a.number_input(t["muscle"], 10.0, 80.0, value=None, key="ib_muscle")
    fat = b.number_input(t["fat"], 3.0, 70.0, value=None, key="ib_fat")
    visceral = a.number_input(t["visceral"], 1, 30, value=None, key="ib_visceral")
    bmr = b.number_input(t["bmr"], 500, 5000, value=None, key="ib_bmr")
    if st.button(t["save"], key="ib_save"):
        if weight is None:
            st.warning(t["required"])
        else:
            try:
                client.table("inbody_reports").insert({
                    "measured_on": measured.isoformat(),
                    "weight_kg": weight,
                    "muscle_kg": muscle,
                    "fat_percent": fat,
                    "visceral_level": visceral,
                    "bmr_kcal": bmr,
                }).execute()
                st.success(t["saved"])
            except Exception as e:
                print(e)
                st.error(t["save_error"])

    rows = (client.table("inbody_reports").select("*")
            .order("measured_on", desc=True).execute().data)
    if rows:
        columns = {
            "measured_on": "measured", "weight_kg": "weight",
            "muscle_kg": "muscle", "fat_percent": "fat",
            "visceral_level": "visceral", "bmr_kcal": "bmr",
        }
        st.dataframe([{t[v]: r[k] for k, v in columns.items()} for r in rows])