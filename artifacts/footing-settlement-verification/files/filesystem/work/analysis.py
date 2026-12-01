import math, json, re, openpyxl, datetime

# ---------------- Inputs (verbatim from project record) ----------------
BASE = '/filesystem/Birchwood/PackageA/'
Cc, Cr, e0 = 0.28, 0.045, 0.92
sig0, sigp = 1850.0, 1900.0     # psf, GIR Rev.2 Table 5-1 at El. 729
H = 18.0                        # ft, CL aquitard El. 738.0 -> 720.0
cv = 0.042                      # ft2/day, VMT-2025-0109-CON
Hdr = H/2.0                     # double drainage
gam_w = 62.4
gam_sand, gam_clay = 118.0, 120.0

def Sc_virgin(ds):   # GIR Rev.2 Sec. 8.1
    return Cc*H/(1+e0)*math.log10((sig0+ds)/sig0)*12.0

def Sc_ocr(ds):      # recompression to sigp then virgin, for completeness
    s1 = Cr*H/(1+e0)*math.log10(sigp/sig0)
    s2 = Cc*H/(1+e0)*math.log10((sig0+ds)/sigp) if (sig0+ds) > sigp else 0.0
    return (s1+s2)*12.0

res = {}
res['Sc_900'] = Sc_virgin(900.0)
res['Sc_900_ocr'] = Sc_ocr(900.0)
res['Sc_table'] = {q: round(Sc_virgin(q),2) for q in (100,300,600,900,1000,1200)}
res['GIR_table_chk'] = {'600':'3.8 in','1000':'5.9 in'}

# pore-pressure regimes at El. 729 (mid-clay)
sv = 12*gam_sand + 9*gam_clay                      # El.750->738 sand 12ft, clay 738->729 9ft
u_hydro = (742.0-729.0)*gam_w
u_two   = ((742.0-738.0)*gam_w + (738.0-720.0)*gam_w)/2.0   # linear between El.742 top and El.738 at base
res['sigma_v_729'] = sv
res['u_hydrostatic'] = u_hydro;  res['sig0_hydro'] = sv-u_hydro
res['u_two_aquifer'] = u_two;    res['sig0_two_aquifer'] = sv-u_two
res['Sc_sig0_hydro'] = Cc*H/(1+e0)*math.log10((sv-u_hydro+900)/(sv-u_hydro))*12
res['Sc_sig0_two']   = Cc*H/(1+e0)*math.log10((sv-u_two+900)/(sv-u_two))*12

# ---------------- Time rate ----------------
def U_from_Tv(T):
    # Terzaghi, double drainage
    if T < 0.2: return math.sqrt(4*T/math.pi)
    return 1 - sum(0 for _ in [])
def Tv_from_U(U):
    # series inversion (U<1)
    T = math.pi/4*U**2 if U <= 0.6 else -0.9332*math.log10(1-U)-0.0851
    return T
res['t90_days'] = Tv_from_U(0.90)*Hdr**2/cv
res['t50_days'] = Tv_from_U(0.50)*Hdr**2/cv
res['t90_years'] = res['t90_days']/365.25

# ---------------- Boussinesq superposition for footing groups ----------------
def rect_stress(q, B, L, z):
    """Vertical stress at depth z beneath the CENTRE of a B x L uniformly loaded rectangle (Newmark/Fadum)."""
    # influence factor for corner = I(B,L,z); centre = 4*I(B/2,L/2,z)
    def I(b,l,zz):
        m, n = l/zz, b/zz
        if m==0 or n==0: return 0.0
        R = math.sqrt(m*m+n*n+1)
        t1 = (2*m*n*R)/(m*m+n*n+1)
        t2 = (m*m+n*n-2)/(m*m+n*n+1)
        t3 = math.atan2(2*m*n*R, m*m+n*n+1-m*m*n*n)
        return (t1*t2+t3)/(4*math.pi)
    return q*4*I(B/2.0, L/2.0, z)

def grid_stress(sizes, qs, z, rows=4, cols=3, dy=26.0, dx=24.0, target='interior'):
    """Sum Boussinesq from 12 footings at mid-clay point under a chosen footing centre."""
    # positions: rows A..D (y), cols 1..3 (x)
    pos = {}
    idx = 0
    for r in range(rows):
        for c in range(cols):
            idx += 1
            pos[f'C-{idx}'] = ((c-(cols-1)/2)*dx, (r-(rows-1)/2)*dy)
    if target=='interior': tgt='C-7'      # row C, col 2 (centre of 4x3 grid)
    elif target=='corner': tgt='C-1'
    else: tgt=target
    x0,y0 = pos[tgt]
    tot = 0.0; parts={}
    for k,(x,y) in pos.items():
        B = sizes[k] if isinstance(sizes,dict) else sizes
        q = qs[k] if isinstance(qs,dict) else qs
        ddx, ddy = abs(x-x0), abs(y-y0)
        if ddx==0 and ddy==0:
            tot += rect_stress(q,B,B,z); parts[k]=rect_stress(q,B,B,z); continue
        # point under centre of target, offset from source centre -> use 4-quadrant corner superposition
        def I(b,l,zz):
            m,n = l/zz, b/zz
            if m==0 or n==0: return 0.0
            R=math.sqrt(m*m+n*n+1)
            return ((2*m*n*R)/(m*m+n*n+1))*((m*m+n*n-2)/(m*m+n*n+1))/1 + math.atan2(2*m*n*R, m*m+n*n+1-m*m*n*n)
        # numeric integration-free approach: point-load Boussinesq approx for offset footings
        R2 = ddx*ddx+ddy*ddy
        P = q*B*B/1000.0   # kips
        s = 3*P*z**3/(2*math.pi*(R2+z*z)**2.5)*1000.0  # psf
        tot += s; parts[k]=s
    return tot, parts

