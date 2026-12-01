"""Independent re-derivation of every number relied on in the Item 051 verification memorandum.
All inputs are taken verbatim from the project record; nothing is read from the memo itself."""
import math, json, re, datetime, openpyxl

BASE='/filesystem/Birchwood/PackageA/'
ok=True
def chk(label, got, exp, tol=0.005):
    global ok
    good = abs(got-exp)<=tol
    ok &= good
    print(('PASS ' if good else 'FAIL ')+f'{label}: got {got:.4f} expected {exp:.4f}')
    return got

# ---------- GIR Rev.2 Table 5-1 / VMT-2025-0109-CON ----------
Cc, Cr, e0, H = 0.28, 0.045, 0.92, 18.0
sig0, sigp, cv = 1850.0, 1900.0, 0.042
gams, gamc, gamw = 118.0, 120.0, 62.4
def Sc(q, s0=sig0):
    return Cc*H/(1+e0)*math.log10((s0+q)/s0)*12.0

# GIR Table 8-1 reproduction (hard cross-check of the formula)
for q,exp in ((100,0.7),(300,2.1),(600,3.8),(1000,5.9),(1200,6.8)):
    chk(f'GIR Table 8-1 reproduction q={q} psf (in)', round(Sc(q),1), exp, 0.05)

# ---------- 1. recorded stress increase ----------
Sc900 = Sc(900.0)
chk('Sc at recorded dsigma 900 psf (in)', round(Sc900,2), 5.42)
chk('Sc + immediate 0.9 in (in)', round(Sc900+0.9,2), 6.32)
chk('utilisation of 1.0 in total tolerance', round((Sc900+0.9)/1.0,1), 6.3, 0.05)

# ---------- 2. sigma'0 baselines ----------
sv = 12*gams + 9*gamc                 # El.750->738 sand, 738->729 clay
chk('total vertical stress at El.729 (psf)', sv, 2496.0)
chk('hydrostatic u at El.729 from WT 742.0 (psf)', (742.0-729.0)*gamw, 811.2)
u2 = ((742.0-738.0)*gamw + (738.0-720.0)*gamw)/2.0
chk("two-aquifer u at El.729 (psf)", u2, 686.4)
chk("sigma'0 two-aquifer (psf)", sv-u2, 1809.6, 0.1)
chk("Sc with hydrostatic sigma'0 1684.8 (in)", round(Sc(900.0, sv-811.2),2), 5.86)
chk("Sc with two-aquifer sigma'0 1809.6 (in)", round(Sc(900.0, sv-686.4),2), 5.52)

# dsigma that the clay can accept within the 1.0 in total tolerance
ds_allow = sig0*(10**(1.0/12.0*(1+e0)/(Cc*H))-1.0)
chk('allowable dsigma at mid-clay for Sc = 1.0 in (psf)', round(ds_allow,0), 140, 1.0)

# ---------- 3. Boussinesq / Newmark superposition on the CB-GEO-007 Sheet 2 schedule ----------
def Icorner(x,y,z):
    if x<=0 or y<=0: return 0.0
    m,n=x/z,y/z; s=m*m+n*n; R=math.sqrt(s+1.0); num=2*m*n*R
    t1=num/(s+1.0+m*m*n*n)*(s+2.0)/(s+1.0)
    t2=math.atan2(num, s+1.0-m*m*n*n)
    if t2<0: t2+=math.pi
    return (t1+t2)/(4*math.pi)
def Fc(x,y,z):
    if x==0 or y==0: return 0.0
    return (1 if x>0 else -1)*(1 if y>0 else -1)*Icorner(abs(x),abs(y),z)
def dsv(q,B,z,dx,dy):
    x0,x1,y0,y1=dx-B/2,dx+B/2,dy-B/2,dy+B/2
    return q*(Fc(x1,y1,z)-Fc(x0,y1,z)-Fc(x1,y0,z)+Fc(x0,y0,z))
chk('Boussinesq validation: centre of 1x1 at z=1, dsigma/q', round(dsv(1,1,1,0,0),4), 0.3361, 0.002)

sched=[('F-C1',8.5,3590),('F-C2',9.5,3720),('F-C3',9.5,3635),('F-C4',8.5,3495),
       ('F-C5',10.5,3650),('F-C6',10.5,3730),('F-C7',10.5,3555),('F-C8',10.5,3450),
       ('F-C9',9.5,3660),('F-C10',9.5,3570),('F-C11',8.5,3540),('F-C12',8.5,3480)]
pos={}
for i,(m,B,q) in enumerate(sched):
    r,c=divmod(i,4); pos[m]=((c-1.5)*24.0,(r-1)*26.0)
