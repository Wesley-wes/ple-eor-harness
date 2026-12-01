#!/usr/bin/env python3
"""
DESERT SAGE RANCH PHASE 3 -- C-9 EMERGENCY SPILLWAY VERIFICATION
Independent check of the spillway as drawn (08/21/2026) and of the proposed revision.
All units US customary (ft, cfs, ft/sec, acres, acre-feet).
No intermediate rounding.
"""
import math

FT3_PER_ACFT = 43560.0
G = 32.2

# ---------------------------------------------------------------- record values
Z_BOT   = 2851.00   # basin bottom (C-6, C-9)
Z_WSE   = 2857.91   # 100-yr WSEL (C-6, C-9, MDS App. D-2)
Z_CREST = 2858.50   # emergency spillway crest (C-6, C-9)
Z_TOB   = 2859.20   # top of berm (C-6, C-9, S-15 rim per HGL wkst Inputs!S15)
Z_GRADE = 2853.00   # natural grade beyond east berm at apron (C-9 Detail - Emergency Spillway)
Q_IN    = 88.4      # Phase 3 peak inflow to basin (MDS App C-2 / Hydrology Wkst Inputs!R14)
Q_OUT_CREST = 41.5  # outlet-works discharge at elev 2,858.50 (MDS App D-2)
Q_OUT_WSE   = 27.9  # outlet-works discharge at elev 2,857.91 (MDS App D-2)
L_WEIR_DRAWN = 20.0
B_WEIR      = 6.0
APRON_L, APRON_W = 15.0, 20.0
EXT_SLOPE = 3.0     # 3H:1V exterior berm slope (C-6)
CW_LIST = [3.33, 3.00, 2.60]

def hdr(t):
    print("\n" + "="*78 + "\n" + t + "\n" + "="*78)

def weir_h(Q, L, Cw):
    return (Q/(Cw*L))**(2.0/3.0)

def weir_Q(h, L, Cw):
    return Cw*L*h**1.5

# ---------------------------------------------------------------- 1. geometry / freeboard
hdr("1. FREEBOARD AND CREST DIMENSIONING AS DRAWN")
print(f"100-yr WSEL  Z_WSE   = {Z_WSE:.2f} ft")
print(f"Spillway crest Z_CREST= {Z_CREST:.2f} ft")
print(f"Top of berm   Z_TOB   = {Z_TOB:.2f} ft")
fb_static = Z_TOB - Z_WSE
crest_above = Z_CREST - Z_WSE
head_to_tob  = Z_TOB - Z_CREST
print(f"freeboard WSEL->TOB           = {fb_static:.6f} ft   (sheet states 1.29 ft)")
print(f"crest above 100-yr WSEL       = {crest_above:.6f} ft  (detail states 0.71 ft; notes state 0.60 ft)")
print(f"head crest->top of berm       = {head_to_tob:.6f} ft  (notes state 0.70 ft)")
print(f"discrepancy detail vs computed= {0.71-crest_above:+.6f} ft")
print(f"discrepancy notes  vs computed= {0.60-crest_above:+.6f} ft")
print(f"incremental storage 2,857.91->2,858.50 (table) = {7.12-6.40:.2f} ac-ft  (possible origin of '0.71')")

# ---------------------------------------------------------------- 2. storage table check
hdr("2. STORAGE TABLE RECOMPUTATION (average end area)")
tab = [(2851.00,29450),(2852.00,32380),(2853.00,35420),(2854.00,38600),(2855.00,41910),
       (2856.00,45340),(2857.00,48900),(2857.91,52250),(2858.50,54480),(2859.20,57180)]
vol = {tab[0][0]:0.0}
for (z0,a0),(z1,a1) in zip(tab, tab[1:]):
    vol[z1] = vol[z0] + (a0+a1)/2.0*(z1-z0)
for z,a in tab:
    print(f"  elev {z:9.2f}  area {a:7.0f} sf   cum {vol[z]/FT3_PER_ACFT:7.4f} ac-ft")
print(f"volume bottom->100-yr WSEL  = {vol[2857.91]/FT3_PER_ACFT:.4f} ac-ft  (allocation 6.4 ac-ft)")
print(f"volume bottom->crest        = {vol[2858.50]/FT3_PER_ACFT:.4f} ac-ft")
print(f"volume bottom->top of berm  = {vol[2859.20]/FT3_PER_ACFT:.4f} ac-ft")
print(f"storage crest->top of berm  = {(vol[2859.20]-vol[2858.50])/FT3_PER_ACFT:.4f} ac-ft")
# control-point check on basin geometry (rectangular prismatoid, 4H:1V)
d_bot_w, d_bot_l = 129.0, 29450.0/129.0
def area_at(z):
    d = z - Z_BOT
    return (d_bot_w+8*d)*(d_bot_l+8*d)
