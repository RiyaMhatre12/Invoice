"""Improved extractor: many keywords, values right of or below the label, ranked candidates."""
import re

from .baseline import lines_of, union
from .normalize import normalize

VERSION = "rules-0.2 (ignore P.O. Box)"

# (label phrase, weight). Weight says how specific the phrase is.
KEYWORDS = {
    "invoice_number": [("invoice number", 1.0), ("invoice no", 1.0), ("invoice #", 1.0),
                       ("inv no", 0.9), ("invoice", 0.5)],
    "purchase_order_number": [("purchase order number", 1.0), ("purchase order no", 1.0),
                              ("purchase order", 0.9), ("po number", 0.9), ("po no", 0.9),
                              ("customer order", 0.7), ("your order", 0.7), ("po", 0.6)],
    "invoice_date": [("invoice date", 1.0), ("date of invoice", 1.0), ("billing date", 0.8), ("date", 0.5)],
    "due_date": [("due date", 1.0), ("payment due", 0.8), ("date due", 0.9), ("pay by", 0.7)],
    "amount_due": [("amount due", 1.0), ("balance due", 1.0), ("total due", 0.9),
                   ("please pay", 0.8), ("pay this amount", 0.9)],
    "total_tax": [("total tax", 1.0), ("sales tax", 0.9), ("vat", 0.8), ("gst", 0.8), ("tax", 0.6)],
    "total_amount": [("invoice total", 1.0), ("total amount", 1.0), ("grand total", 1.0), ("total", 0.6)],
}
# A label is ignored when the word just before it changes its meaning.
BLOCKED_PREVIOUS = {"total": {"sub"}, "date": {"due", "ship", "order"}, "tax": {"before"}}


def clean(text: str) -> str:
    return re.sub(r"[^a-z0-9#]", "", text.lower())


def find_labels(words: list[dict], phrase: str):
    parts = [clean(p) for p in phrase.split()]
    tokens = [clean(w["text"]) for w in words]
    for i in range(len(tokens) - len(parts) + 1):
        if tokens[i:i + len(parts)] == parts:
            if i and tokens[i - 1] in BLOCKED_PREVIOUS.get(phrase, set()):
                continue
            if phrase == "po" and tokens[i + 1:i + 2] in (["box"], ["bx"]):
                continue  # "P.O. Box" is a postal address
            yield words[i:i + len(parts)]


def value_windows(words: list[dict]):
    """Join up to three neighbouring words so 'March 5, 1992' can be read."""
    for start in range(len(words)):
        for size in (1, 2, 3):
            chunk = words[start:start + size]
            if len(chunk) == size:
                yield chunk


def extract(ocr: dict) -> list[dict]:
    candidates = []
    for page in ocr["pages"]:
        lines = lines_of(page)
        for field, phrases in KEYWORDS.items():
            for phrase, weight in phrases:
                for line in lines:
                    for label in find_labels(line, phrase):
                        candidates += near(page, lines, field, phrase, weight, label)
    # keep the best-scoring candidate per (field, page, box)
    best = {}
    for c in candidates:
        key = (c["field"], c["page"], tuple(c["bbox"]))
        if key not in best or c["confidence"] > best[key]["confidence"]:
            best[key] = c
    ranked = sorted(best.values(), key=lambda c: (-c["confidence"], c["page"], c["bbox"][1], c["bbox"][0]))
    chosen = set()
    for c in ranked:
        c["selected"] = c["field"] not in chosen
        chosen.add(c["field"])
    return ranked


def near(page, lines, field, phrase, weight, label) -> list[dict]:
    lx1, ly1, lx2, ly2 = union(label)
    height = max(ly2 - ly1, 1)
    out = []
    for line in lines:
        for chunk in value_windows(line):
            if any(w in label for w in chunk):
                continue
            x1, y1, x2, y2 = union(chunk)
            same_row = abs((y1 + y2) / 2 - (ly1 + ly2) / 2) < height and x1 >= lx2
            below = 0 <= y1 - ly2 < 4 * height and x1 < lx2 + height and x2 > lx1 - height
            if not (same_row or below):
                continue
            text = " ".join(w["text"] for w in chunk)
            value = normalize(field, text)
            if value is None:
                continue
            gap = (x1 - lx2) / page["width"] if same_row else (y1 - ly2) / (8 * height)
            proximity = max(0.0, 1 - gap)
            if below and not same_row:
                proximity *= 0.8
            conf = min(w["conf"] for w in chunk)
            out.append({
                "field": field, "value": value, "page": page["page"], "bbox": [x1, y1, x2, y2],
                "width": page["width"], "height": page["height"],
                "source_text": f"{' '.join(w['text'] for w in label)} -> {text}",
                "ocr_confidence": conf,
                # heuristic ranking score, not a calibrated probability
                "confidence": round(0.5 * weight + 0.2 * proximity + 0.3 * conf, 4),
                "rule": f"keyword:{phrase}:{'right' if same_row else 'below'}",
            })
    return out
