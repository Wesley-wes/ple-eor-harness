import math

# ---------- Independent method: numerical integration of Boussinesq point-load kernel ----------
def point(dx,dy,z):   # vertical stress influence for unit load at (dx,dy) depth z
    R2=dx*dx+dy*dy+z*z
    return 3.0*z**3/(2.0*math.pi*R2**2.5)

def footing_stress(q,B,L,z,cx,cy,nx=60,ny=60):
    # integrate uniformly loaded rectangle centred at (cx,cy)
    da=(B/nx)*(L/ny)
    s=0.0
    for i in range(nx):
        x=cx-B/2+(i+0.5)*B/nx
        for j in range(ny):
            y=cy-L/2+(j+0.5)*L/ny
            s+=point(x,y,z)
    return q*da*s

# ---------- Newmark / corner-influence method (as used in Table 2) ----------
def Icorner(x,y,z):
    if x<=0 or y<=0: return 0.0
    m,n=x/z,y/z; m2n2=m*m+n*n; R=math.sqrt(m2n2+1)
    num=2*m*n*R
    t1=num/(m2n2+1+m*m*n*n)*(m2n2+2)/(m2n2+1)
    t2=math.atan2(num, m2n2+1-m*m*n*n)
    if t2<0: t2+=math.pi
    return (t1+t2)/(4*math.pi)
def F(x,y,z):
    if x==0 or y==0: return 0.0
    s=(1 if x>0 else -1)*(1 if y>0 else -1)
    return s*Icorner(abs(x),abs(y),z)
def ds(q,B,L,z,dx,dy):
    x0,x1,y0,y1=dx-B/2,dx+B/2,dy-L/2,dy+L/2
    return q*(F(x1,y1,z)-F(x0,y1,z)-F(x1,y0,z)+F(x0,y0,z))

print('Validation of Newmark: centre 1x1 z=1 ->',round(ds(1,1,1,1,0,0),4),' exact 0.3362')
print('Validation of integration: centre 1x1 z=1 ->',round(footing_stress(1,1,1,1,0,0,200,200),4))
print('Validation of integration: centre 10x10 z=11.5 ->',round(footing_stress(1,10,10,11.5,0,0,200,200),4),
      ' Newmark:',round(ds(1,10,10,11.5,0,0),4))

sched=[('F-C1',8.5,3590),('F-C2',9.5,3720),('F-C3',9.5,3635),('F-C4',8.5,3495),
       ('F-C5',10.5,3650),('F-C6',10.5,3730),('F-C7',10.5,3555),('F-C8',10.5,3450),
       ('F-C9',9.5,3660),('F-C10',9.5,3570),('F-C11',8.5,3540),('F-C12',8.5,3480)]
pos={}
for i,(m,B,q) in enumerate(sched):
    r,c=divmod(i,4); pos[m]=((c-1.5)*24.0,(r-1)*26.0)

print('\n%-7s %-6s %-8s %-9s %-9s %-9s %-9s'%('ftg','own','neigh','total NM','total int','dSigma tab','delta%'))
for z in (11.5,17.0):
    print('--- z =',z,'ft (underside El.',740.5+(17.0-z),')')
    for m,B,q in sched:
        x,y=pos[m]
        own=ds(q,B,B,z,0,0)
        neigh=0.0
        for m2,B2,q2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]
            neigh+=ds(q2,B2,B2,z,x2-x,y2-y)
        tot=own+neigh
        # independent integration for own + neighbours
        ti=footing_stress(q,B,B,z,0,0,50,50)
        for m2,B2,q2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]
            ti+=footing_stress(q2,B2,B2,z,x2-x,y2-y,40,40)
        print('%-7s %-6.0f %-8.0f %-9.0f %-9.0f %-9s %-9.2f'%(m,own,neigh,tot,ti,'',100*(tot-ti)/ti))
