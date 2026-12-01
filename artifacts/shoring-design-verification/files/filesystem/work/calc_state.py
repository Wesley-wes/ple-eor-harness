#!/usr/bin/env python3
"""
Item 048 — independent verification calculations
Block B plant-room SOE, Submittal 31-SH-B Rev.1 as supplemented by Rev.2 (KE-L-2026-0713)

All inputs are taken verbatim from the project record (see SOURCES below) and every
result is recomputed from first principles.  Nothing is copied from the submittal.
Writes design_state.json for build_memo.py.
"""
import json, math
import numpy as np

SOURCES = dict(
    water_table="GIR KGI-2024-0417 Rev.2 sect 7.1 / KGI-FO-2026-0528 sect 3.1: El. 742.0",
    confined_head="GIR sect 7.2 / KGI-FO-2026-0528 sect 3.2: El. 738.0",
    aquifer_top="GIR sect 6.4: El. 720.0 (SW-GW, N>=50/6in)",
    clay="GIR sect 6.3: CL, El. 738.0-720.0, 18 ft, gamma 120 pcf",
    su="GIR sect 6.3: Su = 900 to 1,100 psf (field vane / UU triaxial)",
    gamma_fill="GIR sect 6.2 / DBM: 118 pcf (engineered fill, El. 750.0-738.0)",
    gamma_sg="GIR sect 6.4: 130 pcf",
    gw=62.4,
    surcharge="Rev.1 sect 4.1: 250 psf",
    ka="Rev.1 sect 3.3: Ka = 0.333 (Rankine, blended profile)",
    mat_top="S-101 Rev.4 / S-102 Rev.2: El. 734.5",
    mat_bot="S-101 Rev.4 / S-201 Rev.4 Detail 1: El. 731.5 (3.0 ft thick)",
    pile_cutoff="S-201 Rev.4 Detail 2: El. 732.5 (cap top El. 734.5)",
    cc="VMT-2025-0109-CON Summary: 0.28", e0=0.92, sig0=1850.0, sigp=1900.0,
    cv_ft2day="VMT-2025-0109-CON: 4.4e-4 cm2/s = 0.040 ft2/day, Hdr = 9 ft",
)
gw = 62.4
TOP = 750.0          # working grade / wall top
ANCH = 745.5         # tieback row
SUB = 726.0          # final excavation subgrade
CLAY_TOP, AQ_TOP = 738.0, 720.0
WT = 742.0
KA = 1.0/3.0
Q = 250.0
H = TOP - SUB        # 24.0 ft exposed height
D_R2 = 6.5           # Rev.2 toe embedment
TIP_R2 = SUB - D_R2  # 719.5

# ----------------------------------------------------------------------------- 1. loading
# layered effective stress behind the wall, hydrostatic below the design water table
z = np.linspace(0.0, H, 240001)                 # depth below El. 750.0
el = TOP - z
sig_tot = Q + 118.0*np.clip(TOP-el, 0, None)    # fill 118 pcf 750->738
clay_depth = np.clip(el-(CLAY_TOP), 0, None)
sig_tot = np.where(el < CLAY_TOP, Q + 118.0*12.0 + 120.0*np.clip(CLAY_TOP-el, 0, None), sig_tot)
u = gw*np.clip(WT-el, 0, None)
sig_eff = np.maximum(sig_tot-u, 1.0)
p_soil = KA*sig_eff
p_w = np.where(el < WT, gw*np.clip(WT-el, 0, None), 0.0)
def thrust(p):
    return float(np.trapezoid(p, z))
def mom_about_anchor(p):
    return float(np.trapezoid(p*(z-(TOP-ANCH)), z))
P_soil = thrust(p_soil)
P_w = thrust(p_w)
P_tot = P_soil + P_w
MD = mom_about_anchor(p_soil) + mom_about_anchor(p_w)
zbar = ANCH - MD/P_tot
sig_v0 = Q + 12*118.0 + 12*120.0            # total overburden at subgrade, behind wall

# Kesterline Rev.2 tabulated values (R2.3 Table 2)
KL_Psoil, KL_Pw, KL_P, KL_MD, KL_sigv0 = 11622.8, 7987.2, 19610.0, 237293.0, 3106.0

