# -*- coding: utf-8 -*-
"""Writes Resource/coop_social.brf: the animations of module_coop_v44.py (sitting, eating, drinking, dancing, bowing).
Own work: every frame is computed here with inverse kinematics for the human skeleton of the game. Needs Python 3 and numpy.
usage: python tools/make_social_animations.py [output.brf]"""
import struct
import sys
from math import cos, pi, radians as rad, sin
from pathlib import Path

import numpy as np

# bone: parent, name, place in the parent (m)
B = [(-1, 'abdomen', [0.0003, -0.0048, 0.9104]),
     (0, 'thigh.L', [0.1089, 0.0629, 0.0409]),
     (1, 'calf.L', [0.0006, 0.4649, 0.0152]),
     (2, 'foot.L', [0.0, 0.4725, 0.0]),
     (0, 'thigh.R', [-0.1121, 0.0616, 0.0412]),
     (4, 'calf.R', [0.0026, 0.467, 0.0152]),
     (5, 'foot.R', [0.0, 0.4698, 0.0]),
     (0, 'spine', [0.0013, 0.1972, 0.0]),
     (7, 'thorax', [0.0002, 0.1985, -0.0]),
     (8, 'head', [0.0, 0.2705, -0.0]),
     (8, 'shoulder.L', [0.0693, 0.1758, -0.0008]),
     (10, 'upperarm.L', [0.0, 0.1454, 0.0]),
     (11, 'forearm.L', [0.0, 0.2771, 0.0]),
     (12, 'hand.L', [-0.0001, 0.272, -0.0011]),
     (13, 'item.L', [0.0122, 0.0642, -0.0167]),
     (8, 'shoulder.R', [-0.0687, 0.1759, 0.0025]),
     (15, 'upperarm.R', [0.0, 0.1454, 0.0]),
     (16, 'forearm.R', [0.0002, 0.2771, 0.0004]),
     (17, 'hand.R', [0.0001, 0.2717, -0.0009]),
     (18, 'item.R', [-0.0124, 0.0648, -0.017])]
# the neutral standing pose every other pose starts from: x, y, z, w
STAND = [[0.01733, 0.77389, 0.63233, 0.03085],
         [0.99115, 0.04142, -0.04619, 0.1174],
         [0.0815, 0.0, 0.0, 0.99667],
         [0.16084, 0.70136, -0.69105, 0.06834],
         [0.99112, -0.01886, 0.01956, 0.13015],
         [0.08374, 0.0, 0.0, 0.99649],
         [0.10475, -0.69623, 0.70539, 0.08203],
         [-0.13688, -0.01465, -0.04454, 0.98948],
         [0.06541, -0.00874, 0.06005, 0.99601],
         [-0.00844, -0.02578, 0.03286, 0.99909],
         [0.6599, 0.41275, 0.41257, -0.47324],
         [-0.44029, 0.2411, -0.06149, 0.86269],
         [-0.03107, -0.01013, -0.22562, 0.97367],
         [0.00816, 0.22112, -0.02036, 0.975],
         [0.00463, -0.02028, -0.69587, 0.71787],
         [0.66816, -0.39602, -0.43465, -0.45586],
         [-0.41968, -0.16523, 0.00573, 0.89249],
         [-0.029, 0.00853, 0.21089, 0.97704],
         [0.06166, -0.15361, 0.03849, 0.98545],
         [0.01038, 0.00273, 0.69762, 0.71639]]
ROOT = [-0.0015, -0.1361, 0.006]