print(f"bottom width {d_bot_w:.1f} ft, bottom length {d_bot_l:.3f} ft (from 29,450 sf)")
for z in (2857.91, 2858.50, 2859.20, 2859.70):
    print(f"  area @ {z:.2f} = {area_at(z):8.1f} sf")

# ---------------------------------------------------------------- 3. capacity as drawn
hdr("3. SPILLWAY CAPACITY AS DRAWN (20-ft broad-crested weir)")
for Cw in CW_LIST:
    qcap = weir_Q(head_to_tob, L_WEIR_DRAWN, Cw)
    print(f"  Cw={Cw:.2f}: Q at h=0.70 ft = {qcap:7.3f} cfs")
QRES = Q_IN - Q_OUT_CREST
print(f"\nSpillway design overflow (outlet credited at crest) = {Q_IN:.1f} - {Q_OUT_CREST:.1f} = {QRES:.1f} cfs")
for Cw in CW_LIST:
    h_req = weir_h(QRES, L_WEIR_DRAWN, Cw)
    h_blk = weir_h(Q_IN,  L_WEIR_DRAWN, Cw)
    print(f"  Cw={Cw:.2f}: h required (outlet operating) = {h_req:.4f} ft -> WSEL {Z_CREST+h_req:.4f} "
          f"-> overtop {Z_CREST+h_req-Z_TOB:+.4f} ft")
    print(f"           h required (outlet blocked)   = {h_blk:.4f} ft -> WSEL {Z_CREST+h_blk:.4f} "
          f"-> overtop {Z_CREST+h_blk-Z_TOB:+.4f} ft")
print(f"\nCombined outflow capacity at top of berm (Cw=3.33) = {Q_OUT_CREST + weir_Q(head_to_tob,L_WEIR_DRAWN,3.33):.3f} cfs"
      f"  vs design peak inflow {Q_IN:.1f} cfs")
print(f"Weir length needed to pass {QRES:.1f} cfs at h=0.70 ft, Cw=3.33 = {QRES/(3.33*head_to_tob**1.5):.4f} ft")
print(f"Weir length needed to pass {QRES:.1f} cfs at h=0.70 ft, Cw=2.60 = {QRES/(2.60*head_to_tob**1.5):.4f} ft")
print(f"Weir length needed to pass {Q_IN:.1f}  cfs at h=0.70 ft, Cw=3.33 = {Q_IN /(3.33*head_to_tob**1.5):.4f} ft")

# ---------------------------------------------------------------- 4. outlet rating slope
hdr("4. OUTLET RATING SLOPE ABOVE THE CREST (MDS App. D-2, two points)")
slope_out = (Q_OUT_CREST-Q_OUT_WSE)/(Z_CREST-Z_WSE)
print(f"dQ/dZ between 2,857.91 and 2,858.50 = ({Q_OUT_CREST}-{Q_OUT_WSE})/({Z_CREST}-{Z_WSE}) = {slope_out:.4f} cfs/ft")
def solve_with_outlet(L, Cw, Qtot):
    lo, hi = 1e-6, 5.0
    for _ in range(200):
        m = 0.5*(lo+hi)
        if Q_OUT_CREST + slope_out*m + weir_Q(m, L, Cw) < Qtot:
            lo = m
        else:
            hi = m
    return 0.5*(lo+hi)
print("Stage at which outlet-weir combination passes 88.4 cfs, as drawn (L=20):")
for Cw in CW_LIST:
    h = solve_with_outlet(L_WEIR_DRAWN, Cw, Q_IN)
    print(f"  Cw={Cw:.2f}: h={h:.4f} ft -> WSEL {Z_CREST+h:.4f} ft (tob {Z_TOB:.2f}) -> {Z_CREST+h-Z_TOB:+.4f} ft")

# ---------------------------------------------------------------- 5. apron / energy
hdr("5. DOWNSTREAM APRON AS DRAWN -- GEOMETRY")
drop = Z_CREST - Z_GRADE
face = math.hypot(drop, EXT_SLOPE*drop)
print(f"drop crest->natural grade       = {drop:.4f} ft")
print(f"3H:1V exterior face horizontal  = {EXT_SLOPE*drop:.4f} ft")
print(f"3H:1V exterior face slope length= {face:.4f} ft")
print(f"apron called out 15 ft x 20 ft; if 15 ft is along flow -> short of toe by {face-APRON_L:.4f} ft")
print(f"if 15 ft is across flow -> narrower than 20-ft weir by {L_WEIR_DRAWN-APRON_L:.2f} ft "
      f"({(L_WEIR_DRAWN-APRON_L)/2:.2f} ft each side)")

