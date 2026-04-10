import os

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None

client = OpenAI(api_key=OPENAI_API_KEY) if OpenAI and OPENAI_API_KEY else None

FALLBACK_CATEGORIES = [
    "Food", "Drinks", "Transportation", "Bills", "Groceries",
    "Shopping", "Health", "Entertainment", "Education", "Savings",
    "Donations", "Rent", "Subscriptions", "Utilities", "Travel"
]

FALLBACK_INSIGHTS = [
    "Start tracking even small daily expenses — awareness is the first step to better budgeting.",
    "Set a simple weekly spending goal and review it every Sunday.",
    "Try to keep essential costs steady while reducing impulse purchases.",
    "Small savings each day add up quickly, so stay consistent.",
    "Review subscriptions monthly to avoid paying for unused services."
]


def _heuristic_category(description: str, amount: float) -> str:
    desc = (description or "").lower()
    if any(keyword in desc for keyword in ["food", "meal", "restaurant", "cafe", "lunch", "dinner", "breakfast"]):
        return "Food"
    if any(keyword in desc for keyword in ["coffee", "drink", "beverage", "bar", "snack"]):
        return "Drinks"
    if any(keyword in desc for keyword in ["uber", "grab", "taxi", "bus", "train", "transport", "fuel", "gas"]):
        return "Transportation"
    if any(keyword in desc for keyword in ["rent", "mortgage", "lease"]):
        return "Rent"
    if any(keyword in desc for keyword in ["school", "tuition", "books", "education", "course", "training"]):
        return "Education"
    if any(keyword in desc for keyword in ["medical", "doctor", "hospital", "pharmacy", "health"]):
        return "Health"
    if any(keyword in desc for keyword in ["movie", "concert", "game", "netflix", "spotify", "entertainment"]):
        return "Entertainment"
    if any(keyword in desc for keyword in ["electricity", "water", "internet", "phone", "utility", "bill"]):
        return "Bills"
    if any(keyword in desc for keyword in ["store", "shopping", "mall", "clothes", "online"]):
        return "Shopping"
    if any(keyword in desc for keyword in ["save", "deposit", "investment", "savings"]):
        return "Savings"
    if amount >= 10000:
        return "Rent"
    if amount >= 3000:
        return "Bills"
    return "Miscellaneous"


def categorize_expense(description: str, amount: float):
    if client is None:
        return _heuristic_category(description, amount)

    prompt = f"""
You are an intelligent assistant that categorizes expenses.

Given an expense description and amount, provide the most suitable category name.
If it doesn’t clearly fit an existing category, create a short and specific category name.

Guidelines:
- The description may be in English, Filipino/Tagalog, or Cebuano/Bisaya.
- Infer the category based on real-world context.
- Output only the category name (no explanation).
- Avoid vague terms like "Other" or "Miscellaneous".
- Keep category names short and consistent.

### Task:
Description: "{description}"
Amount: {amount}

Category:
"""
    try:
        response = client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are a financial assistant that classifies expenses."},
                {"role": "user", "content": prompt}
            ],
            max_completion_tokens=100
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return _heuristic_category(description, amount)


def generate_smartspend_insights(expense_summary: dict):
    if not expense_summary or not any(expense_summary.values()):
        return "\n".join(FALLBACK_INSIGHTS)

    if client is None:
        insights = []
        sorted_items = sorted(expense_summary.items(), key=lambda item: item[1], reverse=True)
        top_category, top_amount = sorted_items[0]
        total = sum(expense_summary.values())
        ratio = (top_amount / total) * 100 if total else 0
        insights.append(f"You spent the most on {top_category} — consider tracking that area more closely.")
        if ratio > 40:
            insights.append(f"{top_category} makes up over {ratio:.0f}% of your spending. Try to balance your budget.")
        if len(sorted_items) > 1:
            second_category, second_amount = sorted_items[1]
            insights.append(f"Your next biggest expense was {second_category}.")
        insights.append("Keep tracking your costs daily to stay ahead of your budget.")
        return "\n".join(insights)

    prompt = f"""
You are SmartSpend AI — a friendly and practical personal finance assistant.

Analyze the user's spending summary below and provide 4–5 short, encouraging insights.

### Spending Summary:
{chr(10).join([f"{cat}: ₱{amt:.2f}" for cat, amt in expense_summary.items()])}

Rules:
- Write 1–2 sentence insights.
- Encourage smarter spending in a positive tone.
- No bullet points; separate each insight with newlines.
- Avoid repeating categories unnecessarily.
"""
    try:
        response = client.chat.completions.create(
            model="gpt-5-mini",
            messages=[
                {"role": "system", "content": "You are a financial assistant generating spending insights."},
                {"role": "user", "content": prompt}
            ],
            max_completion_tokens=300
        )
        return response.choices[0].message.content.strip()
    except Exception:
        return "\n".join(FALLBACK_INSIGHTS)
