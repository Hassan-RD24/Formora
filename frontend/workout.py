from datetime import date

import streamlit as st

# الحركة: (عربي، إنجليزي) لكل نوع معدات
EXERCISES = {
    "squat": {"none": ("سكوات", "Bodyweight squat"), "dumbbells": ("سكوات بالدمبل", "Goblet squat"), "gym": ("ضغط رجل على الجهاز", "Leg press")},
    "hinge": {"none": ("جسر الحوض", "Glute bridge"), "dumbbells": ("رفعة رومانية بالدمبل", "Dumbbell Romanian deadlift"), "gym": ("رفعة رومانية بالبار", "Barbell Romanian deadlift")},
    "lunge": {"none": ("طعن خلفي", "Reverse lunge"), "dumbbells": ("طعن بالدمبل", "Dumbbell lunge"), "gym": ("ثني الرجل الخلفي", "Leg curl")},
    "push": {"none": ("ضغط", "Push-up"), "dumbbells": ("ضغط صدر بالدمبل", "Dumbbell bench press"), "gym": ("ضغط صدر على الجهاز", "Chest press machine")},
    "shoulder": {"none": ("ضغط بايك", "Pike push-up"), "dumbbells": ("ضغط كتف بالدمبل", "Dumbbell shoulder press"), "gym": ("ضغط كتف على الجهاز", "Shoulder press machine")},
    "pull": {"none": ("سوبرمان بسحب الكوع", "Superman pull"), "dumbbells": ("تجديف بالدمبل", "Dumbbell row"), "gym": ("سحب علوي", "Lat pulldown")},
    "core": {"none": ("بلانك (ثانية)", "Plank (seconds)"), "dumbbells": ("ديد باج", "Dead bug"), "gym": ("بلانك (ثانية)", "Plank (seconds)")},
}

DAYS = {
    "full": (("جسم كامل", "Full body"), ["squat", "push", "pull", "hinge", "core"]),
    "upper": (("الجزء العلوي", "Upper body"), ["push", "pull", "shoulder", "core"]),
    "lower": (("الجزء السفلي", "Lower body"), ["squat", "hinge", "lunge", "core"]),
}

SPLITS = {2: ["full", "full"], 3: ["full", "full", "full"], 4: ["upper", "lower", "upper", "lower"]}
LEVELS = {"beginner": (2, "10-12"), "intermediate": (3, "8-12")}


def build_workout(days, level, equipment):
    sets, reps = LEVELS[level]
    plan = []
    for day in SPLITS[days]:
        name, moves = DAYS[day]
        items = [(EXERCISES[m][equipment], sets, "20-40" if m == "core" else reps) for m in moves]
        plan.append((name, items))
    return plan


def show_workout(client, profile, t):
    i = 0 if st.session_state.get("lang") == "ar" else 1
    say = lambda ar, en: (ar, en)[i]

    if profile.get("health_notes"):
        st.warning(say("عندك قيود صحية، خد موافقة دكتور قبل التمرين",
                       "You listed health limits, get a doctor's OK before training"))
    levels = {"beginner": ("مبتدئ", "Beginner"), "intermediate": ("متوسط", "Intermediate")}
    gear = {"none": ("من غير معدات", "No equipment"), "dumbbells": ("دمبل", "Dumbbells"), "gym": ("جيم", "Gym")}
    a, b, c = st.columns(3)
    days = a.selectbox(say("أيام التمرين في الأسبوع", "Days per week"), [2, 3, 4], index=1)
    level = b.selectbox(say("المستوى", "Level"), list(levels), format_func=lambda x: levels[x][i])
    equipment = c.selectbox(say("المعدات", "Equipment"), list(gear), format_func=lambda x: gear[x][i])

    names = []
    cards = st.columns(2)
    for number, (title, items) in enumerate(build_workout(days, level, equipment)):
        with cards[number % 2].container(border=True):
            st.markdown(f"**{say('يوم', 'Day')} {number + 1}: {title[i]}**")
            for move, sets, reps in items:
                st.write(f"- {move[i]}: {sets} × {reps}")
                if move[i] not in names:
                    names.append(move[i])
    st.caption(say("ابدأ بتسخين 5 دقايق، ووقف لو حسيت بألم",
                   "Warm up for 5 minutes, and stop if you feel pain"))

    st.subheader(say("سجل تمرينك", "Log your workout"))
    with st.form("workout_log"):
        move = st.selectbox(say("التمرين", "Exercise"), names)
        x, y, z = st.columns(3)
        done_sets = x.number_input(say("المجموعات", "Sets"), 1, 10, 3)
        done_reps = y.number_input(say("العدات أو الثواني", "Reps or seconds"), 1, 300, 10)
        weight = z.number_input(say("الوزن (كجم)", "Weight (kg)"), 0.0, 500.0, 0.0)
        submitted = st.form_submit_button(t["save"], type="primary")
    if submitted:
        try:
            client.table("workout_logs").insert({
                "done_on": date.today().isoformat(), "exercise": move,
                "sets": done_sets, "reps": done_reps, "weight_kg": weight,
            }).execute()
            st.success(t["saved"])
        except Exception as e:
            print(e)
            st.error(t["save_error"])

    try:
        rows = (client.table("workout_logs").select("done_on,exercise,sets,reps,weight_kg")
                .order("id", desc=True).limit(20).execute().data)
        if rows:
            st.dataframe(rows, width="stretch")
    except Exception as e:
        print(e)