"""Baseline: first 'label then value' match on one OCR line. FROZEN - do not tune."""
import re

from .normalize import normalize

DATE = r"(\d{1,2}[/\-.]\d{1,2}[/\-.]\d{2,4})"
MONEY = r"(\$?\s?\d[\d,]*\.\d{2})"
IDENT = r"([A-Z0-9][A-Z0-9\-/]*\d[A-Z0-9\-/]*)"
SEP = r"\s*[:#.\-]*\s*"
PATTERNS = {
    "invoice_number": r"invoice\s*(?:number|no|#)" + SEP + IDENT,
    "purchase_order_number": r"(?:p\.?o\.?|purchase order)\s*(?:number|no|#)?" + SEP + IDENT,
    "invoice_date": r"(?:invoice\s*)?date" + SEP + DATE,
    "due_date": r"due\s*date" + SEP + DATE,
    "amount_due": r"(?:amount|balance)\s*due" + SEP + MONEY,
    "total_tax": r"\btax" + SEP + MONEY,
    "total_amount": r"\btotal" + SEP + MONEY,
}


def lines_of(page: dict) -> list[list[dict]]:
    lines = {}
    for word in page["words"]:
        lines.setdefault(tuple(word["line"]), []).append(word)
    return [sorted(w, key=lambda x: x["bbox"][0]) for w in lines.values()]


def union(words: list[dict]) -> list[int]:
    boxes = [w["bbox"] for w in words]
    return [min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes)]


def extract(ocr: dict) -> list[dict]:
    found = {}
    for page in ocr["pages"]:
        for words in lines_of(page):
            text, spans = "", []
            for w in words:
                spans.append((len(text), len(text) + len(w["text"]), w))
                text += w["text"] + " "
            for field, pattern in PATTERNS.items():
                if field in found or not (m := re.search(pattern, text, re.I)):
                    continue
                value = normalize(field, m[1])
                used = [w for start, end, w in spans if start < m.end(1) and end > m.start(1)]
                if value and used:
                    found[field] = {
                        "field": field, "value": value, "page": page["page"], "bbox": union(used),
                        "width": page["width"], "height": page["height"], "source_text": text.strip(),
                        "ocr_confidence": min(w["conf"] for w in used),
                        "confidence": min(w["conf"] for w in used),
                        "rule": f"regex:{field}", "selected": True,
                    }
    return list(found.values())
