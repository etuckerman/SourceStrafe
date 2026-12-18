import sys,numpy as np,math
from load import load
from sim import replay
D=load(sys.argv[1]);T=D['ticks']
sp=np.hypot(T[:,3],T[:,4])/10;fl=T[:,2].astype(int);g=(fl&32)>0;t=(T[:,0]-T[0,0])/1000
for s in np.arange(0,45,2.5):
    m=(t>=s)&(t<s+2.5)
    if m.sum()==0: continue
    sides=((fl[m]&64)>0).sum(),((fl[m]&128)>0).sum()
    print(f"{s:5.1f}s speed {sp[m][0]:6.0f}->{sp[m][-1]:6.0f} ground {g[m].mean()*100:4.0f}% D {sides[0]} A {sides[1]} W {((fl[m]&4)>0).sum()} jump {((fl[m]&16)>0).sum()}")
