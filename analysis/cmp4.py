import numpy as np,math
from load import load
from sim import replay,Cfg
from cmp import stats,band
runs=[('run1 0.4mm sens0.7','/home/claude/run1/chunks.txt',14.5,0.7),('run3 DKS sens0.7','/home/claude/run3/chunks.txt',2.4,0.7),('run4 DKS sens0.56','/home/claude/run4/chunks.txt',2.4,0.56)]
R=[]
for name,p,ts,sens in runs:
    Cfg.sens=sens;R.append((name,stats(p,ts)))
print('band     ',' | '.join(n for n,_ in R))
for lo,hi in((300,500),(500,700),(700,900)):
    row=[]
    for n,r in R:
        s=band(r[4],lo,hi);row.append(f"eff {s['eff']:4.1f}% win {s['win']:4.1f} slow {s['slow']:4.1f} fast {s['fast']:3.1f}")
    print(f'{lo}-{hi}  ',' | '.join(row))
for n,r in R:
    sp,t,i0=r[5],r[6],r[2]
    ia=next(i for i in range(i0,len(sp)) if sp[i]>=320);ib=next(i for i in range(i0,len(sp)) if sp[i]>=850)
    o=[x for x in r[4] if not x['onG'] and x['side']!=0 and x['v0']>100]
    rr=[abs(x['yd'])/math.atan(30/x['v0']) for x in o if x['yd']]
    print(f'{n}: 320->850 u/s in {t[ib]-t[ia]:.2f}s   median turn speed {100*np.median(rr):.0f}% of optimal')
# counterfactuals on run4
Cfg.sens=0.56
D,T,i0,iend,_,sp,t=R[2][1];Ts=T[:iend+1];K=D['keys'];M=D['mouse']
b,_=replay(Ts,K,M,start=i0);print('run4 end',round(b))
for ms in [0.85,0.9,0.95,1.05,1.1]:
    f,_=replay(Ts,K,M,start=i0,mouse_scale=ms);print(f' sens x{ms} ({0.56*ms:.3f}): {f-b:+.0f}')
for ps in [10,20,30]:
    f,_=replay(Ts,K,M,start=i0,press_shift=ps);print(f' press +{ps}: {f-b:+.0f}')
