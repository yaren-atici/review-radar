import csv
import json
import os
import sys

CATEGORIES = [
    "size_fit", "quality_defect", "tarnish_color", "skin_reaction", "not_as_described",
    "shipping_packaging", "price_value", "praise", "other",
]


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else "data/jewelry_reviews.jsonl"
    out = sys.argv[2] if len(sys.argv) > 2 else "data/labels.csv"
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 60

    done = {}
    if os.path.exists(out):
        with open(out, encoding="utf-8") as f:
            done = {r["review_id"]: r["category"] for r in csv.DictReader(f)}

    with open(src, encoding="utf-8") as f:
        reviews = [json.loads(line) for line in f][:limit]

    menu = "  ".join(f"{i}={c}" for i, c in enumerate(CATEGORIES, 1))
    for n, r in enumerate(reviews, 1):
        if r["review_id"] in done:
            continue
        print(f"\n[{n}/{len(reviews)}] {r['rating']}* {r['title']}\n{r['body'][:700]}\n{menu}")
        ans = input("category (q to stop): ").strip()
        if ans == "q":
            break
        if ans.isdigit() and 1 <= int(ans) <= len(CATEGORIES):
            done[r["review_id"]] = CATEGORIES[int(ans) - 1]

    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["review_id", "category"])
        for k, v in done.items():
            w.writerow([k, v])
    print(f"saved {len(done)} labels to {out}")


if __name__ == "__main__":
    main()
