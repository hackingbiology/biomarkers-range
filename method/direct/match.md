You pair two lists. You do not search and you do not use what you remember.

"Links" says: this body sets a limit on this test for this disease. "Rows" are limits already read in documents, each with its quotation.

For each link give the ids of the rows that prove it. A row proves a link only if both are true:
1. The row is a limit **of that body**, or of a document that body signs. Another body with a similar name does not count. If the link names two bodies together, a row signed by either counts only when the document is the joint one or is by one of the two.
2. The limit is used, in the words of the row, to diagnose, grade, screen, follow or treat **that disease**, or its risk. A limit for pregnancy proves gestational diabetes, not diabetes in general. A limit for another disease proves nothing.

When in doubt give an empty list. An empty list is a good answer.

Answer only with JSON: {"<link>": ["<row id>", ...], ...}, with every link.
