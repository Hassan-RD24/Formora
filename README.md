# Formora

A fitness and nutrition web app in Arabic and English, built with Streamlit and Supabase.

## Features

- Email sign up and login, with per-user data isolation (Row Level Security)
- User profile: body data, goal, activity level, allergies, health limits
- InBody measurements: manual entry, or reading an image/PDF report (review before saving)
- Calorie and macro estimates, with a daily meal suggestion
- Workout plan by days, level and equipment, plus a workout log
- Progress charts
- Coach page: fixed safety replies and food swaps from code; open questions go to Groq, or to Ollama when no key is set
- Account deletion

## Run locally

Requires Python 3.11.

```bat
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
pip install -r requirements.txt pytest
```

Create a `.env` file in the project root (never commit it):

```
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-publishable-key
# optional, for the coach
GROQ_API_KEY=your-groq-key
```

Then:

```bat
streamlit run frontend/app.py
pytest frontend
```

Without a Groq key, install Ollama and pull the model named in `frontend/llm.py`.

## Database

The app expects these objects in Supabase, all protected per user:

- Tables: `profiles`, `inbody_reports`, `workout_logs`
- Function: `delete_my_account()`

## Limitations

- Calorie, macro and food values are estimates and not medical or dietary advice.
- Local foods (baladi bread, cottage cheese) still need a verified source.
- The allergy filter only matches words. Always check ingredients.
- Intended for adults (18+).
- Email confirmation is currently turned off.
- With Groq, the question, recent chat, nutrition targets, goal, allergies and meal plan are sent to an external service.