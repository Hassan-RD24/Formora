from datetime import date

import streamlit as st


def show_profile(client, user_id, t):
    rows = client.table("profiles").select("*").execute().data
    p = rows[0] if rows else {}

    def choose(field, options):
        saved = p.get(field)
        return st.selectbox(
            t[field], options,
            index=options.index(saved) if saved in options else None,
            format_func=lambda x: t[x], placeholder="—", key=field,
        )

    def number(field, label, low, high):
        saved = p.get(field)
        return st.number_input(
            t[label], low, high,
            value=float(saved) if saved else None, key=field,
        )

    name = st.text_input(t["name"], value=p.get("full_name") or "", key="name")

    # أول نسخة لسن 18 سنة فأكتر
    today = date.today()
    latest = today.replace(year=today.year - 18, day=min(today.day, 28))
    saved_birth = p.get("birth_date")
    birth = st.date_input(
        t["birth"],
        value=date.fromisoformat(saved_birth) if saved_birth else None,
        min_value=date(1930, 1, 1), max_value=latest, key="birth",
    )

    sex = choose("sex", ["male", "female"])
    height = number("height_cm", "height", 100.0, 250.0)
    weight = number("weight_kg", "weight", 30.0, 300.0)
    goal = choose("goal", ["lose", "maintain", "gain"])
    activity = choose("activity", ["sedentary", "light", "moderate", "active"])
    allergies = st.text_area(t["allergies"], value=p.get("allergies") or "", key="allergies")
    health = st.text_area(t["health"], value=p.get("health_notes") or "", key="health")

    if st.button(t["save"]):
        try:
            client.table("profiles").upsert({
                "id": user_id,
                "full_name": name,
                "birth_date": birth.isoformat() if birth else None,
                "sex": sex,
                "height_cm": height,
                "weight_kg": weight,
                "goal": goal,
                "activity": activity,
                "allergies": allergies,
                "health_notes": health,
            }).execute()
            st.success(t["saved"])
        except Exception as e:
            print(e)
            st.error(t["save_error"])