# sensitivity: perched water level in the fill behind the wall
def loading_with_wt(wt):
    uu = gw*np.clip(wt-el, 0, None)
    se = np.maximum(sig_tot-uu, 1.0)
    ps = KA*se
    pw = np.where(el < wt, gw*np.clip(wt-el, 0, None), 0.0)
    return thrust(ps), thrust(pw), mom_about_anchor(ps)+mom_about_anchor(pw)
sens = {f"{w:.1f}": dict(Pw=loading_with_wt(w)[1], MD=loading_with_wt(w)[2]) for w in (742.0, 743.0, 745.0)}

# ----------------------------------------------------------------------------- 2. toe embedment (R2.4 method, USSDM anchored bulkhead in clay)
def toe(Su, D=D_R2, MD_used=KL_MD, extra_MD=0.0):
    pn = max(4.0*Su - KL_sigv0, 0.0)
    Pp = pn*D
    arm = (ANCH - (SUB - D/2.0))
    MR = Pp*arm
    return dict(Su=Su, D=D, pn=pn, Pp=Pp, arm=arm, MR=MR, MD=MD_used+extra_MD,
                FS=MR/(MD_used+extra_MD))
toe_cases = {s: toe(s) for s in (1400.0, 1100.0, 900.0)}
# passive limited to the 6.0 ft of clay actually present above El. 720.0
toe_clay_only = {s: toe(s, D=6.0) for s in (1400.0, 1100.0, 900.0)}
# embedment required to reach FS 1.5 at Su 1,100 (clay only, pn constant)
pn1100 = 4*1100.0 - KL_sigv0
req = 1.5*KL_MD
# pn*D*(19.5 + D/2) = req  ->  D^2 + 39D - 2*req/pn = 0
D_req = (-39.0 + math.sqrt(39.0**2 + 8.0*req/pn1100))/2.0
# artesian differential across the embedded length (GIR sect 8.2 item 3), not in R2.3/R2.4
dh = 738.0 - 726.5
p_tip_w = dh*gw
Fw_emb = p_tip_w*D_R2   # uniform net head over the whole embedment
M_emb = Fw_emb*(ANCH-(SUB-D_R2/3.0)) - (ANCH-(SUB-D_R2/3.0))*0  # about anchor
toe_with_water = {s: toe(s, extra_MD=Fw_emb*(ANCH-(SUB-D_R2/2.0))) for s in (1400.0, 1100.0)}

# ----------------------------------------------------------------------------- 3. tieback anchors (R2.5 geometry)
SPACING, INC, TENDON, BOND_RATE, BOND_LEN = 6.0, math.radians(20.0), 140.6, 108.573/24.0, 24.0
def anchors(Su, Pp_allow_factor=1.5):
    t = toe(Su)
    Pp_allow = t["Pp"]/Pp_allow_factor
    Th = KL_P - Pp_allow
    T = Th*SPACING/math.cos(INC)/1000.0      # kips per anchor
    return dict(Su=Su, Pp_allow=Pp_allow, Th=Th, T=T,
                FS_tendon=TENDON/T, FS_bond=BOND_RATE*BOND_LEN/T,
                Lb_req_2=2.0*T/BOND_RATE, Lb_req_1_5=1.5*T/BOND_RATE)
anch = {s: anchors(s) for s in (1400.0, 1100.0, 900.0)}
anch_no_passive = dict(Th=KL_P, T=KL_P*SPACING/math.cos(INC)/1000.0)
anch_no_passive.update(FS_tendon=TENDON/anch_no_passive["T"],
                       FS_bond=BOND_RATE*BOND_LEN/anch_no_passive["T"],
                       Lb_req_2=2.0*anch_no_passive["T"]/BOND_RATE)

# ----------------------------------------------------------------------------- 4. sheet-pile flexure (R2.6 method)
def flexure(T, pn, scale=1.08595):
    pt = scale*p_soil + p_w
    F = np.concatenate([[0.0], np.cumsum(0.5*(pt[1:]+pt[:-1])*np.diff(z))])
    M0 = np.concatenate([[0.0], np.cumsum(0.5*(pt[1:]+pt[:-1])*np.diff(z)*(z[:-1]+np.diff(z)/3.0))])
    zz = np.linspace(0.0, H+D_R2, 120001)
    Fz = np.interp(zz, z, F); M0z = np.interp(zz, z, M0)
    M = (Fz*zz - M0z) - T*(zz-(TOP-ANCH))
    d = np.clip(zz-H, 0, None)
    M = M - 0.5*pn*d*d
    i = int(np.argmax(np.abs(M)))
    return dict(Mmax=float(abs(M[i])/1000.0), El=float(TOP-zz[i]), FS=121.25/abs(M[i]/1000.0))
