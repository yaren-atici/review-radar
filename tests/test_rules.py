import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from rules import classify


def test_green_finger_is_urgent():
    r = classify(2, "Turned my finger green", "After two days my finger was green and itchy.")
    assert r["category"] == "skin_reaction"
    assert r["urgent"]


def test_broken_clasp_low_rating_is_urgent():
    r = classify(1, "Junk", "The clasp broke the first time I wore it.")
    assert r["category"] == "quality_defect"
    assert r["urgent"]


def test_broken_but_happy_is_not_urgent():
    r = classify(4, "Nice", "One stone fell out but they sent a new one fast, love it.")
    assert r["category"] == "quality_defect"
    assert not r["urgent"]


def test_size():
    assert classify(3, "Runs small", "Ring is too small, order a size up.")["category"] == "size_fit"


def test_happy_customer_is_praise():
    r = classify(5, "Beautiful", "My wife loves this necklace, she wears it every day.")
    assert r == {"category": "praise", "sentiment": "positive", "urgent": False}


def test_unclear_low_rating_is_other():
    r = classify(2, "Meh", "Not what I hoped for, returned it.")
    assert r["category"] == "other"
    assert r["sentiment"] == "negative"
