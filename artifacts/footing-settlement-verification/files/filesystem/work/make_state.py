import math, json, re, datetime, openpyxl
BASE='/filesystem/Birchwood/PackageA/'
Cc,Cr,e0,H=0.28,0.045,0.92,18.0
sig0,sigp,cv=1850.0,1900.0,0.042
def Sc(q,s0=sig0): return Cc*H/(1+e0)*math.log10((s0+q)/s0)*12.0

def Icorner(x,y,z):
    if x<=0 or y<=0: return 0.0
    m,n=x/z,y/z; s=m*m+n*n; R=math.sqrt(s+1.0); num=2*m*n*R
    t1=num/(s+1.0+m*m*n*n)*(s+2.0)/(s+1.0)
    t2=math.atan2(num,s+1.0-m*m*n*n)
    if t2<0: t2+=math.pi
    return (t1+t2)/(4*math.pi)
def Fc(x,y,z):
    if x==0 or y==0: return 0.0
    return (1 if x>0 else -1)*(1 if y>0 else -1)*Icorner(abs(x),abs(y),z)
def dsv(q,B,z,dx,dy):
    x0,x1,y0,y1=dx-B/2,dx+B/2,dy-B/2,dy+B/2
    return q*(Fc(x1,y1,z)-Fc(x0,y1,z)-Fc(x1,y0,z)+Fc(x0,y0,z))

sched=[('F-C1',8.5,3590),('F-C2',9.5,3720),('F-C3',9.5,3635),('F-C4',8.5,3495),
       ('F-C5',10.5,3650),('F-C6',10.5,3730),('F-C7',10.5,3555),('F-C8',10.5,3450),
       ('F-C9',9.5,3660),('F-C10',9.5,3570),('F-C11',8.5,3540),('F-C12',8.5,3480)]
pos={}
for i,(m,B,q) in enumerate(sched):
    r,c=divmod(i,4); pos[m]=((c-1.5)*24.0,(r-1)*26.0)
def tabs(z):
    out={}
    for m,B,q in sched:
        x,y=pos[m]; tot=dsv(q,B,z,0,0)
        for m2,B2,q2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]; tot+=dsv(q2,B2,z,x2-x,y2-y)
        out[m]=round(tot)
    return out
t740,t746=tabs(11.5),tabs(17.0)

ws=openpyxl.load_workbook(BASE+'05_Field/Settlement_Monitoring_BlockC.xlsx',data_only=True)['Readings']
dates=[];vals={}
for row in ws.iter_rows():
    d=row[1].value
    if isinstance(d,str) and re.match(r'\d{2}/\d{2}/\d{4}$',d.strip()):
        dates.append(datetime.datetime.strptime(d.strip(),'%m/%d/%Y'))
        for j,c in enumerate(row[3:15]): vals.setdefault(j,[]).append(abs(c.value))
mp7=vals[6]; days=[(d-dates[0]).days for d in dates]

