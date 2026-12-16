import argparse
import json
import os
import time
import urllib.request


def send(url, review):
    req = urllib.request.Request(
        url,
        data=json.dumps(review).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read() or b"{}")


def main():
    p = argparse.ArgumentParser(description="send reviews to the n8n webhook one by one, like a live store")
    p.add_argument("--file", default="data/jewelry_reviews.jsonl")
    p.add_argument("--url", default="http://localhost:5678/webhook/review")
    p.add_argument("--limit", type=int, default=20)
    p.add_argument("--delay", type=float, default=6.0, help="seconds between reviews, free Gemini tier is slow")
    p.add_argument("--failed-file", default="data/failed.jsonl")
    p.add_argument("--only-missing", action="store_true", help="skip reviews that are already in the database")
    p.add_argument("--only-labeled", action="store_true", help="send only the reviews I labelled by hand")
    args = p.parse_args()

    with open(args.file, encoding="utf-8") as f:
        reviews = [json.loads(line) for line in f][: args.limit]

    if args.only_labeled:
        import csv

        with open("data/labels.csv", encoding="utf-8") as f:
            labeled = {r["review_id"] for r in csv.DictReader(f)}
        reviews = [r for r in reviews if r["review_id"] in labeled]
        print(f"{len(reviews)} labelled reviews to send")

    if args.only_missing:
        import psycopg

        url = os.environ.get("RADAR_DB_URL", "postgresql://radar_reader:reader@localhost:5432/radar")
        with psycopg.connect(url) as conn:
            saved = {r[0] for r in conn.execute("select review_id from reviews")}
        reviews = [r for r in reviews if r["review_id"] not in saved]
        print(f"{len(reviews)} reviews are not in the database yet")

    failed = []
    for i, r in enumerate(reviews, 1):
        try:
            res = send(args.url, r)
            flag = " URGENT" if res.get("urgent") else ""
            print(f"{i:>3}/{len(reviews)} {r['rating']}* -> {res.get('category')} / {res.get('sentiment')}{flag}")
        except Exception as e:
            failed.append(r)
            print(f"{i:>3}/{len(reviews)} failed: {e}")
        time.sleep(args.delay)

    print(f"done, {len(reviews) - len(failed)} ok, {len(failed)} failed")
    if failed:
        with open(args.failed_file, "w", encoding="utf-8") as f:
            for r in failed:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"failed reviews saved to {args.failed_file}, send them again with --file {args.failed_file}")


if __name__ == "__main__":
    main()