res['bouss'] = {}
combos = [
 ('CB-GEO-007 geometry, underside El.740.5 (z=11.5 ft)', 8.5, 3450, 11.5),
 ('CB-GEO-007 geometry, underside El.740.5 (z=11.5 ft)', 10.5, 3730, 11.5),
 ('S-201 Rev.4 geometry, underside El.746.0 (z=17.0 ft)', 7.5, 4000, 17.0),
]
for name,B,q,z in combos:
    tot,_ = grid_stress(B,q,z)
    key = f'{name} | B={B} ft, q_net={q} psf'
    res['bouss'][key] = {'dsigma_psf': round(tot,0), 'Sc_in': round(Sc_virgin(tot),2)}

# ---------------- Monitoring ----------------
wb = openpyxl.load_workbook(BASE+'05_Field/Settlement_Monitoring_BlockC.xlsx', data_only=True)
ws = wb['Readings']
dates=[]; vals={}
for row in ws.iter_rows(min_row=1):
    d = row[1].value
    if isinstance(d,str) and re.match(r'\d{2}/\d{2}/\d{4}$', d.strip()):
        d = datetime.datetime.strptime(d.strip(), '%m/%d/%Y')
        dates.append(d)
        for j,c in enumerate(row[3:15]):
            vals.setdefault(f'MP-{j+1}',[]).append(c.value)

d0 = dates[0]
days = [(d-d0).days for d in dates]
mp = {k:[abs(v) for v in vv] for k,vv in vals.items()}
res['n_readings']=len(dates)
res['period']=[str(dates[0].date()), str(dates[-1].date())]
res['max_point']=max(mp, key=lambda k: mp[k][-1])
res['max_val']=max(mp[k][-1] for k in mp)
last=mp[res['max_point']]
res['max_point_series']=[round(v,3) for v in last]
res['increments_last']=[round(last[i]-last[i-1],3) for i in range(1,len(last))]
# rate over last 3 intervals
res['rate_last_day']=round((last[-1]-last[-4])/(days[-1]-days[-4]),5)
res['rate_first_day']=round((last[3]-last[0])/(days[3]-days[0]),5)
res['days_to_tol']=round((1.0-last[-1])/res['rate_last_day'],0)
res['tol_date']=str((dates[-1]+datetime.timedelta(days=res['days_to_tol'])).date())

# 30-ft gauge differential check (grid: cols 24 ft apart, rows 26 ft apart)
grid = {'MP-1':'A1','MP-2':'B1','MP-3':'C1','MP-4':'D1','MP-5':'A2','MP-6':'B2','MP-7':'C2',
        'MP-8':'D2','MP-9':'A3','MP-10':'B3','MP-11':'C3','MP-12':'D3'}
pos={}
for k,g in grid.items():
    r=ord(g[0])-ord('A'); c=int(g[1])-1
    pos[k]=(c*24.0, r*26.0)
pairs=[]
keys=list(mp)
for i in range(len(keys)):
    for j in range(i+1,len(keys)):
        a,b=keys[i],keys[j]
        dist=math.dist(pos[a],pos[b])
        if dist<=30.0+1e-9:
            pairs.append((a,b,dist,abs(mp[a][-1]-mp[b][-1])))
pairs.sort(key=lambda t:-t[3])
res['max_diff_30ft']=pairs[0]
res['max_diff_30ft_growth']=[round(abs(mp[pairs[0][0]][i]-mp[pairs[0][1]][i]),3) for i in range(len(dates))]
res['overall_spread']=round(max(mp[k][-1] for k in mp)-min(mp[k][-1] for k in mp),3)
res['diff_rate_day']=round((res['max_diff_30ft_growth'][-1]-res['max_diff_30ft_growth'][-4])/(days[-1]-days[-4]),5)
res['days_to_diff_tol']=round((0.5-res['max_diff_30ft'][3])/res['diff_rate_day'],0) if res['diff_rate_day']>0 else None
res['slope_1_in_x']=round((res['max_diff_30ft'][3]/12.0)/res['max_diff_30ft'][2],0)

# immediate settlement from CB-GEO-007 Sheet 3
res['immediate_in']=0.9
res['total_900']=round(res['immediate_in']+res['Sc_900'],2)
res['ratio_total']=round(res['total_900']/1.0,1)
res['U_observed']=round(res['max_val']/res['Sc_900'],3)
res['remaining_in']=round(res['Sc_900']-res['max_val'],2)

print(json.dumps(res, indent=1, default=str))
json.dump(res, open('/filesystem/work/analysis_results.json','w'), indent=1, default=str)
