src=open('verify_design.py').read()
add = r'''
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
for z,tbl in ((11.5,t740),(17.0,t746)):
    for m,B,q in sched:
        x,y=pos[m]; ti=numint(q,B,z,0,0,120)
        for m2,B2,q2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]; ti+=numint(q2,B2,z,x2-x,y2-y,60)
        worst=max(worst, abs(ti-tbl[m])/tbl[m]*100)
chk('max disagreement, corner-influence vs point-load integration (%)', round(worst,2), 0.01, 0.02)

# ---------- 8. footing loads and the MP-7 / MP-6 identification ----------
chk('F-C6 service D+L (kips)', 322+110, 432)
chk('F-C7 service D+L (kips)', 308+104, 412)
chk('MP-6 (F-C6) cumulative 06/26/2026 (in)', round(abs(vals[5][-1]),2), 0.58)
chk('MP-7 / MP-3 differential (in)', round(abs(vals[6][-1]-vals[2][-1]),2), 0.23)
chk('MP-8 / MP-12 differential (in)', round(abs(vals[7][-1]-vals[11][-1]),2), 0.23)
for ft,exp in ((24,1250),(26,1360)):
    chk(f'angular distortion denominator over a {ft}-ft bay', round(ft*12/0.23,0), exp, 6)
chk('ratio Sc(900) / immediate (times)', round(Sc900/0.9,1), 6.0, 0.05)

'''
anchor = "print('\\nALL CHECKS PASSED' if ok else '\\nSOME CHECKS FAILED')"
assert src.count(anchor)==1
src=src.replace(anchor, add+anchor)
open('verify_design.py','w').write(src)
print('verify_design.py extended')
