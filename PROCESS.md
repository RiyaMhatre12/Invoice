# Process log
Record only what really happened.

## Day 1 (22 Dec 2026)
- An AI assistant found salesforce/inv-cdip (350 IDs, 350 annotation files) and wrote the pipeline, tests and docs.
- I installed Git, uv and Tesseract, set up the project on Windows, and ran the tests (10 passed).
- Findings: only page 1 is annotated; the dataset's download script has no server URL.
- Decision: rules before any trained model; no split until the scans were available.
- Before the split existed, label counts for all 350 documents and one annotation (nspc0030) were viewed. nspc0030 later landed in the test set.
- Problem: bulk download failed because the server certificate had expired. Certificate checking stayed on; a browser script clicked the UCSF site's download buttons.
- Froze the 200/150 split. No duplicate groups; I opened the 4 closest pairs and all were different invoices.
- Time spent: __ hours

## Day 2 (23 Dec 2026)
- Development: baseline F1 0.384, rules-0.1 F1 0.526. Recall went up, precision down, and purchase order got worse (0.26 to 0.21).
- rules-0.2 ignored "P.O. Box": purchase order precision 0.17 to 0.41, overall F1 0.545.
- Total tax errors: missing zeros, OCR comma/decimal errors, labels and amounts on separate lines. Not fixed.
- Problem: Label Studio crashed at startup; disabling its error reporting fixed it.
- Reviewed 3 development invoices (12 review changes).
- Test at frozen commit 9b32f9f: baseline F1 0.379, final F1 0.514. No rule changes after scoring.
- Ran the exploration notebooks and wrote the reports.
- Time spent: __ hours

## Day 3 (24 Dec 2026)
- Checked the assignment PDF again and added screenshot captions, data examples and recommendations.
- Time spent: __ hours

## What I learned
- __

## Key events
- Split committed: 2026-12-22 22:35:59 +0530
- Frozen solution commit 9b32f9f: 2026-12-23 11:04:55 +0530
- First test run (UTC run id): 20261223T123143Z; scored the same day.
- After testing: reports, notebooks and documentation only. Extraction code and rules were not changed.