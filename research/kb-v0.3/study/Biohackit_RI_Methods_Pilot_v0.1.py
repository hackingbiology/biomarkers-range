"""Exploratory published-endpoint comparison. NOT evidence of equivalence or clinical targets.
Shah et al. 2018 Table 4, China vs Turkey (DOI 10.1515/cclm-2018-0152).
Lahti simplified distance criteria applied conditionally on normal/log-normal models;
Haeckel 2016 equations 3-5,8-12 under lognormal and same/negligible analytical bias.
No SDR or BR estimates: aggregate intervals are insufficient.
"""
import math
import csv
from pathlib import Path
DATA = [
 ("glucose","mmol/L","M+F","20-64",4.0,5.9,3.96,5.88),
 ("albumin","g/L","M+F","18-65 table row",41,52,41,49),
 ("HDL-C","mmol/L","M","18-65 table row",.80,1.95,.85,1.52),
 ("HDL-C","mmol/L","F","18-65 table row",.91,2.18,.95,1.56),
 ("triglycerides","mmol/L","M","18-65 table row",.53,3.43,.53,3.39),
 ("triglycerides","mmol/L","F","18-65 table row",.46,2.28,.46,2.52),
 ("creatinine","umol/L","M","18-65 table row",57,102,59,92),
 ("creatinine","umol/L","F","18-65 table row",42,73,50,71),
 ("ALT","U/L","M","18-65 table row",10,59,9,57),
 ("ALT","U/L","F","18-65 table row",6,34,7,28),
 ("GGT","U/L","M","18-65 table row",10,62,11,69),
 ("GGT","U/L","F","18-65 table row",8,31,7,33),
 ("AST","U/L","M","18-65 table row",16,39,13,30),
 ("AST","U/L","F","18-65 table row",14,34,11,25),
 ("sodium","mmol/L","M+F","18-65 table row",136,144,137,144),
 ("potassium","mmol/L","M+F","18-65 table row",3.7,4.7,3.7,4.9),
]
def lahti(a,b,transform):
    a,b=tuple(map(transform,a)),tuple(map(transform,b))
    sd1=(a[1]-a[0])/3.92; sd2=(b[1]-b[0])/3.92
    # Guard for simplified distance criterion applicability; if ratio >1.5, don't use distance classification.
    ds=[abs(x-y)/min(sd1,sd2) for x,y in zip(a,b)]
    ratio=max(sd1,sd2)/min(sd1,sd2)
    result="SD_ratio_gt_1.5_review" if ratio>1.5 else "partition_signal" if max(ds)>=.75 else "pooling_signal" if max(ds)<.25 else "indeterminate"
    return *ds, result

def haeckel_margins(a):
    lo,hi=a
    median=math.sqrt(lo*hi)
    sdln=math.log(hi/lo)/3.92
    cve=100*math.sqrt(math.expm1(sdln**2))
    pcva=math.sqrt(cve-.25)
    psa_med=pcva*.01*median
    return tuple(1.28*psa_med*(.8*x/median+.2) for x in a)

def haeckel(a,b):
    margins=haeckel_margins(a)
    return margins, tuple(abs(x-y)<=m for x,y,m in zip(a,b,margins))

rows=[]
for marker,unit,sex,age,*vals in DATA:
    a=tuple(vals[:2]); b=tuple(vals[2:])
    n=lahti(a,b,lambda x:x); log=lahti(a,b,math.log)
    m1,c1=haeckel(a,b);m2,c2=haeckel(b,a)
    rows.append([marker,unit,sex,age,*vals,*n,*log,*m1,*m2,*c1,*c2])
    print(f"{marker:15} {sex:3} {a!s:18} {b!s:18} {n[2]:24} {log[2]:24} Haeckel={c1}/{c2}")
out=Path(__file__).with_name("Biohackit_RI_Methods_Pilot_Results_v0.1.csv")
with out.open("w",newline="") as f:
    w=csv.writer(f);w.writerow(["biomarker","unit","sex","age","china_L","china_U","turkey_L","turkey_U","lahti_normal_L","lahti_normal_U","lahti_normal_signal","lahti_log_L","lahti_log_U","lahti_log_signal","haeckel_delta_china_L","haeckel_delta_china_U","haeckel_delta_turkey_L","haeckel_delta_turkey_U","haeckel_china_L_within","haeckel_china_U_within","haeckel_turkey_L_within","haeckel_turkey_U_within"]);w.writerows(rows)
# Reproduce Haeckel historical table sodium reference tolerance within rounding.
p=haeckel_margins((135,145))
assert abs(p[0]-2.18)<.02 and abs(p[1]-2.31)<.02,p
print("Haeckel numerical sanity check passed",p)
