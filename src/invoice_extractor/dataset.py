"""Download scans and load annotations with a development/test guard."""
import json
import os
import time
import urllib.request

from . import config
from .utils import sha256, write_json


def labeled_ids() -> list[str]:
    return [x.strip() for x in config.IDS_FILE.read_text().splitlines() if x.strip()]


def pdf_url(doc_id: str) -> str:
    template = os.environ.get("INVOICE_PDF_URL", config.PDF_URL)
    a, b, c, d = doc_id[:4]
    return template.format(a=a, b=b, c=c, d=d, id=doc_id)


def download(delay: float = 1.0) -> list[str]:
    """Download missing PDFs. Returns IDs that failed. Safe to re-run."""
    config.PDF_DIR.mkdir(parents=True, exist_ok=True)
    failed = []
    for doc_id in labeled_ids():
        target = config.PDF_DIR / f"{doc_id}.pdf"
        if target.exists():
            continue
        try:
            request = urllib.request.Request(pdf_url(doc_id), headers={"User-Agent": "invoice-extractor"})
            with urllib.request.urlopen(request, timeout=60) as response:
                body = response.read()
            if not body.startswith(b"%PDF"):
                raise ValueError("response is not a PDF")
            target.write_bytes(body)
            print("ok", doc_id)
        except Exception as error:  # one bad document must not stop the batch
            print("FAILED", doc_id, error)
            failed.append(doc_id)
        time.sleep(delay)
    write_json(config.ARTIFACTS / "download_report.json", {
        "failed": failed,
        "sha256": {p.stem: sha256(p) for p in sorted(config.PDF_DIR.glob("*.pdf"))},
    })
    return failed


def load_annotations(doc_ids: list[str], dev_ids: set[str], allow_test: bool = False) -> dict:
    """Return {id: annotation}. Refuses non-development IDs unless allow_test."""
    forbidden = set(doc_ids) - set(dev_ids)
    if forbidden and not allow_test:
        raise PermissionError(f"Refusing to read {len(forbidden)} non-development annotation(s)")
    return {i: json.loads((config.ANNOTATION_DIR / f"{i}.json").read_text()) for i in doc_ids}
