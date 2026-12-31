#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Biomarkers Range — open catalog of reference and optimal values
# Copyright (C) 2026 Associazione Hacking Biology — https://biohack.it
# Full license text: https://www.gnu.org/licenses/agpl-3.0.html
"""Take every source again from where it is published, and take every number again from the source.

1. Download each source into .cache/ (never committed: most are under copyright).
2. Compare its fingerprint with the one we read. Web pages change often: for them only step 3 counts.
3. For each of our rows, find the pattern in the text and compare the numbers with the row.

A scanned page has no text: such a row says ``how: image`` and is reported, never passed as proved.
Needs ``pdftotext`` (poppler-utils). ``--cached`` uses the files already downloaded.
"""

import hashlib
import html
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / ".cache"


def download(url: str, target: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (biomarkers-range; reproducibility check)"})
    with urllib.request.urlopen(request, timeout=90) as answer:
        target.write_bytes(answer.read())


def words(path: Path, kind: str) -> str:
    if kind == "pdf":
        text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "ignore")
        plain = subprocess.run(["pdftotext", str(path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "ignore")
        text += "\n" + plain
    else:
        raw = path.read_text(encoding="utf-8", errors="ignore")
        text = html.unescape(re.sub(r"(?s)<script.*?</script>|<style.*?</style>|<[^>]+>", " ", raw))
    return " ".join(text.split())


def main() -> int:
    CACHE.mkdir(exist_ok=True)
    sources = {k: v for f in sorted((ROOT / "sources").glob("*.json")) for k, v in json.loads(f.read_text(encoding="utf-8")).items()}
    rows = [r for f in sorted((ROOT / "rows").glob("*.json")) for r in json.loads(f.read_text(encoding="utf-8"))]
    bad = 0
    texts: dict[str, str] = {}
    for name in sorted({r["source"] for r in rows}):
        s = sources[name]
        path = CACHE / f"{name}.{s['format']}"
        try:
            if "--cached" not in sys.argv or not path.exists():
                try:
                    download(s["file"], path)
                except OSError:
                    if "mirror" not in s:
                        raise
                    download(s["mirror"], path)
                    print(f"source  {name}: taken from the archive, the site did not answer")
        except OSError as error:
            print(f"SOURCE  {name}: not reachable ({error})")
            bad += 1
            continue
        same = hashlib.sha256(path.read_bytes()).hexdigest() == s["sha256"]
        print(f"source  {name}: {'same file as the one we read' if same else 'web page, checked by its numbers' if s['sha256'] is None else 'FILE CHANGED'}")
        bad += s["sha256"] is not None and not same
        texts[name] = words(path, s["format"])
    for r in rows:
        if r["source"] not in texts:
            continue
        if r["evidence"]["how"] == "image":
            print(f"image   {r['id']}: read on a scanned page, needs a person")
            continue
        found = re.search(r["evidence"]["pattern"], texts[r["source"]])
        got = found.groupdict() if found else {}
        fine = bool(found) and all(got[side] == r[side] for side in got) and all(r[side] is None or side in got for side in ("low", "high"))
        print(f"{'ok     ' if fine else 'WRONG  '} {r['id']}: {got or 'pattern not found'}")
        bad += not fine
    print(f"{bad} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