def table(z):
    out={}
    for m,B,q in sched:
        x,y=pos[m]; tot=dsv(q,B,z,0,0)
        for m2,B2,q2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]; tot+=dsv(q2,B2,z,x2-x,y2-y)
        out[m]=round(tot,0)
    return out
t740, t746 = table(11.5), table(17.0)
chk('dsigma min at El.740.5 (psf)', min(t740.values()), 777, 1)
chk('dsigma max at El.740.5 (psf, F-C6)', max(t740.values()), 1191, 1)
chk('Sc range low at El.740.5 (in)', round(Sc(min(t740.values())),2), 4.80)
chk('Sc range high at El.740.5 (in)', round(Sc(max(t740.values())),2), 6.80)
chk('dsigma min at El.746.0 (psf)', min(t746.values()), 455, 1)
chk('dsigma max at El.746.0 (psf)', max(t746.values()), 768, 1)
chk('Sc range low at El.746.0 (in)', round(Sc(min(t746.values())),2), 3.01)
chk('Sc range high at El.746.0 (in)', round(Sc(max(t746.values())),2), 4.75)
chk('long-term differential at El.740.5 (in)', round(Sc(max(t740.values()))-Sc(min(t740.values())),2), 2.00, 0.01)
chk('long-term differential at El.746.0 (in)', round(Sc(max(t746.values()))-Sc(min(t746.values())),2), 1.74, 0.01)

# ---------- 4. time rate ----------
def Tv(U): return math.pi/4*U*U if U<=0.6 else -0.9332*math.log10(1-U)-0.0851
chk('t90 (days), cv=0.042 ft2/day, Hdr=9 ft', round(Tv(0.90)*81/cv,0), 1636, 2)
chk('t50 (days)', round(Tv(0.50)*81/cv,0), 379, 2)
chk('t90 (years)', round(Tv(0.90)*81/cv/365.25,2), 4.48, 0.02)
chk('U at 196 days under instant full load (%)', round(math.sqrt(4*(cv*196/81)/math.pi)*100,0), 36, 1)

# ---------- 5. monitoring record ----------
ws=openpyxl.load_workbook(BASE+'05_Field/Settlement_Monitoring_BlockC.xlsx',data_only=True)['Readings']
dates=[]; vals={}
for row in ws.iter_rows():
    d=row[1].value
    if isinstance(d,str) and re.match(r'\d{2}/\d{2}/\d{4}$',d.strip()):
        dates.append(datetime.datetime.strptime(d.strip(),'%m/%d/%Y'))
        for j,c in enumerate(row[3:15]): vals.setdefault(j,[]).append(abs(c.value))
days=[(d-dates[0]).days for d in dates]
chk('monitoring rounds', len(dates), 15, 0)
chk('monitoring period (days)', days[-1], 196, 0)
mp7=vals[6]
chk('MP-7 cumulative 06/26/2026 (in)', mp7[-1], 0.61)
chk('MP-7 first-98-day mean rate (in/day)', round(mp7[7]/days[7],4), 0.0024, 0.0001)
chk('MP-7 last-98-day mean rate (in/day)', round((mp7[-1]-mp7[7])/(days[-1]-days[7]),4), 0.0038, 0.0001)
chk('MP-7 last 14-day increment (in)', round(mp7[-1]-mp7[-2],2), 0.07)
chk('MP-7 last-3-round rate (in/day)', round((mp7[-1]-mp7[-4])/(days[-1]-days[-4]),4), 0.0045, 0.0001)
chk('MP-7 rate increase factor (last vs first 98 days)', round(((mp7[-1]-mp7[7])/98)/(mp7[7]/98),1), 1.5, 0.05)
for lbl,rate,exp in (('last-3-round rate',0.00452,86),('last-14-day rate',0.00500,78),('first-98-day rate',0.00245,159)):
    chk(f'days to exhaust 1.0 in total tolerance at {lbl}', round((1.0-mp7[-1])/rate,0), exp, 2)
chk('observed / computed ultimate (U)', round(mp7[-1]/Sc900,3), 0.112, 0.001)
chk('settlement remaining to computed ultimate (in)', round(Sc900-mp7[-1],2), 4.81)
# 30 ft gauge
grid={'MP-1':(0,0),'MP-2':(0,26),'MP-3':(0,52),'MP-4':(0,78),'MP-5':(24,0),'MP-6':(24,26),
      'MP-7':(24,52),'MP-8':(24,78),'MP-9':(48,0),'MP-10':(48,26),'MP-11':(48,52),'MP-12':(48,78)}
best=(None,None,0,0)
for a in grid:
    for b in grid:
        if a<b:
            d=math.dist(grid[a],grid[b])
            if d<=30.0:
                diff=abs(vals[int(a.split('-')[1])-1][-1]-vals[int(b.split('-')[1])-1][-1])
                if diff>best[3]: best=(a,b,d,diff)
