# Baseline versus final

Test predictions were saved and committed before scoring. Nothing was changed after scoring.

## Overall (micro average)
| Split | System | Precision | Recall | F1 | Value+location F1 | Correct | Incorrect | Missed | Spurious | Unknown |
|---|---|---|---|---|---|---|---|---|---|---|
| development | baseline | 0.749 | 0.258 | 0.384 | 0.282 | 185 | 52 | 480 | 10 | 7 |
| development | final | 0.663 | 0.463 | 0.545 | 0.366 | 332 | 106 | 279 | 63 | 17 |
| test | baseline | 0.735 | 0.255 | 0.379 | 0.278 | 139 | 41 | 365 | 9 | 4 |
| test | final | 0.629 | 0.435 | 0.514 | 0.341 | 237 | 83 | 225 | 57 | 9 |

## Test, per field
| Field | Baseline P / R / F1 | Final P / R / F1 | Change in F1 |
|---|---|---|---|
| invoice_number | 0.778 / 0.340 / 0.473 | 0.636 / 0.486 / 0.551 | +0.078 |
| purchase_order_number | 0.550 / 0.297 / 0.386 | 0.355 / 0.297 / 0.324 | -0.062 |
| invoice_date | 0.900 / 0.304 / 0.455 | 0.906 / 0.520 / 0.661 | +0.206 |
| due_date | 1.000 / 0.042 / 0.080 | 0.778 / 0.292 / 0.424 | +0.344 |
| amount_due | 0.688 / 0.169 / 0.272 | 0.614 / 0.415 / 0.495 | +0.224 |
| total_tax | 0.600 / 0.290 / 0.391 | 0.591 / 0.419 / 0.491 | +0.099 |
| total_amount | 0.542 / 0.135 / 0.217 | 0.421 / 0.333 / 0.372 | +0.155 |

## Test, final system counts
| Field | Correct | Incorrect | Missed | Spurious | Unknown | Normalised value accuracy | Correct value and location |
|---|---|---|---|---|---|---|---|
| invoice_number | 70 | 37 | 37 | 3 | 1 | 0.486 | 46 |
| purchase_order_number | 11 | 10 | 16 | 10 | 1 | 0.297 | 7 |
| invoice_date | 77 | 8 | 63 | 0 | 0 | 0.520 | 56 |
| due_date | 7 | 1 | 16 | 1 | 0 | 0.292 | 5 |
| amount_due | 27 | 7 | 31 | 10 | 1 | 0.415 | 17 |
| total_tax | 13 | 4 | 14 | 5 | 4 | 0.419 | 11 |
| total_amount | 32 | 16 | 48 | 28 | 2 | 0.333 | 15 |

## Run
| System | Attempted | Failed | Scored | Frozen commit |
|---|---|---|---|---|
| baseline | 150 | 0 | 150 | 9b32f9f |
| final | 150 | 0 | 150 | 9b32f9f |

Test documents: 150, 234 pages, 33 with more than one page.
Rendering plus OCR: 125.6 s in total, 0.84 s per document (shared by both
systems; extraction time was not measured). CPU only, so there is no GPU memory figure.

## Reading the results
- The final rules find more values than the baseline (higher recall) but are wrong more often (lower precision).
- Check the per-field change column: a field with a negative change is worse than the baseline.
- The rules were adjusted on development documents only, so compare development and test rows to see the gap.
- Scores depend on INV-CDIP annotations, which cover page 1 only and appear to be incomplete in places.
- No vendor or layout breakdown: the annotations used here carry no vendor or layout label.

## Recommendations

**Where proposals help.** As suggestions that a person checks. Invoice date is the strongest field
(test precision 0.91, recall 0.52).

**Where manual work remains.** Every value still needs review: overall precision is 0.63 and recall
0.43, so many fields are wrong or missing. Purchase order (precision 0.35) and total amount
(precision 0.42) need the most care. This is not ready for unattended processing.

**What to try next.** Join words that OCR splits, try deskew and denoise, handle day-first dates, reject
phone numbers as purchase orders, prefer the net payable total, then try a small layout-aware model.

## Document counts
| System | Attempted | Completed | Failed | Scored |
|---|---|---|---|---|
| baseline | 150 | 150 | 0 | 150 |
| final | 150 | 150 | 0 | 150 |
