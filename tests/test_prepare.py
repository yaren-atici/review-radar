import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from prepare_data import is_jewelry, read_lines, sample, to_review


def test_is_jewelry():
    assert is_jewelry("Lovely sterling silver necklace")
    assert is_jewelry("The ring fits well")
    assert not is_jewelry("These shoes are comfortable")
    assert not is_jewelry("Earring holder? no, this is a shirt")


def test_to_review_hides_reviewer():
    raw = {"reviewerID": "A123", "asin": "B00X", "reviewText": "Great ring, fits", "overall": 5.0,
           "summary": "Love", "unixReviewTime": 1388534400, "reviewerName": "Jane Doe"}
    r = to_review(raw)
    assert r["product_id"] == "B00X"
    assert r["rating"] == 5
    assert r["reviewed_at"] == "2014-01-01"
    assert "A123" not in json.dumps(r)
    assert "Jane" not in json.dumps(r)
    assert len(r["review_id"]) == 12


def test_sample_keeps_low_ratings():
    reviews = [{"rating": 5}] * 90 + [{"rating": 1}] * 10 + [{"rating": 3}] * 10
    picked = sample(reviews, 20)
    assert len(picked) == 20
    assert sum(r["rating"] <= 2 for r in picked) == 8


def test_read_gz(tmp_path):
    p = tmp_path / "x.json.gz"
    with gzip.open(p, "wt") as f:
        f.write(json.dumps({"a": 1}) + "\n\n" + json.dumps({"a": 2}) + "\n")
    assert [r["a"] for r in read_lines(str(p))] == [1, 2]
