Invented files for `tests/test_extract.py`. Nothing here is a value of a real marker or a real source.

- `standard-c.txt`: the lines of one page; the test makes a PDF of them, and `pdftotext -layout` reads it back.
- `study-d.xml`: a table in the shape of a journal article (cells that span rows, two units in one table, a missing lower limit, two rows with the same key).
- `page-e.html`: a web page with signs (`>`, `≥`, "less than", "or higher").
- `values-f.csv`, `values-g.json`: the same small table as a CSV file and as JSON.