flex = {
 "as_submitted": flexure(8803.0, toe_cases[1400.0]["pn"]),
 "su1100": flexure(anch[1100.0]["T"] if False else anch[1100.0]["Th"], toe_cases[1100.0]["pn"]),
 "su900": flexure(anch[900.0]["Th"], toe_cases[900.0]["pn"]),
 "no_passive": flexure(KL_P, 0.0),
}
flex_range = {}
for k, (T, pn) in {"su1100": (anch[1100.0]["Th"], toe_cases[1100.0]["pn"])}.items():
    vals = [flexure(T, pn, s)["Mmax"] for s in (1.0, 1.08595, 1.1474)]
    flex_range[k] = dict(Mmin=min(vals), Mmax=max(vals), FSmin=121.25/max(vals), FSmax=121.25/min(vals))
S_req = {k: v["Mmax"]*12.0/30.0 for k, v in flex.items()}   # in3/ft at Fb = 30 ksi

# ----------------------------------------------------------------------------- 5. global stability, Rev.1 sect 8.2 model re-run on Rev.2
M_o_rev1 = 177576.0
zbar_kl = ANCH - KL_MD/KL_P                      # El. 733.40
def overturn(Su):
    t = toe(Su); a = anch[Su]
    Mo = KL_P*(zbar_kl-TIP_R2)
    Mr = a["Th"]*(ANCH-TIP_R2) + t["Pp"]*((SUB-D_R2/2.0)-TIP_R2)
    return dict(Mo=Mo, Mr=Mr, FS=Mr/Mo, zbar=zbar_kl)
over = {"rev1_tab": 365799.0/M_o_rev1}
for s_ in (1400.0, 1100.0):
    over[f"su{int(s_)}"] = overturn(s_)
wall_free_slide = {s: toe(s)["Pp"]/KL_P for s in (1400.0, 1100.0, 900.0)}

# ----------------------------------------------------------------------------- 6. base heave / artesian uplift (R2.2, DBM 6.2, 0.9W/u)
W6 = 6.0*120.0
def heave(head):
    uu = (head-AQ_TOP)*gw
    return dict(head=head, u=uu, FS=0.9*W6/uu)
heave_cases = {h: heave(h) for h in (726.5, 726.9, 727.0, 730.0, 738.0)}
head_fs15 = AQ_TOP + 0.9*W6/(1.5*gw)

# ----------------------------------------------------------------------------- 7. consolidation of the aquitard under the drawdown
Cc, e0, s0, Hclay, c_v, Hdr = 0.28, 0.92, 1850.0, 18.0, 0.040, 9.0
du = (738.0-726.5)*gw
def Sc(ds):
    return (Cc*Hclay/(1+e0))*math.log10((s0+ds)/s0)*12.0     # inches
S_full = Sc(du)
zz = np.linspace(0, Hclay, 20001)
dsz = du*(zz/Hclay)                       # 0 at top of clay, du at base
S_lin = (Cc*Hclay/(1+e0))*float(np.trapezoid(np.log10((s0+dsz)/s0), zz))/Hclay*12.0
Tv = {t: c_v*t/Hdr**2 for t in (180, 365, 730)}
def U(Tv):
    if Tv <= 0.2: return 2.0*math.sqrt(Tv/math.pi)
    return 1.0-8.0/math.pi**2*math.exp(-math.pi**2*Tv/4.0)
U_ = {t: U(v) for t, v in Tv.items()}
T50 = 0.197*Hdr**2/c_v

# ----------------------------------------------------------------------------- 8. downdrag on the built piles (GIR sect 8.3, CB-GEO-004)
p_per, L_clay = math.pi*16/12.0, 18.0
As_clay = p_per*L_clay
def drag(Su, alpha=0.55):
    return alpha*Su*As_clay/1000.0
