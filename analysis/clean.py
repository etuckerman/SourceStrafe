import sys,numpy as np,math
from load import load
from sim import replay
D=load(sys.argv[1]);T=D['ticks'];K=D['keys'];M=D['mouse']
ev=[list(e) for e in K]
out=[e for e in ev if int(e[1]) not in (0,1)];ghosts=0;gstart=[]
for code in (0,1):
    ks=[e for e in ev if int(e[1])==code]
    i=0;res=[]
    while i<len(ks):
        e=ks[i]
        # pattern: up(t1), down(t2<t1+60), up(t3<t2+60) -> replace with single up at t2
        if e[2]==0 and i+2<len(ks) and ks[i+1][2]==1 and ks[i+2][2]==0 and ks[i+1][0]-e[0]<60 and ks[i+2][0]-ks[i+1][0]<60:
            res.append([ks[i+1][0],code,0]);gstart.append(ks[i+1][0]-e[0]);ghosts+=1;i+=3;continue
        res.append(e);i+=1
    out+=res
out.sort(key=lambda e:e[0]);Kc=np.array(out)
print('ghost taps removed',ghosts,' ghost starts after real release: median',np.median(gstart),'ms')
sp=np.hypot(T[:,3],T[:,4])/10;g=(T[:,2].astype(int)&32)>0;t=(T[:,0]-T[0,0])/1000
i0=[i for i in range(len(T)) if t[i]>=2.4 and g[i]][0];iend=int(np.argmax(sp));Ts=T[:iend+1]
rec,_=replay(Ts,K,M,start=i0);cl,o2=replay(Ts,Kc,M,start=i0,record=True)
print(f'segment {t[i0]:.1f}-{t[iend]:.1f}s start {sp[i0]:.0f}: recorded end {rec:.0f}  without ghosts {cl:.0f}  (+{cl-rec:.0f})')
air=[o for o in o2 if not o['onG'] and o['v0']>100 and o['side']!=0]
gg=sum(o['v1']-o['v0'] for o in air);mm=sum(o['mg'] for o in air)
n=np.array([o['info'][2] for o in air])
print(f'without ghosts: efficiency {100*gg/mm:.1f}%  in window {100*np.mean(np.abs(n)<1):.1f}%  too slow {100*np.mean(n>=1):.1f}%  too fast {100*np.mean(n<=-1):.1f}%')
np.save('/home/claude/run2/keys_clean.npy',Kc)
# strafe start profile
strafes=[];cur=None
for o in o2:
    if o['onG'] or o['v0']<100 or o['side']==0:
        if cur: strafes.append(cur);cur=None
        continue
    if cur and cur['s']==o['side']: cur['t'].append(o)
    else:
        if cur: strafes.append(cur)
        cur={'s':o['side'],'t':[o]}
L=[len(s['t']) for s in strafes]
print('strafes',len(strafes),'median length',np.median(L))
first=[[s['t'][j]['info'][2] for s in strafes if len(s['t'])>=8] for j in range(4)]
print('first 4 ticks median angle:',[round(float(np.median(x)),2) for x in first])
ph=[[] for _ in range(5)];ge=[[0,0] for _ in range(5)]
for s in strafes:
    n_=len(s['t'])
    if n_<4: continue
    for j,o in enumerate(s['t']):
        b=min(4,int(5*j/n_));ph[b].append(o['info'][2]);ge[b][0]+=o['v1']-o['v0'];ge[b][1]+=o['mg']
for b in range(5): print(f'  phase {b*20}-{b*20+20}%: in window {100*np.mean(np.abs(np.array(ph[b]))<1):.0f}%  eff {100*ge[b][0]/ge[b][1]:.0f}%')
