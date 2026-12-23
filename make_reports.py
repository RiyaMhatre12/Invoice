"""Write the comparison report, error analysis and README sections from saved results.

Run from the 'submission' folder:  uv run python make_reports.py
It only reads saved results. It does not run or change the extraction.
"""
import json
import re
from pathlib import Path

from invoice_extractor import config, split

ROOT = config.ROOT
SYSTEMS = ("baseline", "final")


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def save(path, text):
    (ROOT / path).write_text(text, encoding="utf-8", newline="\n")
    print("wrote", path)


def num(value):
    return "n/a" if value is None else f"{value:.3f}"


def table(head, rows):
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def replace_section(text, title_start, new):
    pattern = rf"^## {re.escape(title_start)}.*?(?=^## |\Z)"
    if re.search(pattern, text, flags=re.M | re.S):
        return re.sub(pattern, lambda _: new + "\n\n", text, count=1, flags=re.M | re.S)
    return text.rstrip() + "\n\n" + new + "\n"


res = {(s, n): load(f"reports/{s}/{n}_results.json") for s in ("development", "test") for n in SYSTEMS}

overall = table(
    ["Split", "System", "Precision", "Recall", "F1", "Value+location F1", "Correct", "Incorrect",
     "Missed", "Spurious", "Unknown"],
    [[s, n, num(o["precision"]), num(o["recall"]), num(o["f1"]), num(o["value_and_location"]["f1"]),
      o["correct"], o["incorrect"], o["missed"], o["spurious"], o["unknown"]]
     for (s, n), r in res.items() for o in [r["overall_micro"]]])

per_field = table(
    ["Field", "Baseline P / R / F1", "Final P / R / F1", "Change in F1"],
    [[f, *(" / ".join(num(res[("test", n)]["per_field"][f][k]) for k in ("precision", "recall", "f1"))
           for n in SYSTEMS),
      f"{(res[('test', 'final')]['per_field'][f]['f1'] or 0) - (res[('test', 'baseline')]['per_field'][f]['f1'] or 0):+.3f}"]
     for f in config.FIELDS])

counts = table(
    ["Field", "Correct", "Incorrect", "Missed", "Spurious", "Unknown", "Normalised value accuracy",
     "Correct value and location"],
    [[f, m["correct"], m["incorrect"], m["missed"], m["spurious"], m["unknown"],
      num(m["normalized_value_accuracy"]), m["value_and_location"]["correct"]]
     for f, m in res[("test", "final")]["per_field"].items()])

test_ids = split.load()["test"]
ocr = [json.loads((config.OCR_DIR / f"{i}.json").read_text()) for i in test_ids]
multipage = sum(len(d["pages"]) > 1 for d in ocr)
pages = sum(len(d["pages"]) for d in ocr)
seconds = sum(d["seconds"] for d in ocr)
engine = ocr[0]["engine_version"]
commit = res[("test", "final")]["run"]["frozen_commit"]

run_table = table(
    ["System", "Attempted", "Failed", "Scored", "Frozen commit"],
    [[n, r["attempted"], r["failed"], r["scored"], r["run"]["frozen_commit"][:7]]
     for n in SYSTEMS for r in [res[("test", n)]]])

save("reports/comparison_report.md", f"""# Baseline versus final

Test predictions were saved and committed before scoring. Nothing was changed after scoring.

## Overall (micro average)
{overall}

## Test, per field
{per_field}

## Test, final system counts
{counts}

## Run
{run_table}

Test documents: {len(test_ids)}, {pages} pages, {multipage} with more than one page.
Rendering plus OCR: {seconds:.1f} s in total, {seconds / len(test_ids):.2f} s per document (shared by both
systems; extraction time was not measured). CPU only, so there is no GPU memory figure.

## Reading the results
- The final rules find more values than the baseline (higher recall) but are wrong more often (lower precision).
- Check the per-field change column: a field with a negative change is worse than the baseline.
- The rules were adjusted on development documents only, so compare development and test rows to see the gap.
- Scores depend on INV-CDIP annotations, which cover page 1 only and appear to be incomplete in places.
- No vendor or layout breakdown: the annotations used here carry no vendor or layout label.
""")

