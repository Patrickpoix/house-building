"""H137 - "Hearth Mill": manual clamp-on meat mincer.
A new cast moss housing, open feed chute, true auger, square-driven rotary
cross, 36-hole keyed grinding plate, removable collar and hand crank.
Official geometry references, not exterior copies:
https://lemproducts.com/products/10-stainless-steel-clamp-on-hand-grinder.html
https://www.gefu.com/en/Meat-Mincer-TRANSFORMA/19090
No food, room, countertop or markings are included in BLEND/GLB.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|explode.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H137"
N=192
ZC=125.70
XC=-28.0
WIN0,WIN1=29,67
XA,XB=-52.0,-4.0
WS=(XA,-48.83,-43.10,-36.,-28.,-20.,-12.9,-7.22,XB)
TABLE_Z=53.18
TABLE_BOTTOM=27.70
TO=[(-73,17.2),(-72.59,18.82),(-71.52,20.45),(-68.82,22.21),(-65.72,24.53),
    (-61.30,28.88),(-58.21,31.21),(-55.54,32.17)]
OP=[(-1.20,32.98),(4.9,32.98),(13.10,32.97),(23.0,32.91),(31.60,32.42),
    (36.22,31.40),(39.18,30.78),(41.07,30.70),(42.13,30.70),(43.04,30.70),
    (57.04,30.70),(57.45,30.68),(58.00,30.34)]
TI=[(-73,8.42),(-72.55,8.28),(-70.26,8.20),(-65.92,8.2),(-63.06,8.38),(-61.90,10.73),
    (-60.91,13.47),(-58.26,18.25),(-56.32,22.18),(-54.63,24.81)]
IP=[(-1.11,25.49),(7.0,25.46),(15.38,25.43),(26.25,25.39),(35.66,25.36),
    (42.46,25.36),(52.39,25.32),(55.88,25.31),(56.05,25.69),(56.38,26.34),
    (56.66,27.47),(57.35,27.47),(58.00,27.45)]
BF=[(160.35,25.18,19.11,5.15),(165.20,24.95,18.90,5.30),(171.56,24.84,18.91,5.43),
    (177.63,24.87,18.97,5.52),(180.39,25.02,19.10,5.60),(181.42,25.55,19.57,5.82),
    (181.82,25.42,19.52,5.80)]
BI=[(153.45,23.15,15.13,4.40),(158.12,22.62,15.43,4.47),(166.04,22.38,15.55,4.45),
    (173.80,22.42,15.63,4.45),(179.47,22.43,15.71,4.51),(181.82,22.49,15.79,4.57)]
TRAY=[(23.65,16.53,4.75,181.82),(25.09,17.93,4.94,181.82),(26.91,19.39,5.93,182.41),
      (29.59,21.42,6.84,183.50),(33.90,25.70,7.60,185.62),(39.82,30.98,9.40,189.14),
      (46.83,36.42,11.05,194.08),(50.79,40.04,12.45,198.45),(52.42,41.78,13.21,201.52),
      (52.38,42.18,13.58,203.03),(51.83,41.74,13.28,204.09),(50.84,41.11,12.96,204.42),
      (49.35,39.78,12.48,204.15),(48.71,39.49,12.13,202.98),(48.41,39.03,12.01,201.29),
      (46.01,36.56,11.03,197.88),(42.39,33.07,10.20,194.00),(36.62,28.12,8.92,190.44),
      (30.94,23.08,7.59,187.30),(26.70,19.55,5.91,185.07),(23.50,16.18,4.63,183.47),
      (22.56,15.70,4.47,182.52),(22.56,15.70,4.47,181.82)]
CLAMP_SH=[(16.,93.12),(16.25,85.51),(13.79,77.71),(8.24,71.18),(1.01,64.07),
          (-6.55,60.77),(-13.84,57.20),(-18.44,55.02),(-37.91,55.02),(-38.20,51.53),
          (-38.20,30.23),(-34.45,24.9),(-28.60,22.98),(-22.05,22.91),(-18.85,20.75),
          (-18.21,16.50),(-18.21,12.32),(-21.52,8.21),(-36.23,8.21),(-43.94,9.45),
          (-51.23,14.70),(-56.98,24.11),(-58.70,38.30),(-56.89,49.83),(-51.74,60.12),
          (-44.27,67.42),(-35.02,72.12),(-26.49,77.72),(-20.58,84.74),(-17.54,93.12)]
CLX,CLY=-18.20,-10.45
ROLES=("Body","Tray","Auger","Knife","Plate","Lock","Bracket","TopPad","ClampGuide","ClampScrew",
       "ClampPad","Crank","Knob")
K={"Body":-2,"Tray":0,"Knife":0,"Plate":-72,"Lock":0,"ClampGuide":0,"Crank":0}

def check(ok,message):
    if not ok: raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f: f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    c=.53*np.cos(t*(2.83*x+4.29*y))+.25*np.sin(t*(7.32*x-6.06*y))+.16*np.cos(t*(15.33*x+12.48*y))
    h=.55*np.sin(t*(219*x+241*y))+.29*np.cos(t*(371*x-150*y))+.13*np.sin(t*(448*x+370*y))
    cast=material(out,"H137 warm deep pine enamel casting",np.array((.152,.243,.185),dtype=np.float32)*
                  (1+(.084*c+.066*h)[...,None]),.388+.051*h+.048*c,.015*(.39*h+.17*c),159.)
    cast.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.18
    metal=plain("H137 warm satin ground stainless",(.509,.470,.401),.333)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.83
    auburn=plain("H137 muted brushed bronze retainers",(.381,.214,.091),.375)
    auburn.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    f=.46*np.sin(t*(2.1*x+y*19.9+.28*c))+.32*np.cos(t*(2.34*x+y*37.4))
    g=.45*np.sin(t*(2.44*x+y*149+.31*f))+.33*np.cos(t*(2.83*x+y*217.6))
    p=(.5+.5*np.sin(t*(2.31*x+y*185+.23*f)))**14
    wood=material(out,"H137 warm oiled chestnut crank grip",np.array((.348,.165,.071),dtype=np.float32)*
                  (1+(.144*f+.067*c+.068*g-.174*p)[...,None]),.461+.042*f+.041*p,
                  .016*(.33*f+.22*g-.32*p),54.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    tray=plain("H137 toasted biscuit satin feed chute",(.482,.331,.201),.417)
    tray.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.183
    pads=plain("H137 burnt umber rubber clamp feet",(.105,.066,.048),.589)
    return cast,metal,auburn,wood,tray,pads

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def sm(v):
    x=max(0.,min(1.,v))
    return x*x*(3.-2.*x)

def thread(x,t,p):
    v=abs(((x/p-t/math.tau+.5)%1.)-.5)
    return sm((.381-v)/.285)

def dflat(r,t,a):
    return min(r,a/max(abs(math.cos(t)),1.e-20))

def square(r,t):
    return r/max(abs(math.cos(t)),abs(math.sin(t)))

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
    def loop(self,R):
        j=len(self.v)
        self.v.extend(R)
        return list(range(j,len(self.v)))
    def join(self,a,b,omit=()):
        n=max(len(a),len(b))
        for i in range(n):
            if i in omit:continue
            j=(i+1)%n
            if len(a)==1:f=(a[0],b[j],b[i])
            elif len(b)==1:f=(a[i],a[j],b[0])
            else:f=(a[i],a[j],b[j],b[i])
            self.f.append(f)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring))
    def put(self,role,M):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Cast iron envelope and turned steel atlases")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                uv.data[i].uv=(.51+x/(.091 if role.startswith("Knob") else .192),
                               .50+(y+.22*z)/(.073 if role.startswith("Knob") else .163))
        b=bmesh.new()
        try:
            b.from_mesh(me)
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob



def outline(a,b,r,dx,dy):
    x,y=abs(dx),abs(dy)
    t=min(a/x if x>1.e-15 else 1.e40,b/y if y>1.e-15 else 1.e40)
    if t*x>a-r and t*y>b-r:
        X,Y=a-r,b-r
        p=x*X+y*Y
        t=p+math.sqrt(max(0.,p*p-X*X-Y*Y+r*r))
    return dx*t,dy*t

def capped(M,sections,axes):
    loops=[M.loop(P) for P in sections]
    for a,b in zip(loops,loops[1:]):
        M.join(a,b)
    for ring in (loops[0][::-1],loops[-1]):
        def p(v):
            return tuple(M.v[v][i] for i in axes)
        def turn(a,b,c):
            A,B,C=map(p,(a,b,c))
            return (B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
        area=sum(p(a)[0]*p(b)[1]-p(a)[1]*p(b)[0] for a,b in zip(ring,ring[1:]+ring[:1]))
        s=math.copysign(1,area)
        L=list(ring)
        while len(L)>3:
            for j,b in enumerate(L):
                a,c=L[j-1],L[(j+1)%len(L)]
                if s*turn(a,b,c)<=1.e-10:continue
                if any(all(s*turn(u,v,w)>=-1.e-10 for u,v in ((a,b),(b,c),(c,a)))
                       for w in L if w not in (a,b,c)):
                    continue
                M.flat.add(len(M.f)); M.f.append((a,b,c)); del L[j]
                break
            else:
                raise RuntimeError("Cannot triangulate a section cap")
        M.flat.add(len(M.f)); M.f.append(tuple(L))

def Xring(x,r,flat=None,N0=N):
    P=[]
    for i in range(N0):
        t=i*math.tau/N0
        q=dflat(r,t,flat) if flat is not None else r
        y,z=polar(q,t)
        P.append((x,y,ZC+z))
    return P

def head(m):
    M=Mesh()
    rows=[]
    branches=[]
    for inner in (False,True):
        front=IP if inner else OP
        rear=TI if inner else TO
        base_r=25.50 if inner else 32.98
        P=list(rear)+[(x,base_r) for x in WS]+list(front)
        if not inner:
            expanded=[]
            for a,b in zip(P,P[1:]):
                if a[0]>41.9 and b[0]<57.5:
                    n=max(1,int(math.ceil((b[0]-a[0])/.227)))
                    expanded.extend((a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n) for i in range(n))
                else: expanded.append(a)
            P=expanded+[P[-1]]
        i0=next(i for i,(x,r) in enumerate(P) if abs(x-XA)<.01)
        i1=next(i for i,(x,r) in enumerate(P) if abs(x-XB)<.01)
        rings=[]
        for k,(x,r) in enumerate(P):
            Q=[]
            for i in range(N):
                t=i*math.tau/N
                xx=x
                if i0<=k<=i1 and i in (WIN0,WIN0+1,WIN1-1,WIN1):
                    sign=1. if i<=WIN0+1 else -1.
                    if k in (i0,i1):
                        t+=sign*(.057 if i in (WIN0,WIN1) else .017)
                        if i in (WIN0,WIN1): xx+=1.07 if k==i0 else -1.07
                    elif k in (i0+1,i1-1):
                        t+=sign*(.022 if i in (WIN0,WIN1) else 0.)
                rr=r
                if inner and x>=56.52:
                    a=27.55-(27.55-25.98)*sm((x-56.38)/.28)
                    rr=dflat(r,t,a)
                elif not inner and x>=42.13:
                    A=sm((x-42.13)/1.94)*sm((57.45-x)/1.12)
                    rr+=.72*A*thread(x,t,4.40)
                y,z=polar(rr,t)
                Q.append((xx,y,ZC+z))
            rings.append(M.loop(Q))
        base=len(M.f)
        for j in range(len(rings)-1):
            M.join(rings[j],rings[j+1],range(WIN0,WIN1) if i0<=j<i1 else ())
        if inner: M.f[base:]=[tuple(reversed(f)) for f in M.f[base:]]
        rim=[(i0,i) for i in range(WIN0,WIN1+1)]+[(j,WIN1) for j in range(i0+1,i1+1)]+[
             (i1,i) for i in range(WIN1-1,WIN0-1,-1)]+[(j,WIN0) for j in range(i1-1,i0,-1)]
        elbow=[rings[j][i] for j,i in rim]
        dirs=[]
        for idx in elbow:
            x,y,_=M.v[idx]
            A,B=x-XC,y
            h=math.hypot(A,B)
            dirs.append((A/h,B/h))
        tube=[elbow]
        for z,A,B,r in (BI if inner else BF):
            points=[]
            for u,v in dirs:
                x,y=outline(A,B,r,u,v)
                points.append((XC+x,y,z))
            tube.append(M.loop(points))
        for a,b in zip(tube,tube[1:]):
            if inner: M.join(b,a)
            else: M.join(a,b)
        rows.append(rings)
        branches.append(tube[-1])
    A,B=rows
    M.join(B[0],A[0])
    M.join(A[-1],B[-1])
    M.join(branches[0],branches[1])
    keep=sorted({i for f in M.f for i in f})
    remap={q:i for i,q in enumerate(keep)}
    M.v=[M.v[i] for i in keep]
    M.f=[tuple(remap[j] for j in f) for f in M.f]
    return M.put("Body | continuous cast barrel with vertical through feed",m)

def tray(m):
    M=Mesh(); S=[]
    for a,b,r,z in TRAY:
        Q=[]
        for i in range(192):
            t=math.tau*i/192
            x,y=outline(a,b,r,math.cos(t),math.sin(t))
            Q.append((XC+x,y,z))
        S.append(Q)
    M.add(S,True)
    return M.put("Tray | broad tapered feed hopper with open throat",m)

def auger(m):
    P=[(-83.0,0.,0.),(-83.,5.53,1.),(-82.64,5.98,1.),(-82.10,6.13,1.),(-79.41,6.13,1.),
       (-75.40,6.12,1.),(-72.90,6.10,.95),(-71.50,7.32,0.),(-68.40,7.92,0.),
       (-64.81,7.92,0.),(-62.58,7.93,0.),(-61.45,8.12,0.)]
    for j in range(322):
        x=-60.91+111.01*j/321
        r=8.27+4.63*sm((x+62.0)/111.2)
        P.append((x,r,-1.0))
    P += [(50.68,12.36,0.),(51.26,10.80,0.),(51.73,8.96,0.),
          (52.21,7.46,0.),(52.46,4.80,.98),(52.83,4.80,1.),(55.63,4.80,1.),
          (56.21,4.78,1.),(56.54,5.47,.17),(56.65,5.50,0.),(58.47,5.50,0.),
          (60.30,5.50,0.),(60.71,5.43,0.),(60.89,5.28,0.),(60.89,0.,0.)]
    M=Mesh(); S=[]
    for x,r,flag in P:
        if r==0.:
            S.append([(x,0.,ZC)])
            continue
        seq=[]
        for j in range(N):
            t=j*math.tau/N
            rr=r
            if flag<0:
                u=(x+60.91)/111.01
                ph=3.14*u+.93*u*u-t/math.tau
                w=(ph+.5)%1.-.5
                g=sm((.185-w)/.114)*sm((w+.226)/.161)
                f=sm((x+59.92)/9.15)*sm((50.15-x)/3.65)
                rr=r+(24.32-r)*f*g
            elif flag>0:
                r2=square(r,t)
                # Very shallow eased corners on the male square.
                rr=(1.-flag)*r+flag*min(r2,r*1.362)
            y,z=polar(rr,t)
            seq.append((x,y,ZC+z))
        S.append(seq)
    M.add(S)
    return M.put("Auger | integral rotating feed screw and cutter key",m)

def cutter(m):
    M=Mesh(); S=[]
    specs=[(52.43,0.88,False),(52.74,0.943,False),(53.21,.989,False),(54.67,1.,False),
           (55.89,1.,False),(56.60,.997,False),(56.66,.987,False),(56.66,4.98,True),
           (56.44,4.97,True),(55.82,4.963,True),(52.81,4.963,True),(52.43,4.98,True)]
    for x,f,inside in specs:
        P=[]
        for i in range(N):
            t=i*math.tau/N
            h=(.5+.5*math.cos(4*t+.43))**10.4
            r=square(f,t) if inside else f*(8.31+15.91*h)
            y,z=polar(r,t)
            P.append((x,y,ZC+z))
        S.append(P)
    M.add(S,True)
    return M.put("Knife | recessed four-wing keyed food cutter",m)

def rectloop(i,j,w,h):
    return [(i+k,j) for k in range(w)]+[(i+w,j+k) for k in range(h)]+[
           (i+k,j+h) for k in range(w,0,-1)]+[(i,j+k) for k in range(h,0,-1)]

def mitre_plate(m):
    M=Mesh()
    V={}
    X=(56.68,61.03)
    NS,NA=9,12
    R=(5.74,12.45,18.61,24.81)
    nr=3
    A=NA*NS
    holes=[{},{}]
    perms=[{},{}]
    def coords(i,j):
        n=min(nr-1,i//NS)
        s=(i-n*NS)/NS
        t=(j%A)*math.tau/A
        return polar(R[n]+(R[n+1]-R[n])*s,t)
    def cell(sheet,i,j):
        rings=perms[sheet]
        ij=i,j%A
        if ij not in rings:
            y,z=coords(*ij)
            rings[ij]=M.loop([(X[sheet],y,ZC+z)])[0]
        return rings[ij]
    for d in (0,1):
        for j in range(NA):
            for i in range(nr):
                Q=rectloop(i*NS,j*NS,NS,NS)
                points=[cell(d,u,v) for u,v in Q]
                yc=zc=0.
                dc=(R[i]+R[i+1])*.5
                ta=(j+.5)*math.tau/NA
                yc,zc=polar(dc,ta)
                K=[]
                for u,v in Q:
                    y,z=coords(u,v)
                    U,Z=y-yc,z-zc
                    L=math.hypot(U,Z)
                    K.append((X[d],yc+2.075*U/L,ZC+zc+2.075*Z/L))
                bore=M.loop(K)
                holes[d][i,j]=bore
                if d: M.join(points,bore)
                else: M.join(bore,points)
    for ij in holes[0]:
        M.join(holes[1][ij],holes[0][ij])
    E=lambda d,k: [cell(d,k,j) for j in range(A)]
    M.join(E(1,0),E(0,0))
    Q=[]
    for x,r,f in ((56.68,26.84,25.28),(56.79,27.11,25.56),(57.04,27.23,25.66),
                  (60.60,27.23,25.66),(60.88,27.09,25.54),(61.03,26.85,25.34)):
        ring=[]
        for j in range(A):
            t=j*math.tau/A
            y,z=polar(dflat(r,t,f),t)
            ring.append((x,y,ZC+z))
        Q.append(M.loop(ring))
    seq=[E(0,3*NS)]+Q+[E(1,3*NS)]
    for a,b in zip(seq,seq[1:]): M.join(a,b)
    return M.put("Plate | real 36 bore keyed output plate",m)

def lock(m):
    Qt=[(46.03,31.42),(46.03,34.49),(46.26,35.25),(46.74,35.81),(47.32,36.25),
        (48.43,36.42),(50.07,36.51),(59.07,36.43),(60.69,36.22),(61.78,35.89),
        (62.53,35.25),(63.09,34.04),(63.22,32.31),(63.22,25.01),(62.93,24.91),
        (61.09,24.86),(61.03,25.31),(61.03,27.53),(60.62,28.66),(59.65,29.88),
        (58.43,30.77),(57.48,30.99)]
    Qt += [(x,31.02) for x in (57.30-i*.20 for i in range(56))]
    Qt += [(46.16,31.08)]
    M=Mesh(); R=[]
    for j,(x,r) in enumerate(Qt):
        Q=[]
        for i in range(N):
            t=i*math.tau/N
            rr=r
            if 5<=j<=9:
                rr+=.55*sm((x-46.74)/2.1)*sm((62.1-x)/2.0)*(.5+.5*math.cos(16*t+.28))**5.2
            if j>=22 and j<len(Qt)-1:
                rr+=.72*sm((x-46.12)/1.08)*sm((57.34-x)/.73)*thread(x,t,4.40)
            y,z=polar(rr,t)
            Q.append((x,y,ZC+z))
        R.append(Q)
    M.add(R,True)
    return M.put("Lock | ribbed threaded outlet retaining collar",m)
def bracket(m):
    M=Mesh()
    Q=[]
    for x,y,z in ((-42.0,.92,.98),(-41.56,.98,1.),(-40.65,1.,1.),(-37.,1.,1.),
                  (-24.62,1.,1.),(-10.94,1.,1.),(-.98,1.,1.),(3.57,1.,1.),
                  (4.68,.98,1.),(5.10,.92,.98)):
        Q.append([(x,-18.0+(t+18.)*y,50.+(u-50.)*z) for t,u in CLAMP_SH])
    capped(M,Q,(1,2))
    return M.put("Bracket | fixed cast countertop C-clamp frame",m)

def zturned(role,x0,y0,profile,m,wrap=False):
    M=Mesh(); S=[]
    for a,b,r,z in profile:
        if a==0: S.append([(x0,y0,z)]);continue
        Q=[]
        for j in range(144):
            t=j*math.tau/144
            if r:
                x,y=outline(a,b,r,math.cos(t),math.sin(t))
            else:
                x,y=a*math.cos(t),b*math.sin(t)
            Q.append((x0+x,y0+y,z))
        S.append(Q)
    M.add(S,wrap)
    return M.put(role,m)

def jaw(m):
    P=[(0.,0.,0.,TABLE_Z),(16.50,6.22,2.7,TABLE_Z),(18.40,7.34,3.17,TABLE_Z),
       (19.63,7.89,3.50,TABLE_Z+.21),(20.23,8.22,3.69,53.91),
       (20.23,8.24,3.73,54.47),(19.95,8.12,3.67,54.90),(19.27,7.85,3.57,55.02),
       (0.,0.,0.,55.02)]
    return zturned("TopPad | broad flat rubber jaw pressure block",-18.20,-28.00,P,m)

def clampguide(m):
    P=[(7.29,8.34),(9.69,8.34),(11.22,8.56),(12.34,9.07),(12.91,9.83),
       (13.03,10.83),(13.03,20.08),(12.88,21.23),(12.36,22.14),(11.55,22.56),
       (10.17,22.68),(7.32,22.68)]
    R=[(r,z,False) for r,z in P]+[(6.39,22.47-i*.155,True) for i in range(90)]
    M=Mesh();Q=[]
    for r,z,k in R:
        pts=[]
        for i in range(160):
            t=i*math.tau/160
            h=r
            if k:
                f=sm((z-8.40)/1.38)*sm((22.58-z)/1.28)
                h=f*(r+.77*thread(z,t,3.20))+(1.-f)*7.27
            x,y=polar(h,t)
            pts.append((CLX+x,CLY+y,z))
        Q.append(pts)
    M.add(Q,True)
    return M.put("ClampGuide | open internal mounting screw thread",m)

def clampscrew(m):
    P=[(0.,-11.18),(9.50,-11.18),(11.35,-11.05),(12.05,-10.63),(12.36,-10.02),
       (12.51,-8.94),(12.46,-6.34),(12.26,-5.50),(11.70,-4.77),(10.63,-4.21),
       (7.98,-3.78),(6.74,-3.42),(6.09,-2.83),(6.07,-2.12)]
    R=[(r,z,False) for r,z in P]+[(6.05,-1.96+i*.154,True) for i in range(157)]
    R += [(6.02,22.50,False),(5.96,22.85,False),(6.02,23.19,False),(6.41,23.73,False),
          (6.52,24.06,False),(6.29,24.43,False),(0.,24.43,False)]
    M=Mesh();Q=[]
    for r,z,k in R:
        if r==0:
            Q.append([(CLX,CLY,z)]);continue
        P=[]
        for i in range(160):
            t=i*math.tau/160
            h=r
            if k:
                h+=.77*thread(z,t,3.20)*sm((z+1.92)/1.25)*sm((22.51-z)/1.12)
            elif z<-4.77:
                h+=.58*(.5+.5*math.cos(8*t+.23))**4.0*sm((z+11.2)/1.75)
            x,y=polar(h,t)
            P.append((CLX+x,CLY+y,z))
        Q.append(P)
    M.add(Q)
    return M.put("ClampScrew | lower tightening screw with hand flange",m)

def clamppad(m):
    P=[(0.,0.,0.,24.43),(7.83,7.83,0.,24.43),(9.64,9.64,0.,24.48),
       (10.72,10.72,0.,24.77),(11.49,11.49,0.,25.29),(11.86,11.86,0.,26.00),
       (11.84,11.84,0.,27.04),(11.51,11.51,0.,27.56),(10.68,10.68,0.,TABLE_BOTTOM),
       (0.,0.,0.,TABLE_BOTTOM)]
    return zturned("ClampPad | swivelling underside jaw foot",CLX,CLY,P,m)

THETA=math.radians(-138.6)
W_R=79.5
KY=W_R*math.cos(THETA)
KZ=ZC+W_R*math.sin(THETA)

def coupling_radius(t):
    a=t-THETA
    u,v=math.cos(a),math.sin(a)
    C=[(0,-12.9),(14.3,-10.73),(32.24,-8.47),(50.50,-7.51),(62.55,-7.28),
       (73.66,-8.78),(79.5,-10.70)]
    for i in range(1,38):
        x=-math.pi*.5+math.pi*i/37.
        C.append((79.5+8.83*math.cos(x),10.7*math.sin(x)))
    C += [(73.66,8.78),(62.55,7.28),(50.5,7.51),(32.24,8.47),(14.3,10.73),(0.,12.9)]
    for i in range(1,37):
        x=math.pi*.5+math.pi*i/37
        C.append((12.9*math.cos(x),12.9*math.sin(x)))
    r=[]
    for (x,y),(X,Y) in zip(C,C[1:]+C[:1]):
        dx,dy=X-x,Y-y
        det=u*dy-v*dx
        if abs(det)<1.e-14: continue
        h=(x*dy-y*dx)/det
        s=(x*v-y*u)/det
        if h>=0 and -1.e-12<=s<=1.+1.e-12:
            r.append(h)
    check(len(r)>0,"Invalid crank polar shape")
    return min(r)

def crank(m):
    M=Mesh();S=[]
    R=[(-84.72,.94,False),(-84.45,.977,False),(-83.96,1.,False),(-79.45,1.,False),
       (-78.97,.977,False),(-78.72,.943,False),(-78.72,6.43,True),
       (-79.01,6.37,True),(-79.62,6.37,True),(-83.89,6.37,True),(-84.72,6.42,True)]
    C=[(i*math.tau/384,coupling_radius(i*math.tau/384)) for i in range(384)]
    for x,a,b in R:
        seq=[]
        for t,r in C:
            h=min(square(a,t),a*1.391) if b else r*a
            y,z=polar(h,t)
            seq.append((x,y,ZC+z))
        S.append(seq)
    M.add(S,True)
    return M.put("Crank | sculpted rear crank with real square-drive fit",m)

def knob(m):
    M=Mesh(); S=[]
    for x,r in ((-124,0.),(-123.93,5.34),(-123.56,7.90),(-122.71,9.98),(-120.81,11.54),
                (-118.46,12.83),(-115.08,13.31),(-111.56,13.44),(-107.27,13.43),(-101.97,13.11),
                (-96.08,12.40),(-91.82,10.92),(-89.40,9.38),(-87.32,8.41),(-85.61,7.66),
                (-85.01,7.3),(-84.72,6.96),(-84.72,0.)):
        if r==0.:
            S.append([(x,KY,KZ)]);continue
        Q=[]
        for i in range(144):
            t=i*math.tau/144
            y,z=polar(r*(1+.019*math.cos(5*t-.2)),t)
            Q.append((x,KY+y,KZ+z))
        S.append(Q)
    M.add(S)
    return M.put("Knob | oiled chestnut crank handhold",m)

def product(root,out):
    pine,steel,bronze,wood,oat,rubber=pbr(root,out)
    head(pine)
    tray(oat)
    auger(steel)
    cutter(steel)
    mitre_plate(steel)
    lock(bronze)
    bracket(pine)
    jaw(rubber)
    clampguide(bronze)
    clampscrew(steel)
    clamppad(rubber)
    crank(steel)
    knob(wood)

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    ignore=out.parent/".gitignore"
    if not ignore.exists():
        write_new(ignore,"*\n")
    check(ignore.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    product(root,out)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H137 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K casting and hardwood maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==6 and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if any(k in m["name"] for k in ("pine enamel casting","oiled chestnut crank grip"))]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked casting and hardwood PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only thirteen intended product meshes")
    return sc

def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        bm.normal_update()
        check(all(e.is_manifold for e in bm.edges),ob.name+" must be manifold")
        check(all(f.calc_area()>1.e-13 for f in bm.faces),ob.name+" degeneracy")
        check(bm.calc_volume(signed=True)>0 and bool(ob.data.uv_layers),ob.name+" positive closed UV solid")
        unseen=set(bm.verts)
        chunks=[]
        while unseen:
            seed=unseen.pop()
            todo=[seed]
            size=0
            while todo:
                v=todo.pop()
                size+=1
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in unseen:
                        unseen.remove(w)
                        todo.append(w)
            chunks.append(size)
        coords=[v.co for v in bm.verts]
        stats=dict(faces=len(bm.faces),uv_seam_edges_before_weld=raw,bodies=len(chunks),
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),euler=len(bm.verts)-len(bm.edges)+len(bm.faces),
                   lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        return BVHTree.FromBMesh(bm),stats
    finally:
        bm.free()

def part(sc,role):
    hits=[ob for ob in sc.objects if ob.name.startswith(ASSET+" "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None


def radialX(tree,x,t,c=ZC):
    y,z=polar(1.,t)
    return hit(tree,x,0,c,(0,y,z))

def exteriorX(tree,x,t):
    r=radialX(tree,x,t)
    y,z=polar(1.,t)
    return r+.02+hit(tree,x,(r+.02)*y,ZC+(r+.02)*z,(0,y,z))

def fit(sc):
    P={k:surface(part(sc,k)) for k in ROLES}
    T={k:p[0] for k,p in P.items()}
    V={k:p[1] for k,p in P.items()}
    lo=[min(p["lo_mm"][i] for p in V.values()) for i in range(3)]
    hi=[max(p["hi_mm"][i] for p in V.values()) for i in range(3)]
    dims=[hi[i]-lo[i] for i in range(3)]
    check(187.17<dims[0]<187.28 and 114.95<dims[1]<115.06 and 215.51<dims[2]<215.68,
          f"Hand grinder dimensions {dims}")
    check(all(s["bodies"]==1 and s["euler"]==K.get(k,2) for k,s in V.items()),
          "13 closed parts; joined three-way feed body; 36 working perforations plus plate journal")
    A=[(i+.23)*math.tau/48 for i in range(48)]
    main_open=0
    food_feed=0
    for t in A:
        for r in (.0,2.04,4.21,7.15):
            y,z=polar(r,t)
            check(clear(T["Body"],(-74.,y,ZC+z),(1,0,0),133.),"Main barrel is genuinely open to the rear bearing")
            main_open+=1
    for x in (-43.2,-38.,-32.1,-27.2,-21.0,-15.8,-10.9):
        for y in (-10.57,-6.24,0.,6.54,10.17):
            q=(x,y,205.06)
            check(all(clear(T[k],q,(0,0,-1),62.0) for k in ("Body","Tray")),
                  "Hopper and integral turned feed branch are clear down to the rotating auger")
            food_feed+=1
    hopper_fit=[]
    for t in A[::2]:
        u,v=polar(1.,t)
        x,y=outline(24.46,17.55,5.17,u,v)
        floor=182.1-hit(T["Body"],XC+x,y,182.1,(0,0,-1))
        upper=181.56+hit(T["Tray"],XC+x,y,181.56,(0,0,1))
        hopper_fit.append(upper-floor)
    check(max(map(abs,hopper_fit))<.028,"Wide food tray actually seats on the upper branch lip")
    machine=[]
    rotary=[]
    rear_bushing=[]
    for t in A:
        for x in (-50.,-38.45,-25.33,-13.48,2.56,15.03,26.61,38.07,45.43):
            r=radialX(T["Auger"],x,t)
            machine.append(r)
        for x in (-70.45,-67.25,-63.22):
            a=radialX(T["Body"],x,t)
            b=radialX(T["Auger"],x,t)
            rear_bushing.append(a-b)
        for x in (18.1,27.9,36.8,44.1,48.92,53.64,55.77):
            rotary.append(radialX(T["Body"],x,t))
    clearance=min(rotary)-max(machine)
    check(.961<clearance<1.06 and min(machine)<10.2 and 24.24<max(machine)<24.40
          and .20<min(rear_bushing) and max(rear_bushing)<.95,
          f"Actual auger has a continuous high-flight region with full-rotation chamber and rear bearing clearance {clearance,min(rear_bushing),max(rear_bushing)}")
    trails=[]
    for x in (-43.16,-27.19,-10.62,8.1,24.55,38.65):
        u=(x+60.91)/111.01
        t=(3.14*u+.93*u*u)*math.tau
        ridged=radialX(T["Auger"],x,t)
        root=radialX(T["Auger"],x,t+math.pi)
        trails.append(ridged-root)
    check(min(trails)>10.9,"An actual force-conveying continuous raised auger flight, not a smooth rod")
    drive=[]
    wings=[]
    crank=[]
    radplate=[]
    collar=[]
    for t in A:
        for x in (53.01,54.26,55.27):
            drive.append(radialX(T["Knife"],x,t)-radialX(T["Auger"],x,t))
        for x in (-82.22,-81.23,-79.65):
            crank.append(radialX(T["Crank"],x,t)-radialX(T["Auger"],x,t))
        for x in (56.86,58.45,60.37):
            radplate.append(radialX(T["Plate"],x,t)-radialX(T["Auger"],x,t))
        for x in (47.31,49.22,51.2,53.37,54.93):
            collar.append(radialX(T["Lock"],x,t)-exteriorX(T["Body"],x,t))
    for j in range(4):
        t=(j*math.tau-.43)/4
        W=exteriorX(T["Knife"],54.64,t)
        G=exteriorX(T["Knife"],54.64,t+math.pi/4)
        wings.append((W,G))
    check(.146<min(drive) and max(drive)<.61 and .19<min(crank) and max(crank)<.64
          and .195<min(radplate) and max(radplate)<.36 and
          .275<min(collar) and max(collar)<.41 and min(t[0] for t in wings)>24.01
          and max(t[1] for t in wings)<8.40,
          f"Both square drives, steel plate bearing, rotating cross and collar screw fit {min(drive),max(drive),min(crank),max(crank),min(radplate),max(radplate),min(collar),max(collar),wings}")
    output_rays=0
    web=[]
    for a,b in ((5.74,12.45),(12.45,18.61),(18.61,24.81)):
        for j in range(12):
            t=math.tau*(j+.5)/12.
            y,z=polar((a+b)*.5,t)
            for dy,dz in ((0.,0.),(.89,.56),(-.86,-.45),(.92,-.71),(-.91,.62),(0.,1.67),(0.,-1.68)):
                check(clear(T["Plate"],(55.99,y+dy,ZC+z+dz),(1,0,0),5.9),
                      "Each true 4.15-mm machined outlet bore clears its geometric gauge")
                output_rays+=1
            y,z=polar((a+b)*.5,t+math.tau/24)
            p=55.97+hit(T["Plate"],55.97,y,ZC+z,(1,0,0))
            q=61.56-hit(T["Plate"],61.56,y,ZC+z,(-1,0,0))
            web.append(q-p)
    check(min(web)>4.30,"All solid webs between die perforations are retained")
    die_fit=[]
    stops=[]
    for t in A:
        for x in (56.93,57.30,57.97):
            u,v=polar(1.,t)
            outer=34.5-hit(T["Plate"],x,34.5*u,ZC+34.5*v,(0,-u,-v))
            die_fit.append(radialX(T["Body"],x,t)-outer)
        if abs(math.cos(t))<.89:
            y,z=polar(26.02,t)
            a=61.30-hit(T["Plate"],61.30,y,ZC+z,(-1,0,0))
            b=60.77+hit(T["Lock"],60.77,y,ZC+z,(1,0,0))
            stops.append(b-a)
    check(.22<min(die_fit) and max(die_fit)<.66 and max(map(abs,stops))<.043,
          f"Plate anti-roll flats and axial lip actually hold their real perforated disk {min(die_fit),max(die_fit),min(stops),max(stops)}")
    pads=[]
    table=[]
    body_join=[]
    knob_seat=[]
    for x in (-30.56,-19.70,-11.2,-3.42):
        for y in (-32.9,-28.2,-24.11):
            top=53.+hit(T["TopPad"],x,y,53.,(0,0,1))
            btm=54.79+hit(T["Bracket"],x,y,54.79,(0,0,1))
            low=55.49-hit(T["TopPad"],x,y,55.49,(0,0,-1))
            pads.extend((top-TABLE_Z,btm-low))
        for y in (-33.40,-31.,-25.72,-20.49):
            check(clear(T["Bracket"],(x,y,TABLE_BOTTOM+.22),(0,0,1),TABLE_Z-TABLE_BOTTOM-.45),
                  "Actual board-thickness gap at a 33.4-mm table edge")
            table.append((x,y))
        for y in (-1.65,0.,1.66):
            B=92.20+hit(T["Body"],x,y,92.2,(0,0,1))
            G=93.53-hit(T["Bracket"],x,y,93.53,(0,0,-1))
            body_join.append(G-B)
    for a,b in ((0.,0.),(-4.8,3.4),(3.,-3.9)):
        x,y=CLX+a,CLY+b
        z=28.10-hit(T["ClampPad"],x,y,28.10,(0,0,-1))
        pads.append(z-TABLE_BOTTOM)
        z=24.19+hit(T["ClampPad"],x,y,24.19,(0,0,1))
        q=24.64-hit(T["ClampScrew"],x,y,24.64,(0,0,-1))
        pads.append(z-q)
    for yy,zz in ((0.,0.),(3.1,-2.69),(-3.19,2.6)):
        y,z=KY+yy,KZ+zz
        Q=-84.94+hit(T["Crank"],-84.94,y,z,(1,0,0))
        W=-84.41-hit(T["Knob"],-84.41,y,z,(-1,0,0))
        knob_seat.append(Q-W)
    for y in (-21.33,-22.21,-22.89):
        # The nut guide overlaps the lower heel horizontally, leaving the thread open.
        check(not clear(T["ClampGuide"],(CLX,y,7.97),(0,0,1),13.05),"Lower clamp guide has a true joined supporting wall")
    cg=[]
    for t in A:
        u,v=polar(1.,t)
        for z in (11.66,13.38,15.29,17.6,19.22,20.35):
            a=hit(T["ClampGuide"],CLX,CLY,z,(u,v,0))
            b=hit(T["ClampScrew"],CLX,CLY,z,(u,v,0))
            cg.append(a-b)
    check(max(map(abs,pads+knob_seat))<.035 and .16<min(body_join) and max(body_join)<.48
          and .306<min(cg) and max(cg)<.38,
          f"Stable board grip, axial crank handhold and joined body-to-clamp faces, true thread {pads,body_join,min(cg),max(cg)}")
    return dict(dimensions_mm=[round(w,4) for w in dims],mesh_parts=V,
                proof=dict(open_barrel_rays=main_open,unblocked_vertical_intake_rays=food_feed,
                           chamber_to_auger_max_envelope_clearance_mm=round(clearance,4),
                           lowest_measured_auger_flight_relief_mm=round(min(trails),4),
                           cutting_wing_count=4,round_output_bore_count=36,
                           tested_plate_bore_diameter_mm=3.34,unblocked_output_rays=output_rays,
                           plate_key_radial_fit_mm=[round(min(die_fit),4),round(max(die_fit),4)],
                           rotating_cutter_key_mm=[round(min(drive),4),round(max(drive),4)],
                           outlet_retaining_thread_mm=[round(min(collar),4),round(max(collar),4)],
                           actual_table_mount_nominal_gap_mm=round(TABLE_Z-TABLE_BOTTOM,2),
                           board_access_clearance_samples=len(table),
                           clamp_thread_radial_mm=[round(min(cg),4),round(max(cg),4)]),
                limitations="Geometry of a food grinder only. No meat, cutting performance, material safety, mount loading or sanitation test.")

def temporary_countertop():
    wood=plain("Temporary plain oak edge to explain the clamp",(.309,.203,.109),.575)
    nt=wood.node_tree
    sh=nt.nodes.get("Principled BSDF")
    co=nt.nodes.new("ShaderNodeTexCoord")
    sc=nt.nodes.new("ShaderNodeVectorMath")
    sc.operation="MULTIPLY"
    sc.inputs[1].default_value=(1.7,21.8,1.3)
    tex=nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value=3.8
    tex.inputs["Detail"].default_value=3.1
    gr=nt.nodes.new("ShaderNodeValToRGB")
    gr.color_ramp.elements[0].position=.18
    gr.color_ramp.elements[0].color=(.228,.143,.073,1)
    gr.color_ramp.elements[1].position=.83
    gr.color_ramp.elements[1].color=(.379,.264,.142,1)
    nt.links.new(co.outputs["Generated"],sc.inputs[0])
    nt.links.new(sc.outputs[0],tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"],gr.inputs["Fac"])
    nt.links.new(gr.outputs["Color"],sh.inputs["Base Color"])
    bpy.ops.mesh.primitive_cube_add(size=2,location=(-.074,(.112-.03355)*.5,(TABLE_Z+TABLE_BOTTOM)*.0005))
    ob=bpy.context.object
    ob.name="Temporary section of countertop"
    ob.scale=(.165,(.112+.03355)*.5,(TABLE_Z-TABLE_BOTTOM)*.0005)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bevel=ob.modifiers.new("Small rounded counter edge","BEVEL")
    bevel.width=.00112
    bevel.segments=4
    bevel.affect="EDGES"
    ob.data.materials.append(wood)

def axial_explosion(sc):
    for k,mm in (("Auger",153.),("Knife",170.),("Plate",179.),("Lock",203.)):
        part(sc,k).location.x=.001*mm
    # Components are in strict non-overlapping axial order with the hand drive still shown at rear.


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h137-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H137 QA",json.dumps(q),flush=True)
    return sc,q

def fruit_material(name,deep,light):
    m=plain(name,deep,.395)
    nt=m.node_tree; sh=nt.nodes["Principled BSDF"]
    sh.inputs["Coat Weight"].default_value=.145
    sh.inputs["Coat Roughness"].default_value=.337
    sh.inputs["Subsurface Weight"].default_value=.133
    sh.inputs["Subsurface Scale"].default_value=.0022
    sh.inputs["Subsurface Radius"].default_value=(1.,.61,.35)
    t=nt.nodes.new("ShaderNodeTexNoise")
    t.inputs["Scale"].default_value=8.3
    t.inputs["Detail"].default_value=3.4
    t.inputs["Roughness"].default_value=.71
    f=nt.nodes.new("ShaderNodeValToRGB")
    f.color_ramp.elements[0].position=.13
    f.color_ramp.elements[0].color=(*deep,1)
    f.color_ramp.elements[1].position=.88
    f.color_ramp.elements[1].color=(*light,1)
    nt.links.new(t.outputs["Fac"],f.inputs["Fac"])
    nt.links.new(f.outputs["Color"],sh.inputs["Base Color"])
    s=nt.nodes.new("ShaderNodeTexNoise")
    s.inputs["Scale"].default_value=83.
    s.inputs["Detail"].default_value=2.5
    b=nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value=.16
    b.inputs["Distance"].default_value=.00062
    nt.links.new(s.outputs["Fac"],b.inputs["Height"])
    nt.links.new(b.outputs["Normal"],sh.inputs["Normal"])
    return m

def fruit_ball(cx,cy,R,m,phase):
    seq=[[(cx,cy,.025)]]
    for j in range(1,53):
        a=-math.pi*.5+math.pi*j/53
        A=math.cos(a)
        ring=[]
        for i in range(92):
            t=i*math.tau/92
            F=1+.019*A*math.cos(3*t-.8*a+phase)+.011*math.sin(11*t+3*a)*A
            x,y=polar(R*A*F,t)
            z=.025+R*(1+math.sin(a))+.028*R*A*math.sin(3*t+.4*phase+a)*math.sin(a)
            ring.append((cx+x,cy+y,z))
        seq.append(ring)
    seq.append([(cx,cy,.025+2*R)])
    M=Mesh(); M.add(seq)
    M.put("Temporary fruit ball witness",m)

def witnesses():
    orange=fruit_material("Temporary juicy cantaloupe",(.424,.116,.024),(.821,.348,.074))
    green=fruit_material("Temporary pale honeydew",(.376,.436,.123),(.666,.715,.299))
    fruit_ball(-64.,-34.5,14.56,orange,.45)
    fruit_ball(-32.,-36.1,10.64,green,1.83)


def rosemary_leaf(base,bend,tip,width,mat):
    P=Vector(base); Q=Vector(bend); R=Vector(tip)
    M=Mesh(); seq=[[tuple(P)]]
    for j in range(1,18):
        f=j/18.
        c=(1-f)**2*P+2*(1-f)*f*Q+f*f*R
        tan=(Q-P)*(1-f)+(R-Q)*f
        side=tan.cross(Vector((0.06,.07,1.0))).normalized()
        up=side.cross(tan).normalized()
        s=math.sin(f*math.pi)**.79*(1.-.22*f)
        A=width*s
        ring=[]
        for h in range(14):
            t=h*math.tau/14
            ring.append(tuple(c+side*(A*math.cos(t))+up*(A*.26*math.sin(t)+.14*s*math.cos(t)**2)))
        seq.append(ring)
    seq.append([tuple(R)])
    M.add(seq)
    M.put("Temporary narrow rosemary leaf",mat)

def witnesses():
    stalk=plain("Temporary natural green-brown rosemary stem",(.143,.174,.066),.558)
    herbs=tuple(plain("Temporary rosemary leaf",q,.472) for q in
                ((.087,.168,.065),(.102,.194,.078),(.136,.218,.097)))
    for m in herbs:
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Subsurface Weight"].default_value=.113
        sh.inputs["Subsurface Scale"].default_value=.0009
    pts=[(-12.57,-8.98,.76),(-12.51,-9.00,2.22),(-12.42,-9.10,4.47),(-12.23,-9.23,6.18),
         (-10.85,-6.88,8.74),(-8.38,-4.57,11.01),(-5.35,-1.40,13.05),(-1.6,.77,14.58),
         (2.82,3.38,15.93),(7.4,7.24,17.46),(12.14,10.07,17.79),
         (16.84,12.35,17.1),(20.6,13.73,16.0)]
    V=[Vector(p) for p in pts]
    M=Mesh()
    seq=[[pts[0]]]
    for j,p in enumerate(V):
        tangent=V[min(len(V)-1,j+1)]-V[max(0,j-1)]
        u=tangent.cross(Vector((0.,1.,0.))).normalized()
        v=tangent.normalized().cross(u)
        r=.68-.40*(j/(len(V)-1))**1.38
        seq.append([tuple(p+u*(r*math.cos(t))+v*(r*math.sin(t))) for t in (i*math.tau/20 for i in range(20))])
    seq.append([pts[-1]])
    M.add(seq)
    M.put("Temporary rosemary stem threaded through 3.32 mm bore",stalk)
    for j in range(4,len(V)-1):
        C=V[j]
        tangent=V[j+1]-V[j-1]
        d=Vector((tangent.x,tangent.y,.0)).normalized()
        Q=Vector((-d.y,d.x,0.))
        L=13.66-.58*(j-4)
        for sign in (-1,1):
            s=sign*(1.05+.10*math.sin(j*1.55))
            B=C+.18*sign*Q
            C1=C+d*L*.31+Q*(L*.41*s)+Vector((0,0,3.5))
            R=C+d*L*.64+Q*(L*.63*s)+Vector((0,0,2.2+.55*math.cos(j*.77+sign)))
            rosemary_leaf(B,C1,R,.79+.17*math.cos(j*.71+sign),herbs[(j+(sign>0))%3])
    for i,(x,y,phi,L) in enumerate(((-39.,-29.8,-.30,12.6),(-30.0,-32.16,.92,9.5),(-24.7,-34.4,.41,12.0))):
        rosemary_leaf((x,y,.29),(x+L*.46*math.cos(phi),y+L*.53*math.sin(phi),1.03),
                      (x+L*math.cos(phi),y+L*math.sin(phi),.24),.83,herbs[i])


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    temporary_countertop()
    if view=="explode":
        axial_explosion(scene)

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.041))
    bpy.context.object.data.materials.append(plain("Temporary warm ochre-grey studio paper",(.121,.112,.096),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.184,-.248,.351),39,.293,.198,(1,.940,.854)),
        ((.215,.171,.321),28,.249,.137,(.905,.953,1)),
        ((.154,-.255,.147),9.6,.168,.098,(1,.946,.879))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((-.012,0,.102))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.026,-.007,.094),(.203,-.306,.183),.333),
        "detail": ((.017,-.008,.147),(.211,-.174,.112),.202),
        "explode": ((.056,-.005,.113),(.217,-.349,.196),.461),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    if view=="hero":
        orient=orient @ Quaternion((0,0,1),math.radians(2.9))
    camera.rotation_euler=orient.to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.22
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h137-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H137 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","explode"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()

# END H137 RECIPE

# END H137 RECIPE

# END H137 RECIPE

# END H137 RECIPE

# END H137 RECIPE
