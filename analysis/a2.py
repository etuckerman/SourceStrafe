import sys,numpy as np,math
from load import load
from sim import replay
D=load(sys.argv[1]);T=D['ticks'];K=D['keys'];M=D['mouse']
sp=np.hypot(T[:,3],T[:,4])/10;fl=T[:,2].astype(int);g=(fl&32)>0;t=(T[:,0]-T[0,0])/1000
TS=float(sys.argv[2]) if len(sys.argv)>2 else 14.5
i0=[i for i in range(len(T)) if t[i]>=TS and g[i]][0]
VMAX=float(sys.argv[3]) if len(sys.argv)>3 else 1e9
iend=int(np.argmax(np.where(sp<=VMAX,sp,0)*(np.arange(len(sp))>=0)))
print('segment',t[i0],t[iend],'speed',sp[i0],'->',sp[iend], 'ticks',iend-i0)
Ts=T[:iend+1]
fin,out=replay(Ts,K,M,start=i0,record=True)
air=[o for o in out if not o['onG'] and o['v0']>100]
tot_ideal=sum(o['mg'] for o in air if o['side']!=0)
cat={'in window':[0,0,0],'too slow (no gain)':[0,0,0],'too fast (losing)':[0,0,0]}
nokey=0;nokey_ideal=0
for o in air:
    gain=o['v1']-o['v0']
    if o['side']==0:
        nokey+=1
        W=30;nokey_ideal+=math.sqrt(o['v0']**2+900)-o['v0'];continue
    n=o['info'][2]
    c='in window' if abs(n)<1 else ('too slow (no gain)' if n>0 else 'too fast (losing)')
    cat[c][0]+=1;cat[c][1]+=gain;cat[c][2]+=o['mg']
actual=sum(o['v1']-o['v0'] for o in air)
print(f"air ticks {len(air)}  actual air gain {actual:.0f} u/s  ideal (max every tick) {tot_ideal+nokey_ideal:.0f}")
for k,(n,gn,mg) in cat.items():
    print(f"  {k:20s} ticks {n:5d} ({100*n/len(air):4.1f}%)  gained {gn:7.1f}  possible {mg:7.1f}  lost {mg-gn:7.1f}")
print(f"  {'no strafe key':20s} ticks {nokey:5d} ({100*nokey/len(air):4.1f}%)  lost {nokey_ideal:7.1f}")
grd=[o for o in out if o['onG']]
print('ground ticks',len(grd))
# within-window efficiency: how centered
ns=np.array([o['info'][2] for o in air if o['info']])
print('angle (x window) percentiles 5/25/50/75/95:',np.percentile(ns,[5,25,50,75,95]).round(2))
# strafes: runs of constant side in air
strafes=[];curs=None
for o in out:
    if o['onG'] or o['v0']<100 or o['side']==0:
        if curs: strafes.append(curs);curs=None
        continue
    if curs and curs['side']==o['side']: curs['ticks'].append(o)
    else:
        if curs: strafes.append(curs)
        curs={'side':o['side'],'ticks':[o]}
if curs: strafes.append(curs)
L=np.array([len(s['ticks']) for s in strafes])
print('strafes',len(strafes),'length ticks median',np.median(L),'p10/p90',np.percentile(L,[10,90]))
# phase profile: normalized position in strafe in 5 bins
bins=[[] for _ in range(5)];gl=[[0,0] for _ in range(5)];rr=[[] for _ in range(5)]
for s in strafes:
    n=len(s['ticks'])
    if n<4: continue
    for j,o in enumerate(s['ticks']):
        b=min(4,int(5*j/n))
        bins[b].append(o['info'][2]);gl[b][0]+=o['v1']-o['v0'];gl[b][1]+=o['mg']
        opt=math.atan(30/o['v0']);rr[b].append(abs(o['yd'])/opt*np.sign(o['yd'])*-o['side'] if o['yd'] else 0)
print('strafe phase  | median angle(xwin) | % in window | turn speed vs optimal (median) | efficiency')
for b in range(5):
    a=np.array(bins[b]);r=np.array(rr[b])
    print(f"  {b*20:3d}-{b*20+20:3d}%    {np.median(a):6.2f}     {100*np.mean(np.abs(a)<1):5.1f}%     {100*np.median(r):6.0f}%     {100*gl[b][0]/max(1e-9,gl[b][1]):5.1f}%")
# first ticks after a switch
first=[[] for _ in range(4)];last=[[] for _ in range(4)]
for s in strafes:
    tk=s['ticks']
    if len(tk)<8: continue
    for j in range(4):
        first[j].append(tk[j]['info'][2]);last[j].append(tk[-4+j]['info'][2])
print('first 4 ticks of each strafe, median angle:',[round(float(np.median(x)),2) for x in first])
print('last 4 ticks of each strafe, median angle:',[round(float(np.median(x)),2) for x in last])
# left vs right
for sd,name in((1,'D (right)'),(-1,'A (left)')):
    a=np.array([o['info'][2] for s in strafes if s['side']==sd for o in s['ticks']])
    gg=sum(o['v1']-o['v0'] for s in strafes if s['side']==sd for o in s['ticks']);mm=sum(o['mg'] for s in strafes if s['side']==sd for o in s['ticks'])
    print(f"{name}: ticks {len(a)} in window {100*np.mean(np.abs(a)<1):.1f}% median angle {np.median(a):.2f} efficiency {100*gg/mm:.1f}%")
# by speed
for lo,hi in((300,600),(600,850),(850,1200)):
    sel=[o for o in air if o['info'] and lo<=o['v0']<hi]
    if not sel: continue
    a=np.array([o['info'][2] for o in sel]);gg=sum(o['v1']-o['v0'] for o in sel);mm=sum(o['mg'] for o in sel)
    print(f"speed {lo}-{hi}: in window {100*np.mean(np.abs(a)<1):.1f}%  too slow {100*np.mean(a>=1):.1f}% too fast {100*np.mean(a<=-1):.1f}%  eff {100*gg/mm:.1f}%")
