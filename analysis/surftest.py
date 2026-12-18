# synthetic bot: does the surf map work? spawn with boost, steer to surf ramp faces.
import math,numpy as np
from sim2 import Cfg,collide,ground_at
DEG=math.pi/180
th=55*DEG;tops=[0,-256,-448,-640,-832];Hs=[768,1280,1280,1280,1280];lens=[3584]*5;gaps=[1152,1344,1472,1600]
ramps=[];z0=-900
for i,top in enumerate(tops):
    ramps.append(dict(cx=0,top=top,base=top-Hs[i],z0=z0,z1=z0-lens[i],th=th,hw=Hs[i]/math.tan(th)));z0-=lens[i]+(gaps[i] if i<len(gaps) else 0)
m=dict(mode='surf',plat=dict(x0=-288,x1=288,z0=0,z1=-640,y=128),ramps=ramps,death=tops[-1]-Hs[-1]-1500)
# drop a point onto ramp 0 face from above with forward speed and check it stays on the surface and slides
s=dict(x=200,y=200,z=-1200,vx=0,vy=0,vz=-1000,pz=-1200);dt=1/66.6667
hist=[]
for k in range(300):
    s['vy']-=800*dt;s['pz']=s['z']
    s['x']+=s['vx']*dt;s['y']+=s['vy']*dt;s['z']+=s['vz']*dt
    collide(m,s)
    hist.append((s['x'],s['y'],s['z'],math.hypot(s['vx'],s['vz']),s['vy']))
for i in (0,20,60,120,200,299): print(i,[round(v) for v in hist[i]])