def q2m(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def fk(quats, root):
    out = [None] * len(B)
    for k, (par, _, p) in enumerate(B):
        r = q2m(quats[k])
        out[k] = (r, np.array(p) + root) if par < 0 else (out[par][0] @ r, out[par][1] + out[par][0] @ np.array(p))
    return out


IDX = {b[1]: k for k, b in enumerate(B)}
BASE = [q2m(q) for q in STAND]
W0 = fk(STAND, np.array(ROOT))


def rx(t): c,s=cos(t),sin(t); return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def ry(t): c,s=cos(t),sin(t); return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def rz(t): c,s=cos(t),sin(t); return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def unit(v): return v/np.linalg.norm(v)
def frame(d,pole):
    d=unit(d); s=unit(np.cross(d,pole)); return np.stack([s,d,np.cross(s,d)],1)
def m2q(m):
    t=np.trace(m)
    if t>0: s=(t+1)**.5*2; w=s/4; x=(m[2,1]-m[1,2])/s; y=(m[0,2]-m[2,0])/s; z=(m[1,0]-m[0,1])/s
    else:
        i=int(np.argmax(np.diag(m))); j=(i+1)%3; k=(i+2)%3
        s=(1+m[i,i]-m[j,j]-m[k,k])**.5*2; q=[0]*3; q[i]=s/4; q[j]=(m[j,i]+m[i,j])/s; q[k]=(m[k,i]+m[i,k])/s; w=(m[k,j]-m[j,k])/s; x,y,z=q
    q=np.array([x,y,z,w]); return q/np.linalg.norm(q)
def swing(v,w):
    v,w=unit(v),unit(w); c=np.cross(v,w); d=float(v@w)
    if d<-.9999: return rx(pi)
    K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]); return np.eye(3)+K+K@K/(1+d)
UP=np.array([0,0,1.]); FWD=np.array([0,1.,0])
# the hinge of a limb: the direction, seen from the bone itself, in which knee or elbow points
def limb_axes(up,low,pole):
    U=W0[IDX[up]][0]; L=W0[IDX[low]][0]
    return U.T@frame(U[:,1],pole), L.T@frame(L[:,1],pole)
AX={}
for s in 'LR':
    AX['leg'+s]=limb_axes('thigh.'+s,'calf.'+s,FWD)
    AX['arm'+s]=limb_axes('upperarm.'+s,'forearm.'+s,np.array([(-1 if s=='L' else 1)*.5,-1,0.]))
def hinge(d,side):
    d=unit(d); s=unit(side-(side@d)*d); return np.stack([s,d,np.cross(s,d)],1)
def ik(p,t,l1,l2,pole):
    v=t-p; d=min(max(np.linalg.norm(v),abs(l1-l2)+.02),(l1+l2)*.995); v=unit(v)
    c=(l1*l1+d*d-l2*l2)/(2*l1*d); n=pole-(pole@v)*v; n=unit(n)
    k=p+v*l1*c+n*l1*max(0,1-c*c)**.5; return k,p+v*d,unit(np.cross(v,n)) # the last one: the axis of knee or elbow
def pose(pelvis,prot=np.eye(3),spine=np.eye(3),chest=np.eye(3),head=np.eye(3),hands=None,elbow=None,feet=None,knee=None,footyaw=(0,0),footpitch=(0,0),handtwist=(None,None)):
    """hands/feet: dict L/R -> world target of wrist/ankle; elbow/knee: pole vectors"""
    W=[None]*len(B)
    def setw(k,Rw):
        par=B[k][0]; W[k]=(Rw, np.array(pelvis,float) if par<0 else W[par][1]+W[par][0]@np.array(B[k][2]))
    setw(0,prot@W0[0][0])
    setw(7,prot@spine@W0[7][0]); setw(8,prot@spine@chest@W0[8][0]); setw(9,prot@spine@chest@head@W0[9][0])
    for i,s in enumerate('LR'):
        th,ca,fo=(IDX[n+'.'+s] for n in('thigh','calf','foot'))
        setw(th,W0[th][0]); p=W[th][1]
        kp=np.array(knee[s] if knee else FWD,float); k,t,ax=ik(p,np.array(feet[s],float),.4655,.4715,kp)
        setw(th,hinge(k-p,ax)@AX['leg'+s][0].T); setw(ca,np.eye(3))
        W[ca]=(hinge(t-W[ca][1],ax)@AX['leg'+s][1].T,W[ca][1]); setw(fo,rz(footyaw[i])@rx(footpitch[i])@W0[fo][0])
        sh,ua,fa,ha,it=(IDX[n+'.'+s] for n in('shoulder','upperarm','forearm','hand','item'))
        setw(sh,prot@spine@chest@W0[sh][0]); setw(ua,np.eye(3)); p=W[ua][1]
        ep=np.array(elbow[s] if elbow else ((-.5 if s=='L' else .5),-1,-.3),float)
        k,t,ax=ik(p,np.array(hands[s],float),.277,.272,ep)
        W[ua]=(hinge(k-p,ax)@AX['arm'+s][0].T,p); setw(fa,np.eye(3)); W[fa]=(hinge(t-W[fa][1],ax)@AX['arm'+s][1].T,W[fa][1])
        h=BASE[ha] if handtwist[i] is None else BASE[ha]@handtwist[i]
        setw(ha,W[fa][0]@h); setw(it,W[ha][0]@BASE[it])
    q=[]
    for k,b in enumerate(B): q.append(m2q(W[k][0] if b[0]<0 else W[b[0]][0].T@W[k][0]))
    return q,np.array(pelvis)-np.array(B[0][2])
