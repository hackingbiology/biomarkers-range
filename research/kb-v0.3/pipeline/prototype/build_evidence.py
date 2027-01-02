"""Research staging database, not a medical reference selector. Python stdlib only."""
from pathlib import Path
import argparse, csv, hashlib, json, sqlite3
from decimal import Decimal, InvalidOperation
from collections import Counter
ROOT=Path(__file__).resolve().parent
PINS={
'catalog':('29ebd22c4fa7396cd6824c1d369b8fdd2317c47695008b9a34efcadba35351ea','47a33850689ae41e9a2c725d056ebe9542bebf21','https://raw.githubusercontent.com/hackingbiology/biomarkers-range/47a33850689ae41e9a2c725d056ebe9542bebf21/catalog/catalog.json'),
'lifefrom':('0dfda7c5904ecdcafae5b68383c91163246b9b0c10ea3d70a96e6f12f1cb13f2','4fda6882f47343fb9df2f34bf77a6a69262f642e','https://raw.githubusercontent.com/caraulani/lab-reference-ranges/4fda6882f47343fb9df2f34bf77a6a69262f642e/data/ranges.csv')}
PRIORITY=['apob','ldl-cholesterol','lipoprotein-a','triglycerides','hdl-cholesterol','hba1c','fasting-glucose','fasting-insulin','hs-crp','egfr','uacr','alt','ggt','albumin','hemoglobin','rdw','white-blood-cells','ferritin','tsh','vitamin-d']
# Map only exact identifiers after manual review. Unmapped records remain namespace-isolated.
MAP={'albumin-serum':'albumin','wbc':'white-blood-cells','glucose-fasting':'fasting-glucose','vitamin-d-25-oh':'vitamin-d'}
def canonical(v):return json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(v if isinstance(v,bytes) else canonical(v).encode()).hexdigest()
def strval(v):return None if v is None or v=='' else str(v)
def numeric(v):
 if v in ('',None):return None
 try:
  d=Decimal(str(v))
  if not d.is_finite():raise ValueError('nonfinite')
  return str(v)
 except (InvalidOperation,ValueError):return None
def boolval(v):return int(v) if type(v) is bool else None
def kind(v):return v if v in {'reference_interval','population_percentiles','decision_limit','optimal','context_limit','target','context_effect','critical_limit','analytical_range'} else 'unclassified'
def read_pinned(name,path):
 data=path.read_bytes()
 if digest(data)!=PINS[name][0]:raise ValueError(f'Pin mismatch for {name}: {digest(data)}')
 return data
