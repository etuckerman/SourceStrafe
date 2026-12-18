import sys,numpy as np,math
from load import load
from sim import replay,Cfg
D=load(sys.argv[1]);T=D['ticks']
sp=np.hypot(T[:,3],T[:,4])/10
g=(T[:,2].astype(int)&32)>0
print('duration s',(T[-1,0]-T[0,0])/1000,'start speed',sp[0],'end',sp[-1],'max',sp.max())
# segments: resets (speed drops to ~0)
starts=[0]+[i for i in range(1,len(T)) if sp[i]<1 and sp[i-1]>50]
print('possible resets at',starts[:10])
fin,out=replay(T,D['keys'],D['mouse'],record=True)
rs=np.array([o['v1'] for o in out]);ry=np.array([o['yaw'] for o in out])
err=np.abs(rs-sp[1:]);ye=np.abs(ry-T[1:,1]/1e5)
print('replay final',fin,'recorded',sp[-1])
print('speed err median/max',np.median(err),err.max(),' yaw err median/max deg',np.median(ye)/math.pi*180,ye.max()/math.pi*180)
bad=np.where(err>5)[0]
print('first divergence tick',bad[:5])
