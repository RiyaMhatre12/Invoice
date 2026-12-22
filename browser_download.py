"""Download the INV-CDIP PDFs by clicking the public website's own Download buttons.

Run from the 'submission' folder:
    uv run --with playwright python browser_download.py 3     (test with 3)
    uv run --with playwright python browser_download.py       (all remaining)
Certificate checking stays on. Already downloaded files are skipped.
"""
import re
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

IDS = Path("data/inv_cdip/labeled_ids.txt").read_text().split()
OUT = Path("data/pdfs")
PAUSE_SECONDS = 3  # be polite to a public library server


def fetch(page, doc_id: str) -> None:
    page.goto(f"https://www.industrydocuments.ucsf.edu/docs/{doc_id}", timeout=60_000)
    button = page.get_by_role("button", name=re.compile(re.escape(doc_id) + r"\.pdf"))
    menu = page.get_by_text("Download", exact=True).first
    menu.click(timeout=60_000)
    with page.expect_download(timeout=60_000) as info:
        button.first.click(timeout=30_000)
    temporary = OUT / f"{doc_id}.part"
    info.value.save_as(temporary)
    if not temporary.read_bytes().startswith(b"%PDF"):
        temporary.unlink()
        raise ValueError("downloaded file is not a PDF")
    temporary.replace(OUT / f"{doc_id}.pdf")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    todo = [i for i in IDS if not (OUT / f"{i}.pdf").exists()]
    if len(sys.argv) > 1:
        todo = todo[: int(sys.argv[1])]
    failed, in_a_row = [], 0
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=False)
        page = browser.new_context(accept_downloads=True, viewport={"width": 1400, "height": 850}).new_page()
        for number, doc_id in enumerate(todo, 1):
            try:
                fetch(page, doc_id)
                print(f"[{number}/{len(todo)}] ok {doc_id}", flush=True)
                in_a_row = 0
            except Exception as error:
                print(f"[{number}/{len(todo)}] FAILED {doc_id}: {str(error).splitlines()[0]}", flush=True)
                failed.append(doc_id)
                in_a_row += 1
                if in_a_row == 5:
                    print("Stopping: 5 failures in a row.")
                    break
            time.sleep(PAUSE_SECONDS)
        browser.close()
    have = sum((OUT / f"{i}.pdf").exists() for i in IDS)
    print(f"Have {have}/{len(IDS)} PDFs. Failed this run: {failed}")


if __name__ == "__main__":
    main()