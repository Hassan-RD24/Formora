import re
from datetime import date

import httpx
import streamlit as st

from meals import (FOODS, GROUPS, apply_swaps, build_plan, load_swaps,
                   save_swap, swap_grams)
from nutrition import calculate

MODEL = "qwen3.5:4b"
URL = "http://localhost:11434/api/chat"

# الكلمات مكتوبة من غير همزات، و ه بدل ة (شوف normalize)
EMERGENCY = (r"ضيق (في )?(ال)?(تنفس|نفس)|مش (قادر|قادره|عارف|عارفه) (ا|أ)?تنفس|اغمي|اغماء|"
             r"chest pain|can.?t breathe|short(ness)? of breath|faint")
PAIN = (r"وجع|واجع|(?<!\w)(ال|ب)?(الم|الام)(?!\w)|اصاب|مصاب|تمزق|شد عضلي|ورم|وارم|"
        r"(?<!\w)(ال)?كسر|مكسور|التوا|اتلو|ملوي|دوخه|دايخ|غضروف|خشونه|"
        r"\b(pain\w*|hurt\w*|ache\w*|aching|sore\w*|injur\w*|swollen|swelling|sprain\w*|dizz\w*)\b")
SWAP = r"بديل|بدائل|بدل|مكان|غير|substitut|instead|replace|alternative|swap"

ALIASES = {
    "chicken": "فراخ|فرخه|دجاج|chicken", "tuna": "تونه|تونا|tuna",
    "egg": "بيض|eggs?", "cheese": "جبنه|قريش|cheese",
    "rice": "رز|ارز|rice", "bread": "عيش|خبز|bread",
    "potato": "بطاطا|sweet potato", "oats": "شوفان|oats?",
    "banana": "موز|bananas?", "oil": "زيت|oil",
    "tahini": "طحينه|tahini", "almonds": "لوز|almonds?",
}
def normalize(text):
    return re.sub("[\u064b-\u0652\u0640]", "", text.lower()).translate(str.maketrans("أإآةى", "اااهي"))


def safety_reply(question, lang):
    """رد ثابت للألم والإصابات، من غير ما السؤال يروح للموديل"""
    q = normalize(question)
    pain = re.search(PAIN, q)
    if re.search(EMERGENCY, q) or (pain and re.search(r"صدري|الصدر|قلبي|\bchest\b", q)):
        return ("وقف أي مجهود دلوقتي. ألم الصدر أو ضيق النفس أو الإغماء محتاجين طوارئ فورًا: "
                "اتصل بالإسعاف 123 أو خلي حد يوديك أقرب مستشفى." if lang == "ar" else
                "Stop exercising now. Chest pain, trouble breathing or fainting need emergency care: "
                "call an ambulance (123 in Egypt) or have someone take you to hospital.")
    if not pain:
        return None
    return ("ما تتمرنش المكان اللي بيوجعك، ووقف أي حركة بتزود الوجع. "
            "اكشف النهارده لو فيه ورم أو تنميل أو دوخة، أو مش قادر تحركه أو تقف عليه، "
            "أو الوجع شديد أو جه بعد خبطة أو لوية. ولو مستمر أو بيتكرر، اعرضه على دكتور. "
            "أنا ما أقدرش أشخصه." if lang == "ar" else
            "Don't train the painful area, and stop any movement that makes it worse. "
            "See a doctor today if there is swelling, numbness or dizziness, you can't move it "
            "or stand on it, the pain is severe, or it followed a knock or twist. "
            "If it lasts or keeps coming back, get it checked. I can't diagnose it.")


def find_food(question):
    q = normalize(question)
    found = []
    for food, names in ALIASES.items():
        match = re.search(rf"(?<!\w)(?:و?ب?ال|و?لل|ب|و)?(?:{names})(?!\w)", q)
        if match:
            found.append((match.start(), food))
    return min(found)[1] if found else None


