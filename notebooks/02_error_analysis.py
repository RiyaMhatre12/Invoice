# ---
# jupyter:
#   jupytext:
#     formats: py:percent
# ---
# %% [markdown]
# Development errors only. Run `invoice run` and `invoice evaluate development` first.
# Status: written, not yet run.

# %%
import json
from collections import Counter

from invoice_extractor import config, ocr
from invoice_extractor.normalize import compare_form

rows = json.loads((config.ROOT / "reports/development/final_disagreements.json").read_text())
print(Counter((r["field"], r["outcome"]) for r in rows))

# %% Split misses into "OCR never read it" and "rules failed to pick it"
tally = Counter()
for r in rows:
    if r["outcome"] in ("missed", "incorrect"):
        words = [w["text"] for p in ocr.ocr_pdf(r["id"])["pages"] for w in p["words"]]
        seen = {compare_form(r["field"], w) for w in words}
        tally[(r["field"], "rules" if set(r["reference"]) & seen else "ocr_or_split_words")] += 1
print(tally)