def ease(t): t=min(max(t,0),1); return t*t*(3-2*t)
def mix(a,b,t): return np.array(a,float)*(1-t)+np.array(b,float)*t
def track(t,keys):
    for (t0,v0),(t1,v1) in zip(keys,keys[1:]):
        if t<=t1: return mix(v0,v1,ease((t-t0)/float(t1-t0)))
    return np.array(keys[-1][1],float)
LEG=.0
# ---- on a bench: the feet of the agent stand on the seat, so the legs hang below it
SEAT=.13
def sit_base(ground=False):
    if ground: # crossed legs on the floor
        return dict(pelvis=(0,-.12,.14),feet=dict(L=(.12,.30,.10),R=(-.10,.22,.09)),knee=dict(L=(-1,.35,.25),R=(1,.35,.25)),footyaw=(rad(-50),rad(50)),footpitch=(rad(-25),rad(-25)))
    return dict(pelvis=(0,-.10,SEAT),feet=dict(L=(-.13,.36,-.535),R=(.13,.33,-.535)),knee=dict(L=(-.15,.6,1),R=(.15,.6,1)))
def sit(t,ground=False,hands=None,lean=0,nod=0,look=0):
    b=sit_base(ground); br=sin(2*pi*t/4)*.004
    b['pelvis']=np.array(b['pelvis'])+[0,0,br*.3]
    lean=rad(6)+lean
    h=hands or (dict(L=(-.30,.24,.24),R=(.30,.24,.24)) if ground else dict(L=(-.17,.24,.27),R=(.17,.22,.27)))
    return pose(spine=rx(-lean),chest=rx(-rad(3)-br*2),head=rz(look)@rx(rad(5)-nod+lean*.8),hands=h,elbow=dict(L=(-1,-.5,-.5),R=(1,-.5,-.5)),**b)
MOUTH=lambda g:(.05,.17+(-.02 if g else 0),.70+(.01 if g else 0))
def sit_eat(t,ground=False,drink=False):
    P=6.; k=t%P
    down=(.16,.36,.33) if not drink else (.17,.38,.34)
    keys=[(0,down),(.6,down),(1.5,MOUTH(ground)),(2.3 if not drink else 3.0,MOUTH(ground)),(3.2 if not drink else 3.9,down),(P,down)]
    if drink: keys=[(0,down),(.5,down),(1.2,(.12,.45,.62)),(1.8,(.12,.45,.62)),(2.4,MOUTH(ground)),(3.6,MOUTH(ground)),(4.5,down),(P,down)]
    r=track(k,keys); up=max(0,(r[2]-.33)/.34)
    l=(-.17,.30,.30) if not ground else (-.28,.24,.24)
    tilt=(ease((k-2.3)/.5)*(1-ease((k-3.4)/.4)) if drink else 0)
    return sit(t,ground,dict(L=l,R=r),lean=rad(3)*up,nod=-rad(12)*tilt+rad(5)*(1-up),look=0)
