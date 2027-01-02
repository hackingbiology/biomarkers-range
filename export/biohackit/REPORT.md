# Export for biohack.it: report

Release 0.1.0, rules 2.4-draft. Written by `scripts/export_biohackit.py`; the contract is [README](README.md).

- Rows: 220, of 133 evidence rows.
- Made with a method that a named person signed (`method_approved`): 0 of 220. People review the method, not each value.
- Checked by a program only (`machine_verified`): 220 of 220.
- Scopes without a row (abstentions): 590.

## Rows by kind, region and review state

| Kind | Region | Decision | Review state | Rows |
|---|---|---|---|---|
| context_limit | WORLD | side by side | machine_verified | 8 |
| critical_limit | EU | conditional_candidate | machine_verified | 4 |
| decision_limit | CN | conditional_candidate | machine_verified | 20 |
| decision_limit | EU | conditional_candidate | machine_verified | 10 |
| decision_limit | EU | machine_candidate | machine_verified | 22 |
| decision_limit | US | conditional_candidate | machine_verified | 24 |
| decision_limit | WORLD | conditional_candidate | machine_verified | 28 |
| decision_limit | WORLD | machine_candidate | machine_verified | 34 |
| reference_interval | CN | conditional_candidate | machine_verified | 4 |
| reference_interval | CN | machine_candidate | machine_verified | 16 |
| reference_interval | EU | conditional_candidate | machine_verified | 18 |
| reference_interval | EU | machine_candidate | machine_verified | 14 |
| therapeutic_target | CN | conditional_candidate | machine_verified | 8 |
| therapeutic_target | EU | conditional_candidate | machine_verified | 4 |
| therapeutic_target | US | machine_candidate | machine_verified | 2 |
| therapeutic_target | WORLD | machine_candidate | machine_verified | 4 |

## Scopes without a row, by state

| State | Scopes |
|---|---|
| insufficient_evidence | 586 |
| not_exported | 4 |

## Left out, and why

Rows of a decided kind that no decision names are not listed: they are not candidates for this file.

| Reason | Kind | Rows |
|---|---|---|
| AGE_BOUND_INCLUSION_UNKNOWN | context_limit | 1 |
| AGE_NOT_IN_WHOLE_YEARS | context_limit | 2 |
| AGE_NOT_IN_WHOLE_YEARS | decision_limit | 10 |
| AGE_NOT_REPORTED | context_limit | 13 |
| AGE_NOT_REPORTED | decision_limit | 1 |
| NOT_VERIFIED | outcome_association | 96 |
| NOT_VERIFIED | population_percentiles | 573 |
| NOT_VERIFIED | stated_optimal | 75 |
| SEX_NOT_REPORTED | decision_limit | 7 |

## Rows of a measure without exactly one LOINC code: 0