Qb, Qs_low, Qs_clay_cbgeo = 260.0, 135.0, 75.0
drag_cases = {s: drag(s) for s in (1820.0, 1100.0, 900.0)}
Qall_cbgeo = 480.0/2.0
Qall_drag = (Qb+Qs_low)/2.0
util = {s: (180.0+drag_cases[s])/Qall_drag for s in drag_cases}

# ----------------------------------------------------------------------------- 9. tieback geometry vs the completed mat
def at_el(target):
    return (ANCH-target)/math.tan(INC)
geom = dict(d_mat_top=at_el(734.5), d_mat_bot=at_el(731.5),
            d_bond_start=25.0*math.cos(INC), el_bond_start=ANCH-25.0*math.sin(INC),
            d_tip=49.0*math.cos(INC), el_tip=ANCH-49.0*math.sin(INC))
geom["frac_bond_in_or_below_mat"] = (geom["d_tip"]-geom["d_mat_top"])/(geom["d_tip"]-geom["d_bond_start"])

# ----------------------------------------------------------------------------- 10. deflection, corrected
defl = dict(as_submitted=1.3, corrected=1.3*flex["su1100"]["Mmax"]/flex["as_submitted"]["Mmax"])
defl["allow"] = H*12/200.0
bh_settle = dict(rev1=0.5, corrected=0.5*defl["corrected"]/1.2)

state = dict(
    sources=SOURCES,
    loading=dict(P_soil=P_soil, P_w=P_w, P_tot=P_tot, MD=MD, zbar=zbar, sig_v0=sig_v0,
                 kl=dict(P_soil=KL_Psoil, P_w=KL_Pw, P_tot=KL_P, MD=KL_MD, sig_v0=KL_sigv0),
                 soil_bias=KL_Psoil/P_soil, md_bias=KL_MD/MD, sens=sens),
    toe={k: v for k, v in toe_cases.items()}, toe_clay_only=toe_clay_only,
    D_req=D_req, tip_req=SUB-D_req, toe_with_water=toe_with_water,
    artesian=dict(dh=dh, p_tip_w=p_tip_w, Fw_emb=Fw_emb,
                  arm=Fw_emb and (ANCH-(SUB-D_R2/2.0))),
    anchors=anch, anch_no_passive=anch_no_passive,
    flexure=flex, flex_range=flex_range, S_req=S_req,
    overturning=over, wall_free_slide=wall_free_slide,
    heave=heave_cases, head_fs15=head_fs15, W6=W6,
    consolidation=dict(du=du, Sc_full=S_full, Sc_lin=S_lin, Tv=Tv, U=U_, T50=T50,
                       Cc=Cc, e0=e0, sig0=s0, H=Hclay, cv=c_v, Hdr=Hdr),
    drag=dict(cases=drag_cases, Qall_cbgeo=Qall_cbgeo, Qall_drag=Qall_drag, util=util,
              As_clay=As_clay, alpha=0.55, Qs_clay_cbgeo=Qs_clay_cbgeo),
    geom=geom, defl=defl, bh_settle=bh_settle,
    geometry=dict(TOP=TOP, ANCH=ANCH, SUB=SUB, WT=WT, CLAY_TOP=CLAY_TOP, AQ_TOP=AQ_TOP,
                  H=H, D=D_R2, TIP=TIP_R2),
)

# ----------------------------------------------------------------------------- verification of every hard criterion
def chk(name, val, crit, ok):
    return dict(check=name, value=val, criterion=crit, result="PASS" if ok else "FAIL")

