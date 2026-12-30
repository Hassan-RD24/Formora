from datetime import date

import streamlit as st


def show_profile(client, user_id, t):
    rows = client.table("profiles").select("*").execute().data
    p = rows[0] if rows else {}

    def choose(column, field, options):
        saved = p.get(field)
        return column.selectbox(
            t[field], options,
            index=options.index(saved) if saved in options else None,
            format_func=lambda x: t[x], placeholder="—", key=field,
        )

    def number(column, field, label, low, high):
        saved = p.get(field)
        return column.number_input(
            t[label], low, high,
            value=float(saved) if saved else None, key=field,
        )

    # أول نسخة لسن 18 سنة فأكتر
    today = date.today()
    latest = today.replace(year=today.year - 18, day=min(today.day, 28))
    saved_birth = p.get("birth_date")

    with st.form("profile_form"):
        a, b = st.columns(2)
        name = a.text_input(t["name"], value=p.get("full_name") or "", key="name")
        birth = b.date_input(
            t["birth"],
            value=date.fromisoformat(saved_birth) if saved_birth else None,
            min_value=date(1930, 1, 1), max_value=latest, key="birth",
        )
        sex = choose(a, "sex", ["male", "female"])
        height = number(b, "height_cm", "height", 100.0, 250.0)
        weight = number(a, "weight_kg", "weight", 30.0, 300.0)
        goal = choose(b, "goal", ["lose", "maintain", "gain"])
        activity = choose(a, "activity", ["sedentary", "light", "moderate", "active"])
        allergies = st.text_area(t["allergies"], value=p.get("allergies") or "", key="allergies")
        health = st.text_area(t["health"], value=p.get("health_notes") or "", key="health")
        submitted = st.form_submit_button(t["save"], type="primary")

    if submitted:
        try:
            client.table("profiles").upsert({
                "id": user_id, "full_name": name,
                "birth_date": birth.isoformat() if birth else None,
                "sex": sex, "height_cm": height, "weight_kg": weight,
                "goal": goal, "activity": activity,
                "allergies": allergies, "health_notes": health,
            }).execute()
            st.success(t["saved"])
        except Exception as e:
            print(e)
            st.error(t["save_error"])