# Export for biohack.it: report

Release 0.0.0-invented, rules 0.0-invented. Written by `scripts/export_biohackit.py`; the contract is [README](README.md).

- Rows: 8, of 7 evidence rows.
- Made with a method that a named person signed (`method_approved`): 0 of 8. People review the method, not each value.
- Checked by a program only (`machine_verified`): 8 of 8.
- Scopes without a row (abstentions): 5.

## Rows by kind, region and review state

| Kind | Region | Decision | Review state | Rows |
|---|---|---|---|---|
| decision_limit | WORLD | machine_candidate | machine_verified | 2 |
| population_percentiles | US | side by side | machine_verified | 1 |
| reference_interval | CN | machine_candidate | machine_verified | 2 |
| reference_interval | EU | conflict | machine_verified | 2 |
| reference_interval | EU | machine_candidate | machine_verified | 1 |

## Scopes without a row, by state

| State | Scopes |
|---|---|
| insufficient_evidence | 4 |
| not_applicable | 1 |

## Left out, and why

Rows of a decided kind that no decision names are not listed: they are not candidates for this file.

| Reason | Kind | Rows |
|---|---|---|
| NOT_VERIFIED | stated_optimal | 2 |

## Rows of a measure without exactly one LOINC code: 0
