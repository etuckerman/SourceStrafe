"""Surf run breakdown: ramp vs air phases, per-transfer strafing, and per-transfer counterfactuals."""
import sys,json,math,numpy as np
from load import load
from sim2 import replay,Cfg
from validate_surf import load_meta,segments
D=load(sys.argv[1]);meta=load_meta(sys.argv[2]);m=json.loads(meta['map']);S=json.loads(meta['settings'])
Cfg.sens=S['sens'];Cfg.nulls=S['socd'];Cfg.auto=S['auto'];Cfg.aa=S['aa'];Cfg.tick=S['tick']
T=D['ticks'];K=D['keys'];M=D['mouse']
allo=[]
for a,b in segments(T):
    if b-a<5: continue
    _,o=replay(T,K,M,m,start=a,stop=b,record=True);allo+= [dict(x,seg=a) for x in o]
def ramp_of(z):
    for i,r in enumerate(m['ramps']):
        if r['z1']<=z<=r['z0']: return i
    return None
# phase classification
for x in allo: x['ph']='ground' if x['onG'] else ('ramp' if x['hit'] else 'air')
def summ(sel,name):
    st=[x for x in sel if x['side']!=0 and x['info']]
    n=np.array([x['info'][2] for x in st]) if st else np.array([0])
    gg=sum(x['v1']-x['v0'] for x in sel if x['v0']>100);mm=sum(x['mg'] for x in sel if x['v0']>100 and x['side']!=0)
    nok=sum(1 for x in sel if x['side']==0)
    print(f'{name:6s} ticks {len(sel):5d} ({len(sel)/66.67:5.1f}s) strafe-accel gain {gg:7.0f} of {mm:7.0f} possible ({100*gg/max(mm,1e-9):4.1f}%)  in window {100*np.mean(np.abs(n)<1):4.1f}%  lag {100*np.mean(n>=1):4.1f}%  ahead {100*np.mean(n<=-1):4.1f}%  no key {100*nok/max(1,len(sel)):3.1f}%')
print('== where the time goes');summ([x for x in allo if x['ph']=='ramp'],'ramp');summ([x for x in allo if x['ph']=='air'],'air')
# transfers: air phases between ramp contacts
tr=[];cur=None
for j,x in enumerate(allo):
    if x['ph']=='air':
        if cur is None: cur={'s':j,'from':ramp_of(allo[j-1]['z']) if j>0 and allo[j-1]['ph']=='ramp' else None}
    else:
        if cur is not None:
            cur['e']=j;cur['to']=ramp_of(x['z']) if x['ph']=='ramp' else None;tr.append(cur);cur=None
if cur is not None: cur['e']=len(allo);cur['to']=None;tr.append(cur)
print('\n== transfers (air time > 0.4 s)')
print(' from->to  air s  speed leave->land  air-strafe gain/possible  in window  lag  ahead  turn vs opt  key switches')
rows=[]
for t_ in tr:
    seg=allo[t_['s']:t_['e']]
    if len(seg)<27: continue
    st=[x for x in seg if x['side']!=0 and x['info']]
    n=np.array([x['info'][2] for x in st]) if st else np.array([np.nan])
    gg=sum(x['v1']-x['v0'] for x in seg);mm=sum(x['mg'] for x in seg if x['side']!=0)
    rr=[abs(x['yd'])/math.atan(30/x['v0']) for x in st if x['yd'] and x['v0']>100]
    sw=sum(1 for i in range(1,len(seg)) if seg[i]['side']!=seg[i-1]['side'] and seg[i]['side']!=0)
    died=t_['to'] is None
    rows.append((t_,gg,mm))
    print(f"  {str(t_['from']):>3}->{'DIED' if died else t_['to']:<4} {len(seg)/66.67:5.2f}  {seg[0]['v0']:5.0f}->{seg[-1]['vh']:5.0f}   {gg:6.1f}/{mm:6.1f} ({100*gg/max(mm,1e-9):4.0f}%)   {100*np.mean(np.abs(n)<1):4.0f}%  {100*np.mean(n>=1):4.0f}% {100*np.mean(n<=-1):4.0f}%   {100*np.median(rr) if rr else float('nan'):5.0f}%   {sw}")
# per-transfer counterfactual: replay just the air phase from its first tick, compare speed after same number of ticks
print('\n== same transfers replayed with changes (sum of speed change over all transfers vs actual)')
def cf(**kw):
    tot=0
    for t_,gg,mm in rows:
        k0=allo[t_['s']]['k']-1;k1=allo[t_['e']-1]['k']+1
        base,_=replay(T,K,M,m,start=k0,stop=k1)
        alt,_=replay(T,K,M,m,start=k0,stop=k1,**kw)
        tot+=math.hypot(alt['vx'],alt['vz'])-math.hypot(base['vx'],base['vz'])
    return tot
for ms in [0.8,0.9,1.1,1.2,1.3]: print(f'  sens x{ms} ({S["sens"]*ms:.3f}): {cf(mouse_scale=ms):+7.1f} u/s')
for ps in [-20,-10,10,20]: print(f'  presses {ps:+d} ms: {cf(press_shift=ps):+7.1f} u/s')
