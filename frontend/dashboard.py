from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import plotly.express as px
import streamlit as st

from coach import build_plan_for
from meals import FOODS, apply_swaps, load_swaps, totals
from nutrition import calculate


def show_dashboard(client, user_id, t):
    ar = st.session_state.get("lang") == "ar"
    i = 0 if ar else 1
    say = lambda a, e: a if ar else e
    rows = client.table("profiles").select("*").execute().data
    p = rows[0] if rows else {}
    reports = (client.table("inbody_reports").select("measured_on,weight_kg")
               .order("measured_on").execute().data)
    weight = reports[-1]["weight_kg"] if reports else p.get("weight_kg")
    needed = ["sex", "birth_date", "height_cm", "activity", "goal"]
    if not weight or not all(p.get(k) for k in needed):
        st.warning(t["complete"])
        return

    today = datetime.now(ZoneInfo("Africa/Cairo")).date()
    born = date.fromisoformat(p["birth_date"])
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    target = calculate(p["sex"], age, float(p["height_cm"]), float(weight),
                       p["activity"], p["goal"])
    plan = apply_swaps(build_plan_for(p, weight, st.session_state.get("variant", 0)),
                       load_swaps(client), p.get("allergies") or "")

    logs = (client.table("daily_logs").select("*")
            .gte("day", (today - timedelta(days=29)).isoformat())
            .order("day").execute().data)
    log = next((r for r in logs if r["day"] == today.isoformat()), {})
    done = log.get("meals_done") or []
    eaten = totals([x for name, items in plan if name[1] in done for x in items])
    workouts = (client.table("workout_logs").select("done_on")
                .gte("done_on", (today - timedelta(days=6)).isoformat()).execute().data)

    st.subheader(say("أهلًا ", "Hi ") + (p.get("full_name") or ""))
    if p.get("health_notes"):
        st.warning(t["doctor"])
    a, b, c, d = st.columns(4)
    a.metric(say("سعرات النهارده", "Calories today"), f"{eaten[0]} / {target['calories']}")
    b.metric(say("بروتين (جم)", "Protein (g)"), f"{eaten[1]} / {target['protein']}")
    c.metric(say("مية (كوبايات)", "Water (cups)"), log.get("water_cups") or 0)
    d.metric(say("أيام تمرين (7 أيام)", "Training days (7)"),
             len({w["done_on"] for w in workouts}))
    st.progress(min(eaten[0] / target["calories"], 1.0))

    left, right = st.columns(2)
    with left, st.form("daily"):
        st.markdown(say("**متابعة النهارده**", "**Today's check-in**"))
        checked = []
        for name, items in plan:
            foods = ", ".join(f"{FOODS[f][i]} {g}" for f, g in items)
            if st.checkbox(name[i], value=name[1] in done, key=f"{today}_{name[1]}"):
                checked.append(name[1])
            st.caption(foods)
        water = st.number_input(say("المية", "Water"), 0, 20, int(log.get("water_cups") or 0))
        saved = log.get("weight_kg")
        new_weight = st.number_input(t["weight"], 30.0, 300.0,
                                     value=float(saved) if saved else None)
        if st.form_submit_button(t["save"]):
            try:
                client.table("daily_logs").upsert({
                    "user_id": user_id, "day": today.isoformat(), "meals_done": checked,
                    "water_cups": water, "weight_kg": new_weight}).execute()
                st.rerun()
            except Exception as e:
                print(e)
                st.error(t["save_error"])

    with right:
        points = {r["measured_on"]: float(r["weight_kg"]) for r in reports}
        points.update({r["day"]: float(r["weight_kg"]) for r in logs if r.get("weight_kg")})
        if points:
            days = sorted(points)
            fig = px.line(x=days, y=[points[k] for k in days], markers=True,
                          title=t["weight"], labels={"x": "", "y": ""})
            fig.update_traces(line_color="#9BE29B")
            fig.update_xaxes(type="date", tickformat="%m-%d")
            st.plotly_chart(fig)