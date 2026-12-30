from datetime import date

import streamlit as st
from meals import show_meals
ACTIVITY = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "active": 1.725}
GOAL = {"lose": 0.85, "maintain": 1.0, "gain": 1.10}


def calculate(sex, age, height, weight, activity, goal):
    bmr = 10 * weight + 6.25 * height - 5 * age + (5 if sex == "male" else -161)
    tdee = bmr * ACTIVITY[activity]
    minimum = 1500 if sex == "male" else 1200
    calories = round(max(tdee * GOAL[goal], minimum))
    protein = min(1.6 * weight, calories * 0.30 / 4)
    fat = calories * 0.25 / 9
    carbs = (calories - protein * 4 - fat * 9) / 4
    return {"bmr": round(bmr), "tdee": round(tdee), "calories": calories,
            "protein": round(protein), "carbs": round(carbs), "fat_g": round(fat)}


def show_nutrition(client, t):
    rows = client.table("profiles").select("*").execute().data
    p = rows[0] if rows else {}
    reports = (client.table("inbody_reports").select("weight_kg")
               .order("measured_on", desc=True).limit(1).execute().data)
    weight = reports[0]["weight_kg"] if reports else p.get("weight_kg")
    needed = ["sex", "birth_date", "height_cm", "activity", "goal"]
    if not weight or not all(p.get(k) for k in needed):
        st.warning(t["complete"])
        return

    born = date.fromisoformat(p["birth_date"])
    today = date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    r = calculate(p["sex"], age, float(p["height_cm"]), float(weight),
                  p["activity"], p["goal"])

    for column, key in zip(st.columns(4), ["calories", "protein", "carbs", "fat_g"]):
        column.metric(t[key], r[key])
    for column, key in zip(st.columns(2), ["bmr", "tdee"]):
        column.metric(t[key], r[key])
    st.caption(t["estimate"])
    if p.get("health_notes"):
        st.warning(t["doctor"])
    show_meals(p, r, t)
    