hdr("6. APRON / ENERGY DISSIPATION CHECK (as drawn, q based on 20-ft weir)")
def jet(q, drop_total, friction_frac=0.0):
    yc = (q*q/G)**(1.0/3.0)
    Vc = q/yc
    E = yc + Vc*Vc/(2*G) + drop_total
    lo, hi = 1e-12, yc          # supercritical branch root bracketed by (0, yc)
    for _ in range(300):
        y = 0.5*(lo+hi)
        if y + q*q/(2*G*y*y) > E:
            lo = y
        else:
            hi = y
    y2 = 0.5*(lo+hi)
    V2 = q/y2
    Fr = V2/math.sqrt(G*y2)
    y3 = (y2/2.0)*(math.sqrt(1+8*Fr*Fr)-1)
    Lj = 6.0*y3
    return yc, Vc, E, y2, V2, Fr, y3, Lj

for L in (L_WEIR_DRAWN, 40.0):
    q = QRES/L
    yc,Vc,E,y2,V2,Fr,y3,Lj = jet(q, drop)
    D50 = V2**2/(0.81*2*G*(2.65-1.0))
    print(f"\n  Weir length {L:.0f} ft:  q = {QRES:.1f}/{L:.0f} = {q:.6f} cfs/ft")
    print(f"    critical depth {yc:.5f} ft, Vc {Vc:.4f} ft/s, energy above apron toe {E:.4f} ft")
    print(f"    FRICTIONLESS bound: arrival depth {y2:.5f} ft, V {V2:.4f} ft/s, Fr {Fr:.3f}")
    print(f"       sequent depth {y3:.5f} ft, jump length {Lj:.4f} ft")
    print(f"       required D50 (Isbash C=0.9) = {D50:.4f} ft = {D50*12:.2f} in")
# Manning-normal-depth chute estimate, ACB n=0.025 on 3H:1V
for L in (L_WEIR_DRAWN, 40.0):
    q = QRES/L; n=0.025; S=1.0/3.0
    yn = (q*n/(1.486*math.sqrt(S)))**(3.0/5.0)
    print(f"  Manning normal depth on ACB chute, L={L:.0f}: y={yn:.5f} ft, V={q/yn:.4f} ft/s")

# ---------------------------------------------------------------- 7. proposed revision
hdr("7. PROPOSED REVISION -- 40-ft weir, top of berm 2,859.70 ft")
Z_TOB_NEW = 2859.70
L_NEW = 40.0
head_new = Z_TOB_NEW - Z_CREST
print(f"top of berm raised {Z_TOB_NEW-Z_TOB:.2f} ft to {Z_TOB_NEW:.2f}; head crest->berm = {head_new:.4f} ft")
print(f"static freeboard 100-yr WSEL -> top of berm = {Z_TOB_NEW-Z_WSE:.4f} ft")
print(f"crest above 100-yr WSEL = {Z_CREST-Z_WSE:.4f} ft (unchanged)")
for Cw in CW_LIST:
    h1 = weir_h(QRES, L_NEW, Cw); h2 = weir_h(Q_IN, L_NEW, Cw)
    print(f"  Cw={Cw:.2f}: outlet operating h={h1:.4f} -> WSEL {Z_CREST+h1:.4f}, fb {Z_TOB_NEW-Z_CREST-h1:.4f} ft")
    print(f"           outlet blocked   h={h2:.4f} -> WSEL {Z_CREST+h2:.4f}, fb {Z_TOB_NEW-Z_CREST-h2:.4f} ft")
    print(f"           capacity at top of berm = {weir_Q(head_new,L_NEW,Cw):.3f} cfs")
