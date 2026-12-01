import math

def Icorner(x, y, z):
    if x<=0 or y<=0: return 0.0
    m, n = x/z, y/z
    m2n2 = m*m+n*n
    R = math.sqrt(m2n2+1.0)
    num = 2.0*m*n*R
    t1 = num/(m2n2+1.0+m*m*n*n) * (m2n2+2.0)/(m2n2+1.0)
    t2 = math.atan2(num, m2n2+1.0-m*m*n*n)
    if t2 < 0: t2 += math.pi
    return (t1+t2)/(4.0*math.pi)

def F(x,y,z):
    if x==0 or y==0: return 0.0
    s = (1 if x>0 else -1)*(1 if y>0 else -1)
    return s*Icorner(abs(x),abs(y),z)

def rect_stress(q,B,L,z,dx=0.0,dy=0.0):
    x0,x1, y0,y1 = dx-B/2, dx+B/2, dy-L/2, dy+L/2
    return q*(F(x1,y1,z)-F(x0,y1,z)-F(x1,y0,z)+F(x0,y0,z))

print('CHECK centre 10x10 z=11.5 dsigma/q =', round(rect_stress(1,10,10,11.5),3), '(expect ~0.29)')
print('CHECK corner 10x10 z=11.5 dsigma/q =', round(rect_stress(1,10,10,11.5,dx=5,dy=5),3), '(expect ~0.05)')
print('CHECK centre 1x1 z=1 dsigma/q =', round(rect_stress(1,1,1,1),4), '(expect ~0.33)')
print('CHECK 10x10 z=11.5 centre exact 4*I(0.435) =', round(4*Icorner(5,5,11.5),4))

def grid(B, q, z, rows=4, cols=3, dy=26.0, dx=24.0, target=(2,1), sizes=None):
    pos={}; n=0
    for r in range(rows):
        for c in range(cols):
            n+=1; pos[f'F-C{n}']=((c-(cols-1)/2)*dx,(r-(rows-1)/2)*dy)
    tx,ty=pos[f'F-C{target[0]*cols+target[1]+1}']
    tot=0.0; parts={}
    for k,(x,y) in pos.items():
        Bi = sizes[k] if sizes else B
        s=rect_stress(q,Bi,Bi,z,x-tx,y-ty); parts[k]=round(s,0); tot+=s
    return tot,parts

out={}
for z,lbl in ((11.5,'underside El.740.5 (z=11.5 ft)'),(17.0,'underside El.746.0 (z=17.0 ft)')):
    for B,q in ((8.5,3450),(10.5,3730),(7.5,4000)):
        t,p=grid(B,q,z)
        print(f'{lbl} B={B} q={q}: dsigma={t:7.0f} psf')
        out[f'{lbl}|B={B}|q={q}']=round(t,0)
# mixed schedule: corners 8.5, edge 9.5, interior 10.5 @3450/3600/3730 (CB-GEO-007 basis)
sizes={'F-C1':8.5,'F-C2':9.5,'F-C3':8.5,'F-C4':8.5,'F-C5':9.5,'F-C6':10.5,'F-C7':10.5,
       'F-C8':9.5,'F-C9':8.5,'F-C10':9.5,'F-C11':9.5,'F-C12':8.5}
qs   ={'F-C1':3450,'F-C2':3600,'F-C3':3450,'F-C4':3450,'F-C5':3600,'F-C6':3730,'F-C7':3730,
       'F-C8':3600,'F-C9':3450,'F-C10':3600,'F-C11':3600,'F-C12':3450}
for z,lbl in ((11.5,'mixed El.740.5'),(17.0,'mixed El.746.0')):
    pos={}; n=0
    for r in range(4):
        for c in range(3):
            n+=1; pos[f'F-C{n}']=((c-1)*24.0,(r-1.5)*26.0)
    tx,ty=pos['F-C7']; tot=0
    for k,(x,y) in pos.items():
        tot+=rect_stress(qs[k],sizes[k],sizes[k],z,x-tx,y-ty)
    print(f'{lbl} mixed schedule: dsigma at F-C7 = {tot:6.0f} psf'); out[lbl+'|mixed']=round(tot,0)
import json; json.dump(out,open('bouss_out.json','w'),indent=1)

print('\n--- differential potential: corner vs interior (same size/load) ---')
for z,lbl in ((11.5,'El.740.5 z=11.5'),(17.0,'El.746.0 z=17.0')):
    for B,q in ((8.5,3450),(10.5,3730),(7.5,4000)):
        ti,_=grid(B,q,z,target=(2,1))   # interior F-C7
        tc,_=grid(B,q,z,target=(0,0))   # corner F-C1
        print(f'{lbl} B={B} q={q}: interior={ti:6.0f}  corner={tc:6.0f}  diff={ti-tc:6.0f} psf')
