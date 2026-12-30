import streamlit as st

# لكل 100 جم: سعرات، بروتين، كارب، دهون، أقصى كمية، كلمات الحساسية
# أرقام تقريبية ولازم تتراجع على USDA FoodData Central
FOODS = {
    "chicken": ("صدور فراخ مطبوخة", "Cooked chicken breast", 165, 31, 0, 3.6, 300, "فراخ دجاج chicken"),
    "tuna": ("تونة مصفاة من المية", "Tuna in water", 116, 25.5, 0, 0.8, 250, "تونة تونا سمك tuna fish"),
    "egg": ("بيض مسلوق", "Boiled eggs", 155, 13, 1.1, 11, 200, "بيض egg"),
    "cheese": ("جبنة قريش", "Cottage cheese", 105, 18, 4, 2, 300, "لبن ألبان البان جبن لاكتوز milk dairy cheese lactose"),    "yogurt": ("زبادي", "Plain yogurt", 61, 3.5, 4.7, 3.3, 400, "لبن ألبان البان زبادي لاكتوز milk dairy yogurt lactose"),
    "fava": ("فول مسلوق", "Boiled fava beans", 110, 7.6, 19.7, 0.4, 250, "فول بقول fava bean legume"),
    "rice": ("رز مطبوخ", "Cooked rice", 130, 2.7, 28, 0.3, 450, "رز أرز rice"),
    "bread": ("عيش بلدي", "Baladi bread", 250, 9, 50, 1.5, 200, "قمح جلوتين عيش خبز wheat gluten bread"),
    "potato": ("بطاطا مطبوخة", "Cooked sweet potato", 90, 2, 21, 0.1, 500, "بطاطا potato"),
    "oats": ("شوفان", "Oats", 379, 13.2, 67.7, 6.5, 100, "شوفان جلوتين oat gluten"),
    "banana": ("موز", "Banana", 89, 1.1, 23, 0.3, 240, "موز banana"),
    "oil": ("زيت زيتون", "Olive oil", 884, 0, 0, 100, 30, "زيتون olive"),
    "tahini": ("طحينة", "Tahini", 595, 17, 21, 54, 40, "سمسم طحينة sesame tahini"),
    "almonds": ("لوز", "Almonds", 579, 21, 22, 50, 40, "مكسرات لوز nut almond"),
}

# الوجبة: (الاسم، نصيبها، بدائل البروتين، بدائل الكارب، بدائل الدهون، إضافة ثابتة)
MEALS = [
    (("الفطار", "Breakfast"), 0.25, ["egg", "cheese"], ["bread", "oats"], ["oil", "almonds"], ("fava", 150)),
    (("الغدا", "Lunch"), 0.35, ["chicken", "tuna"], ["rice", "potato"], ["oil", "tahini"], None),
    (("العشا", "Dinner"), 0.25, ["cheese", "tuna", "egg"], ["bread", "potato"], ["tahini", "oil"], None),
    (("سناك", "Snack"), 0.15, ["yogurt"], ["banana", "oats"], ["almonds"], None),
]

# (المجموعة، رقم العنصر اللي بنساويه: 3 بروتين، 4 كارب، 5 دهون)
GROUPS = [
    (["chicken", "tuna", "egg", "cheese"], 3),
    (["rice", "potato", "bread", "oats", "banana"], 4),
    (["oil", "tahini", "almonds"], 5),
]


def allowed(food, allergies):
    text = (allergies or "").lower()
    return not any(word in text for word in FOODS[food][7].split())


def swap_grams(old, grams, new, allergies=""):
    """كمية البديل، أو None لو مش مناسب"""
    column = next((c for g, c in GROUPS if old in g and new in g), None)
    if column is None or old == new or not allowed(new, allergies):
        return None
    need = int(5 * round(FOODS[old][column] * grams / FOODS[new][column] / 5))
    return need if 0 < need <= FOODS[new][6] else None