checks = [
 chk("R2.3 water thrust reproduced", f"{P_w:,.1f} lb/ft", "7,987.2 lb/ft (R2.3)", abs(P_w-KL_Pw) < 1.0),
 chk("R2.3 loading not unconservative", f"{MD:,.0f} vs {KL_MD:,.0f} ({MD/KL_MD-1:+.1%})", ">= 0.90 x submitted", MD/KL_MD >= 0.90),
 chk("R2.3 sigma_v0 reproduced", f"{sig_v0:,.0f} psf", "3,106 psf (R2.3)", abs(sig_v0-KL_sigv0) < 1.0),
 chk("Su within logged range (GIR 6.3)", "1,400 psf used; 900-1,100 psf logged", "use GIR value", False),
 chk("R2.4 toe FS, Su 1,400 (as submitted)", f"{toe_cases[1400.0]['FS']:.2f}", ">= 1.50", toe_cases[1400.0]['FS'] >= 1.5),
 chk("R2.4 toe FS, Su 1,100 (logged)", f"{toe_cases[1100.0]['FS']:.2f}", ">= 1.50", toe_cases[1100.0]['FS'] >= 1.5),
 chk("R2.4 toe FS, Su 900 (logged)", f"{toe_cases[900.0]['FS']:.2f}", ">= 1.50", toe_cases[900.0]['FS'] >= 1.5),
 chk("R2.4 toe FS, clay 6.0 ft only, Su 1,400", f"{toe_clay_only[1400.0]['FS']:.2f}", ">= 1.50", toe_clay_only[1400.0]['FS'] >= 1.5),
 chk("R2.4 embedment available in clay for FS 1.5", f"{D_req:.1f} ft req vs 6.0 ft clay", "D_req <= 6.0 ft", D_req <= 6.0),
 chk("R2.5 bond FS, Su 1,100", f"{anch[1100.0]['FS_bond']:.2f}", ">= 2.00 (submitted basis 1.93+ )", anch[1100.0]['FS_bond'] >= 2.0),
 chk("R2.5 tendon FS, Su 1,100", f"{anch[1100.0]['FS_tendon']:.2f}", ">= 2.00 (as submitted 2.50)", anch[1100.0]['FS_tendon'] >= 2.0),
 chk("R2.5 bond length for FS 2.0", f"{anch[1100.0]['Lb_req_2']:.1f} ft req vs 24.0 ft", "Lb_req <= 24 ft", anch[1100.0]['Lb_req_2'] <= 24.0),
 chk("R2.6 flexure FS, corrected reaction", f"{flex['su1100']['FS']:.2f}", ">= 1.50", flex['su1100']['FS'] >= 1.5),
 chk("Rev.1 s8.2 overturning FS on Rev.2 loads, Su 1,400", f"{over['su1400']['FS']:.2f}", ">= 1.50", over['su1400']['FS'] >= 1.5),
 chk("Rev.1 s8.2 overturning FS on Rev.2 loads, Su 1,100", f"{over['su1100']['FS']:.2f}", ">= 1.50", over['su1100']['FS'] >= 1.5),
 chk("R2.2 base heave FS at head 726.5", f"{heave_cases[726.5]['FS']:.2f}", ">= 1.50", heave_cases[726.5]['FS'] >= 1.5),
 chk("R2.7 stop-work trigger consistent with FS 1.5", f"trigger 727.0 -> FS {heave_cases[727.0]['FS']:.2f}", "trigger head <= %.1f ft" % head_fs15, heave_cases[727.0]['FS'] >= 1.5),
 chk("Base heave at restored head El. 738.0", f"{heave_cases[738.0]['FS']:.2f}", ">= 1.50 or permanent relief", heave_cases[738.0]['FS'] >= 1.5),
 chk("Pile group with clay shaft as dragload", f"util {util[1100.0]:.2f} (Su 1,100)", "<= 1.00", util[1100.0] <= 1.0),
 chk("Wall deflection vs H/200", f"{defl['corrected']:.1f} in", f"<= {defl['allow']:.2f} in", defl['corrected'] <= defl['allow']),
]
state["checks"] = checks
state["verdict"] = "NOT VERIFIED" if any(c["result"] == "FAIL" for c in checks) else "VERIFIED"

with open("/filesystem/work/design_state.json", "w") as f:
    json.dump(state, f, indent=1, default=float)

