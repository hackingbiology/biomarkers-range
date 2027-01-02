Another AI read public pages of services that deal with health tests, and made the claims below. Each quotation is real. Your job is to doubt: does the quotation really support the claim? Answer only from the quotations.

For each service:
- "optimal_ok": true only if the quotation in "optimal" shows that this service itself uses or publishes an optimal, ideal or target value or range for the result of a test. False for a risk score, for sport or diet in general, for advertising words, for a value that the service only reports as used by others.
- "optimal_level": how the quotations in "origin" account for **optimal** values: "names them" (names a study, a guideline, a society or a document behind an optimal value), "explains the method" (says how optimal values are made), "says only the kind" (only general words, such as research or our doctors), "says nothing" (the quotations are about normal ranges, or about something else)
- "level": the same four words, for **any** value, normal or optimal. Naming a laboratory whose normal range is used counts as "explains the method".
- "best": the number, from 0, of the quotation in "origin" that says most about optimal values; null if none does
- "why": at most 15 words

If in doubt, take the lower level. Answer with one JSON object and nothing else:
{"services": [{"domain": "", "optimal_ok": true, "optimal_level": "", "level": "", "best": 0, "why": ""}]}

CLAIMS:
