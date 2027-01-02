"""Reproducible coverage counts; no source numeric clinical ranges exported."""
import csv, json, argparse, collections
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('labnorm_coverage',type=Path);p.add_argument('lifefrom_ranges',type=Path);p.add_argument('mft_tests',type=Path);p.add_argument('output',type=Path)
a=p.parse_args()
ln={(x['cohort'],x['short_name']):x for x in csv.DictReader(a.labnorm_coverage.open())}
lf=[x for x in csv.DictReader(a.lifefrom_ranges.open()) if x['interval_kind']=='reference_interval' and x['organisation_type']!='harmonisation body']
mft={x['id']:x for x in json.load(a.mft_tests.open())['tests']}
mapping=[
('ApoB','','','','missing'),('LDL-C','LDL Cholesterol','ldl-cholesterol','','exact'),
('Lp(a)','','','','missing'),('Triglycerides','Triglycerides','triglycerides','triglycerides','exact'),
('HDL-C','HDL Cholesterol','hdl-cholesterol','','exact'),('HbA1c','Hemoglobin A1c','hba1c','glycated-haemoglobin','exact'),
('Fasting glucose','Glucose','glucose-fasting','glucose','fasting_not_verified'),
('Fasting insulin','','','insulin','missing'),('hsCRP','CRP','','','assay_not_verified'),
('eGFR','','','','missing'),('Urine ACR','Microalbumin:Creatinine','','albumin-creatinine-ratio-acr','exact'),
('ALT','ALT','alt','alanine-aminotransferase','exact'),('GGT','GGT','ggt','gamma-glutamyl-transferase','exact'),
('Albumin','Albumin','albumin-serum','albumin','exact'),('Hemoglobin','Hemoglobin','hemoglobin','','exact'),
('RDW','RDW','','','exact_generic_percent'),('WBC','WBC','wbc','','exact'),
('Ferritin','Ferritin','ferritin','ferritin','exact'),('TSH','TSH','tsh','thyroid-stimulating-hormone','exact'),
('25-OH vitamin D','Vitamin D (25-OH)','vitamin-d-25-oh','vitamin-d','exact')]
rows=[]
for marker,name,slug,mid,status in mapping:
 r=dict(marker=marker,labnorm_short_name=name,labnorm_mapping_status=status)
 for ds in ('Clalit','UKBB'):
  x=ln.get((ds,name),{})
  for k in ('both_sexes_age_bands_valid_95','first_both_valid_95','last_both_valid_95','bounds_differ_by_sex_at_least_one_age','bounds_vary_by_age_in_at_least_one_sex'):
   r[ds+'_'+k]=x.get(k,'')
 rr=[x for x in lf if slug and x['marker_slug']==slug]
 sx=collections.defaultdict(set)
 age=[x for x in rr if x['age_min_years'] or x['age_max_years']]
 for x in age:sx[x['source_id']].add(x['sex'])
 r.update(lifefrom_RI_rows=len(rr),lifefrom_RI_sources=len(set(x['source_id'] for x in rr)),lifefrom_numeric_age_rows=len(age),lifefrom_numeric_age_sex_rows=sum(x['sex'] in ('M','F') for x in age),lifefrom_sources_with_both_sexes_and_numeric_age=sum(v>={'M','F'} for v in sx.values()),lifefrom_source_ids_both=';'.join(sorted(k for k,v in sx.items() if v>={'M','F'})))
 ss=(mft.get(mid,{}).get('reference_intervals') or {}).get('strata',[])
 ax=[s for s in ss if s.get('age_unit') in ('days','years','day','year') and (s.get('age_min') is not None or s.get('age_max') is not None)]
 r.update(mft_test_id=mid,mft_structured_rows=len(ss),mft_single_unit_numeric_age_rows=len(ax),mft_age_rows_explicit_both_sexes={s.get('sex') for s in ax}>={'male','female'},mft_semantics='decision_limit_not_RI' if marker=='Urine ACR' else 'requires_primary_document_verification')
 rows.append(r)
with a.output.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
for ds in ('Clalit','UKBB'):print(ds,sum(x['labnorm_mapping_status'].startswith('exact') and int(x[ds+'_both_sexes_age_bands_valid_95'] or 0)>0 for x in rows))
print('LifeFrom markers with age-sex pair source:',sum(x['lifefrom_sources_with_both_sexes_and_numeric_age']>0 for x in rows))
print('MFT priority explicit age and both sexes:',sum(x['mft_age_rows_explicit_both_sexes'] for x in rows))
