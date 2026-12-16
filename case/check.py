import struct, sys, collections
def load(p):
    d=open(p,'rb').read(); n=struct.unpack('<I',d[80:84])[0]; T=[]
    for i in range(n):
        v=struct.unpack('<12f',d[84+i*50:84+i*50+48]); T.append((v[3:6],v[6:9],v[9:12]))
    return T
for p in sys.argv[1:]:
    T=load(p); vol=0
    for a,b,c in T:
        vol+= (a[0]*(b[1]*c[2]-b[2]*c[1]) - a[1]*(b[0]*c[2]-b[2]*c[0]) + a[2]*(b[0]*c[1]-b[1]*c[0]))/6
    E=collections.Counter()
    r=lambda v: tuple(round(x,3) for x in v)
    for a,b,c in T:
        for u,w in ((a,b),(b,c),(c,a)): E[(r(u),r(w))]+=1
    bad=sum(1 for (u,w),k in E.items() if E.get((w,u),0)!=k)
    print(f'{p.split("/")[-1]:24s} volume {vol/1000:7.1f} cm3  bordi non accoppiati {bad}')