rows = load("reports/test/final_disagreements.json")
examples = []
for field in config.FIELDS:
    found = [r for r in rows if r["field"] == field and r["outcome"] == "incorrect"][:2]
    examples += [[field, r["id"], r["predicted"], ", ".join(r["reference"])] for r in found]

save("reports/error_analysis.md", f"""# Error analysis

## Causes observed on development documents
These were seen by inspecting development files. They are not measured shares of all errors.

| Cause | Example | Status |
|---|---|---|
| "P.O. Box" in an address read as a purchase order | many documents | Fixed in rules-0.2 |
| Phone number read as a purchase order | rnfb0105 | Open |
| Gross total chosen instead of net payable total | rnfb0105 | Open |
| Day/month date read as US month/day | krbj0062 | Open |
| No proposals although values are readable to a person | ffyb0108 | Open, cause not checked |
| OCR read a decimal point as a comma | lhvm0029 | Open |
| Label and amount on separate lines, or zero not found | total_tax | Open |
| Reference "00" does not match prediction "0.00" | total_tax | Scoring limitation |
| Correct value with no annotation is counted as spurious | krbj0062 | Annotation limitation |

## Test counts (final system)
{counts}

## Examples of incorrect test values
Picked automatically (first two per field), after the code was frozen. Causes were not investigated.

{table(["Field", "Document", "Predicted", "Annotated"], examples)}

## Failed experiments and limits of them
- rules-0.1 made purchase orders worse than the baseline on development (F1 0.26 to 0.21), mostly from P.O. Box.
  rules-0.2 fixed that specific cause (development F1 0.33).
- A trained model, image preprocessing and vendor templates were not tried.
""")

readme = (ROOT / "README.md").read_text(encoding="utf-8")
readme = replace_section(readme, "Status", f"""## Status (23 Dec 2026)

| Item | State |
|---|---|
| Scans | 350 downloaded. The bulk download failed (expired server certificate), so `browser_download.py` clicks the UCSF website's own download buttons |
| Split | Frozen: 200 development, 150 test |
| Runs | Baseline and final on development and test |
| Label Studio | 3 development invoices reviewed: accept, correct value, correct box, reject, add |
| Notebooks | Written, not run |""")
readme = replace_section(readme, "Results", f"""## Results

{overall}

Test, per field:

{per_field}

Frozen code commit: `{commit}` (tag `final-frozen`). Tesseract {engine}. Test OCR: {seconds / len(test_ids):.2f} s per document.

Details: [comparison report](reports/comparison_report.md), [error analysis](reports/error_analysis.md),
[screenshots](evidence/screenshots/) (excerpts of scans from the UCSF Industry Documents Library).""")
note = "- The annotation viewed before the split (`nspc0030`) landed in the **test** set."
if note not in readme:
    readme = replace_section(readme, "Disclosure", re.search(
        r"^## Disclosure.*?(?=^## |\Z)", readme, flags=re.M | re.S).group().rstrip() + "\n" + note)
save("README.md", readme)

model = load("artifacts/model_config.json")
model["models"][0].pop("engine_version_in_build_sandbox", None)
model["models"][0]["engine_version"] = engine
save("artifacts/model_config.json", json.dumps(model, indent=2) + "\n")

process = (ROOT / "PROCESS.md").read_text(encoding="utf-8")
if "Test run and scoring" not in process:
    f1 = {n: res[("test", n)]["overall_micro"]["f1"] for n in SYSTEMS}
    save("PROCESS.md", process.rstrip() + f"\n- Test run and scoring at frozen commit {commit[:7]}: "
         f"baseline F1 {f1['baseline']:.3f}, final F1 {f1['final']:.3f}. No changes after scoring.\n")