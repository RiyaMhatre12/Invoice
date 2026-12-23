# Process log
Record only what really happened. Add a section per working day.

## Day 1 (22 Dec 2026)
- Planned: inspect dataset, build pipeline.
- Actual (done by an AI coding assistant): found salesforce/inv-cdip, 350 IDs matching 350 annotation files;
  wrote pipeline, tests and docs; 10 tests passed on synthetic fixtures.
- Observations: annotations cover page 1; the download script has no server URL.
- Decisions: rules before any model; no split until scans exist; annotations not committed.
- Failed/blocked: PDF host did not resolve in the sandbox. A web search did not confirm the PDF URL pattern.
- Exposure: all-350 label counts and annotation nspc0030 were viewed before any split.
- Time spent (yours): _fill in_
- Next: download PDFs, freeze split, run the baseline.
- Split created (200/150). No groups at the 10-bit threshold. Opened the 4 closest pairs (15-17 bits): all different invoices.
- 23 Dec: development run. Baseline F1 0.384; rules-0.1 F1 0.526. Recall up, precision down. Purchase order got worse (0.26 to 0.21).
- rules-0.2: ignore 'P.O. Box' as a PO label. PO precision 0.17 to 0.41, recall unchanged; overall F1 0.526 to 0.545.
- total_tax analysis (15 errors): missing zero values, OCR comma/decimal errors, labels and amounts on separate lines. Reference '00' does not match '0.00' in scoring. Not fixed yet.
- Reviewed 3 development invoices in Label Studio (ffyb0108, krbj0062, rnfb0105): 12 review changes.
- Test run and scoring at frozen commit 9b32f9f: baseline F1 0.379, final F1 0.514. No changes after scoring.
