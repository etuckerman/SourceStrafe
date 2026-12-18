"""Validate a surf recording: replay every segment (split at respawns) and compare with recorded state."""
import sys,json,math,numpy as np
from load import load
from sim2 import replay,Cfg
def load_meta(path):
    for line in open(path):
        i=line.find('{')
        if i<0: continue
        d=json.loads(line[i:])['data']
        return d
def segments(T):
    fl=T[:,2].astype(int);starts=[0]+[i for i in range(1,len(T)) if fl[i]&256]
    return [(a,(starts[j+1] if j+1<len(starts) else len(T))) for j,a in enumerate(starts)]
if __name__=='__main__':
    D=load(sys.argv[1]);meta=load_meta(sys.argv[2]);m=json.loads(meta['map']);S=json.loads(meta['settings'])
    Cfg.sens=S['sens'];Cfg.myaw=S['yaw'];Cfg.nulls=S['socd'];Cfg.auto=S['auto'];Cfg.aa=S['aa'];Cfg.tick=S['tick']
    T=D['ticks'];print('ticks',T.shape)
    worst=0
    for a,b in segments(T):
        if b-a<5: continue
        _,o=replay(T,D['keys'],D['mouse'],m,start=a,stop=b,record=True)
        sp=np.hypot(T[a+1:a+1+len(o),3],T[a+1:a+1+len(o),4])/10
        rs=np.array([x['vh'] for x in o]);pz=T[a+1:a+1+len(o),8]/10;rz=np.array([x['z'] for x in o])
        e=np.abs(rs-sp);ez=np.abs(rz-pz)
        print(f'segment ticks {a}-{b} ({(b-a)/66.67:.1f}s) peak {sp.max():.0f}  speed err max {e.max():.3f}  pos err max {ez.max():.2f}  ramp-contact ticks {sum(x["hit"] for x in o)}')
        worst=max(worst,e.max())
    print('WORST speed err',worst)
