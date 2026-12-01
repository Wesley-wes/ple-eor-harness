import math, json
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

# Sheet 2 schedule: 3 rows (spacing 26 ft) x 4 cols (spacing 24 ft)
sched=[('F-C1','8.5',3590,'corner'),('F-C2','9.5',3720,'edgeN'),('F-C3','9.5',3635,'edgeN'),('F-C4','8.5',3495,'corner'),
       ('F-C5','10.5',3650,'edgeW'),('F-C6','10.5',3730,'int'),('F-C7','10.5',3555,'int'),('F-C8','10.5',3450,'edgeE'),
       ('F-C9','9.5',3660,'corner'),('F-C10','9.5',3570,'edgeS'),('F-C11','8.5',3540,'edgeS'),('F-C12','8.5',3480,'corner')]
pos={}
for i,(m,B,q,t) in enumerate(sched):
    r,c=divmod(i,4)
    pos[m]=((c-1.5)*24.0,(r-1)*26.0)
Cc,e0,H,sig0=0.28,0.92,18.0,1850.0
def Sc(d): return Cc*H/(1+e0)*math.log10((sig0+d)/sig0)*12
res={}
for z,lbl in ((11.5,'El.740.5'),(17.0,'El.746.0')):
    row={}
    for m,B,q,t in sched:
        x,y=pos[m]; tot=0
        for m2,B2,q2,t2 in sched:
            if m2==m: continue
            x2,y2=pos[m2]
            tot+=ds(q2,float(B2),float(B2),z,x2-x,y2-y)
        own=ds(q,float(B),float(B),z,0,0)
        d=own+tot
        row[m]={'B':float(B),'q':q,'dsigma':round(d),'Sc':round(Sc(d),2),'type':t}
    res[lbl]=row
    ds_=[v['dsigma'] for v in row.values()]; sc=[v['Sc'] for v in row.values()]
    print(lbl,'dsigma range',min(ds_),max(ds_),' Sc range',min(sc),max(sc),' diff',round(max(sc)-min(sc),2))
    for m in row: print('   ',m,row[m])
json.dump(res,open('footing_ds.json','w'),indent=1)
