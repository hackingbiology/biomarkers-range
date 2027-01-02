# Rules of reproducibility

They hold from the first commit. A change that breaks one is not merged.

1. **No number is typed without a way back.** An imported row comes from a program that reads the other project at a fixed commit. A row of our own is written by `scripts/extract.py`, which reads the number in the document at a stated place: page, table, row and column, or a pattern anchored on the words of the row. The place must be found exactly once.
2. **Each document has an address, a day and a fingerprint** (SHA-256). A web page whose bytes change at each download has no stable fingerprint: its numbers are found again instead.
3. **Files of others are not republished** when they are under copyright. Anybody downloads them with the same command. A quotation is stored only when the terms of the source allow it; otherwise the numbers, the place and the fingerprint stand for it.
4. **The same input gives the same output.** A build reads no clock and no network and calls no AI. Two builds are equal when every table has the same digest and every CSV and JSONL file the same bytes; `make check` builds twice and compares. The bytes of the SQLite file are compared too, as information, because they hold the version of SQLite.
5. **What a program cannot check says so.** A number on a scanned page is not read by a program: it needs two readers and answers no question until then.
6. **A changed source never changes a number by itself.** The check fails, somebody reads, the row gets a new revision, and the old one stays.
7. **Rules are data and code, with a version.** The gates and the decision table are in `method/rules-v2.json`; the programs are `scripts/gates.py` and `scripts/decide.py`. Every stored value carries, for every question, the answer of each gate and its reasons. To disagree, change the rule and see the effect with `make diff`.
8. **AI helps to find and to check, never to fill.** An AI may propose where a number is; the program reads it. A second, independent AI may read a value again and leave a remark in `data/audits/`: a remark can stop a value and never admit one. No AI is called in a build, a test or a query.
9. **Units are kept as printed.** Another name of the same unit, a power of ten, or a stored molar mass make two values comparable; the list and its basis are in `scripts/units.py`. Nothing is converted in the stored rows.
10. **Missing stays missing.** A sex, an age or a material that the document does not state is "not reported", never "all", "adult" or zero. An answer that rests on such a row says so as its condition.

## The steps
| Step | Command | Result | Network |
|---|---|---|---|
| 1. Take the open projects at their version, and the documents | `make fetch` | `imports/*.json`, `.cache/` (not committed), records of each file with its fingerprint | yes |
| 2. Find every number again at its place | `python3 scripts/extract.py --check` | a report, line by line | yes, or `--cached` |
| 3. Check the shapes and the rules between fields | `make validate` | no line, or one line for each problem | no |
| 4. Run the tests, on invented data | `make test` | | no |
| 5. Build the release | `make build` | `build/release/`: SQLite, CSV, JSONL, manifest | no |
| 6. Write the pages and the file for biohack.it | `make dashboards export` | `dash/`, `export/biohackit/` | no |
| 7. Prove | `make check && git diff --exit-code` | two builds equal; nothing changed | no |

GitHub runs steps 3 to 7 at each change, after taking one open file (LifeFrom lab-reference-ranges) that a test reads. Steps 1 and 2 run every week. The first catalog is rebuilt apart with `make legacy`.

## Known limits
- Some publishers answer 403 to a program. Then the guideline itself is not read: a summary by its authors, or a copy on another site, is stored as such and says so beside each value.
- The site of the Nordic project answers from our server and not from GitHub: a copy in the Internet Archive is the second way, accepted only if the fingerprint is the same.
- Two rows of the first catalog come from a scanned page.
- The rows taken from other open projects are repeated from their files, not yet from their sources: they are shown and answer no question.
- The text taken out of a PDF can change with the version of `pdftotext`; the manifest of a release holds the version used.
