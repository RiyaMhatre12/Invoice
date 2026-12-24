"""Add captions, data-contract examples, recommendations and notes. Reads saved files only.

Run from the 'submission' folder:  uv run python finish_docs.py
"""
import json
import subprocess
from pathlib import Path

DOC = "rnfb0105"


def read(path):
    return Path(path).read_text(encoding="utf-8-sig")


def rows(path):
    return [json.loads(line) for line in read(path).splitlines() if line.strip()]


def write(path, text):
    Path(path).write_text(text, encoding="utf-8", newline="\n")
    print("wrote", path)


def append(path, heading, body):
    text = read(path).replace("\r\n", "\n")
    if heading not in text:
        write(path, text.rstrip() + f"\n\n{heading}\n{body}\n")


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


# 1. Screenshot captions
captions = {
    "01_proposals": "Suggested boxes loaded on the scan (document krbj0062, task 20).",
    "02_corrected_value": "Corrected value: invoice_date 1996-01-03 to 1996-03-01 (krbj0062, task 20).",
    "03_added_fields": "Missed fields added by hand (ffyb0108, task 1).",
    "04_before_reject": "Suggestions before review: a phone number proposed as purchase order (rnfb0105, task 9).",
    "05_accepted": "Accepted suggestion (krbj0062, task 20).",
    "06_rejected_and_box_corrected": "Phone-number suggestion rejected and total_amount box moved to the net total (rnfb0105, task 9).",
}
body = "# Label Studio screenshots\nScan excerpts come from the UCSF Industry Documents Library.\n"
for name, caption in captions.items():
    if Path(f"evidence/screenshots/{name}.png").exists():
        body += f"\n## {name}\n{caption}\n\n![{caption}](screenshots/{name}.png)\n"
    else:
        print("MISSING screenshot:", name)
write("evidence/README.md", body)

# 2. Real examples for the data contracts
record = next(r for r in rows("outputs/development/final/extractions.jsonl") if r["id"] == DOC)
proposal = next(p for p in rows("outputs/development/final/proposals.jsonl")
                if p["document_id"] == DOC and p["selected"])
task = next(t for t in json.loads(read("label_studio/import_tasks.json")) if t["data"]["document_id"] == DOC)
task["predictions"][0]["result"] = task["predictions"][0]["result"][:2]
export = next(t for t in json.loads(read("label_studio/reviewed_export.json")) if t["data"]["document_id"] == DOC)
reviewed = {"id": export["id"], "data": export["data"], "annotations": [
    {"id": a["id"], "result": a["result"][:2]} for a in export["annotations"][-1:]]}
change = next(c for c in rows("label_studio/review_changes.jsonl") if c["document_id"] == DOC)

examples = f"Real records for document `{DOC}`. Task and export examples are shortened.\n"
for title, value in [("Extraction record", record), ("Grounded proposal", proposal),
                     ("Label Studio import task", task), ("Reviewed export", reviewed),
                     ("Review change", change)]:
    examples += f"\n### {title}\n```json\n{json.dumps(value, indent=2)}\n```\n"
append("DATA_CONTRACTS.md", "## Real examples", examples)

# 3. File URL note
note = ("`fileurl` is the UCSF download-server address for each ID. Requests to it failed here with an "
        "expired certificate. The working document page is `https://www.industrydocuments.ucsf.edu/docs/<id>`.")
append("DATA_CONTRACTS.md", "## About fileurl", note)

# 4. Recommendations, from the saved test results
res = {n: json.loads(read(f"reports/test/{n}_results.json")) for n in ("baseline", "final")}
final = res["final"]["per_field"]
date, po, total = (final[f] for f in ("invoice_date", "purchase_order_number", "total_amount"))
overall = res["final"]["overall_micro"]
append("reports/comparison_report.md", "## Recommendations", f"""
**Where proposals help.** As suggestions that a person checks. Invoice date is the strongest field
(test precision {date['precision']:.2f}, recall {date['recall']:.2f}).

**Where manual work remains.** Every value still needs review: overall precision is {overall['precision']:.2f} and recall
{overall['recall']:.2f}, so many fields are wrong or missing. Purchase order (precision {po['precision']:.2f}) and total amount
(precision {total['precision']:.2f}) need the most care. This is not ready for unattended processing.

**What to try next.** Join words that OCR splits, try deskew and denoise, handle day-first dates, reject
phone numbers as purchase orders, prefer the net payable total, then try a small layout-aware model.

## Document counts
| System | Attempted | Completed | Failed | Scored |
|---|---|---|---|---|
""" + "\n".join(f"| {n} | {r['attempted']} | {r['attempted'] - r['failed']} | {r['failed']} | {r['scored']} |"
                for n, r in res.items()))

# 5. Key events for the process log, from Git and the run records
split_time = git("log", "-1", "--date=iso", "--format=%ad", "--", "data/manifest/split_manifest.json")
frozen = res["final"]["run"]["frozen_commit"]
frozen_time = git("log", "-1", "--date=iso", "--format=%ad", frozen)
run_id = res["baseline"]["run"]["run_id"]
append("PROCESS.md", "## Key events", f"""- Split committed: {split_time}
- Frozen solution commit {frozen[:7]}: {frozen_time}
- First test run (UTC run id): {run_id}; scored the same day.
- After testing: reports, notebooks and documentation only. Extraction code and rules were not changed.""")

changed = git("diff", "final-frozen", "--stat", "--", "src", "uv.lock", "pyproject.toml", "data/manifest")
assert not changed, "Code or split differs from final-frozen:\n" + changed

append("README.md", "## Evidence and recommendations",
       "[Captioned screenshots](evidence/README.md), [recommendations](reports/comparison_report.md#recommendations), "
       "[real data examples](DATA_CONTRACTS.md#real-examples). " + note)