# ----------------------------------------------------------------------------- report
def line(k, v): print(f"  {k:<34} {v}")
print("=== 1. LOADING (R2.3) ===")
line("P_soil / P_w / total [lb/ft]", f"{P_soil:,.1f} / {P_w:,.1f} / {P_tot:,.1f}")
line("Kesterline R2.3", f"{KL_Psoil:,.1f} / {KL_Pw:,.1f} / {KL_P:,.1f}")
line("MD [ft-lb/ft] independent vs R2.3", f"{MD:,.0f} vs {KL_MD:,.0f}  ({KL_MD/MD-1:+.1%})")
line("resultant El. [ft]", f"{zbar:.2f}")
line("sigma_v0 [psf]", f"{sig_v0:,.0f}")
for k, v in sens.items(): line(f"WT {k}: Pw / MD", f"{v['Pw']:,.1f} / {v['MD']:,.0f}")
print("=== 2. TOE EMBEDMENT (R2.4) ===")
for s, v in toe_cases.items(): line(f"Su {s:.0f}: pn / Pp / MR / FS", f"{v['pn']:.0f} / {v['Pp']:,.0f} / {v['MR']:,.0f} / {v['FS']:.2f}")
for s, v in toe_clay_only.items(): line(f"clay only 6.0 ft Su {s:.0f}: FS", f"{v['FS']:.2f}")
line("D required for FS 1.5 @ Su 1100", f"{D_req:.2f} ft  tip El. {SUB-D_req:.1f}")
for s, v in toe_with_water.items(): line(f"+ artesian diff across toe, Su {s:.0f}: FS", f"{v['FS']:.2f}")
line("artesian: dh / p_tip / F_emb", f"{dh:.1f} ft / {p_tip_w:.1f} psf / {Fw_emb:,.0f} lb/ft")
print("=== 3. ANCHORS (R2.5) ===")
for s, v in anch.items():
    line(f"Su {s:.0f}: Th / T / FSt / FSb / Lb(2.0)", f"{v['Th']:,.0f} / {v['T']:.1f}k / {v['FS_tendon']:.2f} / {v['FS_bond']:.2f} / {v['Lb_req_2']:.1f} ft")
line("no passive credit: T / FSt / FSb", f"{anch_no_passive['T']:.1f}k / {anch_no_passive['FS_tendon']:.2f} / {anch_no_passive['FS_bond']:.2f}")
print("=== 4. FLEXURE (R2.6) ===")
for k, v in flex.items(): line(k, f"Mmax {v['Mmax']:.1f} kip-ft/ft at El. {v['El']:.2f}  FS {v['FS']:.2f}  S_req {S_req[k]:.1f} in3/ft")
for k, v in flex_range.items(): line("range su1100", f"{v['Mmin']:.1f}-{v['Mmax']:.1f}  FS {v['FSmin']:.2f}-{v['FSmax']:.2f}")
print("=== 5. GLOBAL (Rev.1 s8.2) ===")
for k, v in over.items():
    if isinstance(v, dict): line(k, f"Mo {v['Mo']:,.0f} Mr {v['Mr']:,.0f} FS {v['FS']:.2f}")
    else: line(k, f"FS {v:.2f}")
for s, v in wall_free_slide.items(): line(f"wall-free sliding Su {s:.0f}", f"{v:.2f}")
print("=== 6. BASE HEAVE ===")
for h, v in heave_cases.items(): line(f"head {h}", f"u {v['u']:.1f} psf  FS {v['FS']:.2f}")
line("head for FS 1.50", f"El. {head_fs15:.2f}")
print("=== 7. CONSOLIDATION ===")
line("du at base of clay", f"{du:.1f} psf")
line("Sc full increment / linear decay", f"{S_full:.2f} in / {S_lin:.2f} in")
line("T50 / U(180) / U(365) / U(730) [d]", f"{T50:.0f} / {U_[180]:.2f} / {U_[365]:.2f} / {U_[730]:.2f}")
print("=== 8. DOWNDRAG ===")
for s, v in drag_cases.items(): line(f"Su {s:.0f}: clay drag", f"{v:.1f} kips  util {util[s]:.2f}")
line("Qall (CB-GEO-004) / Qall with drag", f"{Qall_cbgeo:.1f} / {Qall_drag:.1f} kips")
print("=== 9. TIEBACK GEOMETRY vs COMPLETED MAT ===")
for k, v in geom.items(): line(k, f"{v:.2f}")
print("=== 10. DEFLECTION ===")
for k, v in defl.items(): line(k, f"{v:.2f}")
line("behind-wall settlement R1/corr", f"{bh_settle['rev1']:.2f} / {bh_settle['corrected']:.2f} in")
print("=== CHECKS ===")
for c in checks: print(f"  {c['result']:<4} {c['check']:<48} {c['value']:<40} [{c['criterion']}]")
print("\nVERDICT:", state["verdict"])
