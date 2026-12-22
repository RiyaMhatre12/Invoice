"""Score saved predictions against INV-CDIP annotations (which cover page 1 only)."""
import json

from . import config, dataset, split
from .normalize import compare_form
from .utils import git, read_jsonl, sha256, write_json


def iou(a: list[float], b: list[float]) -> float:
    w = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    h = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = w * h
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union else 0.0


def gold_fields(annotation: dict) -> dict:
    """{field: [ {value, box in 0..1} ]}. image_dims is read as [height, width, channels]."""
    height, width = json.loads(annotation["image_dims"])[:2]
    names = {label: name for name, label in config.FIELDS.items()}
    gold = {}
    for item in annotation["Fields"]:
        v = item["value"]
        b = v["bbox"]
        gold.setdefault(names[v["label"]], []).append({
            "value": compare_form(names[v["label"]], v["tag"]),
            "box": [b["xmin"] / width, b["ymin"] / height, b["xmax"] / width, b["ymax"] / height]})
    return gold


def score_field(prediction: dict | None, references: list[dict], field: str) -> tuple[str, bool]:
    """Return (outcome, jointly_correct)."""
    if prediction is None:
        return ("missed" if references else "true_absent"), False
    if not references:
        # an unannotated later page is unknown, not absent
        return ("unknown" if prediction["page"] > 1 else "spurious"), False
    value = compare_form(field, prediction["value"])
    matches = [r for r in references if r["value"] == value]
    if not matches:
        return "incorrect", False
    x1, y1, x2, y2 = prediction["bbox"]
    box = [x1 / prediction["width"], y1 / prediction["height"],
           x2 / prediction["width"], y2 / prediction["height"]]
    return "correct", prediction["page"] == 1 and any(iou(box, r["box"]) >= 0.5 for r in matches)


def prf(correct: int, predicted: int, expected: int) -> dict:
    precision = correct / predicted if predicted else None
    recall = correct / expected if expected else None
    f1 = None if precision is None or recall is None else (
        2 * precision * recall / (precision + recall) if precision + recall else 0.0)
    return {"precision": precision, "recall": recall, "f1": f1}


def summarise(outcomes: list[tuple[str, bool]]) -> dict:
    names = [o for o, _ in outcomes]
    counts = {k: names.count(k) for k in
              ("correct", "incorrect", "missed", "spurious", "unknown", "true_absent")}
    predicted = counts["correct"] + counts["incorrect"] + counts["spurious"]
    expected = counts["correct"] + counts["incorrect"] + counts["missed"]
    joint = sum(j for _, j in outcomes)
    return {**counts, **prf(counts["correct"], predicted, expected),
            "normalized_value_accuracy": counts["correct"] / expected if expected else None,
            "value_and_location": {"correct": joint, **prf(joint, predicted, expected)}}


def evaluate(split_name: str, system: str) -> dict:
    manifest = split.load()
    out = config.OUTPUTS / split_name / system
    meta = json.loads((out / "run_meta.json").read_text())
    for name, digest in meta["files_sha256"].items():
        if sha256(out / name) != digest:
            raise ValueError(f"{name} was modified after the run")
    if split_name == "test":
        for name in ("baseline", "final"):
            if not (config.OUTPUTS / "test" / name / "run_meta.json").exists():
                raise RuntimeError("Save BOTH test prediction sets before reading test annotations")
        if git("status", "--porcelain", "--", "outputs/test", "src"):
            raise RuntimeError("Commit test predictions (and leave src unchanged) before evaluating")
    ids = manifest[split_name]
    annotations = dataset.load_annotations(ids, set(manifest["development"]),
                                           allow_test=split_name == "test")
    selected = {(p["document_id"], p["field"]): p
                for p in read_jsonl(out / "proposals.jsonl") if p["selected"]}
    outcomes = {field: [] for field in config.FIELDS}
    per_document, disagreements = {}, []
    for doc_id in ids:
        gold = gold_fields(annotations[doc_id])
        per_document[doc_id] = {}
        for field in config.FIELDS:
            prediction = selected.get((doc_id, field))
            outcome, joint = score_field(prediction, gold.get(field, []), field)
            outcomes[field].append((outcome, joint))
            per_document[doc_id][field] = {"outcome": outcome, "value_and_location": joint}
            if outcome in ("incorrect", "missed", "spurious") or (outcome == "correct" and not joint):
                disagreements.append({"id": doc_id, "field": field, "outcome": outcome,
                                      "predicted": prediction and prediction["value"],
                                      "reference": [r["value"] for r in gold.get(field, [])]})
    report = {"split": split_name, "system": system, "run": meta,
              "attempted": len(ids), "failed": meta["failed"], "scored": len(per_document),
              "overall_micro": summarise([o for rows in outcomes.values() for o in rows]),
              "per_field": {f: summarise(rows) for f, rows in outcomes.items()}}
    folder = config.ROOT / "reports" / split_name
    write_json(folder / f"{system}_results.json", report)
    write_json(folder / f"{system}_per_document.json", per_document)
    write_json(folder / f"{system}_disagreements.json", disagreements)
    return report
