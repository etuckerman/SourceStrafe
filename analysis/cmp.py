import numpy as np,math
from load import load
from sim import replay
def stats(path,ts):
    D=load(path);T=D['ticks'];sp=np.hypot(T[:,3],T[:,4])/10;g=(T[:,2].astype(int)&32)>0;t=(T[:,0]-T[0,0])/1000
    i0=[i for i in range(len(T)) if t[i]>=ts and g[i]][0];iend=int(np.argmax(sp))
    _,o=replay(T[:iend+1],D['keys'],D['mouse'],start=i0,record=True)
    return D,T,i0,iend,o,sp,t
def band(o,lo,hi):
    air=[x for x in o if not x['onG'] and lo<=x['v0']<hi]
    st=[x for x in air if x['side']!=0]
    if not air: return None
    n=np.array([x['info'][2] for x in st if x['info']])
    gg=sum(x['v1']-x['v0'] for x in air);mm=sum(x['mg'] for x in st)+sum(math.sqrt(x['v0']**2+900)-x['v0'] for x in air if x['side']==0)
    return dict(eff=100*gg/mm,win=100*np.mean(np.abs(n)<1),slow=100*np.mean(n>=1),fast=100*np.mean(n<=-1),nokey=100*(len(air)-len(st))/len(air),secs=len(air)/66.67)
r1=stats('/home/claude/run1/chunks.txt',14.5);r3=stats('/home/claude/run3/chunks.txt',2.4)
print('band       | run1 (0.4mm)              | run3 (DKS fixed)')
for lo,hi in((300,500),(500,700),(700,900),(900,1050)):
    a=band(r1[4],lo,hi);b=band(r3[4],lo,hi)
    f=lambda s:f"eff {s['eff']:4.1f}% win {s['win']:4.1f} slow {s['slow']:4.1f} fast {s['fast']:3.1f} nokey {s['nokey']:3.1f} {s['secs']:4.1f}s"
    print(f'{lo}-{hi}  | {f(a)} | {f(b)}')
# time from 320 to 1000
for name,r in (('run1',r1),('run3',r3)):
    sp,t=r[5],r[6];i0=r[2]
    ia=next(i for i in range(i0,len(sp)) if sp[i]>=320);ib=next(i for i in range(i0,len(sp)) if sp[i]>=1000)
    print(name,'time 320->1000 u/s:',round(t[ib]-t[ia],2),'s')
# counterfactuals on run3
D,T,i0,iend,_,sp,t=r3;Ts=T[:iend+1];K=D['keys'];M=D['mouse']
b,_=replay(Ts,K,M,start=i0)
print('run3 baseline end',round(b))
for rs in [10,20,40]:
    f,_=replay(Ts,K,M,start=i0,release_shift=rs);print(f' release {rs:+d}ms later: {f-b:+.0f}')
for ps in [5,10,15,20,30]:
    f,_=replay(Ts,K,M,start=i0,press_shift=ps,release_shift=40);print(f' release +40 & press +{ps}: {f-b:+.0f}')
for ms in [0.8,0.9]:
    f,_=replay(Ts,K,M,start=i0,mouse_scale=ms,release_shift=40);print(f' release +40 & sens x{ms}: {f-b:+.0f}')
