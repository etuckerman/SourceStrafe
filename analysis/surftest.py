# synthetic bot: does the surf map work? spawn with boost, steer to surf ramp faces.
import math,numpy as np
from sim2 import Cfg,collide,ground_at
DEG=math.pi/180
th=55*DEG;H=640;hw=H/math.tan(th);L=3200;gap=640;drop=448
ramps=[];
for i in range(12):
    z0=-900-i*(L+gap);ramps.append(dict(cx=(1 if i%2 else -1)*288,top=-i*drop,base=-i*drop-H,z0=z0,z1=z0-L,th=th,hw=hw))
m=dict(mode='surf',plat=dict(x0=-288,x1=288,z0=0,z1=-640,y=224),ramps=ramps,death=-11*drop-H-1500)
# drop a point onto ramp 0 face from above with forward speed and check it stays on the surface and slides
s=dict(x=-288+200,y=200,z=-1200,vx=0,vy=0,vz=-1000,pz=-1200);dt=1/66.6667
hist=[]
for k in range(300):
    s['vy']-=800*dt;s['pz']=s['z']
    s['x']+=s['vx']*dt;s['y']+=s['vy']*dt;s['z']+=s['vz']*dt
    collide(m,s)
    hist.append((s['x'],s['y'],s['z'],math.hypot(s['vx'],s['vz']),s['vy']))
for i in (0,20,60,120,200,299): print(i,[round(v) for v in hist[i]])
