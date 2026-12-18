import sys,numpy as np,math
from load import load
from sim import replay
D=load(sys.argv[1]);T=D['ticks'];K=D['keys'];M=D['mouse']
sp=np.hypot(T[:,3],T[:,4])/10;g=(T[:,2].astype(int)&32)>0;t=(T[:,0]-T[0,0])/1000
i0=[i for i in range(len(T)) if t[i]>=14.5 and g[i]][0];iend=int(np.argmax(sp));Ts=T[:iend+1]
base,_=replay(Ts,K,M,start=i0)
print('sens scale alone:')
for ms in [0.7,0.75,0.8,0.85,0.9]:
    f,_=replay(Ts,K,M,start=i0,mouse_scale=ms);print(f'  x{ms} {f-base:+6.1f}')
print('grid press+release delay x sens:')
for ps in [0,15,25,30]:
    row=[]
    for ms in [0.8,0.85,0.9,0.95,1.0]:
        f,_=replay(Ts,K,M,start=i0,press_shift=ps,release_shift=ps,mouse_scale=ms);row.append(f'{f-base:+6.1f}')
    print(f'  delay {ps:2d}:',' '.join(row),'  (sens x0.8 .. x1.0)')
print('deeper actuation model (press +3ms/mm, release -14ms/mm), from 0.4mm:')
for d in [0.4,0.8,1.2,1.6,2.0,3.0]:
    dd=d-0.4
    f,_=replay(Ts,K,M,start=i0,press_shift=3*dd,release_shift=-14*dd);print(f'  {d}mm {f-base:+6.1f}')
print('decoupled: press at bottom-out (+N ms), release stays shallow:')
for ps in [5,10,15,20,25]:
    f,_=replay(Ts,K,M,start=i0,press_shift=ps);print(f'  +{ps}ms {f-base:+6.1f}')
