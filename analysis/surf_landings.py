"""Surf: landing losses and air-only counterfactuals (stop before the landing tick)."""
import sys,json,math,numpy as np
from load import load
from sim2 import replay,Cfg
from validate_surf import load_meta,segments
D=load(sys.argv[1]);meta=load_meta(sys.argv[2]);m=json.loads(meta['map']);S=json.loads(meta['settings'])
Cfg.sens=S['sens'];Cfg.nulls=S['socd'];Cfg.auto=S['auto'];Cfg.aa=S['aa'];Cfg.tick=S['tick']
T=D['ticks'];K=D['keys'];M=D['mouse']
v3=np.sqrt((T[:,3]/10)**2+(T[:,4]/10)**2+(T[:,5]/10)**2);vh=np.hypot(T[:,3],T[:,4])/10
allo=[]
for a,b in segments(T):
    if b-a<5: continue
    _,o=replay(T,K,M,m,start=a,stop=b,record=True);allo+=o
byk={x['k']:x for x in allo}
# landings: first contact tick after >=27 air ticks
print('== landings (speed lost to the ramp clip)')
print(' tick  horiz before->after   3D before->after   lost 3D   angle into ramp')
lost=[]
for i in range(1,len(allo)):
    x=allo[i];p=allo[i-1]
    if x['hit'] and not p['hit'] and not p['onG']:
        # count preceding air ticks
        j=i-1;n=0
        while j>=0 and not allo[j]['hit'] and not allo[j]['onG']: n+=1;j-=1
        if n<27: continue
        k=x['k']
        # velocity just before landing = state after tick k-1 then gravity; approximate: v3 at k-1 vs k
        b3=v3[k-1];a3=v3[k]
        # angle: vertical speed vs horizontal at k-1
        ang=math.degrees(math.atan2(-T[k-1,5]/10,vh[k-1]))
        lost.append(b3-a3)
        print(f' {k:5d}  {vh[k-1]:6.0f}->{vh[k]:6.0f}      {b3:6.0f}->{a3:6.0f}    {b3-a3:6.0f}     falling at {ang:4.1f}° below horizontal')
print(f'total 3D speed lost on landings: {sum(lost):.0f} over {len(lost)} landings (avg {np.mean(lost):.0f})')
# air-only counterfactual
tr=[];cur=None
for j,x in enumerate(allo):
    air=not x['hit'] and not x['onG']
    if air and cur is None: cur=j
    if not air and cur is not None:
        if j-cur>=27: tr.append((cur,j))
        cur=None
def cf(**kw):
    out=[]
    for s_,e_ in tr:
        k0=allo[s_]['k']-1;k1=allo[e_-1]['k']  # stop before landing tick
        b,_=replay(T,K,M,m,start=k0,stop=k1);a,ao=replay(T,K,M,m,start=k0,stop=k1,record=True,**kw)
        clean=len(ao)==k1-k0-1 and not any(x['hit'] or x['onG'] for x in ao)
        out.append(math.hypot(a['vx'],a['vz'])-math.hypot(b['vx'],b['vz']) if clean else None)
    return out
print('\n== air time only, per transfer (speed change vs what you did; transfers at the 3500 cap can only lose)')
for ms in [0.8,0.9,1.1,1.2]:
    o=cf(mouse_scale=ms);c=[v for v in o if v is not None];print(f'  sens x{ms} ({S["sens"]*ms:.3f}): total over {len(c)} clean {sum(c):+6.1f}   per transfer',[('x' if v is None else round(v,1)) for v in o])
for ps in [-20,-10,10,20]:
    o=cf(press_shift=ps);c=[v for v in o if v is not None];print(f'  presses {ps:+d}ms: total over {len(c)} clean {sum(c):+6.1f}   per transfer',[('x' if v is None else round(v,1)) for v in o])
