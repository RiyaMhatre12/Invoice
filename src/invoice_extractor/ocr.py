"""Render every PDF page and OCR it. Coordinates are rendered-image pixels, origin top-left."""
import json
import time

import pymupdf
import pytesseract
from PIL import Image

from . import config


def render(page: "pymupdf.Page") -> Image.Image:
    pix = page.get_pixmap(dpi=config.DPI, colorspace=pymupdf.csGRAY)
    return Image.frombytes("L", (pix.width, pix.height), pix.samples)


def read_words(image: Image.Image) -> list[dict]:
    data = pytesseract.image_to_data(image, config=config.TESSERACT_CONFIG,
                                     output_type=pytesseract.Output.DICT, timeout=180)
    words = []
    for i, text in enumerate(data["text"]):
        conf = float(data["conf"][i])
        if not text.strip() or conf < 0:
            continue
        x, y, w, h = (data[k][i] for k in ("left", "top", "width", "height"))
        words.append({"text": text.strip(), "conf": round(conf / 100, 4), "bbox": [x, y, x + w, y + h],
                      "line": [data["block_num"][i], data["par_num"][i], data["line_num"][i]]})
    return words


def ocr_pdf(doc_id: str, use_cache: bool = True) -> dict:
    cache = config.OCR_DIR / f"{doc_id}.json"
    if use_cache and cache.exists():
        return json.loads(cache.read_text())
    start = time.perf_counter()
    pages = []
    with pymupdf.open(config.PDF_DIR / f"{doc_id}.pdf") as doc:
        for number, page in enumerate(doc, start=1):
            image = render(page)
            out = config.PAGE_DIR / doc_id / f"page_{number}.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            image.save(out)
            try:
                words, error = read_words(image), None
            except Exception as exc:
                words, error = [], str(exc)
            pages.append({"page": number, "width": image.width, "height": image.height,
                          "words": words, "error": error})
    record = {"id": doc_id, "pages": pages, "seconds": round(time.perf_counter() - start, 3),
              "engine": "tesseract", "engine_version": str(pytesseract.get_tesseract_version()),
              "dpi": config.DPI, "config": config.TESSERACT_CONFIG}
    config.OCR_DIR.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(record))
    return record
