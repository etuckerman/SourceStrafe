import sys,numpy as np,math
from load import load
from sim import replay
D=load(sys.argv[1]);T=D['ticks'];K=D['keys'];M=D['mouse']
sp=np.hypot(T[:,3],T[:,4])/10;g=(T[:,2].astype(int)&32)>0;t=(T[:,0]-T[0,0])/1000
TS=float(sys.argv[2]) if len(sys.argv)>2 else 14.5
i0=[i for i in range(len(T)) if t[i]>=TS and g[i]][0];VMAX=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
iend=int(np.argmax(np.where(sp<=VMAX,sp,0)*(np.arange(len(sp))>=0)));Ts=T[:iend+1]
base,_=replay(Ts,K,M,start=i0)
print('baseline end speed',round(base,1),'(start',round(sp[i0]),')')
print('press delay (ms) -> end speed, gain vs now')
for ps in [-20,-10,0,5,10,15,20,25,30,35,40,45,50,60]:
    f,_=replay(Ts,K,M,start=i0,press_shift=ps)
    print(f'  {ps:+4d}  {f:7.1f}  {f-base:+6.1f}')
print('press AND release delay together (whole key later):')
for ps in [10,20,30,40]:
    f,_=replay(Ts,K,M,start=i0,press_shift=ps,release_shift=ps)
    print(f'  {ps:+4d}  {f:7.1f}  {f-base:+6.1f}')
print('release later only:')
for rs in [10,20,40]:
    f,_=replay(Ts,K,M,start=i0,release_shift=rs)
    print(f'  {rs:+4d}  {f:7.1f}  {f-base:+6.1f}')
print('mouse turn scale (sensitivity multiplier, open-loop):')
for ms in [0.9,0.95,1.05,1.1,1.15,1.2,1.3]:
    f,_=replay(Ts,K,M,start=i0,mouse_scale=ms)
    print(f'  x{ms:.2f} (sens {0.7*ms:.3f})  {f:7.1f}  {f-base:+6.1f}')
print('press delay + sens combos:')
best=None
for ps in [20,30,40]:
    for ms in [1.0,1.05,1.1]:
        f,_=replay(Ts,K,M,start=i0,press_shift=ps,mouse_scale=ms)
        print(f'  delay {ps} sens x{ms}: {f:7.1f} {f-base:+6.1f}')
