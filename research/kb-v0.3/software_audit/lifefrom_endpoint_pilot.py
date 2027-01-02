"""Exploratory application of published simplified Lahti and Haeckel criteria.
Source: LifeFrom Lab Reference Ranges v1.0, CC BY 4.0, pinned commit
4fda6882f47343fb9df2f34bf77a6a69262f642e, https://github.com/caraulani/lab-reference-ranges .
Not proof of equivalence or need for clinical partition; raw distribution, prevalence,
assay alignment and analytical bias largely unknown. No SDR or BR inferred.
Run: python lifefrom_endpoint_pilot.py input_ranges.csv output.csv
"""
import csv,math,itertools,collections,sys
def lahti(a,b,transform):
 a,b=tuple(map(transform,a)),tuple(map(transform,b))
 s1=(a[1]-a[0])/3.92;s2=(b[1]-b[0])/3.92
 d=[abs(x-y)/min(s1,s2) for x,y in zip(a,b)]
 ratio=max(s1,s2)/min(s1,s2)
 return *d, 'SD_ratio_gt_1.5_review' if ratio>1.5 else 'partition_signal' if max(d)>=.75 else 'pooling_signal' if max(d)<.25 else 'indeterminate'
def haeckel(a,b):
 lo,hi=a; median=math.sqrt(lo*hi);sdln=math.log(hi/lo)/3.92;cve=100*math.sqrt(math.expm1(sdln**2))
 if cve<=.25:return None,None,None,None
 psa=math.sqrt(cve-.25)*.01*median
 m=tuple(1.28*psa*(.8*x/median+.2) for x in a)
 return *m,*[abs(x-y)<=t for x,y,t in zip(a,b,m)]
def main(inp,out):
 rows=list(csv.DictReader(open(inp,encoding='utf8')));groups=collections.defaultdict(list)
 for r in rows:
  if r['interval_kind']!='reference_interval' or r['applies_at_age_40']!='yes' or r['organisation_type']=='harmonisation body':continue
  try:a,b=float(r['low_common']),float(r['high_common'])
  except ValueError:continue
  if not 0<a<b:continue
  for sex in ['F','M'] if r['sex']=='all' else [r['sex']]:
   groups[(r['marker_slug'],r['unit_common'],sex,r['source_id'])].append(r)
 selected={};ambiguous=0
 for key,g in groups.items():
  g=[r for r in g if r['sex']==key[2]] or g
  if len(g)!=1:ambiguous+=1;continue
  selected.setdefault(key[:3],[]).append(g[0])
 fields=['marker','unit','sex','row_a','row_b','country_a','country_b','method_a','method_b','same_nonempty_method_label','specimen_a','specimen_b','low_a','high_a','low_b','high_b','lahti_normal_L','lahti_normal_U','lahti_normal_signal','lahti_log_L','lahti_log_U','lahti_log_signal','haeckel_A_margin_L','haeckel_A_margin_U','haeckel_A_L_within','haeckel_A_U_within','haeckel_B_margin_L','haeckel_B_margin_U','haeckel_B_L_within','haeckel_B_U_within']
 results=[]
 for (marker,unit,sex),g in selected.items():
  for a,b in itertools.combinations(sorted(g,key=lambda r:r['source_id']),2):
   x=tuple(float(a[k]) for k in ('low_common','high_common'));y=tuple(float(b[k]) for k in ('low_common','high_common'))
   results.append([marker,unit,sex,a['row_id'],b['row_id'],a['country'],b['country'],a['method_or_platform'],b['method_or_platform'],bool(a['method_or_platform'] and a['method_or_platform']==b['method_or_platform']),a['specimen'],b['specimen'],*x,*y,*lahti(x,y,float),*lahti(x,y,math.log),*haeckel(x,y),*haeckel(y,x)])
 with open(out,'w',newline='',encoding='utf8') as f:w=csv.writer(f);w.writerow(fields);w.writerows(results)
 print('input',len(rows),'groups omitted ambiguity',ambiguous,'selected lab/marker/sex records',sum(map(len,selected.values())),'pairs',len(results),'markers',len({r[0] for r in results}))
 for label,subset in [('ALL',results),('cross-country',[r for r in results if r[5]!=r[6]]),('same nonempty platform label',[r for r in results if r[9]])]:
  print(label,len(subset), 'normal',collections.Counter(r[18] for r in subset),'log',collections.Counter(r[21] for r in subset),'haeckel both directions both endpoints',sum(all(r[j] is True for j in (24,25,28,29)) for r in subset))
if __name__=='__main__':main(*sys.argv[1:])
