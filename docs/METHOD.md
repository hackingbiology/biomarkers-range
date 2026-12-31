# The method decides

Who are we to choose a number? Nobody. **We choose a method, and say it before looking at the numbers.** The authority of a value is of who stated it. Our part is to carry it here without loss, by rules that anybody can read, repeat and contest.

## How a decision is made
1. **The rules come first.** They are written in [rules.json](../method/rules.json), numbered and with a version. They speak of sources, voices, kinds and conflicts. None speaks of a marker or a value.
2. **A program applies them** to every row (`scripts/build.py`). Nobody edits the catalog.
3. **Each row says which rules brought it there**: the field `rules` in [catalog.json](../catalog/catalog.json). A row that is left out says it too.
4. **Nothing is chosen between authorities** (rule D1). The United States, Europe and China can differ, and so can two experts: all are shown.
5. **A rule can be contested, a number cannot be negotiated.** Whoever thinks that a value is wrong shows a better source, or an error in applying a rule. Whoever thinks that a rule is wrong proposes a new version, and the program shows every row that would change.

## What we still decide, and how we limit it
No method removes every choice. These are ours, and are declared:
| Choice | Why it is a choice | The brake |
|---|---|---|
| which regions come first | asked by the project: United States, Europe, China | the others are in the inventory, not hidden |
| which markers come first | those useful to biohack.it | the list is public |
| who counts as a named expert | no body decides it | numbers on own pages, name and interests always shown; anybody can propose one |
| which studies are read | nobody reads them all | words, place and day of each search are kept in the review |
| two people for the second reading | they can be wrong too | names and disagreements are public |

## Methods of others that we follow
Before the first `reviewed` row we compare our rules with these, one by one, and write where we differ: the IFCC on intervals and decision limits, the EFLM on reviewing intervals, CLSI EP28 on making them, GRADE on the strength of evidence, AGREE II on the quality of guidelines, PRISMA on reporting a search, FAIR on data. **This comparison is still to be done.**

## Test of the method
The method is good if two people, or two programs, that do not know each other reach the same rows. The first trial on three markers measures this: same rows, different rows, and why.

## Boundary with biohack.it
This project realises theme R1 of the [roadmap of biohack.it](https://github.com/hackingbiology/biohackit/blob/main/docs/ROADMAP.md). **Here**: which values exist, who says so, by which rules. **There**: how a person's result is compared and shown, in its [OpenSpec](https://github.com/hackingbiology/biohackit/tree/main/openspec/changes/r1-optimal-ranges). Neither repeats the other. biohack.it reads `catalog/catalog.json` at a fixed commit: a change of its shape is announced in an issue first.
