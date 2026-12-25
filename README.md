# InvoiceLens: Invoice Understanding and Extraction

Offline extraction of seven invoice fields from scanned PDFs, with grounded bounding boxes and Label Studio review.

## Status (23 Dec 2026)

| Item | State |
|---|---|
| Scans | 350 downloaded. The bulk download failed (expired server certificate), so `browser_download.py` clicks the UCSF website's own download buttons |
| Split | Frozen: 200 development, 150 test |
| Runs | Baseline and final on development and test |
| Label Studio | 3 development invoices reviewed: accept, correct value, correct box, reject, add |
| Notebooks | Run on development documents; output in reports/notebooks/ |

## Chosen fields

| Field | Why |
|---|---|
| `invoice_number` | Primary key for matching and duplicate-payment checks |
| `purchase_order_number` | Links the invoice to what was ordered |
| `invoice_date` | Accounting period and payment terms |
| `due_date` | Payment scheduling |
| `amount_due` | What must be paid now |
| `total_tax` | Tax reporting; annotation label total_tax_amount |
| `total_amount` | Annotated in INV-CDIP and often confused with amount_due |

## Architecture

PDF -> PyMuPDF render (200 DPI, grayscale) -> Tesseract words and boxes -> keyword candidates ->
typed validation and normalisation -> ranking -> proposals + JSONL record -> Label Studio -> evaluation.

There is no trained model. Rules are offline, explainable and need no GPU. A small layout model should
only be added if development errors show that selection, not OCR, is the limit.

## Dataset

