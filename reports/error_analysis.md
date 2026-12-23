# Error analysis

## Causes observed on development documents
These were seen by inspecting development files. They are not measured shares of all errors.

| Cause | Example | Status |
|---|---|---|
| "P.O. Box" in an address read as a purchase order | many documents | Fixed in rules-0.2 |
| Phone number read as a purchase order | rnfb0105 | Open |
| Gross total chosen instead of net payable total | rnfb0105 | Open |
| Day/month date read as US month/day | krbj0062 | Open |
| No proposals although values are readable to a person | ffyb0108 | Open, cause not checked |
| OCR read a decimal point as a comma | lhvm0029 | Open |
| Label and amount on separate lines, or zero not found | total_tax | Open |
| Reference "00" does not match prediction "0.00" | total_tax | Scoring limitation |
| Correct value with no annotation is counted as spurious | krbj0062 | Annotation limitation |

## Test counts (final system)
| Field | Correct | Incorrect | Missed | Spurious | Unknown | Normalised value accuracy | Correct value and location |
|---|---|---|---|---|---|---|---|
| invoice_number | 70 | 37 | 37 | 3 | 1 | 0.486 | 46 |
| purchase_order_number | 11 | 10 | 16 | 10 | 1 | 0.297 | 7 |
| invoice_date | 77 | 8 | 63 | 0 | 0 | 0.520 | 56 |
| due_date | 7 | 1 | 16 | 1 | 0 | 0.292 | 5 |
| amount_due | 27 | 7 | 31 | 10 | 1 | 0.415 | 17 |
| total_tax | 13 | 4 | 14 | 5 | 4 | 0.419 | 11 |
| total_amount | 32 | 16 | 48 | 28 | 2 | 0.333 | 15 |

## Examples of incorrect test values
Picked automatically (first two per field), after the code was frozen. Causes were not investigated.

| Field | Document | Predicted | Annotated |
|---|---|---|---|
| invoice_number | fjvp0060 | 001 | 898-2120180 |
| invoice_number | ggmb0036 | CLESS7 | CLE897 |
| purchase_order_number | ffcy0002 | M-193 | M10874-M-193 |
| purchase_order_number | fmnp0115 | 1576-10 | 346-A |
| invoice_date | hzpx0071 | 1986-03-07 | 1986-04-14 |
| invoice_date | kfkh0042 | 1991-03-28 | 1991-04-16 |
| due_date | lzph0118 | 1995-08-03 | 1993-05-03 |
| amount_due | fqwm0045 | 212.96 | 212.98 |
| amount_due | fxxp0137 | 0.15 | 115870.15 |
| total_tax | nlyx0146 | 1.28 | 1.00 |
| total_tax | pmvc0030 | 15.44 | 15.41 |
| total_amount | fjmp0115 | 403.66 | 1430.66 |
| total_amount | grxp0028 | 16.97 | 12.14 |

## Failed experiments and limits of them
- rules-0.1 made purchase orders worse than the baseline on development (F1 0.26 to 0.21), mostly from P.O. Box.
  rules-0.2 fixed that specific cause (development F1 0.33).
- A trained model, image preprocessing and vendor templates were not tried.
