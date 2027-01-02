For each service below you get its home page and some passages of its public pages, each with its address. Answer only from that text. What you remember about the company does not count.

The question: does this service tell people which values are optimal, and does it say where its values come from?

For each service:
- "domain": as given
- "is_service": true if the text shows that it sells blood tests or other health tests, reads test results, or teaches how to read them; otherwise false
- "what": what it offers, in at most 12 plain words
- "optimal": {"shows": "yes" or "no", "quote": "", "url": ""}. "yes" only if the text says that the service uses or publishes an optimal, ideal or target range or value **for test results**, other than the normal range of the laboratory. The word "optimal" used for health in general, for sleep, or in advertising is not enough.
- "origin": every statement about **where the ranges or the judgement of a result come from**: [{"kind": "", "quote": "", "url": ""}], at most 4, the clearest. Kinds: "published studies", "guidelines", "own data", "laboratory", "population statistics", "named experts", "unnamed experts", "functional medicine". A sentence about the quality of the test, about supplements, or about studies in general is not an origin of the values.
- "about": "optimal" if those statements are about optimal ranges, "reference" if they are about normal or reference ranges, "both"
- "level", how far the service lets a person check its values:
  - "names them": names the studies, the guideline or the society behind at least one value
  - "explains the method": says how the ranges are made, without naming documents
  - "says only the kind": only words like "based on science" or "reviewed by our doctors"
  - "says nothing": no statement on the origin; then "origin" is empty

Each quote is copied word for word from one single passage, at most 40 words, in its own language, with the address of that passage. A program looks for it: a changed word means that the claim is refused. If you are in doubt, the answer is "no" or "says nothing".

Answer with one JSON object and nothing else:
{"services": [{"domain": "", "is_service": true, "what": "", "optimal": {"shows": "", "quote": "", "url": ""}, "origin": [{"kind": "", "quote": "", "url": ""}], "about": "", "level": ""}]}

SERVICES:
