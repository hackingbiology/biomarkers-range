# AI for Longevity Biomarkers

**Prototype.** The method of [AI4L](https://github.com/forever-healthy/AI4L) (Forever Healthy, MIT), applied to a blood test instead of a treatment: which values are usual, optimal or a limit, for which sex, age and ancestry, who says so and on what basis. An extension proposed by [biohack.it](https://biohack.it), not a product of Forever Healthy. Design: [docs/ai4l-biomarkers.md](../docs/ai4l-biomarkers.md).

```
python3 tools/run.py full hba1c      # needs Claude Code, logged in, and Node for evidence-mcp
python3 tools/run.py blind hba1c     # without what we already know: measures the method
```

| Piece | Job |
|---|---|
| `prompts/BR.md` | the audit: 56 points in 10 sections; the creator writes to pass it |
| `.claude/agents/` | creator, auditor, fixer: each in a clean session |
| `tools/dossier.py` | what the project already knows on the test, as leads |
| `tools/check.py` | the program that opens pages, looks for quotations and numbers, gives the two marks of authority |
| `tools/run.py` | runs the steps and keeps the trace |
| `creation/` | the results, with every audit |

**Not medical advice. No review here was read by a person unless it says so.**

Licence: MIT, so that AI4L can take it as it is.