chk('max 30-ft gauge differential 06/26/2026 (in)', round(best[3],2), 0.23)
print(f'      worst 30-ft pair: {best[0]} - {best[1]} at {best[2]:.0f} ft')
chk('differential as % of 0.5 in tolerance', round(best[3]/0.5*100,0), 46, 1)
chk('observed angular distortion 1 in', round(1/((best[3]/12.0)/best[2]),0), 1250, 10, ) if False else chk('observed angular distortion denominator', round((best[2]*12)/best[3],0), 1250, 5)
slope_ratio=(mp7[-1]-mp7[0])/days[-1]
chk('mean MP-7 rate over full period (in/day)', round(slope_ratio,5), 0.00311, 0.00002)

# ---------- 6. Schmertmann term as computed by the SEOR ----------
chk('Schmertmann C1 = 1-0.5*(1027/3730)', round(1-0.5*1027/3730,2), 0.86)
si = 0.86*1.00*1.865*0.0468076923076923
chk('Schmertmann immediate settlement F-C6 (in)', round(si*12,2), 0.90, 0.005)
chk('same with C2 at 10 years (C2=1.40) (in)', round(si*1.40*12,2), 1.26, 0.01)
chk('C2 at t=10 yr', round(1+0.2*math.log10(10/0.1),2), 1.40)


# ---------- 7. own-footing vs group contribution, and independent method cross-check ----------
def own_and_group(z, name):
    x,y=pos[name]
    own=dsv(dict((m,(B,q)) for m,B,q in sched)[name][1], dict((m,(B,q)) for m,B,q in sched)[name][0], z, 0,0)
    grp=0.0
    for m2,B2,q2 in sched:
        if m2==name: continue
        x2,y2=pos[m2]; grp+=dsv(q2,B2,z,x2-x,y2-y)
    return own, grp
o740,g740=own_and_group(11.5,'F-C6'); o746,g746=own_and_group(17.0,'F-C6')
chk('F-C6 own-footing dsigma at El.740.5 (psf)', round(o740,0), 1100, 2)
chk('F-C6 group (other 11) dsigma at El.740.5 (psf)', round(g740,0), 91, 2)
chk('F-C6 own-footing dsigma at El.746.0 (psf)', round(o746,0), 586, 2)
chk('F-C6 group (other 11) dsigma at El.746.0 (psf)', round(g746,0), 182, 2)
chk('group share at El.740.5 (%)', round(100*g740/o740,0), 8, 0.6)
chk('group share at El.746.0 (%)', round(100*g746/o746,0), 31, 0.6)

def pt(dx,dy,z):
    R2=dx*dx+dy*dy+z*z
    return 3.0*z**3/(2.0*math.pi*R2**2.5)
def numint(q,B,z,cx,cy,n=160):
    da=(B/n)*(B/n); s=0.0
    for i in range(n):
        x=cx-B/2+(i+0.5)*B/n
        for j in range(n):
            y=cy-B/2+(j+0.5)*B/n
            s+=pt(x,y,z)
    return q*da*s
worst=0.0
for z in (11.5,17.0):
    for m,B,q in sched:
        x,y=pos[m]
        nm=dsv(q,B,z,0,0); ti=numint(q,B,z,0,0,120)
        for m2,B2,q2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]
            nm+=dsv(q2,B2,z,x2-x,y2-y); ti+=numint(q2,B2,z,x2-x,y2-y,60)
        worst=max(worst, abs(ti-nm)/nm*100)
chk('max disagreement, corner-influence vs point-load integration (%)', round(worst,3), 0.01, 0.01)

# ---------- 8. footing loads and the MP-7 / MP-6 identification ----------
chk('F-C6 service D+L (kips)', 322+110, 432)
chk('F-C7 service D+L (kips)', 308+104, 412)
chk('MP-6 (F-C6) cumulative 06/26/2026 (in)', round(abs(vals[5][-1]),2), 0.58)
chk('MP-7 / MP-3 differential (in)', round(abs(vals[6][-1]-vals[2][-1]),2), 0.23)
chk('MP-8 / MP-12 differential (in)', round(abs(vals[7][-1]-vals[11][-1]),2), 0.23)
for ft,exp in ((24,1250),(26,1360)):
    chk(f'angular distortion denominator over a {ft}-ft bay', round(ft*12/0.23,0), exp, 6)
chk('ratio Sc(900) / immediate (times)', round(Sc900/0.9,1), 6.0, 0.05)

print('\nALL CHECKS PASSED' if ok else '\nSOME CHECKS FAILED')