def stand_base(sway=0): return dict(pelvis=(sway,-.10,.905),feet=dict(L=(-.12,-.06,.045),R=(.13,-.10,.045)),knee=dict(L=(-.15,1,0),R=(.2,1,0)),footyaw=(rad(12),rad(-14)))
def stand_eat(t,drink=False):
    k=t%5.; low=(.20,.22,1.12); m=(.05,.10,1.49)
    if drink: keys=[(0,low),(.4,low),(1.0,(.14,.38,1.45)),(1.5,(.14,.38,1.45)),(2.1,m),(3.2,m),(4.0,low),(5,low)]
    else: keys=[(0,low),(.6,low),(1.4,m),(2.2,m),(3.1,low),(5,low)]
    r=track(k,keys); b=stand_base(.01*sin(2*pi*t/5)); tilt=(ease((k-2.0)/.5)*(1-ease((k-3.0)/.4)) if drink else 0)
    return pose(spine=rx(rad(1)),head=rx(rad(12)*tilt),hands=dict(L=(-.27,.02,.92),R=r),elbow=dict(L=(-.6,-1,0),R=(.8,-.6,-.6)),**b)
def dance(t,woman=False):
    # eight beats of half a second: step to the side, close, heel; the same back. Hands on the hips / arms up and open.
    T=8.; b=t/.5; w=2*pi*t
    side=sin(2*pi*t/4.)*.22
    hop=abs(sin(pi*b/2*1.0))*.035
    yaw=rad(18)*sin(2*pi*t/4.+.6); roll=rad(4)*sin(2*pi*t/2.)
    def foot(sg,ph):
        x=sin(2*pi*(t+ph)/4.)*.22; u=max(0,sin(2*pi*(t+ph)/2.+pi/2*(1 if sg<0 else -1)))
        return (sg*.13+x,-.08+.05*u,.045+.16*u)
    f=dict(L=foot(-1,.18),R=foot(1,-.18))
    px=side; half=ease((t%T-3.6)/.8)*(1-ease((t%T-7.4)/.6))
    sw=sin(2*pi*t/2.)
    hip=dict(L=(px-.25,-.10,1.03),R=(px+.25,-.10,1.03))
    up=dict(L=(px-.38+.05*sw,.12,1.72+.06*sw),R=(px+.38+.05*sw,.12,1.72-.06*sw))
    if woman: hip=dict(L=(px-.36,.10,.95+.05*sw),R=(px+.36,.10,.95-.05*sw)); up=dict(L=(px-.42,.18,1.45+.08*sw),R=(px+.42,.18,1.45-.08*sw))
    h={s:mix(hip[s],up[s],half) for s in 'LR'}
    e=dict(L=(-1,-.35,-.4),R=(1,-.35,-.4))
    return pose((px,-.10,.865+hop),prot=rz(yaw)@ry(roll),spine=rz(-yaw*.4)@ry(-roll*.8),chest=rz(-yaw*.4),head=rz(-yaw*.3)@ry(rad(5)*sw),hands=h,elbow=e,feet=f,knee=dict(L=(-.35,1,0),R=(.35,1,0)),footyaw=(rad(14)+yaw*.5,rad(-14)+yaw*.5),footpitch=(-rad(25)*(f['L'][2]-.045)/.16,-rad(25)*(f['R'][2]-.045)/.16))
def bow(t):
    k=ease(t/1.0)*(1-ease((t-1.9)/1.0)); b=stand_base(); b['pelvis']=(0,-.10-.10*k,.905-.01*k); b['feet']=dict(L=(-.12,-.02,.045),R=(.13,-.12,.045))
    r=mix((.26,.02,.92),(-.05,.22,1.10),k); 
    return pose(spine=rx(-rad(28)*k),chest=rx(-rad(14)*k),head=rx(-rad(10)*k),hands=dict(L=mix((-.27,.02,.92),(-.45,-.22,1.0),k),R=r+np.array([0,.10*k,-.05*k])),elbow=dict(L=(-.6,-1,0),R=(.9,-.5,-.4)),**b)
FPS=30; STEP=3
def wrestle(level):
    # 0 losing .. 4 winning: the clasped hands go to his left when he wins, to his right when he loses. The other one stands 90 cm away.
    k = level - 2
    def at(t):
        shake = .008*sin(2*pi*t)+.005*sin(4*pi*t)
        r = np.array([-.13*k+shake, .37, 1.16-.045*abs(k)+shake])
        lean = rad(12)+rad(4)*k
        return pose((0, -.16, .87), spine=rz(rad(6)*k)@rx(-lean), chest=rx(-rad(4)), head=rx(rad(8)+rad(3)*k), hands=dict(L=(-.22, .02, .98), R=r),
                    elbow=dict(L=(-1, -.5, -.2), R=(.9, -.3, -1)), feet=dict(L=(-.15, .10, .045), R=(.17, -.34, .045)), knee=dict(L=(-.15, 1, 0), R=(.3, 1, 0)), footyaw=(rad(8), rad(-35)))
    return at
