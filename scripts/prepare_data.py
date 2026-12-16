import argparse
import gzip
import hashlib
import json
import random
import re
from datetime import datetime, timezone

JEWELRY = re.compile(
    r"\b(ring|rings|necklace|necklaces|bracelet|bracelets|earring|earrings|pendant|"
    r"bangle|anklet|brooch|jewelry|jewellery|sterling)\b",
    re.I,
)
NOT_JEWELRY = re.compile(
    r"\b(shoe|shoes|boot|boots|sandal|sandals|sneaker|sneakers|shirt|dress|pants|jeans|"
    r"bra|socks|jacket|hat|wallet|purse|backpack|watch band)\b",
    re.I,
)


def read_lines(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def is_jewelry(text):
    return bool(JEWELRY.search(text)) and not NOT_JEWELRY.search(text)


def to_review(raw):
    body = (raw.get("reviewText") or "").strip()
    title = (raw.get("summary") or "").strip()
    # reviewer ids are not needed, only used to make a stable id
    key = f"{raw.get('reviewerID', '')}-{raw.get('asin', '')}"
    day = datetime.fromtimestamp(int(raw.get("unixReviewTime", 0)), tz=timezone.utc).date()
    return {
        "review_id": hashlib.sha1(key.encode()).hexdigest()[:12],
        "product_id": raw.get("asin"),
        "rating": int(float(raw.get("overall", 0))),
        "title": title,
        "body": body,
        "reviewed_at": day.isoformat(),
    }


def sample(reviews, n, seed=7):
    # real data is mostly 5 stars, so take more low ratings to have complaints to test on
    rnd = random.Random(seed)
    low = [r for r in reviews if r["rating"] <= 2]
    mid = [r for r in reviews if r["rating"] == 3]
    high = [r for r in reviews if r["rating"] >= 4]
    want = {"low": int(n * 0.4), "mid": int(n * 0.2)}
    want["high"] = n - want["low"] - want["mid"]
    picked = []
    for group, name in ((low, "low"), (mid, "mid"), (high, "high")):
        rnd.shuffle(group)
        picked += group[: want[name]]
    rnd.shuffle(picked)
    return picked


def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", help="reviews_Clothing_Shoes_and_Jewelry_5.json.gz")
    p.add_argument("--out", default="data/jewelry_reviews.jsonl")
    p.add_argument("-n", type=int, default=300)
    args = p.parse_args()

    total = 0
    reviews = []
    for raw in read_lines(args.source):
        total += 1
        r = to_review(raw)
        if len(r["body"]) < 30:
            continue
        if is_jewelry(r["title"] + " " + r["body"]):
            reviews.append(r)

    picked = sample(reviews, args.n)
    with open(args.out, "w", encoding="utf-8") as f:
        for r in picked:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"read {total} reviews, {len(reviews)} look like jewelry, wrote {len(picked)} to {args.out}")


if __name__ == "__main__":
    main()
