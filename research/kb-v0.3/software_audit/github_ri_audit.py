#!/usr/bin/env python3
"""Reproducible GitHub discovery and bounded static audit. Python stdlib only."""
import argparse, csv, concurrent.futures as cf, io, json, os, re, time, urllib.parse, urllib.request, urllib.error, zipfile
from pathlib import Path
from datetime import datetime, timezone
BASE=Path(__file__).resolve().parent
Q=[
 '("reference range" OR "reference ranges" OR "reference interval") (lab OR blood OR medical) fork:false',
 '("blood test" OR "blood tests" OR "lab results" OR "lab report") (medical OR health OR patient OR biomarker) fork:false',
 'topic:electronic-health-record fork:false',
 '(LIS OR LIMS OR "laboratory information system") (clinical OR medical OR healthcare) fork:false',
 '("clinical decision support" OR "medical calculator" OR "clinical calculator") fork:false',
 '(EHR OR EMR OR "hospital management") (healthcare OR medical OR patient) fork:false',
 '(FHIR OR HL7) (laboratory OR lab OR observation) fork:false',
 '(biomarker OR "laboratory results" OR "blood analysis") (health OR medical OR clinical) fork:false',
 '("lab test" OR "laboratory test" OR "blood report") (patient OR health OR medical) fork:false',
]
Q_B=['"blood test" fork:false', '"lab results" fork:false', '"reference range" fork:false', '"clinical decision support" fork:false', '"hospital management system" fork:false', '"electronic medical record" fork:false', '"laboratory information system" fork:false', 'FHIR laboratory fork:false', '"blood report" fork:false', 'biomarker medical fork:false']
HEAD={'User-Agent':'Biohackit-reference-interval-research/0.1','Accept':'application/vnd.github+json'}
def fetch(url,cap=40*1024*1024,timeout=25):
 req=urllib.request.Request(url,headers=HEAD)
 with urllib.request.urlopen(req,timeout=timeout) as r:
  data=r.read(cap+1)
  if len(data)>cap: raise ValueError('download cap')
  return data
def write_json(path,d): path.write_text(json.dumps(d,ensure_ascii=False,indent=2))
def discover(queries=Q):
 found={}; logs=[]
 for i,q in enumerate(queries):
  url='https://api.github.com/search/repositories?'+urllib.parse.urlencode({'q':q,'per_page':100,'sort':'best-match','page':1})
  try:
   d=json.loads(fetch(url,cap=25*1024*1024)); items=d.get('items',[])
   for a in items:
    if a.get('fork'):continue
    k=a['full_name'].lower()
    if k not in found:
     found[k]={key:a.get(key) for key in ['id','full_name','html_url','description','default_branch','size','stargazers_count','archived','language','pushed_at','topics']}
     found[k]['queries']=[]
    found[k]['queries'].append(i+1)
   logs.append({'query':q,'url':url,'total':d.get('total_count'),'incomplete_results':d.get('incomplete_results'),'returned':len(items)})
  except Exception as e: logs.append({'query':q,'url':url,'error':str(e)})
  print('discovery',i+1,len(found),logs[-1].get('error',''),flush=True)
  write_json(BASE/'discovery_log.json',logs);write_json(BASE/'repositories.json',list(found.values()))
  time.sleep(0.7)
 return list(found.values())
RANGE=re.compile(r'(?i)reference[ _-]?(?:range|interval|limit)s?|ref(?:erence)?[ _-]?(?:range|interval|low|high)|normal[ _-]?(?:range|value|limit)s?|(?:lower|upper)[ _-]?(?:reference|normal)|OBX[.\- _]?7|参考(?:范围|区间|值)|正常(?:值|范围)|intervallo di riferimento|valori di riferimento|intervalle de référence|referenzbereich|rango de referencia')
ANALYTE=re.compile(r'(?i)\b(?:ha?emoglobin|hba1c|glucose|glycated|creatinine|cholesterol|triglyceride|ferritin|albumin|sodium|potassium|thyrotropin|tsh|platelet|leukocyte|hematocrit|haematocrit|wbc|rbc|hdl|ldl|alt|ast|ggt|calcium|bilirubin|neutrophil|apob|egfr|crp|urea|insulin)\b|血糖|血红蛋白|肌酐|胆固醇')
SOURCE=re.compile(r'(?i)\b(?:CLSI|IFCC|EFLM|LOINC|NHANES|CALIPER|Mayo Clinic|MedlinePlus|Labcorp|Quest Diagnostics|Tietz|Merck Manual|Cleveland Clinic|UpToDate|NHS|WHO|ADA)\b|doi\s*:|doi\.org|pubmed\.ncbi')
NUM=re.compile(r'\d(?:\.\d+)?\s*(?:[-–—~]|to)\s*\d|["\']?(?:low|lower|min|high|upper|max)["\']?\s*[:=]\s*["\']?\d',re.I)
EXT=set('.py .js .jsx .ts .tsx .java .kt .cs .cpp .c .h .php .rb .go .rs .swift .dart .r .jl .m .sql .json .csv .tsv .yaml .yml .xml .html .htm .md .rst .txt .ini .conf .toml .vue .svelte .ipynb .properties .ftl .jsp .cshtml .xhtml .po .pot'.split())
SKIP=re.compile(r'(?i)(?:^|/)(?:node_modules|vendor|\.git|dist|build|\.venv|venv|target|coverage|bower_components|\.next|__pycache__)(?:/|$)')
FIX=re.compile(r'(?i)(?:^|/)(?:tests?|fixtures?|examples?|samples?|mock[s]?|demo|testdata|synthetic)(?:/|$)|(?:\.test\.|\.spec\.|_test\.|test_)')
def path_kind(p):
 if FIX.search(p):return 'test_example'
 if Path(p).suffix.lower() in {'.md','.rst','.txt','.po','.pot'}:return 'documentation'
 if Path(p).suffix.lower() in {'.json','.csv','.tsv','.sql','.yaml','.yml','.xml','.ini','.conf','.toml','.properties'}:return 'data_configuration'
 return 'source'