def slump(t):
    s = sin(2*pi*t/4)
    return sit(t, True, dict(L=(-.34, .12, .12), R=(.33, .16, .13)), lean=rad(24)+rad(5)*s, nod=-rad(2), look=rad(18)*s)
CLAP = .4 # seconds from one clap to the next, the sound (make_clap_sound.py) keeps the same time
def clap(t, seat=0):
    beat = .5-.5*cos(2*pi*(t/CLAP+.5))           # 0 the hands meet, 1 wide apart; they meet at .2, .6, 1.0 ...
    gap = .055+.15*beat**.8
    if seat: c = np.array([0, .33, .50 if seat == 1 else .48])
    else: c = np.array([0, .33, 1.24])
    c = c+[.01*sin(2*pi*t/2), 0, .012*sin(2*pi*t/2)]
    h = dict(L=c+[-gap, -.02*beat, -.015*beat], R=c+[gap, 0, .025*beat])
    flat = (ry(rad(-55)), ry(rad(55))) # palm to palm
    if seat:
        b = sit_base(seat == 2)
        return pose(spine=rx(-rad(5)), chest=rx(-rad(3)), head=rx(rad(5)), hands=h, elbow=dict(L=(-1, -.6, -.7), R=(1, -.6, -.7)), handtwist=flat, **b)
    return pose(spine=rx(rad(1)), head=rx(rad(2)*sin(2*pi*t/2)), hands=h, elbow=dict(L=(-1, -.6, -.7), R=(1, -.6, -.7)), handtwist=flat, **stand_base(.008*sin(2*pi*t/4)))
CLIPS=[('sit',0,8,lambda t:sit(t,look=rad(14)*sin(2*pi*t/8))),('sit_eat',300,6,lambda t:sit_eat(t)),('sit_drink',600,6,lambda t:sit_eat(t,drink=True)),
 ('stand_eat',900,5,lambda t:stand_eat(t)),('stand_drink',1100,5,lambda t:stand_eat(t,True)),('dance_m',1300,8,lambda t:dance(t)),('dance_w',1600,8,lambda t:dance(t,True)),
 ('bow',1900,3,bow),('ground',2000,8,lambda t:sit(t,True,look=rad(14)*sin(2*pi*t/8))),('ground_eat',2300,6,lambda t:sit_eat(t,True)),('ground_drink',2600,6,lambda t:sit_eat(t,True,True)),
 ('slump',3600,4,slump),('clap',3800,4,clap),('sit_clap',4000,4,lambda t:clap(t,1)),('ground_clap',4200,4,lambda t:clap(t,2))]+[('wrestle_%d'%k,3000+100*k,1,wrestle(k)) for k in range(5)]
CLIPS.sort(key=lambda c: c[1])
def build():
    fr=[]
    for n,s,L,f in CLIPS:
        for j in range(0,int(L*FPS)+1,STEP): fr.append((s+j,)+f(j/float(FPS)))
    return fr
def write(fn, name='coop_social'):
    fr=build(); st=lambda s:struct.pack('<i',len(s))+s.encode(); o=st('rfver ')+struct.pack('<i',1)+st('skeleton_anim')+struct.pack('<i',1)+st(name)+struct.pack('<i',len(B))
    for k in range(len(B)):
        o+=struct.pack('<i',len(fr)); prev=None
        for n,q,r in fr:
            v=q[k]
            if prev is not None and v@prev<0: v=-v
            prev=v; o+=struct.pack('<i4f',n,*v)
    o+=struct.pack('<i',len(fr))+b''.join(struct.pack('<i3f',n,*r) for n,q,r in fr)+st('end')
    open(fn,'wb').write(o); return fr

if __name__ == '__main__':
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / 'module_files/Resource/coop_social.brf'
    target.parent.mkdir(parents=True, exist_ok=True)
    print(target, len(write(target)), 'frames')
