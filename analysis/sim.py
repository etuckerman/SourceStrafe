import numpy as np, math
from load import load
DEG=math.pi/180
class Cfg:
    tick=66.6667;aa=150;acc=5;fric=4;stop=75;mx=250;grav=800;auto=True;nulls=True;sens=0.7;myaw=0.022
def replay(T,keys,mouse,c=Cfg,press_shift=0.0,release_shift=0.0,mouse_scale=1.0,start=0,walls=False,record=False,rec_yaw=True,yaw_shift_ticks=0):
    """press_shift/release_shift in ms applied to A/D events (negative = earlier)."""
    dt=1/c.tick
    ev=[]
    for t,code,down in keys:
        code=int(code)
        if code in (0,1): t=t+(press_shift if down else release_shift)
        ev.append((t,0,code,int(down)))
    for t,dx in mouse: ev.append((t,1,dx,0))
    ev.sort(key=lambda e:(e[0],e[1]))
    # initial state from tick `start` (must be ground)
    t0=T[start,0];yaw=T[start,1]/1e5
    vx,vz,vy=T[start,3]/10,T[start,4]/10,T[start,5]/10
    onG=bool(int(T[start,2])&32);y=0.0;x=0.0
    held={i:False for i in range(6)};tap={i:False for i in range(6)}
    # key state at start: replay key events before t0
    ei=0;last=None;prevJ=False;wheel=False;gt=99
    while ei<len(ev) and ev[ei][0]<=t0:
        e=ev[ei];ei+=1
        if e[1]==1: continue
        if e[2]==5: continue
        held[e[2]]=bool(e[3])
        if e[3] and e[2] in(0,1): last=e[2]
    lastyaw=yaw
    out=[]
    for k in range(start+1,len(T)):
        tk=T[k,0]
        while ei<len(ev) and ev[ei][0]<=tk-0.006:
            e=ev[ei];ei+=1
            if e[1]==1:
                if not rec_yaw: yaw-=e[2]*mouse_scale*c.sens*c.myaw*DEG
                continue
            if e[2]==5: wheel=True;continue
            held[e[2]]=bool(e[3])
            if e[3]: tap[e[2]]=True
            if e[3] and e[2] in(0,1): last=e[2]
        if rec_yaw:
            kk=min(len(T)-1,max(0,k+yaw_shift_ticks))
            yaw=T[start,1]/1e5+mouse_scale*(T[kk,1]-T[start,1])/1e5
        h=lambda i:held[i] or tap[i]
        a,d,w,s=h(0),h(1),h(2),h(3);jh=h(4) or wheel
        for i in tap: tap[i]=False
        wheel=False
        if c.nulls and a and d: side=-1 if last==0 else 1
        else: side=(1 if d else 0)-(1 if a else 0)
        fwd=(1 if w else 0)-(1 if s else 0)
        fx,fz,rx,rz=-math.sin(yaw),-math.cos(yaw),math.cos(yaw),-math.sin(yaw)
        wx=fx*fwd*450+rx*side*450;wz=fz*fwd*450+rz*side*450
        ws=math.hypot(wx,wz)
        if ws>0: wx/=ws;wz/=ws
        ws=min(ws,c.mx)
        jr=jh if c.auto else (jh and not prevJ);prevJ=jh
        if onG:
            if jr: vy=math.sqrt(2*c.grav*57);onG=False
            else:
                sp=math.hypot(vx,vz)
                if sp<0.1: vx=vz=0
                else:
                    ctl=max(sp,c.stop);ns=max(0,sp-ctl*c.fric*dt);vx*=ns/sp;vz*=ns/sp
        v0=math.hypot(vx,vz);info=None
        if onG:
            cur=vx*wx+vz*wz;add=ws-cur
            if add>0:
                a_=min(c.acc*dt*ws,add);vx+=a_*wx;vz+=a_*wz
            vy=0
        else:
            if v0>100 and side!=0:
                vf=vx*fx+vz*fz;vr=vx*rx+vz*rz
                dl=math.atan2(vr,vf);al=math.asin(min(1,min(ws,30)/v0))
                info=(dl,al,dl*side/al)
            cap=min(ws,30);cur=vx*wx+vz*wz;add=cap-cur
            if add>0:
                a_=min(c.aa*ws*dt,add);vx+=a_*wx;vz+=a_*wz
        v1=math.hypot(vx,vz)
        mg=0
        if not onG and v0>0 and side!=0 and ws>0:
            W=min(ws,30);A=c.aa*ws*dt;xs=min(max(0,W-A),v0);mg=math.sqrt(v0*v0+W*W-xs*xs)-v0
        yd=yaw-lastyaw;lastyaw=yaw
        if not onG: vy-=c.grav*dt
        x+=vx*dt;y+=vy*dt
        if walls:
            pass
        landed=False
        if not onG and y<=0 and vy<=0: y=0;vy=0;onG=True;landed=True
        if record: out.append(dict(k=k,t=tk,yaw=yaw,yd=yd,a=a,d=d,side=side,onG=onG,v0=v0,v1=v1,mg=mg,info=info))
    return math.hypot(vx,vz),out
