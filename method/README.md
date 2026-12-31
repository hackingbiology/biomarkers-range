# Method

Two tools with an AI, both for finding and checking. Neither can write a number into the catalog.

1. **[Measure review](MR.md)**: one page on one measure, written to pass a strict audit. It adapts the audit-driven method of [AI4L](https://github.com/forever-healthy/AI4L) (Forever Healthy, MIT licence, version 3.0.1), which reviews interventions, to measures.
2. **[The same question to several AIs](ask/README.md)**: to see where they agree and what one of them finds.

## How a review is made
1. **Create.** An agent receives [MR.md](MR.md) and a measure, and writes a review that can pass it, with a file of proposed rows.
2. **Extract.** `scripts/sources.py` downloads each source and takes the numbers again. A row that fails goes back.
3. **Audit.** Another agent, with an empty context, checks every item of MR.md and opens the sources. It does not see how the review was written.
4. **Correct**, and audit again with a new agent, until every item passes. Three rounds at most: what still fails is written in the review.
5. **Read.** A person reads the rows. Only then `draft` becomes `reviewed`.

Kept in `reviews/<measure>/`: review, audits, proposed rows, model and day.

[evidence-mcp](https://github.com/forever-healthy/evidence-mcp) (MIT) can keep a library of papers and check whether a source states a claim, also in Chinese. To be tried in the first trial.