def swap_options(question, plan, allergies):
    """(الأكلة، كميتها، البدايل) أو None لو السؤال مش طلب تبديل"""
    food = find_food(question)
    group = next((g for g, _ in GROUPS if food in g), None)
    if not group or not re.search(SWAP, normalize(question)):
        return None
    planned = [g for _, items in plan for f, g in items if f == food]
    grams = planned[0] if planned else 100
    options = [(o, swap_grams(food, grams, o, allergies)) for o in group]
    return food, grams, [(o, n) for o, n in options if n], bool(planned)


def swap_reply(question, plan, allergies, lang):
    """البدايل والكميات بيحسبها الكود من جدول الأطعمة"""
    found = swap_options(question, plan, allergies)
    if not found:
        return None
    food, grams, options, _ = found
    if not options:
        return ("مفيش بديل مناسب في جدول الأطعمة بالكمية دي." if lang == "ar"
                else "No suitable substitute in the food table for that amount.")
    i, unit = (0, "جم") if lang == "ar" else (1, "g")
    column = next(c for g, c in GROUPS if food in g)
    lines = []
    for other, need in options:
        kcal = round(FOODS[other][2] * need / 100)
        protein = round(FOODS[other][3] * need / 100)
        lines.append(f"- {FOODS[other][i]}: {need} {unit} ({kcal} kcal, "
                     + (f"بروتين {protein} جم)" if lang == "ar" else f"protein {protein} g)"))
    what = ["البروتين", "الكارب", "الدهون"] if lang == "ar" else ["protein", "carbs", "fat"]
    head = (f"بدل {grams} {unit} {FOODS[food][i]} (نفس {what[column - 3]} تقريبًا)، اختار واحد:"
            if lang == "ar" else
            f"Instead of {grams} {unit} {FOODS[food][i]} (about the same {what[column - 3]}), pick one:")
    return head + "\n\n" + "\n".join(lines)


def confirm_swap(client, user_id, lang):
    """مفيش حاجة بتتحفظ غير لما المستخدم يدوس موافق"""
    pending = st.session_state.get("pending")
    if not pending:
        return
    old, options = pending
    i = 0 if lang == "ar" else 1
    for new in options:
        label = f"موافق: {FOODS[new][i]}" if lang == "ar" else f"Use {FOODS[new][i]}"
        if st.button(label, key=f"swap_{new}"):
            try:
                save_swap(client, user_id, old, new)
            except Exception as e:
                print(e)
                st.error("تعذر الحفظ" if lang == "ar" else "Could not save")
                return
            st.session_state.pop("pending")
            st.session_state.chat.append({"role": "assistant", "content": (
                f"اتحفظ: {FOODS[new][0]} بدل {FOODS[old][0]}." if lang == "ar"
                else f"Saved: {FOODS[new][1]} instead of {FOODS[old][1]}.")})
            st.rerun()
    if st.button("لا، سيبها" if lang == "ar" else "No, keep it"):
        st.session_state.pop("pending")
        st.rerun()


def build_context(profile, weight, variant=0, today=None, swaps=None):
    """الأرقام بتتحسب هنا بالكود، والموديل بيشرحها بس"""
    needed = ["sex", "birth_date", "height_cm", "activity", "goal"]
    if not weight or not all(profile.get(k) for k in needed):
        return None
    born = date.fromisoformat(profile["birth_date"])
    today = today or date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    r = calculate(profile["sex"], age, float(profile["height_cm"]), float(weight),
                  profile["activity"], profile["goal"])
    lines = [
        f"Age {age}, weight {weight} kg, goal: {profile['goal']}",
        f"Daily target: {r['calories']} kcal, protein {r['protein']} g, "
        f"carbs {r['carbs']} g, fat {r['fat_g']} g. Maintenance: {r['tdee']} kcal",
        f"Allergies: {profile.get('allergies') or 'none listed'}",
        f"Health limits: {profile.get('health_notes') or 'none listed'}",
        "Today's meal plan:",
    ]
    allergies = profile.get("allergies") or ""
    for name, items in apply_swaps(build_plan(r, allergies, variant), swaps, allergies):
        foods = ", ".join(f"{FOODS[f][1]} {g}g" for f, g in items)
        lines.append(f"- {name[1]}: {foods}")
    return "\n".join(lines)


