"""Run one system over one split and save outputs."""
import hashlib
from datetime import datetime, timezone

from . import baseline, config, dataset, ocr, rules, split
from .schemas import Extraction, Proposal
from .utils import git, read_jsonl, sha256, write_json, write_jsonl

SYSTEMS = {"baseline": (baseline.extract, "baseline-1"), "final": (rules.extract, rules.VERSION)}


def build(doc_id: str, candidates: list[dict], version: str, run_id: str):
    proposals = []
    for c in candidates:
        key = f"{doc_id}|{c['field']}|{c['page']}|{c['bbox']}|{c['rule']}"
        proposals.append(Proposal(proposal_id=hashlib.sha256(key.encode()).hexdigest()[:16],
                                  document_id=doc_id, version=version, run_id=run_id, **c).model_dump())
    fields = {name: None for name in config.FIELDS}
    fields.update({p["field"]: p["value"] for p in proposals if p["selected"]})
    record = Extraction(id=doc_id, filename=f"{doc_id}.pdf", fileurl=dataset.pdf_url(doc_id),
                        fields=fields).model_dump()
    return record, proposals


def require_freeze() -> str:
    """Test runs need a committed, unchanged code tree."""
    if git("status", "--porcelain", "--", "src", "pyproject.toml", "uv.lock", "data/manifest"):
        raise RuntimeError("Commit all code and the manifest before running on test")
    frozen = git("log", "-1", "--format=%H", "--", "src", "pyproject.toml", "uv.lock")
    if not frozen:
        raise RuntimeError("No frozen commit found")
    return frozen


def run(split_name: str, system: str) -> dict:
    manifest = split.load()
    frozen = require_freeze() if split_name == "test" else None
    out = config.OUTPUTS / split_name / system
    if split_name == "test" and (out / "extractions.jsonl").exists():
        raise FileExistsError("Test predictions already exist and are frozen")
    extract, version = SYSTEMS[system]
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    records, proposals, errors, seconds = [], [], [], 0.0
    for n, doc_id in enumerate(manifest[split_name], start=1):
        try:
            text = ocr.ocr_pdf(doc_id)
            seconds += text["seconds"]
            errors += [{"id": doc_id, "page": p["page"], "error": p["error"]}
                       for p in text["pages"] if p["error"]]
            record, found = build(doc_id, extract(text), version, run_id)
        except Exception as error:
            errors.append({"id": doc_id, "page": None, "error": str(error)})
            record, found = build(doc_id, [], version, run_id)
        records.append(record)
        proposals += found
        print(f"[{n}/{len(manifest[split_name])}] {doc_id}")
    write_jsonl(out / "extractions.jsonl", records)
    write_jsonl(out / "proposals.jsonl", proposals)
    write_jsonl(out / "errors.jsonl", errors)
    meta = {"run_id": run_id, "system": system, "version": version, "split": split_name,
            "frozen_commit": frozen, "documents": len(records),
            "failed": len({e["id"] for e in errors}), "ocr_seconds": round(seconds, 1),
            "files_sha256": {f: sha256(out / f) for f in ("extractions.jsonl", "proposals.jsonl")}}
    write_json(out / "run_meta.json", meta)
    return meta


def validate() -> list[str]:
    """Check every saved output against the contracts."""
    errors = []
    manifest = split.load()
    for out in sorted(config.OUTPUTS.glob("*/*")):
        try:
            records = [Extraction(**r) for r in read_jsonl(out / "extractions.jsonl")]
            if sorted(r.id for r in records) != sorted(manifest[out.parent.name]):
                errors.append(f"{out}: IDs do not match the {out.parent.name} split")
            for row in read_jsonl(out / "proposals.jsonl"):
                Proposal(**row)
        except Exception as error:
            errors.append(f"{out}: {error}")
    return errors
