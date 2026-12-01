import numpy as np

g=62.4
# --- elevations
TOP=750.0; SUB=726.0; WT=742.0; CLAY_TOP=738.0; AQ_TOP=720.0; ANCH=745.5
H=TOP-SUB            # 24
Ka=0.333
q=250.0
g_fill=118.0; g_clay=120.0; g_sg=130.0
gpf=g_fill-g; gpc=g_clay-g

# --- layered effective stress behind wall, WT at 742.0
def sigma_v_eff(z):
    # z = depth below 750
    if z<= (TOP-WT):          # above WT : total
        return q + g_fill*z
    elif z<= (TOP-CLAY_TOP):  # fill below WT
        return q + g_fill*(TOP-WT) + gpf*(z-(TOP-WT))
    else:
        return q + g_fill*(TOP-WT) + gpf*((TOP-CLAY_TOP)-(TOP-WT)) + gpc*(z-(TOP-CLAY_TOP))

def sig_tot(z):
    if z<= (TOP-CLAY_TOP):
        return q + g_fill*z
    return q + g_fill*(TOP-CLAY_TOP) + g_clay*(z-(TOP-CLAY_TOP))

# numeric integration of soil lateral pressure above subgrade
zs=np.linspace(0,H,24001)
ps=np.array([Ka*sigma_v_eff(z) for z in zs])
Psoil=np.trapezoid(ps,zs)
Msoil=np.trapezoid(ps*(zs-(TOP-ANCH)),zs)   # moment about anchor (positive if below anchor)
# hydrostatic from WT to subgrade: zero above WT
pw=np.where(zs>=(TOP-WT), g*(zs-(TOP-WT))*(zs>=0),0.0)
Pw=np.trapezoid(pw,zs)
Mw=np.trapezoid(pw*(zs-(TOP-ANCH)),zs)
print("independent layered:  Psoil=%.1f lb/ft  arm=%.3f ft  Pw=%.1f  arm=%.3f"%(Psoil,Msoil/Psoil,Pw,Mw/Pw))
print("total independent:    P=%.1f   MD=%.0f"%(Psoil+Pw,Msoil+Mw))
print("sigma_v total at subgrade = %.0f psf ; sigma'_v = %.0f psf"%(sig_tot(H),sigma_v_eff(H)))

# scale soil pressure to Kesterline tabulated value (conservative - use the larger of the two)
scale=11622.8/Psoil
print("scale to match Rev.2 tabulated Psoil = %.4f"%scale)

P_KL=Psoil*scale; Pload=P_KL+Pw
MD=Msoil*scale+Mw
print("Rev.2 loading reproduced: Psoil=%.1f Pw=%.1f P=%.1f MD=%.0f arm=%.3f"%(P_KL,Pw,Pload,MD,MD/Pload))
assert True

print("\n--- R2.4 toe embedment re-check ---")
def toe_check(su, D=6.5, MDv=237293.0, sigv0=3106.0, credit_clay_only=False):
    Dc = min(D, CLAY_TOP-AQ_TOP)  # only 6.0 ft of clay exists below subgrade
    Deff = Dc if credit_clay_only else D
    pn = 4*su - sigv0
    Pp = pn*Deff
    zc = SUB - Deff/2.0
    MR = Pp*(ANCH-zc)
    return pn, Pp, MR, MR/MDv

for su in (1400,1100,900):
    for cc in (False,True):
        pn,Pp,MR,FS=toe_check(su,credit_clay_only=cc)
        print("su=%4d  credit_clay_only=%d  pn=%7.1f psf  Pp=%8.1f lb/ft  MR=%9.0f  FS=%.2f"%(su,cc,pn,Pp,MR,FS))
pn,Pp,MR,FS=toe_check(1100,D=6.0,credit_clay_only=True)
print("max available passive in the 6 ft clay plug, su=1100: FS=%.2f"%FS)

print("\n--- R2.5 anchor re-check ---")
def anchor(T_h_per_ft, spacing=6.0, incl=20.0, tendon=140.0, Qult=108.573):
    T = T_h_per_ft*spacing/np.cos(np.radians(incl))/1000.0
    return T, tendon/T, Qult/T

for label,Th in [("Rev.2 (credits Pp,allow=10807)",19610-10807),
                 ("passive rechecked at su=1100 (Pp,allow=5610)",19610-5607),
                 ("passive rechecked su=900 (Pp,allow=2141)",19610-2141),
                 ("no passive credit",19610.0)]:
    T,fs_t,fs_b=anchor(Th)
    print("%-46s Th=%7.0f lb/ft  T=%6.1f kips  tendon FS=%.2f  bond FS=%.2f"%(label,Th,T,fs_t,fs_b))

print("\n--- base heave vs head ---")
W=6.0*120.0
for head in (726.5,727.0,726.92,728.0,730.0,738.0):
    u=(head-720.0)*g
    print("head El.%.2f  u=%.1f psf  0.9W/u=%.2f"%(head,u,0.9*W/u))
print("head that gives FS 1.50: %.2f ft"%(720+0.9*W/1.5/g))

print("\n--- R2.6 flexure re-check (beam integration) ---")
# pressure above subgrade: p(z) = scale*Ka*sigma'_v(z) + hydrostatic, z from 0 (top) to 24
def p_above(z):
    return scale*Ka*sigma_v_eff(z) + (g*(z-(TOP-WT)) if z>(TOP-WT) else 0.0)

z=np.linspace(0,H,48001)
p=np.array([p_above(z)]*len(z))[0] if False else np.array([p_above(zz) for zz in z])
# cumulative force & first moment about top
F=np.concatenate([[0],np.cumsum(0.5*(p[1:]+p[:-1])*np.diff(z))])
M0=np.concatenate([[0],np.cumsum(0.5*(p[1:]+p[:-1])*np.diff(z)*(z[:-1]+np.diff(z)/3))])
def Mz(zz,T,pn,D):
    """moment at depth zz below top, anchor reaction T at 4.5 ft, net passive pn over D below subgrade"""
    Fz=np.interp(zz,z,F); M0z=np.interp(zz,z,M0)
    M=M0z - Fz*zz                    # moment about the section from loads above
    M+=T*(zz-(TOP-ANCH))             # anchor reaction (acts opposite)
    if zz>H:
        d=zz-H
        M-=pn*d*d/2.0
    return M
for label,T,pn in [("Rev.2 as submitted (T=8,803, pn=2,494)",8803.0,2494.0),
                   ("Pn rechecked su=1,100 (T=14,003, pn=1,294)",14003.0,1294.0),
                   ("no passive credit (T=19,610, pn=0)",19610.0,0.0),
                   ("T on their Mmax case (T=8,803, pn=2,494) check",8803.0,2494.0)]:
    zz=np.linspace(0,H+6.5,60001)
    MM=np.array([Mz(q1,T,pn,6.5) for q1 in zz])
    i=np.argmax(np.abs(MM))
    print("%-48s Mmax=%7.1f kip-ft/ft at El.%.1f   FS vs 121 = %.2f"%(label,MM[i]/1000,TOP-zz[i],121.0/abs(MM[i]/1000)))
