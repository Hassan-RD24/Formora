import plotly.express as px
import streamlit as st


def daily_sets(rows):
    """إجمالي المجموعات في كل يوم تمرين"""
    days = {}
    for r in rows:
        days[r["done_on"]] = days.get(r["done_on"], 0) + r["sets"]
    return dict(sorted(days.items()))


def show_progress(client, t):
    ar = st.session_state.get("lang") == "ar"
    say = lambda a, e: a if ar else e

    def line(rows, field, title):
        points = [r for r in rows if r.get(field) is not None]
        if points:
            fig = px.line(x=[r["measured_on"] for r in points],
                          y=[float(r[field]) for r in points],
                          title=title, markers=True, labels={"x": "", "y": ""})
            fig.update_xaxes(type="date", tickformat="%Y-%m-%d")
            st.plotly_chart(fig)

    reports = (client.table("inbody_reports").select("*")
               .order("measured_on").execute().data)
    if reports:
        line(reports, "weight_kg", t["weight"])
        line(reports, "fat_percent", t["fat"])
        line(reports, "muscle_kg", t["muscle"])
        if len(reports) == 1:
            st.info(say("ضيف قياس تاني بتاريخ مختلف عشان يظهر التطور",
                        "Add another measurement on a different date to see a trend"))
    else:
        st.info(say("لسه ما فيش قياسات InBody", "No InBody measurements yet"))

    logs = client.table("workout_logs").select("done_on,sets").execute().data
    if logs:
        days = daily_sets(logs)
        fig = px.bar(x=list(days), y=list(days.values()),
                     title=say("المجموعات في كل يوم تمرين", "Sets per training day"),
                     labels={"x": "", "y": ""})
        fig.update_xaxes(type="category")
        st.plotly_chart(fig)
    else:
        st.info(say("لسه ما سجلتش تمارين", "No workouts logged yet"))