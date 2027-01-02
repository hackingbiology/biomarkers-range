"""Integration tests with pinned files passed via CLI; no internet."""
import hashlib,json,sqlite3,sys,tempfile
from pathlib import Path
from build_evidence import build,read_pinned
cat,lf=map(Path,sys.argv[1:3])
with tempfile.TemporaryDirectory() as t:
 p=Path(t); build(cat,lf,p/'a.sqlite',p/'a.json');build(cat,lf,p/'b.sqlite',p/'b.json')
 assert (p/'a.sqlite').read_bytes()==(p/'b.sqlite').read_bytes()
 assert (p/'a.json').read_bytes()==(p/'b.json').read_bytes()
 db=sqlite3.connect(p/'a.sqlite')
 assert db.execute('select count(*) from evidence').fetchone()[0]==1422
 assert db.execute("select count(*) from evidence where kind='reference_interval'").fetchone()[0]==600
 assert db.execute("select count(*) from evidence where kind='population_percentiles'").fetchone()[0]==573
 assert db.execute("select count(*) from evaluation where status='insufficient_evidence' and selected_evidence_id is null").fetchone()[0]==20
 assert db.execute("select count(*) from candidate").fetchone()[0]==325
 assert db.execute("select count(*) from evidence where review_status!='unreviewed'").fetchone()[0]==0
 assert db.execute("select count(*) from artifact where redistribution_status != 'pending_per_source'").fetchone()[0]==0
 assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
 assert db.execute('pragma foreign_key_check').fetchall()==[]
 p.joinpath('tampered').write_bytes(cat.read_bytes()+b'\n')
 try:read_pinned('catalog',p/'tampered')
 except ValueError:pass
 else:raise AssertionError('mutated input accepted')
 try:build(cat,lf,p/'a.sqlite',p/'c.json')
 except FileExistsError:pass
 else:raise AssertionError('existing db overwritten')
 assert db.execute("select count(*) from measure where id='lipoprotein-a'").fetchone()[0]==1
 assert db.execute("select count(*) from measure where id='lipoprotein-a-molar'").fetchone()[0]==1
 print('PASS: identical rebuilds, row/kind counts, abstention, review and permission flags, SQLite integrity and FKs, tamper rejection, overwrite refusal, separate Lp(a) identifiers')
