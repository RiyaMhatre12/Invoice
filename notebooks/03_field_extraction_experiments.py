# ---
# jupyter:
#   jupytext:
#     formats: py:percent
# ---
# %% [markdown]
# Compares three extractor versions on DEVELOPMENT documents, in memory.
# Nothing is saved and the frozen code is not changed.
# rules-0.1 is recreated by switching off the "P.O. Box" filter added in rules-0.2.

# %%
from invoice_extractor import baseline, config, dataset, evaluate, ocr, pipeline, rules, split

dev = split.load()["development"]
annotations = dataset.load_annotations(dev, set(dev))
records = {i: ocr.ocr_pdf(i) for i in dev}


def score(extract):
    outcomes = {f: [] for f in config.FIELDS}
    for doc_id in dev:
        _, proposals = pipeline.build(doc_id, extract(records[doc_id]), "experiment", "notebook")
        chosen = {p["field"]: p for p in proposals if p["selected"]}
        gold = evaluate.gold_fields(annotations[doc_id])
        for field in config.FIELDS:
            outcomes[field].append(evaluate.score_field(chosen.get(field), gold.get(field, []), field))
    overall = evaluate.summarise([o for rows in outcomes.values() for o in rows])
    return overall, {f: evaluate.summarise(rows) for f, rows in outcomes.items()}


def find_labels_without_box_filter(words, phrase):
    parts = [rules.clean(p) for p in phrase.split()]
    tokens = [rules.clean(w["text"]) for w in words]
    for i in range(len(tokens) - len(parts) + 1):
        if tokens[i:i + len(parts)] == parts:
            if i and tokens[i - 1] in rules.BLOCKED_PREVIOUS.get(phrase, set()):
                continue
            yield words[i:i + len(parts)]


# %%
results = {"baseline": score(baseline.extract)}
current = rules.find_labels
rules.find_labels = find_labels_without_box_filter
results["rules-0.1"] = score(rules.extract)
rules.find_labels = current
results["rules-0.2"] = score(rules.extract)

# %% Overall
for name, (overall, _) in results.items():
    print(name, {k: round(overall[k], 3) for k in ("precision", "recall", "f1")})

# %% F1 per field
print("field".ljust(24), *[n.ljust(10) for n in results])
for field in config.FIELDS:
    print(field.ljust(24), *[str(round(r[1][field]["f1"] or 0, 2)).ljust(10) for r in results.values()])
