# Rules of reproducibility

They hold from the first commit. A change that breaks one is not merged.

1. **No number is typed without a way back.** An imported row comes from a program that reads the project at a fixed commit. A row of our own names a source, a quotation and the pattern with which `scripts/sources.py` finds the number again.
2. **Each source has an address, a day and a fingerprint** (SHA-256). A web page has no stable fingerprint: its numbers are extracted again instead.
3. **Files of others are not republished** when they are under copyright. Anybody downloads them with the same command.
4. **The same input gives the same output, byte for byte.** No date, no order by chance, no AI in the build.
5. **What a program cannot check says so.** `evidence: image` marks a number read on a scanned page. It needs two people.
6. **A changed source never changes a number by itself.** The check fails, somebody reads, the row gets a new version.
7. **Joining rules are code**: kinds, voices, regions, what is left out (`scripts/build.py`). To disagree, change the rule and see the effect on every row.
8. **AI helps to find and to check, never to fill.** The question, the model, the day and the whole answer are kept (`method/`). An AI is not repeatable: that is why its answer is a lead and not a source.
9. **Units are kept as printed.** A conversion is a field with its factor and its source.

## The steps
| Step | Command | Result |
|---|---|---|
| 1. Take the open projects at their version | `make imports` | `imports/*.json` |
| 2. Take every source, extract every number of ours | `make sources` | a report, line by line |
| 3. Join | `make catalog` | `catalog/` |
| 4. Prove | `git diff --exit-code` | nothing changed |

GitHub runs steps 1, 3 and 4 at each change, and all of them every week.

## Known limits, 2026-12-31
- The site of the Nordic project answers from our server and not from GitHub: a copy in the Internet Archive is the second way, accepted only if the fingerprint is the same.
- Two rows come from a scanned page.
- The rows of Longevity Ranges are repeated from their file, not yet from their sources: in 52 of them the bound is derived from the quotation. [We asked the authors](https://github.com/Biokub/longevity-ranges/issues/43).
- The voice (official, research…) of an imported row is read from the words of its source, so it is approximate.
- The unit is not always the same inside a page: hematocrit is 0.45 in one source and 45% in another.
