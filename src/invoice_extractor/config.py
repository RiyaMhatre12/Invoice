"""Shared constants and paths. Change behaviour here, not inside modules."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
PDF_DIR = DATA / "pdfs"
PAGE_DIR = DATA / "pages"
OCR_DIR = DATA / "ocr"
IDS_FILE = DATA / "inv_cdip" / "labeled_ids.txt"
ANNOTATION_DIR = DATA / "inv_cdip" / "annotation"
MANIFEST = DATA / "manifest" / "split_manifest.json"
ARTIFACTS = ROOT / "artifacts"
OUTPUTS = ROOT / "outputs"

# our field name -> INV-CDIP annotation label
FIELDS = {
    "invoice_number": "Invoice_number",
    "purchase_order_number": "Purchase_order",
    "invoice_date": "Invoice_date",
    "due_date": "due_date",
    "amount_due": "amount_due",
    "total_tax": "total_tax_amount",
    "total_amount": "total_amount",
}
DATE_FIELDS = {"invoice_date", "due_date"}
AMOUNT_FIELDS = {"amount_due", "total_tax", "total_amount"}

DPI = 200          # the dataset's own script renders at 200 DPI
SEED = 42
DEV_SIZE = 200
TEST_SIZE = 150
TESSERACT_CONFIG = "--oem 1 --psm 3"
# NOT verified: the dataset's download script ships with '<placeholder>' here.
# Override with the INVOICE_PDF_URL environment variable if it fails.
PDF_URL = "https://download.industrydocuments.ucsf.edu/{a}/{b}/{c}/{d}/{id}/{id}.pdf"
DOC_PAGE_URL = "https://www.industrydocuments.ucsf.edu/docs/{id}"
