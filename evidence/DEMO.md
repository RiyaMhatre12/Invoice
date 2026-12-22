# 15-minute demo outline (talk naturally; show only real results)
Video link: _add after recording_. Camera and screen both visible.

| Minutes | Topic | Show |
|---|---|---|
| 0-1 | Problem and fields | README, artifacts/chosen_fields.json |
| 1-3 | Dataset, page-1 limit, split | split.py, manifest, `uv run invoice validate-split` |
| 3-5 | OCR and baseline | ocr.py, baseline.py, one OCR JSON |
| 5-7 | Experiments, including failures | notebooks, PROCESS.md |
| 7-9 | Pipeline, contracts, boxes | rules.py, DATA_CONTRACTS.md, proposals.jsonl |
| 9-11 | Review | Label Studio: accept, reject, correct value and box, add |
| 11-13 | Test metrics | reports/test, frozen commit |
| 13-14 | Failure cases | two real documents from the disagreement report |
| 14-15 | AI usage, limits, next steps | agent_traces, README |

## Screenshot checklist (save in evidence/screenshots/)
- [ ] proposals on the correct invoice
- [ ] accepted
- [ ] rejected
- [ ] corrected value
- [ ] corrected box
- [ ] added field
