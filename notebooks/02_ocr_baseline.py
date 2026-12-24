# ---
# jupyter:
#   jupytext:
#     formats: py:percent
# ---
# %% [markdown]
# OCR quality and baseline results, DEVELOPMENT DOCUMENTS ONLY. Reads saved OCR.

# %%
from statistics import mean, median

from invoice_extractor import baseline, ocr, split

dev = split.load()["development"]
records = {i: ocr.ocr_pdf(i) for i in dev}

# %% Size and speed
pages = [p for r in records.values() for p in r["pages"]]
print("documents:", len(records), "pages:", len(pages))
print("multi-page documents:", sum(len(r["pages"]) > 1 for r in records.values()))
print("pages with no words:", sum(not p["words"] for p in pages))
print("mean OCR seconds per document:", round(mean(r["seconds"] for r in records.values()), 2))

# %% Low confidence points to poor scans, stamps or handwriting
conf = {i: mean([w["conf"] for p in r["pages"] for w in p["words"]] or [0]) for i, r in records.items()}
print("median of document mean confidence:", round(median(conf.values()), 3))
print("10 lowest:", [(i, round(c, 2)) for i, c in sorted(conf.items(), key=lambda x: x[1])[:10]])

# %% How often does the baseline find each field?
found = {}
for r in records.values():
    for c in baseline.extract(r):
        found[c["field"]] = found.get(c["field"], 0) + 1
print(found)
