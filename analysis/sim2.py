"""Replay engine v2: corridor + surf ramps, starts from any recorded tick (stride-9 recordings)."""
import math
DEG=math.pi/180
class Cfg:
    tick=66.6667;aa=150;acc=5;fric=4;stop=75;mx=250;grav=800;auto=True;nulls=True;sens=0.56;myaw=0.022
def ground_at(m,x,z):
    if m['mode']!='surf': return 0.0
    p=m['plat']
    return p['y'] if (p['x0']-16<=x<=p['x1']+16 and p['z1']<=z<=p['z0']) else None
def collide(m,s):
    hit=False
    for r in m['ramps']:
        if s['z']>r['z0'] or s['z']<r['z1']: continue
        dx=s['x']-r['cx']
        if abs(dx)>r['hw']+16 or s['y']<r['base']-72: continue
        sg=1 if dx>=0 else -1;nx=sg*math.sin(r['th']);ny=math.cos(r['th'])
        dist=nx*dx+ny*(s['y']-r['top'])-16*math.sin(r['th'])
        if dist<0:
            if dist<-48 and s['pz']>r['z0']:
                s['z']=r['z0']+1;hit=True
                if s['vz']<0: s['vz']=0
                continue
            s['x']-=nx*dist;s['y']-=ny*dist;hit=True
            vn=s['vx']*nx+s['vy']*ny
            if vn<0: s['vx']-=nx*vn;s['vy']-=ny*vn
    return hit
def replay(T,keys,mouse,m,c=Cfg,start=0,stop=None,press_shift=0.0,release_shift=0.0,mouse_scale=1.0,yaw_offset_fn=None,record=False):
    dt=1/c.tick;N=len(T) if stop is None else stop
    ev=[]
    for t,code,down in keys:
        code=int(code)
        if code in(0,1): t=t+(press_shift if down else release_shift)
        ev.append((t,code,int(down)))
    ev.sort()
    t0=T[start,0];y0=T[start,1]/1e5
    s=dict(vx=T[start,3]/10,vz=T[start,4]/10,vy=T[start,5]/10,x=T[start,6]/10,y=T[start,7]/10,z=T[start,8]/10,pz=T[start,8]/10)
    onG=bool(int(T[start,2])&32)
    held={i:False for i in range(6)};tap={i:False for i in range(6)};last=None;prevJ=False;wheel=False
    ei=0
    while ei<len(ev) and ev[ei][0]<=t0-0.006:
        t,cde,d=ev[ei];ei+=1
        if cde==5: continue
        held[cde]=bool(d)
        if d and cde in(0,1): last=cde
    out=[];lastyaw=y0
    for k in range(start+1,N):
        if int(T[k,2])&256: break
        tk=T[k,0]
        while ei<len(ev) and ev[ei][0]<=tk-0.006:
            t,cde,d=ev[ei];ei+=1
            if cde==5: wheel=True;continue
            held[cde]=bool(d)
            if d: tap[cde]=True
            if d and cde in(0,1): last=cde
        yaw=y0+mouse_scale*(T[k,1]/1e5-y0)
        h=lambda i:held[i] or tap[i]
        a,d,w,sk=h(0),h(1),h(2),h(3);jh=h(4) or wheel
        for i in tap: tap[i]=False
        wheel=False
        if onG:
            gh=ground_at(m,s['x'],s['z'])
            if gh is None or s['y']>gh+0.5: onG=False
        if c.nulls and a and d: side=-1 if last==0 else 1
        else: side=(1 if d else 0)-(1 if a else 0)
        fwd=(1 if w else 0)-(1 if sk else 0)
        fx,fz,rx,rz=-math.sin(yaw),-math.cos(yaw),math.cos(yaw),-math.sin(yaw)
        wx=fx*fwd*450+rx*side*450;wz=fz*fwd*450+rz*side*450
        ws=math.hypot(wx,wz)
        if ws>0: wx/=ws;wz/=ws
        ws=min(ws,c.mx)
        jr=jh if c.auto else (jh and not prevJ);prevJ=jh
        if onG:
            if jr: s['vy']=math.sqrt(2*c.grav*57);onG=False
            else:
                sp=math.hypot(s['vx'],s['vz'])
                if sp<0.1: s['vx']=s['vz']=0
                else:
                    ctl=max(sp,c.stop);ns=max(0,sp-ctl*c.fric*dt);s['vx']*=ns/sp;s['vz']*=ns/sp
        v0=math.hypot(s['vx'],s['vz']);info=None;mg=0
        if onG:
            cur=s['vx']*wx+s['vz']*wz;add=ws-cur
            if add>0: a_=min(c.acc*dt*ws,add);s['vx']+=a_*wx;s['vz']+=a_*wz
            s['vy']=0
        else:
            if v0>100 and side!=0:
                vf=s['vx']*fx+s['vz']*fz;vr=s['vx']*rx+s['vz']*rz
                dl=math.atan2(vr,vf);al=math.asin(min(1,min(ws,30)/v0));info=(dl,al,dl*side/al)
            cap=min(ws,30);cur=s['vx']*wx+s['vz']*wz;add=cap-cur
            if add>0: a_=min(c.aa*ws*dt,add);s['vx']+=a_*wx;s['vz']+=a_*wz
            if side!=0 and ws>0 and v0>0:
                W=min(ws,30);A=c.aa*ws*dt;xs=min(max(0,W-A),v0);mg=math.sqrt(v0*v0+W*W-xs*xs)-v0
        v1=math.hypot(s['vx'],s['vz'])
        yd=yaw-lastyaw;lastyaw=yaw
        if not onG: s['vy']-=c.grav*dt
        hv=math.hypot(s['vx'],s['vz'])
        if hv>3500: s['vx']*=3500/hv;s['vz']*=3500/hv
        py=s['y'];s['pz']=s['z']
        s['x']+=s['vx']*dt;s['y']+=s['vy']*dt;s['z']+=s['vz']*dt
        hit=False
        if m['mode']=='surf':
            hit=collide(m,s)
            if s['z']>-16 and s['y']>m['plat']['y']-64:
                s['z']=-16
                if s['vz']>0: s['vz']=0
        gh=ground_at(m,s['x'],s['z'])
        if not onG and gh is not None and s['vy']<=0 and s['y']<=gh and py>=gh-8:
            s['y']=gh;s['vy']=0;onG=True
        if record: out.append(dict(k=k,yaw=yaw,yd=yd,side=side,a=a,d=d,onG=onG,v0=v0,v1=v1,mg=mg,info=info,x=s['x'],y=s['y'],z=s['z'],hit=hit,vy=s['vy'],vh=math.hypot(s['vx'],s['vz']),v3=math.sqrt(s['vx']**2+s['vz']**2+s['vy']**2)))
        if m['mode']=='surf' and s['y']<m['death']: break
    return s,out
