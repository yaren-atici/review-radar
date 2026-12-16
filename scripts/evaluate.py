import argparse
import csv
import os
from collections import Counter

import psycopg

from rules import classify

DB_URL = os.environ.get("RADAR_DB_URL", "postgresql://radar_reader:reader@localhost:5432/radar")


def stars_to_sentiment(rating):
    if rating <= 2:
        return "negative"
    if rating == 3:
        return "neutral"
    return "positive"


def load_rows():
    with psycopg.connect(DB_URL) as conn:
        cur = conn.execute(
            "select review_id, rating, title, body, category, sentiment, urgent, classified_by from reviews"
        )
        cols = [c.name for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


def load_labels(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["review_id"]: r["category"] for r in csv.DictReader(f) if r.get("category")}


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "-"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--labels", default="data/labels.csv", help="categories I checked by hand")
    args = p.parse_args()

    rows = load_rows()
    labels = load_labels(args.labels)
    print(f"{len(rows)} reviews in the database, classified by: {dict(Counter(r['classified_by'] for r in rows))}")

    # sentiment against the star rating, a free check that needs no labels
    # the keyword rules take sentiment straight from the stars, so only the model is checked here
    differ = [r for r in rows if r["sentiment"] != stars_to_sentiment(r["rating"])]
    print(f"sentiment matches stars: {pct(len(rows) - len(differ), len(rows))}")
    for r in differ[:5]:
        print(f"  {r['rating']}* but {r['sentiment']}: {r['title'][:60]}")

    checked = [r for r in rows if r["review_id"] in labels]
    if not checked:
        print("no hand labels yet, run scripts/label.py first to check categories")
        return
    ok_model = sum(r["category"] == labels[r["review_id"]] for r in checked)
    ok_rules = sum(classify(r["rating"], r["title"], r["body"])["category"] == labels[r["review_id"]] for r in checked)
    print(f"category matches my labels ({len(checked)} reviews): model {pct(ok_model, len(checked))}, keyword rules {pct(ok_rules, len(checked))}")

    print("\nwhere the model was wrong:")
    misses = Counter((labels[r["review_id"]], r["category"]) for r in checked if r["category"] != labels[r["review_id"]])
    for (truth, guess), n in misses.most_common(10):
        print(f"  {truth:<20} -> {guess:<20} {n}")


if __name__ == "__main__":
    main()
