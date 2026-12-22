# ---
# jupyter:
#   jupytext:
#     formats: py:percent
# ---
# %% [markdown]
# Dataset exploration, DEVELOPMENT DOCUMENTS ONLY. Needs a frozen split.
# Status: written, not yet run.

# %%
from collections import Counter

from invoice_extractor import dataset, split

dev = split.load()["development"]
annotations = dataset.load_annotations(dev, set(dev))

# %% Field coverage
print(Counter(x["value"]["label"] for a in annotations.values() for x in a["Fields"]))

# %% Which label words sit next to each value? Use this to improve rules.KEYWORDS.
keys = {}
for a in annotations.values():
    for x in a["Fields"]:
        if x["key"]["tag"]:
            keys.setdefault(x["value"]["label"], Counter())[x["key"]["tag"].lower()] += 1
for label, counts in keys.items():
    print(label, counts.most_common(20))

# %% Are the annotation coordinates consistent with our 200 DPI rendering?
# Ratios far from 1.0 (or unequal) mean image_dims is being read wrongly.
import json
from PIL import Image
from invoice_extractor import config

for doc_id in dev[:20]:
    page = config.PAGE_DIR / doc_id / "page_1.png"
    if page.exists():
        h, w = json.loads(annotations[doc_id]["image_dims"])[:2]
        width, height = Image.open(page).size
        print(doc_id, round(width / w, 3), round(height / h, 3))