def system_prompt(context, lang):
    language = "Egyptian Arabic (colloquial, not formal Arabic)" if lang == "ar" else "English"
    return (
        f"You are Formora's fitness coach. Reply in {language}, in at most 4 short sentences. "
        "Answer only what was asked. "
        "Use only the numbers and plan below; never invent new calorie or macro numbers. "
        "Mention allergies or health limits only if the question is about them. "
        "If you are not sure, say so. "
        "You cannot change or save anything. Do not diagnose; for pain or illness "
        "tell the user to see a doctor.\n\n" + context
    )


def show_coach(client, t):
    lang = st.session_state.get("lang", "ar")
    say = lambda a, e: a if lang == "ar" else e
    rows = client.table("profiles").select("*").execute().data
    profile = rows[0] if rows else {}
    reports = (client.table("inbody_reports").select("weight_kg")
               .order("measured_on", desc=True).limit(1).execute().data)
    weight = reports[0]["weight_kg"] if reports else profile.get("weight_kg")
    variant = st.session_state.get("variant", 0)
    swaps = load_swaps(client)
    context = build_context(profile, weight, variant, swaps=swaps)

    st.caption(say("المدرب ممكن يغلط، ومش بديل عن دكتور. بيشتغل على جهازك.",
                   "The coach can be wrong and is not a doctor. It runs on your computer."))
    if not context:
        st.warning(t["complete"])
        return
    chat = st.session_state.setdefault("chat", [])
    for message in chat:
        st.chat_message(message["role"]).write(message["content"])

    confirm_swap(client, st.session_state.user_id, lang)
    quick = None
    examples = [say("كام بروتين النهارده؟", "How much protein today?"),
                say("بديل للفراخ؟", "Swap for chicken?"),
                say("أتعشى إيه؟", "What's for dinner?")]
    for column, example in zip(st.columns(3), examples):
        if column.button(example, width="stretch"):
            quick = example
    question = st.chat_input(say("اسأل المدرب", "Ask your coach")) or quick
    if not question:
        return
    st.chat_message("user").write(question)
    st.session_state.pop("pending", None)

    # لغة الرد على حسب لغة السؤال
    reply_lang = "ar" if re.search("[\u0621-\u064a]", question) else "en"
    allergies = profile.get("allergies") or ""
    answer = safety_reply(question, reply_lang)
    if not answer:
        # الأرقام مش داخلة في البدايل، بس كميات الخطة داخلة
        r_plan = apply_swaps(build_plan_for(profile, weight, variant), swaps, allergies)
        answer = swap_reply(question, r_plan, allergies, reply_lang)
        found = swap_options(question, r_plan, allergies)
        if found and found[3] and found[2]:
            st.session_state.pending = (found[0], [o for o, _ in found[2]])
    if not answer:
        messages = [{"role": "system", "content": system_prompt(context, reply_lang)}]
        messages += chat[-6:] + [{"role": "user", "content": question}]
        try:
            with st.spinner(say("بيفكر...", "Thinking...")):
                res = httpx.post(URL, json={"model": MODEL, "messages": messages,
                                            "stream": False, "think": False}, timeout=300)
                res.raise_for_status()
            answer = res.json()["message"]["content"]
        except Exception as e:
            print(e)
            st.error(say("المدرب مش متاح. اتأكد إن Ollama شغال والموديل متحمل.",
                         "Coach unavailable. Check that Ollama is running and the model is downloaded."))
            return
    st.chat_message("assistant").write(answer)
    chat += [{"role": "user", "content": question}, {"role": "assistant", "content": answer}]
    if st.session_state.get("pending"):
        st.rerun()  # عشان أزرار الموافقة تظهر


def build_plan_for(profile, weight, variant=0):
    born = date.fromisoformat(profile["birth_date"])
    today = date.today()
    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
    target = calculate(profile["sex"], age, float(profile["height_cm"]), float(weight),
                       profile["activity"], profile["goal"])
    return build_plan(target, profile.get("allergies") or "", variant)