"""Fill the gaps in README.md. Run once from the 'submission' folder:
    uv run python fix_readme.py
"""
import hashlib
import json
import subprocess
from pathlib import Path

readme = Path("README.md")
text = readme.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
manifest = "data/manifest/split_manifest.json"
digest = hashlib.sha256(Path(manifest).read_bytes()).hexdigest()
commit = subprocess.run(["git", "log", "-1", "--format=%H", "--", manifest],
                        capture_output=True, text=True, check=True).stdout.strip()
recorded = json.loads(Path("artifacts/split_metadata.json").read_text(encoding="utf-8-sig"))["manifest_sha256"]
assert digest == recorded, "Manifest hash differs from the recorded one. Stop and ask."


def edit(old, new):
    global text
    if new in text:
        return
    if old not in text:
        print("NOT FOUND, edit by hand:", old[:60])
        return
    text = text.replace(old, new, 1)


edit("# Invoice Understanding and Extraction", "# InvoiceLens: Invoice Understanding and Extraction")
edit("- Manifest SHA-256: _pending_", f"- Manifest SHA-256: `{digest}`")
edit("- Freeze commit: _pending_", f"- Freeze commit: `{commit}`")
edit(" That document may land in test.", "")

fields = json.loads(Path("artifacts/chosen_fields.json").read_text(encoding="utf-8-sig"))
rows = "\n".join(f"| `{name}` | {why} |" for name, why in fields.items())
edit("## Architecture", f"## Chosen fields\n\n| Field | Why |\n|---|---|\n{rows}\n\n## Architecture")

start = text.find("- The dataset's download script has")
end = text.find("## Setup")
if 0 <= start < end:
    text = text[:start] + """- The dataset's download script has no server address, and `uv run invoice download` failed here
  because the download server's certificate had expired.

To get the scans, after Setup run this (it needs Google Chrome, and clicks the UCSF website's own
download buttons with certificate checking on):

```bash
uv run --with playwright python browser_download.py
```

""" + text[end:]

edit("uv run invoice download          # fetch PDFs; safe to re-run\n",
     "uv run --with playwright python browser_download.py   # fetch PDFs; safe to re-run\n")
edit("uv run invoice split             # creates the manifest ONCE\n",
     "# The split is already committed. Do NOT run `invoice split` again.\n")
edit("git add data/manifest artifacts && git commit -m \"Freeze 200/150 split\"\n"
     "git log -1 --format=%H           # record this and the manifest SHA-256 below\n", "")
edit("uvx label-studio start\n```", """uvx --python 3.12 label-studio@1.23.2 start
```
On Windows, set the two variables with `$env:NAME="value"`. If startup fails with
`Unknown option 'send_default_pii'`, put the lines `SENTRY_DSN=` and `FRONTEND_SENTRY_DSN=` in the
`.env` file in the Label Studio data folder shown in the startup log.
To edit suggestions, select a task and use **Create Annotations From Predictions**.""")

trace = ("I used Claude (chat) to build and debug this project. I could not export the session trace. "
         "AI involvement is shown in the commit history and PROCESS.md.")
text = text.replace("\n" + trace, "").rstrip() + "\n"

if "## Future improvements" not in text:
    text += """
## Future improvements
- Join values that OCR splits into several words, and try deskew and denoise.
- Handle day-first dates and skip phone numbers as purchase orders.
- Prefer the net payable total over the gross total.
- Balance vendors and layouts in the split if labels for them become available.

## Deliverables
[Split manifest](data/manifest/split_manifest.json), [outputs](outputs/), [reports](reports/),
[Label Studio files](label_studio/), [notebooks](notebooks/), [tests](tests/), [process log](PROCESS.md).

## AI assistance
I built and debugged this project with Claude (chat). See the commit history, PROCESS.md and
[agent traces](agent_traces/README.md).
"""
readme.write_text(text, encoding="utf-8", newline="\n")
print("README.md updated")