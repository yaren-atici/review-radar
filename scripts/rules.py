import re

RULES = [
    ("skin_reaction", r"green|rash|allerg|itch|irritat|nickel|burn"),
    ("quality_defect", r"broke|broken|fell (off|out)|snapped|clasp|bent|missing stone|came apart|fall out"),
    ("tarnish_color", r"tarnish|faded|fade|discolor|turned (black|dark)|rust|peel"),
    ("size_fit", r"too (small|big|large|tight|loose)|size|fit"),
    ("not_as_described", r"not as (pictured|described)|smaller than|looks cheap|picture|fake|different"),
    ("shipping_packaging", r"shipping|arrived|package|packaging|delivery|late"),
    ("price_value", r"price|worth|money|value"),
]


def classify(rating, title, body):
    text = f"{title} {body}".lower()
    category = None
    for name, pattern in RULES:
        if re.search(pattern, text):
            category = name
            break
    if category is None:
        category = "praise" if rating >= 4 else "other"
    if category == "praise" or rating >= 4:
        sentiment = "positive"
    elif rating == 3:
        sentiment = "neutral"
    else:
        sentiment = "negative"
    urgent = category == "skin_reaction" or (category == "quality_defect" and rating <= 2)
    return {"category": category, "sentiment": sentiment, "urgent": urgent}