def audit(a,max_archive=24*1024*1024):
 n=a['full_name']; b=a['default_branch']; meta={'repo':n,'branch':b,'url':a['html_url'],'size_kb':a['size'],'stars':a['stargazers_count'],'description':a.get('description'),'queries':a['queries']}
 if not b: return {**meta,'status':'no_branch'}
 url='https://codeload.github.com/'+n+'/zip/refs/heads/'+urllib.parse.quote(b,safe='')
 try:
  data=fetch(url,cap=max_archive,timeout=25)
  z=zipfile.ZipFile(io.BytesIO(data))
  commit=z.comment.decode('ascii','replace') if z.comment else ''
  if not re.fullmatch('[a-f0-9]{40,64}',commit):commit=''
  hits=[]; counts={}; scanned=0; skipped=0; range_files=set(); strong_files=set(); sources=set(); numeric_files=set()
  for f in z.infolist():
   if f.is_dir():continue
   p=f.filename.split('/',1)[-1]
   if SKIP.search(p) or Path(p).suffix.lower() not in EXT or f.file_size>2*1024*1024:
    skipped+=1; continue
   if re.search(r'(?i)(?:\.min\.|(?:^|/)(?:package-lock\.json|yarn\.lock|pnpm-lock\.yaml))',p): skipped+=1;continue
   try: s=z.read(f).decode('utf-8','replace')
   except Exception: skipped+=1;continue
   if '\x00' in s[:1000]:skipped+=1;continue
   scanned+=1
   lines=s.splitlines(); kind=path_kind(p)
   for i,line in enumerate(lines):
    if not RANGE.search(line):continue
    range_files.add(p); counts[kind]=counts.get(kind,0)+1
    window=' '.join(lines[max(0,i-3):i+4])
    analyte=bool(ANALYTE.search(window)); num=bool(NUM.search(window)); source=bool(SOURCE.search(window)); score=2*analyte+2*num+2*source+(kind not in ('test_example','documentation'))
    if analyte:strong_files.add(p)
    if num:numeric_files.add(p)
    if source:sources.add(p)
    if len(line)>2000: continue
    hits.append({'path':p,'line':i+1,'kind':kind,'score':score,'analyte_nearby':analyte,'numeric_nearby':num,'source_keyword_nearby':source})
  hits.sort(key=lambda x:(-x['score'],x['path'],x['line']))
  # retain richest hits, at most 3/file, 15 overall
  evidence=[]; per={}
  for h in hits:
   if per.get(h['path'],0)>=3:continue
   evidence.append(h);per[h['path']]=per.get(h['path'],0)+1
   if len(evidence)>=15:break
  return {**meta,'status':'scanned','archive_bytes':len(data),'commit':commit,'files_scanned':scanned,'files_skipped':skipped,'range_files':len(range_files),'analyte_near_range_files':len(strong_files),'numeric_near_range_files':len(numeric_files),'source_keyword_near_range_files':len(sources),'hits_by_kind':counts,'evidence':evidence}
 except Exception as e: return {**meta,'status':'not_scanned','error':str(e)}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--discover',action='store_true');ap.add_argument('--search-set',choices=['A','B'],default='A');ap.add_argument('--workers',type=int,default=10);ap.add_argument('--limit',type=int,default=0); args=ap.parse_args()
 repos=discover(Q if args.search_set=="A" else Q_B) if args.discover else json.loads((BASE/'repositories.json').read_text())
 out=BASE/'audit_results.jsonl'; done={}
 if out.exists():
  for l in out.read_text().splitlines():
   try:
    r=json.loads(l); done[r['repo']]=r
   except: pass
 todo=[a for a in repos if a['full_name'] not in done]
 # Prioritize smaller repositories for high-throughput screening, retain larger in queue.
 todo.sort(key=lambda a:(a.get('size',0)>30000, min(a['queries']),-a.get('stargazers_count',0)))
 if args.limit:todo=todo[:args.limit]
 with out.open('a') as f, cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
  for i,t in enumerate(cf.as_completed([ex.submit(audit,a) for a in todo]),1):
   r=t.result(); f.write(json.dumps(r,ensure_ascii=False)+'\n');f.flush()
   if i%20==0:print('audit',i,'/',len(todo),flush=True)
 if out.exists(): print('total',len(out.read_text().splitlines()),flush=True)
if __name__=='__main__':main()