q_new = QRES/L_NEW
print(f"\nunit discharge q = {QRES:.1f}/{L_NEW:.0f} = {q_new:.6f} cfs/ft")
yc,Vc,E,y2,V2,Fr,y3,Lj = jet(q_new, drop)
D50_new = V2**2/(0.81*2*G*(2.65-1.0))
print(f"  critical depth {yc:.5f} ft; energy above toe {E:.4f} ft")
print(f"  frictionless arrival: y={y2:.5f} ft, V={V2:.4f} ft/s, Fr={Fr:.3f}, sequent y3={y3:.5f} ft, Lj={Lj:.4f} ft")
print(f"  required D50 (Isbash) = {D50_new:.4f} ft = {D50_new*12:.2f} in")
print(f"  chosen stilling basin length 20 ft = {20/Lj:.2f} x jump length")
print(f"  basin exit velocity at y3 = {q_new/y3:.4f} ft/s ; D50 required = {(q_new/y3)**2/(0.81*2*G*1.65):.5f} ft")
print(f"  proposed ACB chute slope length 18 ft >= face {face:.4f} ft? {18>=face}")
# new structural volume
print(f"  area @ 2,859.70 = {area_at(2859.70):.1f} sf ; vol 2,859.20->2,859.70 = "
      f"{(vol[2859.20]+(57180+area_at(2859.70))/2.0*0.5)/FT3_PER_ACFT:.4f} ac-ft cumulative")

# ---------------------------------------------------------------- 8. outflow swale
hdr("8. OUTFLOW SWALE CAPACITY (4-ft bottom, 4H:1V, n=0.035, S=0.75%)")
b, z, n, S = 4.0, 4.0, 0.035, 0.0075
def swale_Q(y):
    A = b*y + z*y*y
    P = b + 2*y*math.sqrt(1+z*z)
    R = A/P
    return (1.486/n)*A*R**(2.0/3.0)*math.sqrt(S), A, R
lo, hi = 1e-4, 6.0
for _ in range(300):
    m = 0.5*(lo+hi)
    if swale_Q(m)[0] < QRES: lo = m
    else: hi = m
y = 0.5*(lo+hi); Qs, A, R = swale_Q(y)
print(f"depth for {QRES:.1f} cfs = {y:.5f} ft ; A = {A:.4f} sf ; R = {R:.4f} ft ; V = {QRES/A:.4f} ft/s")
print(f"with 1.0 ft freeboard: depth {y+1:.4f} ft, top width {b+2*z*(y+1):.4f} ft")
print(f"required D50 at V={QRES/A:.4f} ft/s = {(QRES/A)**2/(0.81*2*G*1.65):.5f} ft = "
      f"{(QRES/A)**2/(0.81*2*G*1.65)*12:.3f} in")
print(f"fall from spillway toe {Z_GRADE:.2f} to outfall stub invert 2850.75 = {Z_GRADE-2850.75:.2f} ft; "
      f"at 0.75% needs {(Z_GRADE-2850.75)/0.0075:.1f} ft of swale")

# ---------------------------------------------------------------- 9. existing 30-in outfall
hdr("9. EXISTING 30-in RCP OUTFALL STUB -- capacity at the fall shown on C-9")
D = 2.5; npipe = 0.013
A = math.pi*D*D/4.0
Pw = math.pi*D
Rh = A/Pw
print(f"30-in RCP: A = {A:.4f} sf, R = {Rh:.4f} ft; total fall 2,851.00->2,850.75 = 0.25 ft")
for Lpipe in (50,100,150,200,250,300):
    Sp = 0.25/Lpipe
    Qc = (1.486/npipe)*A*Rh**(2.0/3.0)*math.sqrt(Sp)
    print(f"  length {Lpipe:4d} ft -> S = {Sp*100:6.3f}% -> Q(full, n=0.013) = {Qc:7.3f} cfs")

# ---------------------------------------------------------------- 10. summary
hdr("10. VERDICT SUMMARY")
print(f"AS DRAWN: capacity at top of berm (20-ft weir, Cw=3.33) = "
      f"{Q_OUT_CREST + weir_Q(head_to_tob,L_WEIR_DRAWN,3.33):.2f} cfs < peak inflow {Q_IN:.1f} cfs  -> FAIL")
print(f"AS DRAWN: required head for {QRES:.1f} cfs = {weir_h(QRES,L_WEIR_DRAWN,3.33):.3f} ft > {head_to_tob:.2f} ft available -> FAIL")
print(f"AS DRAWN: apron 15 ft flow-length vs 3H:1V face {face:.2f} ft -> SHORT by {face-APRON_L:.2f} ft -> FAIL")
print(f"REVISED : 40-ft weir + berm 2,859.70 -> WSEL {Z_CREST+weir_h(QRES,L_NEW,3.33):.3f}, "
      f"fb {Z_TOB_NEW-Z_CREST-weir_h(QRES,L_NEW,3.33):.3f} ft -> PASS")
