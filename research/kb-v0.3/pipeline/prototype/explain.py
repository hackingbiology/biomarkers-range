"""Read-only explanation of candidate inventory. No patient selection."""
import argparse,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('database',type=Path);p.add_argument('measure');a=p.parse_args()
db=sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
e=db.execute('SELECT * FROM evaluation WHERE measure_id=?',(a.measure,)).fetchone()
if e is None: raise SystemExit('No staged evaluation for this measure')
c=db.execute("""SELECT e.id,e.artifact_id,e.original_locator,e.kind,e.low,e.high,e.unit,e.sex,e.age_from,e.age_to,e.age_text,e.assay,e.specimen,s.url, c.disposition,c.reason_codes_json FROM candidate c JOIN evidence e ON e.id=c.evidence_id JOIN source s ON s.id=e.source_id WHERE c.evaluation_id=? ORDER BY e.artifact_id,e.original_locator,e.id""",(e['id'],)).fetchall()
out={'evaluation':dict(e),'candidates':[dict(x) for x in c],'warning':'Research-only, no clinical range selected or validated'}
print(json.dumps(out,indent=2,ensure_ascii=False,sort_keys=True))