[INV-CDIP](https://github.com/salesforce/inv-cdip): 350 annotated invoices from the UCSF Industry Documents
Library. The repository is archived. Licence CC BY-NC 4.0 (non-commercial); the underlying documents have
their own copyright terms. Scans and annotations are not committed here.

Important limits:
- Only **page 1** is annotated. An unannotated value predicted from a later page is scored "unknown".
- The dataset's download script has no server address, and `uv run invoice download` failed here
  because the download server's certificate had expired.

To get the scans, after Setup run this (it needs Google Chrome, and clicks the UCSF website's own
download buttons with certificate checking on):

```bash
uv run --with playwright python browser_download.py
```

## Setup

Needs Python 3.11 or 3.12, [uv](https://docs.astral.sh/uv/) and Tesseract 5. CPU only.
Install Tesseract with `sudo apt install tesseract-ocr`, `brew install tesseract`, or a Windows installer
(add it to PATH).

```bash
uv sync --locked
git clone https://github.com/salesforce/inv-cdip ../inv-cdip
git -C ../inv-cdip checkout 80a7c2cfb6838f4a02d04257444b528837d6fda9
cp -r ../inv-cdip/annotation data/inv_cdip/annotation
uv run pytest
```

**Re-running scoring without inference:** the saved predictions are in `outputs/`, but scoring compares them
with the reference annotations, which are not committed. Copy them as shown above (the `cp -r` line), then run
`uv run invoice evaluate test baseline` and `uv run invoice evaluate test final`. Without the annotations,
validation commands (`validate-split`, `validate`) still work, and one test is skipped
("annotations not fetched"). Re-running scoring does not need the scans or Tesseract.

## Workflow (run in this order)

```bash
uv run --with playwright python browser_download.py   # fetch PDFs; safe to re-run
# The split is already committed. Do NOT run `invoice split` again.
git add data/manifest artifacts && git commit -m "Freeze 200/150 split"
git log -1 --format=%H           # record this and the manifest SHA-256 below
uv run invoice validate-split

uv run invoice run development baseline
uv run invoice run development final
uv run invoice evaluate development baseline
uv run invoice evaluate development final
uv run invoice validate
```

Then improve `rules.py` using the notebooks (development only). `baseline.py` stays unchanged.
Notebooks: `uv run jupytext --to notebook --output /tmp/01.ipynb notebooks/01_dataset_exploration.py`,
or open the `.py` in VS Code and run cell by cell.

### Label Studio review
Label Studio is installed separately so it does not affect the lock file.

```bash
uv run invoice ls-export
export LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true
export LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT="$PWD/data"
uvx --python 3.12 label-studio@1.23.2 start
```
On Windows, set the two variables with `$env:NAME="value"`. If startup fails with
`Unknown option 'send_default_pii'`, put the lines `SENTRY_DSN=` and `FRONTEND_SENTRY_DSN=` in the
`.env` file in the Label Studio data folder shown in the startup log.
To edit suggestions, select a task and use **Create Annotations From Predictions**.
1. Create a project; paste `label_studio/labeling_config.xml` under Settings, Labeling Interface.
2. Settings, Cloud Storage, add **Local files** with path `$PWD/data/pages` (do not sync it).
3. Import `label_studio/import_tasks.json`.
4. Accept, delete, edit or add regions, then submit. Export as **JSON** to `label_studio/reviewed_export.json`.
5. `uv run invoice ls-import label_studio/reviewed_export.json`

### Final test (only after development and review are finished)
```bash
git commit -am "Freeze final solution"
uv run invoice run test baseline
uv run invoice run test final
git add outputs/test && git commit -m "Save test predictions before scoring"
uv run invoice evaluate test baseline
uv run invoice evaluate test final
```
The code refuses to score test documents until both prediction sets exist and are committed.

## Split method
Pages are grouped if the files are identical or first-page 256-bit difference hashes differ in at most 10 bits.
Groups are ordered by SHA-256 of `42:<first id>` and fill development up to exactly 200. No labels or
model results are used. The hash threshold is a first choice: look at the listed duplicate groups before committing.
Vendor and layout coverage are not balanced, and INV-CDIP annotations carry no vendor label.

- Manifest SHA-256: `c3034741f9a86da1dbb2193b52c248e046b260e095a44107104e488f758d6741`
- Freeze commit: `80e72fac96323b58f87963c3ea9a091f9aa9fb12`

## Disclosure
Before any split existed, the coding assistant counted field labels across all 350 annotations and printed
one annotation (`nspc0030`) to learn the file format. That document may land in test. Its label words
"TOTAL DUE" and "YOUR ORDER" appear in the keyword list.
- The annotation viewed before the split (`nspc0030`) landed in the **test** set.

## Results

| Split | System | Precision | Recall | F1 | Value+location F1 | Correct | Incorrect | Missed | Spurious | Unknown |
|---|---|---|---|---|---|---|---|---|---|---|
| development | baseline | 0.749 | 0.258 | 0.384 | 0.282 | 185 | 52 | 480 | 10 | 7 |
| development | final | 0.663 | 0.463 | 0.545 | 0.366 | 332 | 106 | 279 | 63 | 17 |
| test | baseline | 0.735 | 0.255 | 0.379 | 0.278 | 139 | 41 | 365 | 9 | 4 |
| test | final | 0.629 | 0.435 | 0.514 | 0.341 | 237 | 83 | 225 | 57 | 9 |

Test, per field:

| Field | Baseline P / R / F1 | Final P / R / F1 | Change in F1 |
|---|---|---|---|
| invoice_number | 0.778 / 0.340 / 0.473 | 0.636 / 0.486 / 0.551 | +0.078 |
| purchase_order_number | 0.550 / 0.297 / 0.386 | 0.355 / 0.297 / 0.324 | -0.062 |
| invoice_date | 0.900 / 0.304 / 0.455 | 0.906 / 0.520 / 0.661 | +0.206 |
| due_date | 1.000 / 0.042 / 0.080 | 0.778 / 0.292 / 0.424 | +0.344 |
| amount_due | 0.688 / 0.169 / 0.272 | 0.614 / 0.415 / 0.495 | +0.224 |
| total_tax | 0.600 / 0.290 / 0.391 | 0.591 / 0.419 / 0.491 | +0.099 |
| total_amount | 0.542 / 0.135 / 0.217 | 0.421 / 0.333 / 0.372 | +0.155 |

Frozen code commit: `9b32f9f1522a6483b7f0d88ad4cc81fe56be9ac6` (tag `final-frozen`). Tesseract 5.5.6.20261219. Test OCR: 0.84 s per document.

Details: [comparison report](reports/comparison_report.md), [error analysis](reports/error_analysis.md),
[screenshots](evidence/screenshots/) (excerpts of scans from the UCSF Industry Documents Library).

## Known limitations
- Handwriting and stamps will often defeat Tesseract.
- No deskew or denoise yet; add only if development results justify it.
- Ambiguous numeric dates are read as US month/day; two-digit years 30-99 become 19xx.
- Values on the line above their label, and table-column layouts, are likely missed.
- Confidence is a ranking score, not a probability.
- A bare "total" fills `total_amount`, never `amount_due`.
- One annotated value per field per document, so repeated occurrences elsewhere fail the location check.
- Vendor and layout breakdowns, peak GPU memory (no GPU used) and vendor templates are not implemented.
- PyMuPDF is AGPL-3.0 (or commercial); check that this suits your use.

## Documents
[DATA_CONTRACTS.md](DATA_CONTRACTS.md), [PROCESS.md](PROCESS.md), [demo outline](evidence/DEMO.md),
[agent traces](agent_traces/README.md), [schemas](schemas/), [Label Studio config](label_studio/labeling_config.xml).

## Model
Tesseract 5.5.6 LSTM, eng traineddata 4.00.00alpha:eng:synth20170629, Apache-2.0. At most about 0.4 million parameters (upper bound from the 401,636-byte LSTM component; exact count not determined). No other model is used.

## Future improvements
- Join values that OCR splits into several words, and try deskew and denoise.
- Handle day-first dates and skip phone numbers as purchase orders.
- Prefer the net payable total over the gross total.
- Balance vendors and layouts in the split if labels for them become available.

## Deliverables
[Split manifest](data/manifest/split_manifest.json), [outputs](outputs/), [reports](reports/),
[Label Studio files](label_studio/), [notebooks](notebooks/), [tests](tests/), [process log](PROCESS.md).

## AI assistance
I built and debugged this project with Claude (chat on claude.ai). The exported session is committed as
[agent_traces/claude_chat_inv-cdip_2026-12-22_to_25.jsonl](agent_traces/claude_chat_inv-cdip_2026-12-22_to_25.jsonl);
its scope, limits and redactions are in [agent traces](agent_traces/README.md). See also PROCESS.md and the commit history.

## Redactions
The Label Studio export ([label_studio/reviewed_export.json](label_studio/reviewed_export.json)) originally
contained the reviewer's account email in two places (the draft `user` and `created_username` fields). On
25 Dec 2026 both were replaced with `reviewer@redacted.invalid`. Nothing else in the file was changed. The
original is kept locally and is not published. Git history was not rewritten, because that would change commit
hashes after the freeze, so commits from `047f398` up to this redaction still contain the original email.

## Evidence and recommendations
[Captioned screenshots](evidence/README.md), [recommendations](reports/comparison_report.md#recommendations), [real data examples](DATA_CONTRACTS.md#real-examples). `fileurl` is the UCSF download-server address for each ID. Requests to it failed here with an expired certificate. The working document page is `https://www.industrydocuments.ucsf.edu/docs/<id>`.