def apply_swaps(plan, swaps, allergies=""):
    result = []
    for name, items in plan:
        changed = []
        for food, grams in items:
            new = (swaps or {}).get(food)
            need = swap_grams(food, grams, new, allergies) if new in FOODS else None
            changed.append((new, need) if need else (food, grams))
        result.append((name, changed))
    return result


def load_swaps(client):
    try:
        rows = client.table("meal_swaps").select("from_food, to_food").execute().data
    except Exception as e:
        print(e)
        return {}
    return {r["from_food"]: r["to_food"] for r in rows}


def save_swap(client, user_id, old, new):
    table = lambda: client.table("meal_swaps")
    for source, target in load_swaps(client).items():
        if target == old:  # بديل سابق وصل للأكلة دي
            if source == new:
                table().delete().eq("from_food", source).execute()
            else:
                table().upsert({"user_id": user_id, "from_food": source, "to_food": new}).execute()
    table().upsert({"user_id": user_id, "from_food": old, "to_food": new}).execute()


def build_plan(target, allergies="", variant=0):
    plan = []
    for name, share, proteins, carbs, fats, extra in MEALS:
        roles = []  # (الأكلة، رقم العنصر في FOODS، الهدف)
        for options, column, goal in ((proteins, 3, "protein"), (carbs, 4, "carbs"), (fats, 5, "fat_g")):
            ok = [f for f in options if allowed(f, allergies)]
            if ok:
                roles.append((ok[variant % len(ok)], column, target[goal] * share))
        grams = {food: 0.0 for food, _, _ in roles}
        if extra and allowed(extra[0], allergies):
            grams[extra[0]] = extra[1]
        for _ in range(30):
            for food, column, goal in roles:
                others = sum(FOODS[f][column] * g / 100 for f, g in grams.items() if f != food)
                need = (goal - others) * 100 / FOODS[food][column]
                grams[food] = min(max(need, 0), FOODS[food][6])
        items = [(f, int(5 * round(g / 5))) for f, g in grams.items() if g >= 2.5]
        plan.append((name, items))
    return plan


def totals(items):
    return [round(sum(FOODS[f][i] * g / 100 for f, g in items)) for i in (2, 3, 4, 5)]


def show_meals(profile, target, t):
    ar = st.session_state.get("lang") == "ar"
    i = 0 if ar else 1
    st.subheader("وجبات اليوم" if ar else "Today's meals")
    if st.button("اقتراح تاني" if ar else "Another suggestion"):
        st.session_state.variant = st.session_state.get("variant", 0) + 1
    allergies = profile.get("allergies") or ""
    if allergies:
        st.warning("فلتر الحساسية بيدور على كلمات بس، راجع المكونات بنفسك" if ar
                   else "The allergy filter only matches words, check ingredients yourself")

    client = st.session_state.get("client")
    swaps = load_swaps(client) if client else {}
    if swaps:
        text = "، ".join(f"{FOODS[a][i]} ← {FOODS[b][i]}" if ar else f"{FOODS[a][i]} → {FOODS[b][i]}"
                        for a, b in swaps.items() if a in FOODS and b in FOODS)
        st.caption(("البدايل المحفوظة: " if ar else "Saved swaps: ") + text)
        if st.button("رجّع الأكل الأصلي" if ar else "Restore original foods"):
            client.table("meal_swaps").delete().eq("user_id", st.session_state.user_id).execute()
            st.rerun()

    everything = []
    plan = build_plan(target, allergies, st.session_state.get("variant", 0))
    cards = st.columns(2)
    for number, (name, items) in enumerate(apply_swaps(plan, swaps, allergies)):
        everything += items
        with cards[number % 2].container(border=True):
            st.markdown(f"**{name[i]}**")
            st.caption(f"{totals(items)[0]} kcal")
            for food, grams in items:
                st.write(f"- {FOODS[food][i]}: {grams} {'جم' if ar else 'g'}")
    kcal, protein, carbs, fat = totals(everything)
    st.info(f"{t['calories']}: {kcal} | {t['protein']}: {protein} | "
            f"{t['carbs']}: {carbs} | {t['fat_g']}: {fat}")
    st.caption("قيم الأكل تقريبية" if ar else "Food values are approximate")