def write(db,table,values):
 cols=list(values);db.execute(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",list(values.values()))
def source(db,**v):
 v={'issuer':None,'url':None,'title':None,'version':None,'country_raw':None,'type_raw':None,**v}; sid='src:'+digest(v)
 db.execute('INSERT OR IGNORE INTO source VALUES (?,?,?,?,?,?,?)',(sid,*v.values()))
 return sid
def build(catpath,lfpath,out,report):
 catalog=json.loads(read_pinned('catalog',catpath)); raw=read_pinned('lifefrom',lfpath)
 records=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
 if out.exists():raise FileExistsError(out)
 db=sqlite3.connect(out);db.executescript((ROOT/'schema.sql').read_text())
 for k,v in sorted({'schema_version':'prototype-0.1','policy_version':'staging-only-0.1','release_status':'research_unreviewed','sqlite_version':sqlite3.sqlite_version}.items()):write(db,'manifest',dict(key=k,value=v))
 for name,(h,rev,url) in sorted(PINS.items()):write(db,'artifact',dict(id=name,url=url,sha256=h,licence_claim='CC BY 4.0 catalog claim; verify underlying rights',redistribution_status='pending_per_source',version=rev))
 for k,m in sorted(catalog['measures'].items()):write(db,'measure',dict(id=k,label=m.get('name'),canonical_loinc=canonical(m.get('loinc')) if m.get('loinc') else None,canonical_unit=m.get('unit')))
 known=set(catalog['measures'])
 def ev(r,origin,index):
  lf=origin=='lifefrom'; original=r['marker_slug'] if lf else r['measure']
  # Only manually mapped LF priority IDs; all other LF identities stay isolated.
  mapped=(MAP.get(original,original) if (original in MAP or original in PRIORITY) else 'lifefrom:'+original) if lf else original
  if mapped not in known:
   db.execute('INSERT OR IGNORE INTO measure VALUES (?,?,NULL,NULL)',(mapped,r.get('marker_name',original)))
  rid=r.get('row_id') if lf else r.get('id'); locator=rid or f'catalog.rows[{index}]'
  rawhash=digest(r); eid=origin+':'+digest([locator,rawhash])
  sid=source(db,issuer=r.get('lab') if lf else r.get('said_by'),url=r.get('source_url') if lf else r.get('url'),title=r.get('document_title'),version=r.get('document_version'),country_raw=r.get('country') if lf else canonical({'region':r.get('region'),'countries':r.get('countries')}),type_raw=r.get('organisation_type') if lf else r.get('layer'))
  s=r.get('sex'); sex={'all':'any','M':'male','F':'female','any':'any','male':'male','female':'female'}.get(s,'unknown')
  lo,hi=numeric(r.get('low')),numeric(r.get('high')); reasons=['not_independently_reviewed','transferability_unverified','source_licence_pending']
  if r.get('low') not in ('',None) and lo is None or r.get('high') not in ('',None) and hi is None:reasons.append('invalid_numeric_bound')
  if lo is None and hi is None:reasons.append('no_numeric_bound')
  if lo is not None and hi is not None and Decimal(lo)>=Decimal(hi):reasons.append('invalid_order')
  if lo is not None and (lf or r.get('low_included') is None) or hi is not None and (lf or r.get('high_included') is None):reasons.append('bound_operator_unverified')
  if not r.get('method_or_platform') and not r.get('method'):reasons.append('assay_unknown')
  if lf:reasons.append('external_lab_or_harmonisation_claim_unverified')
  if not r.get('specimen'):reasons.append('specimen_unknown')
  if kind(r.get('interval_kind') if lf else r.get('kind'))!='reference_interval':reasons.append('not_reference_interval')
  a,b=numeric(r.get('age_min_years') if lf else r.get('age_from')),numeric(r.get('age_max_years') if lf else r.get('age_to'))
  if a is None and b is None:reasons.append('numeric_age_unknown')
  write(db,'evidence',dict(id=eid,artifact_id=origin,source_id=sid,measure_id=mapped,original_measure=original,original_locator=locator,raw_row_sha256=rawhash,kind=kind(r.get('interval_kind') if lf else r.get('kind')),source_kind=r.get('interval_kind') if lf else r.get('kind'),low=lo,high=hi,unit=strval(r.get('unit_printed') if lf else r.get('unit')),low_included=None if lf else boolval(r.get('low_included')),high_included=None if lf else boolval(r.get('high_included')),low_common=numeric(r.get('low_common')),high_common=numeric(r.get('high_common')),unit_common=strval(r.get('unit_common')),conversion_basis=strval(r.get('conversion_basis')),sex=sex,sex_raw=s,age_from=a,age_to=b,age_unit='year' if a is not None or b is not None else None,age_text=r.get('age_printed'),age_from_included=None,age_to_included=None,specimen=r.get('specimen'),assay=r.get('method_or_platform') if lf else r.get('method'),descriptors_json=canonical({'ancestry_as_printed':r.get('ancestry'),'ethnicity_use':'research_only'}),context_json=canonical(r.get('applies_when')),source_location=r.get('source_location') if lf else r.get('where'),source_document_sha256=r.get('archive_sha256'),population_n=numeric(r.get('people')),q_low=None,q_high=None,review_status='unreviewed',source_status=r.get('state','imported'),reasons_json=canonical(sorted(reasons))))
 for i,r in enumerate(catalog['rows']):ev(r,'catalog',i)
 for i,r in enumerate(records):ev(r,'lifefrom',i)
 # Candidate inventory, not ranking. No transfer or methodological assumption inferred.
 summary=[]
 for m in PRIORITY:
  eid='evaluation:'+m
  write(db,'evaluation',dict(id=eid,measure_id=m,scope_json=canonical({'kind':'reference_interval','age':None,'sex':None,'assay':None,'clinical_use':False}),policy_version='staging-only-0.1',status='insufficient_evidence',selected_evidence_id=None,reason_codes_json=canonical(['no_independently_reviewed_and_transfer_validated_candidates','scope_unspecified'])))
  rr=db.execute('SELECT id,artifact_id,kind,sex,age_from,age_to,reasons_json FROM evidence WHERE measure_id=? ORDER BY id',(m,)).fetchall()
  for i,origin,k,s,lo,hi,reasons in rr:
   write(db,'candidate',dict(evaluation_id=eid,evidence_id=i,disposition='not_eligible_for_selection',reason_codes_json=reasons))
  cc=Counter((x[1],x[2]) for x in rr)
  summary.append({'marker':m,'legacy_RI':cc['catalog','reference_interval'],'legacy_population_percentiles':cc['catalog','population_percentiles'],'lifefrom_RI':cc['lifefrom','reference_interval'],'legacy_RI_age_sex_rows':sum(x[1]=='catalog' and x[2]=='reference_interval' and x[3] in ('male','female') and (x[4] is not None or x[5] is not None) for x in rr),'all_candidates':len(rr),'selected':False})
 db.commit()
 assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
 assert not db.execute('PRAGMA foreign_key_check').fetchall()
 totals=[dict(artifact=a,kind=k,rows=n) for a,k,n in db.execute('SELECT artifact_id,kind,count(*) FROM evidence GROUP BY 1,2 ORDER BY 1,2')]
 logical={}
 for table in ('manifest','artifact','source','measure','evidence','evaluation','candidate'):
  cols=[x[1] for x in db.execute(f'PRAGMA table_info({table})')]
  logical[table]=digest([list(x) for x in db.execute(f'SELECT * FROM {table} ORDER BY '+','.join(cols))])
 db.close()
 report.write_text(json.dumps({'status':'research_only','totals':totals,'priority':summary,'logical_table_sha256':logical,'sqlite_sha256':digest(out.read_bytes())},indent=2,sort_keys=True)+'\n')
def main():
 p=argparse.ArgumentParser();p.add_argument('catalog',type=Path);p.add_argument('lifefrom',type=Path);p.add_argument('output',type=Path);p.add_argument('report',type=Path);a=p.parse_args();build(a.catalog,a.lifefrom,a.output,a.report)
if __name__=='__main__':main()
