import rdata,tarfile,csv,collections,pathlib,warnings,numpy as np,re,json
warnings.filterwarnings('ignore')
import argparse
parser=argparse.ArgumentParser(description='Inspect public labNorm RDS aggregate knots without executing R closures')
parser.add_argument('input_dir',type=pathlib.Path,help='directory with Clalit.tar.gz, UKBB.tar.gz, tanaylab__labNorm/data-raw/quantile2feature.csv')
parser.add_argument('--output',type=pathlib.Path,default=pathlib.Path('labnorm_coverage.csv'))
args=parser.parse_args()
base=args.input_dir
mapping=list(csv.DictReader(open(base/'tanaylab__labNorm/data-raw/quantile2feature.csv')))
fields=['cohort','short_name','source_file','age_bands_total','male_cells','female_cells','both_sexes_age_bands','age_sex_cells_valid_95','both_sexes_age_bands_valid_95','first_both_valid_95','last_both_valid_95','bounds_differ_by_sex_at_least_one_age','bounds_vary_by_age_in_at_least_one_sex','status']
def deref(t):
 while t.info.type.name=='REF':t=t.referenced_object
 return t
def sym(t):
 t=deref(t)
 return t.value.value.decode() if t.info.type.name=='SYM' else ''
def pairlist(o):
 while o.info.type.name=='LIST':
  k=sym(o.tag);v,o=o.value;yield k,deref(v)
def limits(c):
 if c.info.type.name!='CLO':return None
 env=deref(c.tag)
 if env.info.type.name!='ENV':return None
 vals=dict(pairlist(env.value.frame))
 x,y=vals.get('x'),vals.get('y')
 if x is None or y is None:return None
 x,y=np.asarray(x.value),np.asarray(y.value)
 if len(x)<2 or len(x)!=len(y) or not np.isfinite(x).all() or not np.isfinite(y).all():return None
 if np.any(np.diff(x)<0) or np.any(np.diff(y)<-1e-10):return None
 if y[0]>.025 or y[-1]<.975:return None
 return tuple(np.interp([.025,.975],y,x))
out=[]
for ds in ['Clalit','UKBB']:
 t=tarfile.open(base/(ds+'.tar.gz'));members={pathlib.PurePosixPath(m.name).stem:m for m in t if m.name.endswith('.rds')}
 print(ds,'files',len(members),flush=True)
 for item in mapping:
  name,f=item['short_name'],item['quantile_file'];m=members.get(f)
  if not m:out.append(dict(cohort=ds,short_name=name,source_file=f,status='not_in_archive'));continue
  try:
   obj=rdata.parser.parse_data(t.extractfile(m).read()).object
   names=[z.value.decode() for z in dict(pairlist(obj.attributes))['names'].value]
   age_sex={};raw=collections.defaultdict(set)
   for label,c in zip(names,obj.value,strict=True):
    age,sex=label.rsplit('.',1)
    if c.info.type.name=='CLO':raw[age].add(sex)
    b=limits(c)
    if b is not None:age_sex.setdefault(age,{})[sex]=b
   both=[a for a in age_sex if set(age_sex[a])>= {'male','female'}]
   sexdiff=any(not np.allclose(age_sex[a]['male'],age_sex[a]['female'],rtol=0,atol=1e-10) for a in both)
   agediff=any(len({v[s] for v in age_sex.values() if s in v})>1 for s in ['male','female'])
   out.append(dict(cohort=ds,short_name=name,source_file=f,age_bands_total=len(set(n.rsplit('.',1)[0] for n in names)),male_cells=sum('male' in v for v in raw.values()),female_cells=sum('female' in v for v in raw.values()),both_sexes_age_bands=sum(len(v)==2 for v in raw.values()),age_sex_cells_valid_95=sum(len(v) for v in age_sex.values()),both_sexes_age_bands_valid_95=len(both),first_both_valid_95=both[0] if both else '',last_both_valid_95=both[-1] if both else '',bounds_differ_by_sex_at_least_one_age=sexdiff,bounds_vary_by_age_in_at_least_one_sex=agediff,status='parsed'))
  except Exception as e:out.append(dict(cohort=ds,short_name=name,source_file=f,status='parse_error:'+str(e)))
 with open(args.output,'w',newline='') as f:w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(out)
 print(ds,collections.Counter(x['status'] for x in out if x['cohort']==ds),flush=True)