state={
 "memo":{
  "to":"Adrian Vance, Project Engineer","to_org":"Thelbridge Project Management Services — Owner's Representative",
  "from":"Rahul Nimkar, Geotechnical Reviewer","from_org":"Thelbridge Project Management Services",
  "cc":"Rachel Marlbeck, University Program Director, Thornbury State University (Owner)",
  "date":"July 17, 2026",
  "subject":"Item 051 — Block C spread footings: long-term settlement of the underlying CL clay — NOT VERIFIED",
  "register_item":"051","raised":"07/10/2026","due":"07/20/2026",
  "docname":"Thelbridge_Verification_Memo_Item051_BlockC.docx"},
 "params":{"Cc":0.28,"Cr":0.045,"e0":0.92,"H_ft":18.0,"sigma0_psf":1850,"sigmap_psf":1900,
           "cv_ft2day":0.042,"Hdr_ft":9.0,"gamma_sand":118,"gamma_clay":120,"gamma_w":62.4,
           "clay_top":738.0,"clay_base":720.0,"mid_depth":729.0,"wt":742.0,"deep_head":738.0},
 "criteria":{"total_in":1.0,"diff_in":0.5,"gauge_ft":30.0},
 "calc":{
   "Sc_900":round(Sc(900.0),2),"immediate":0.90,"total_900":round(Sc(900.0)+0.90,2),
   "utilisation":round((Sc(900.0)+0.90)/1.0,1),
   "coef":round(Cc*H/(1+e0),4),"logterm":round(math.log10(2750/1850),5),
   "Sc_ocr":round(((Cr*H/(1+e0))*math.log10(sigp/sig0)+(Cc*H/(1+e0))*math.log10(2750/sigp))*12,2),
   "sig_v_729":2496.0,"u_hydro":811.2,"u_two":686.4,"sig0_two":1809.6,"sig0_hydro":1684.8,
   "Sc_sig0_two":round(Sc(900.0,1809.6),2),"Sc_sig0_hydro":round(Sc(900.0,1684.8),2),
   "ds_allow":round(sig0*(10**((1.0/12.0)*(1+e0)/(Cc*H))-1.0)),
   "t90_days":round((-0.9332*math.log10(0.10)-0.0851)*81/cv),"t90_yr":round((-0.9332*math.log10(0.10)-0.0851)*81/cv/365.25,1),
   "t50_days":round((math.pi/4*0.25)*81/cv),
   "U_196":round(math.sqrt(4*(cv*196/81)/math.pi)*100),
   "t740":{"min":min(t740.values()),"max":max(t740.values()),"gov":max(t740,key=t740.get)},
   "t746":{"min":min(t746.values()),"max":max(t746.values()),"gov":max(t746,key=t746.get)},
   "Sc740":{"lo":round(Sc(min(t740.values())),2),"hi":round(Sc(max(t740.values())),2)},
   "Sc746":{"lo":round(Sc(min(t746.values())),2),"hi":round(Sc(max(t746.values())),2)},
   "diff740":round(Sc(max(t740.values()))-Sc(min(t740.values())),2),
   "diff746":round(Sc(max(t746.values()))-Sc(min(t746.values())),2),
   "C1":0.86,"C2_01":1.00,"C2_10":1.40,"imm_C2_10":1.26,
   "report_diff_in":0.2,"report_diff_ft":35.8,"report_adj_diff_in":0.08,"report_distortion":"1/2,150",
   "table81":[[100,0.72],[300,2.06],[600,3.84],[900,5.42],[1000,5.91],[1200,6.84]],
 },
 "footings":{m:{"B":B,"q":q,"ds740":t740[m],"ds746":t746[m],
                "Sc740":round(Sc(t740[m]),2),"Sc746":round(Sc(t746[m]),2)} for m,B,q in sched},
 "monitor":{
   "rounds":len(dates),"start":dates[0].strftime("%m/%d/%Y"),"end":dates[-1].strftime("%m/%d/%Y"),"days":days[-1],
   "mp7":mp7[-1],"mp7_series":[round(v,2) for v in mp7],
   "inc_last":[round(mp7[i]-mp7[i-1],2) for i in range(1,len(mp7))],
   "rate_early":round(mp7[7]/days[7],4),"rate_late":round((mp7[-1]-mp7[7])/98,4),
   "rate_last3":round((mp7[-1]-mp7[-4])/(days[-1]-days[-4]),4),"rate_last14":0.0050,
   "rate_factor":1.5,"days_last3":86,"days_last14":78,"days_early":159,
   "date_last3":"09/20/2026","date_last14":"09/12/2026","date_early":"12/02/2026",
   "U_obs":round(mp7[-1]/Sc(900.0),3),"remaining":round(Sc(900.0)-mp7[-1],2),
   "diff30":0.23,"diff30_pair":"MP-8 / MP-12 (24 ft)","diff30_pct":46,"distortion":"1/1,250",
   "diff30_rate":0.00167,"diff30_days":162,"diff30_date":"12/05/2026",
   "worst_point":"MP-7 (FTG-C7)","min_point":"MP-12","min_val":min(v[-1] for v in vals.values()),
   "max_val":max(v[-1] for v in vals.values()),"max_point":"MP-8" if max(v[-1] for v in vals.values())==vals[7][-1] else "MP-7",
   "prec_in":0.06,"bm_recovery_ft":0.003},
}
# correct max point (MP-8 and MP-7 are 0.61/0.61 - check)
state["monitor"]["max_val"]=max(v[-1] for v in vals.values())
top=[f'MP-{i+1}' for i in range(12) if abs(vals[i][-1]-max(v[-1] for v in vals.values()))<1e-9]
state["monitor"]["max_point"]=" / ".join(top)
json.dump(state,open('design_state.json','w'),indent=1)
print(json.dumps(state["calc"],indent=1))
print('max',state["monitor"]["max_point"],state["monitor"]["max_val"],'min',state["monitor"]["min_point"],state["monitor"]["min_val"])
print('footings',list(state["footings"].items())[:2])
