"""Fixtures here are SYNTHETIC test inputs only. They are never used for results."""
import pymupdf
import pytest

from invoice_extractor import baseline, config, dataset, evaluate, label_studio, ocr, pipeline, rules, split
from invoice_extractor.normalize import parse_amount, parse_date, parse_identifier
from invoice_extractor.schemas import Proposal


def test_dates_and_amounts():
    assert parse_date("12/16/88") == "1988-12-16"
    assert parse_date("March 5, 1992") == "1992-03-05"
    assert parse_date("5-Mar-92") == "1992-03-05"
    assert parse_date("99/99/99") is None
    assert parse_amount("$15,726.56") == "15726.56"
    assert parse_amount("(10.00)") == "-10.00"
    assert parse_amount("17795") is None
    assert parse_identifier("M10874-M-193") == "M10874-M-193"
    assert parse_identifier("NUMBER") is None


@pytest.mark.skipif(not config.ANNOTATION_DIR.exists(), reason="annotations not fetched")
def test_dataset_ids_and_annotations_match():
    ids = dataset.labeled_ids()
    assert len(ids) == len(set(ids)) == 350
    assert {p.stem for p in config.ANNOTATION_DIR.glob("*.json")} == set(ids)


def test_annotation_guard():
    with pytest.raises(PermissionError):
        dataset.load_annotations(["blocked"], dev_ids=set())


def test_split_is_exact_deterministic_and_keeps_duplicates_together():
    ids = [f"d{i:03d}" for i in range(350)]
    prints = {i: (i, int.from_bytes(__import__("hashlib").sha256(i.encode()).digest(), "big")) for i in ids}
    prints["d001"] = prints["d000"]
    groups = split.group_duplicates(prints)
    dev, test = split.assign(groups, 200, 42)
    assert (dev, test) == split.assign(groups, 200, 42)
    assert ("d000" in dev) == ("d001" in dev)
    manifest = {"development": dev, "test": test, "duplicate_groups": [["d000", "d001"]]}
    assert split.problems(manifest, ids) == []
    manifest["test"] = test[:-1] + [dev[0]]
    assert split.problems(manifest, ids)


@pytest.fixture
def scanned_pdf(tmp_path, monkeypatch):
    """Two-page image-only PDF."""
    monkeypatch.setattr(config, "PDF_DIR", tmp_path)
    monkeypatch.setattr(config, "PAGE_DIR", tmp_path / "pages")
    monkeypatch.setattr(config, "OCR_DIR", tmp_path / "ocr")
    out = pymupdf.open()
    for lines in (["ACME SUPPLY", "Invoice Number: 48213", "Invoice Date: 03/05/1992"],
                  ["Sales Tax: $8.00", "Amount Due: $108.00"]):
        source = pymupdf.open()
        page = source.new_page()
        for n, line in enumerate(lines):
            page.insert_text((72, 90 + 40 * n), line, fontsize=16)
        image = page.get_pixmap(dpi=200)
        out.new_page().insert_image(out[-1].rect, pixmap=image)
    out.save(tmp_path / "fixt0001.pdf")
    return "fixt0001"


@pytest.mark.parametrize("extractor", [baseline.extract, rules.extract])
def test_ocr_to_grounded_output(scanned_pdf, extractor):
    text = ocr.ocr_pdf(scanned_pdf)
    assert [p["page"] for p in text["pages"]] == [1, 2]
    record, proposals = pipeline.build(scanned_pdf, extractor(text), "test", "test")
    assert record["fields"]["invoice_number"] == "48213"
    assert record["fields"]["invoice_date"] == "1992-03-05"
    assert record["fields"]["amount_due"] == "108.00"
    assert record["fields"]["total_tax"] == "8.00"
    assert record["fields"]["purchase_order_number"] is None
    assert set(record["fields"]) == set(config.FIELDS)
    assert any(p["page"] == 2 for p in proposals)


def test_corrupt_pdf_raises(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PDF_DIR", tmp_path)
    monkeypatch.setattr(config, "OCR_DIR", tmp_path / "ocr")
    (tmp_path / "bad.pdf").write_bytes(b"not a pdf")
    with pytest.raises(Exception):
        ocr.ocr_pdf("bad")


def proposal(**changes):
    base = dict(proposal_id="p1", document_id="d", field="amount_due", value="10.00", page=1,
                bbox=[10, 10, 50, 20], width=100, height=200, source_text="x", ocr_confidence=0.9,
                confidence=0.9, rule="r", version="v", run_id="i", selected=True)
    return {**base, **changes}


def test_bad_box_rejected():
    with pytest.raises(ValueError):
        Proposal(**proposal(bbox=[10, 10, 500, 20]))


def test_scoring():
    assert evaluate.iou([0, 0, 2, 2], [1, 0, 3, 2]) == pytest.approx(1 / 3)
    gold = [{"value": "10.00", "box": [0.1, 0.05, 0.5, 0.1]}]
    assert evaluate.score_field(proposal(), gold, "amount_due") == ("correct", True)
    assert evaluate.score_field(proposal(page=2), gold, "amount_due") == ("correct", False)
    assert evaluate.score_field(proposal(value="11.00"), gold, "amount_due")[0] == "incorrect"
    assert evaluate.score_field(None, gold, "amount_due")[0] == "missed"
    assert evaluate.score_field(proposal(), [], "amount_due")[0] == "spurious"
    assert evaluate.score_field(proposal(page=2), [], "amount_due")[0] == "unknown"


def test_label_studio_round_trip():
    task = label_studio.make_task("d", 1, [proposal()])
    original = task["predictions"][0]["result"]
    assert original[0]["value"]["x"] == 10 and original[0]["value"]["height"] == 5
    unchanged = {**task, "id": 1, "annotations": [{"result": original}]}
    assert [c["action"] for c in label_studio.diff(unchanged, original)] == ["accept"]
    rejected = {**task, "id": 1, "annotations": [{"result": []}]}
    assert [c["action"] for c in label_studio.diff(rejected, original)] == ["reject"]
    assert label_studio.diff({**task, "id": 1, "annotations": []}, original) == []
