"""Label Studio config, task export and review import."""
import json
from pathlib import Path

from . import config
from .schemas import ReviewChange
from .utils import read_jsonl, write_json, write_jsonl


def labeling_config() -> str:
    labels = "\n".join(f'    <Label value="{name}"/>' for name in config.FIELDS)
    return f"""<View>
  <RectangleLabels name="field" toName="scan">
{labels}
  </RectangleLabels>
  <TextArea name="value" toName="scan" perRegion="true" editable="true" maxSubmissions="1"
            placeholder="Normalised value"/>
  <Image name="scan" valueList="$pages" zoom="true" zoomControl="true"/>
</View>
"""


def to_percent(p: dict) -> dict:
    x1, y1, x2, y2 = p["bbox"]
    return {"x": 100 * x1 / p["width"], "y": 100 * y1 / p["height"],
            "width": 100 * (x2 - x1) / p["width"], "height": 100 * (y2 - y1) / p["height"], "rotation": 0}


def make_task(doc_id: str, page_count: int, proposals: list[dict]) -> dict:
    results = []
    for p in proposals:
        common = {"id": p["proposal_id"], "to_name": "scan", "item_index": p["page"] - 1,
                  "original_width": p["width"], "original_height": p["height"]}
        box = to_percent(p)
        results.append({**common, "from_name": "field", "type": "rectanglelabels",
                        "value": {**box, "rectanglelabels": [p["field"]]}})
        results.append({**common, "from_name": "value", "type": "textarea",
                        "value": {**box, "text": [p["value"]]}})
    pages = [f"/data/local-files/?d=pages/{doc_id}/page_{n}.png" for n in range(1, page_count + 1)]
    return {"data": {"document_id": doc_id, "pages": pages},
            "predictions": [{"model_version": "final", "result": results}]}


def export_tasks(count: int = 20) -> int:
    """Pick a varied development subset: spread evenly from fewest to most fields found."""
    out = config.OUTPUTS / "development" / "final"
    records = read_jsonl(out / "extractions.jsonl")
    records.sort(key=lambda r: (sum(v is not None for v in r["fields"].values()), r["id"]))
    step = max(len(records) // count, 1)
    chosen = records[::step][:count]
    proposals = [p for p in read_jsonl(out / "proposals.jsonl") if p["selected"]]
    tasks = []
    for r in chosen:
        pages = len(list((config.PAGE_DIR / r["id"]).glob("page_*.png")))
        tasks.append(make_task(r["id"], pages, [p for p in proposals if p["document_id"] == r["id"]]))
    folder = config.ROOT / "label_studio"
    (folder / "labeling_config.xml").write_text(labeling_config())
    write_json(folder / "import_tasks.json", tasks)
    return len(tasks)


def regions(results: list[dict]) -> dict:
    found = {}
    for r in results:
        item = found.setdefault(r["id"], {"page": r.get("item_index", 0) + 1})
        v = r["value"]
        item["box"] = [round(v[k], 2) for k in ("x", "y", "width", "height")]
        if r["type"] == "rectanglelabels":
            item["field"] = v["rectanglelabels"][0]
        if r["type"] == "textarea":
            item["value"] = v["text"][0] if v["text"] else None
    return found


def diff(task: dict, original: list[dict]) -> list[dict]:
    """Compare a reviewed task with the proposals originally sent."""
    done = [a for a in task.get("annotations", []) if not a.get("was_cancelled")]
    if not done:
        return []  # not reviewed: never count as rejected
    before, after = regions(original), regions(done[-1]["result"])
    changes = []
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key), after.get(key)
        if old is None:
            action = "add"
        elif new is None:
            action = "reject"
        elif old.get("field") != new.get("field"):
            action = "correct_field"
        else:
            value_changed = old.get("value") != new.get("value")
            box_changed = old["page"] != new["page"] or max(
                abs(a - b) for a, b in zip(old["box"], new["box"])) > 0.1
            action = ("correct_value_and_box" if value_changed and box_changed else
                      "correct_value" if value_changed else "correct_box" if box_changed else "accept")
        changes.append(ReviewChange(
            task_id=task.get("id", ""), document_id=task["data"]["document_id"], proposal_id=key,
            action=action, field=(new or old).get("field"), page=(new or old)["page"],
            original_value=old and old.get("value"), corrected_value=new and new.get("value"),
            original_box=old and old["box"], corrected_box=new and new["box"]).model_dump())
    return changes


def import_reviews(export_path: Path) -> int:
    folder = config.ROOT / "label_studio"
    originals = {t["data"]["document_id"]: t["predictions"][0]["result"]
                 for t in json.loads((folder / "import_tasks.json").read_text())}
    changes = []
    for task in json.loads(export_path.read_text()):
        changes += diff(task, originals[task["data"]["document_id"]])
    write_jsonl(folder / "review_changes.jsonl", changes)
    return len(changes)
