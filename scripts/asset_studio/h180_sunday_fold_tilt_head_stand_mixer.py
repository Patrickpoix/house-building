"""H180 | 'Sunday Fold': original tilt-head countertop stand mixer.
Flax and orchard-sage housings, removable true stainless bowl, fixed
rear pivot and independent keyed implements. A real 34-degree tilt
endpoint is provided for native and GLB edits. Planetary clearance is
checked geometrically, not a powered electrical or performance claim.
https://www.smeg.com/products/SMF04WHEU
https://www.kitchenaid.com/countertop-appliances/stand-mixers/tilt-head-stand-mixers.p.artisan-plus-series-5-quart-tilt-head-stand-mixer-porcelain-white.KSM50PKVXPL.html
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
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ASSET="H180"
N=192
CY=-47.90
HY=111.60
HZ=285.40
AX=11.40
LIFT=math.radians(-34.)
ROLES=("Plinth","Feet","Pillar","Seat","Bowl","BowlHandle","Studs","HingeFixed","HingeMoving","Pin",
       "Head","Drive","Spindle","Paddle","DoughHook","Whisk","Speed","Marks","Release")
MOVING=("HingeMoving","Head","Drive","Spindle","Paddle","Speed","Marks")
MATS=("H180 satin steel","H180 honey cherry","H180 warm flax base","H180 sage enamel head",
      "H180 rubbed brass hardware","H180 carbon elastomer insert")
def check(ok,message):
    if not ok:raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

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
    x,y=u[None,:],u[:,None];t=math.tau
    a=.51*np.sin(t*(5.24*x-8.3*y))+.34*np.cos(t*(8.27*x+6.56*y))
    metal=.62*np.sin(t*(354.7*x+2.83*y+.29*a))+.21*np.cos(t*(647.4*x-7.8*y))
    grit=.47*np.sin(t*(201.4*x-185.3*y))+.34*np.cos(t*(367*x+243.7*y))
    wood=.51*np.cos(t*(41.77*x+1.58*y+.78*a))+.34*np.sin(t*(91.28*x+4.11*y))
    pores=(.5+.5*np.sin(t*(178.1*x+5.11*y+.51*a)))**12
    steel=material(out,MATS[0],np.array((.508,.493,.465),dtype=np.float32)*(1+(.041*a+.032*metal+.026*grit)[...,None]),
                   .371+.042*metal+.028*a,.008*(.53*metal+.21*grit),83.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    oak=material(out,MATS[1],np.array((.396,.189,.092),dtype=np.float32)*(1+(.18*wood+.119*a-.124*pores)[...,None]),
                 .471+.043*wood+.057*pores,.0103*(.34*wood-.21*pores+.18*grit),78.)
    oak.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    flax=plain(MATS[2],(.475,.319,.198),.471)
    olive=plain(MATS[3],(.184,.239,.160),.374)
    olive.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.22
    bronze=plain(MATS[4],(.339,.228,.125),.387)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.77
    elastomer=plain(MATS[5],(.084,.064,.052),.65)
    return steel,oak,flax,olive,bronze,elastomer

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
    def put(self,role,M,uv_fn=None,interior=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        if interior is not None:
            material,first=interior
            me.materials.append(material)
            for p in me.polygons:
                if p.index>=first:
                    p.material_index=1
        uv=me.uv_layers.new(name="Brushed stainless and cherry UV")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*4.,.5+(y+.17*z)*8.)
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












def xy(w,l,t,p=.68):
    c,s=math.cos(t),math.sin(t)
    return w*math.copysign(abs(c)**p,c),l*math.copysign(abs(s)**p,s)

def circle(r,z,n=N,x=0.,y=CY):
    return [(x+r*math.cos(a),y+r*math.sin(a),z) for a in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def ring_x(x,y,z,r,n=108):
    return [(x,y+r*math.cos(a),z+r*math.sin(a)) for a in (i*math.tau/n for i in range(n))] if r else [(x,y,z)]

def ring_y(x,y,z,w,h=None,p=.74,n=144):
    if h is None:h=w
    return [(x+a,y,z+b) for t in (i*math.tau/n for i in range(n)) for a,b in (xy(w,h,t,p),)] if w else [(x,y,z)]

def tilt(x,y,z,a=LIFT):
    c,s=math.cos(a),math.sin(a)
    return (x,HY+(y-HY)*c-(z-HZ)*s,HZ+(y-HY)*s+(z-HZ)*c)

def tilt_key(o):
    if o is not None:
        o.shape_key_add(name="Basis")
        k=o.shape_key_add(name="Raise mixer head")
        for p,q in zip(o.data.vertices,k.data):
            q.co=tuple(.001*v for v in tilt(*(1000.*u for u in p.co)))
        k.value=0.

def supports(flax,olive,bronze,rubber):
    m=Mesh()
    P=((0.,0.,0.,3.78,.62),(108.21,137.52,1.28,3.78,.61),(112.81,144.53,1.97,5.12,.62),
       (115.86,148.61,3.04,8.83,.62),(117.08,151.47,3.98,15.80,.62),(116.89,151.88,4.62,23.46,.63),
       (114.72,149.51,5.12,29.35,.64),(110.98,145.66,6.03,32.37,.65),
       (104.85,139.71,7.19,33.04,.65),(101.91,135.60,8.02,33.46,.66),(0.,0.,8.2,33.46,.66))
    for j in (0,):
        Q=[[(x,c+y,z) for a in (i*math.tau/N for i in range(N)) for x,y in (xy(w,l,a,p),)]
           if w else [(0.,c,z)] for w,l,c,z,p in P]
        m.add(Q)
    m.put("Plinth | grounded flax enamel cast base with low radiused stance",flax)
    m=Mesh()
    for x in (-78.6,78.6):
        for y in (-106.23,106.23):
            P=((.07,0.),(.07,14.76),(.87,16.02),(2.14,16.66),(4.42,16.37),(5.09,15.18),(5.09,0.))
            m.add([[(x+u,y+v,z) for u,v,z in circle(r,z,n=84,y=0.)] for z,r in P])
    m.put("Feet | four dark soft appliance foot pads",rubber)
    m=Mesh()
    A=((32.13,0.,0.,105.93,.67),(32.13,55.72,49.62,105.93,.66),(35.8,58.66,51.43,107.5,.64),
       (44.52,58.45,50.33,108.43,.64),(64.95,52.91,45.80,111.27,.67),
       (95.63,48.74,41.69,115.67,.68),(147.3,45.43,37.97,119.87,.68),
       (202.41,46.32,36.99,119.21,.68),(242.27,49.43,39.21,116.94,.68),
       (257.17,50.19,39.62,116.23,.67),(265.26,47.04,38.31,115.40,.67),
       (268.91,42.87,33.12,114.79,.69),(269.47,34.77,27.07,114.29,.72),(269.47,0.,0.,114.11,.72))
    m.add([[(u,c+v,z) for a in (i*math.tau/N for i in range(N)) for u,v in (xy(w,l,a,p),)]
          if w else [(0.,c,z)] for z,w,l,c,p in A])
    m.put("Pillar | sculpted olive rear stand with true motor-hinge mounting width",olive)
    m=Mesh()
    A=((32.86,54.55,0.),(32.86,64.59,0.),(33.25,66.88,0.),(34.24,67.9,0.),(35.7,67.78,0.),
       (36.61,66.49,.09),(36.80,63.70,.25),(37.05,57.36,2.13),(36.35,55.42,2.88),
       (34.72,55.24,2.16),(33.79,55.09,1.08))
    Q=[]
    for z,r,k in A:
        Q.append([((r+k*max(0.,math.cos(3*t+.18))**9)*math.cos(t),
                   CY+(r+k*max(0.,math.cos(3*t+.18))**9)*math.sin(t),z)
                  for t in (i*math.tau/N for i in range(N))])
    m.add(Q,close=True)
    m.put("Seat | physical three-entry scalloped bowl interlock collar",bronze)

def vessel(steel,bronze):
    m=Mesh()
    P=((34.10,0.),(34.10,50.94),(34.67,52.71),(35.18,53.62),(39.72,53.73),
       (42.28,57.74),(45.09,63.33),(50.47,71.41),(57.98,79.28),(69.91,86.15),
       (86.24,92.81),(103.84,97.42),(124.44,101.21),(144.28,103.94),
       (163.41,106.14),(174.93,107.49),(177.62,108.41),(179.21,109.19),(180.77,109.14),
       (181.49,107.94),(181.63,106.81),(180.67,105.92),(177.94,105.71),(174.88,105.24),
       (163.04,103.72),(143.63,101.49),(123.93,98.82),(103.11,94.59),(86.81,90.93),
       (71.07,84.25),(60.75,77.97),(53.49,70.76),(48.79,62.93),(46.47,56.34),
       (45.8,47.51),(45.90,0.))
    m.add([circle(r,z) for z,r in P])
    m.put("Bowl | removable deep satin steel mixing bowl with true rounded cavity",steel,
          lambda _,x,y,z,p,me:(.47+x*3.87+y*3.51+z*7.86,.41+y*3.77+z*4.52))
    m=Mesh()
    P=((6.9,11.43,28.06),(8.01,12.82,29.43),(8.6,19.44,36.24),(7.40,21.42,38.70),
       (0.,22.18,39.31),(-7.40,21.42,38.70),(-8.60,19.44,36.24),(-8.01,12.82,29.43),(-6.90,11.43,28.06))
    m.add([[(124.29+w*math.cos(t),CY+y,114.52+h*math.sin(t)+1.4*math.cos(t)) for t in
            (j*math.tau/144 for j in range(144))] for y,w,h in P],close=True)
    for z,x0 in ((95.37,94.57),(131.52,100.81)):
        P=((x0,3.35),(x0+1.13,4.07),(x0+3.97,4.31),(107.32,4.12),(109.36,3.53))
        m.add([ring_x(x,CY,z,r) for x,r in P])
    m.put("BowlHandle | curved open pouring handhold with two real welded shoulders",steel)
    m=Mesh()
    for a in (-.06,math.tau/3-.06,2*math.tau/3-.06):
        c,s=math.cos(a),math.sin(a)
        P=[]
        for z,rad,wide in ((34.99,1.51,2.13),(35.25,2.47,3.30),(36.13,2.61,3.67),(37.02,2.44,3.41),(37.23,1.69,2.64)):
            P.append([(54.12*c+rad*c*math.cos(t)-wide*s*math.sin(t),
                       CY+54.12*s+rad*s*math.cos(t)+wide*c*math.sin(t),z)
                      for t in (i*math.tau/100 for i in range(100))])
        m.add(P)
    m.put("Studs | three separate bowl locating lugs",bronze)
def hinge(steel,olive,bronze):
    def larger(t,length,r):
        u,v=math.cos(t),math.sin(t)
        d=abs(r/max(1.e-10,abs(v)))
        g=length if u>0 else 0.
        return d if d*abs(u)<g else g*abs(u)+math.sqrt(max(0.,r*r-g*g*v*v))
    for wiggle in (False,True):
        m=Mesh()
        x0,x1=(36.82,45.47) if wiggle else (48.62,58.77)
        A=((x0,6.94,1),(x0+.74,6.65,1),(x1-.55,6.65,1),(x1,6.92,1),
           (x1,.81,0),(x1-.51,.21,0),(x0+.61,.21,0),(x0,.81,0))
        for side in (-1.,1.):
            Q=[]
            phi=math.radians(106 if wiggle else -96)
            for x,v,k in A:
                Y=[]
                for t in (i*math.tau/156 for i in range(156)):
                    r=v if k else larger(t-phi,15.91 if wiggle else 19.82,13.51 if wiggle else 15.16)-v
                    Y.append((x*side,HY+r*math.cos(t),HZ+r*math.sin(t)))
                Q.append(Y)
            m.add(Q if side>0 else Q[::-1],close=True)
        if wiggle:tilt_key(m.put("HingeMoving | two rotating jaws with genuinely pierced hinge eyes",olive))
        else:m.put("HingeFixed | two capped stand cheeks with real coaxial bores",bronze)
    m=Mesh()
    P=((-61.43,0.),(-61.43,5.94),(-61.11,7.44),(-60.62,8.13),(-59.58,8.25),
       (-59.01,7.69),(-58.79,6.41),(58.79,6.41),(59.01,7.69),(59.58,8.25),
       (60.62,8.13),(61.11,7.44),(61.43,5.94),(61.43,0.))
    m.add([ring_x(x,HY,HZ,r) for x,r in P])
    m.put("Pin | actual retained solid full-width tilt axis",steel)

def motor(olive,bronze,steel):
    m=Mesh()
    A=((-148.2,0.,319.41,0.,0.,.90),(-146.9,0.,319.48,19.72,8.03,.76),
       (-143.7,0.,319.99,35.45,15.96,.73),(-136.6,0.,320.16,48.17,22.36,.71),
       (-122.6,0.,318.38,58.18,25.78,.68),(-106.4,0.,317.25,63.32,28.83,.68),
       (-82.44,0.,316.83,66.65,30.71,.68),(-52.71,0.,317.29,68.59,30.13,.68),
       (-21.36,0.,317.89,69.84,30.15,.68),(12.89,0.,317.44,69.39,30.38,.68),
       (40.22,0.,317.18,66.71,29.67,.69),(68.22,0.,318.15,61.37,28.26,.70),
       (90.58,0.,320.01,55.57,25.44,.72),(106.61,0.,321.12,49.25,22.36,.73),
       (120.19,0.,320.42,43.21,20.44,.76),(130.69,0.,320.31,33.94,18.61,.78),
       (137.71,0.,319.83,19.83,12.17,.81),(140.29,0.,319.56,8.42,5.81,.87),
       (141.02,0.,319.48,0.,0.,1.))
    m.add([ring_y(x,y,z,w,h,p) for y,x,z,w,h,p in A])
    tilt_key(m.put("Head | original lifted sage motor housing",olive))
    m=Mesh()
    P=((273.67,49.84),(273.67,55.62),(274.04,56.89),(275.42,58.48),(278.22,59.11),
       (284.31,59.23),(287.55,58.27),(289.65,56.04),(289.65,50.20),(287.69,49.51),(275.03,49.17))
    m.add([circle(r,z) for z,r in P],close=True)
    tilt_key(m.put("Drive | genuine circular lower planetary carrier and beveled aperture",bronze))
    m=Mesh()
    P=((289.73,0.),(289.73,40.11),(288.42,46.86),(271.51,47.61),(268.21,46.91),(266.84,42.73),
       (266.36,35.68),(266.12,26.89),(265.68,23.80),(264.08,22.03),
       (260.76,21.23),(257.09,21.16),(255.98,19.77),(255.57,15.58),(255.59,7.17),
       (257.11,6.79),(260.11,6.62),(268.03,6.62),(270.96,6.28),(271.63,5.41),(271.63,0.))
    # Off-axis working mounting socket is separate from the motor's outer carrier.
    Q=[]
    for j,(z,r) in enumerate(P):
        f=1. if j>=14 else max(0.,min(1.,(271.2-z)/5.9))
        Q.append(circle(r,z,x=AX*f))
    m.add(Q)
    tilt_key(m.put("Spindle | offset planetary hub and genuine upward blind drive socket",steel,
                    lambda _,x,y,z,p,me:(.51+x*5.22+z*11.8,.49+y*6.79+z*3.73)))

def control(wood,bronze,rubber):
    m=Mesh()
    P=((58.61,0.),(58.61,9.86),(60.19,11.23),(62.54,11.85),(65.21,13.13),
       (66.69,13.46),(69.17,13.31),(71.34,12.54),(72.58,11.53),(73.27,8.79),(73.80,0.))
    L=[]
    for x,r in P:
        L.append([(x,-9.32+(r+.31*math.cos(23*t))*math.cos(t),319.41+(r+.31*math.cos(23*t))*math.sin(t))
                  for t in (j*math.tau/168 for j in range(168))] if r else [(x,-9.32,319.41)])
    m.add(L)
    tilt_key(m.put("Speed | knurled warm cherry control on moving head",wood,
                   lambda _,x,y,z,p,me:(.51+y*8.11+z*8.41,.44+z*4.22+x*3.17)))
    m=Mesh()
    for i in range(9):
        ang=-1.03+2.08*i/8
        y=-9.32+21.02*math.sin(ang)
        z=319.41+21.65*math.cos(ang)
        zz=abs((z-317.65)/30.25)
        x=69.37*max(.01,1.-zz**(2./.68))**(.68/2.)-.24
        P=((x-.83,0.),(x-.83,.93),(x+.14,1.41),(x+.43,1.32),(x+.64,.72),(x+.64,0.))
        m.add([ring_x(x,y,z,r,n=60) for x,r in P])
    tilt_key(m.put("Marks | nine tiny raised physical speed indicators",bronze))
    m=Mesh()
    P=((47.63,0.),(47.63,8.62),(48.23,10.12),(49.50,10.30),(52.03,9.51),
       (54.37,7.89),(55.58,5.43),(55.83,0.))
    m.add([ring_x(x,116.7,251.14,r,n=104) for x,r in P])
    m.put("Release | independent oval head-release button on fixed stand",rubber)
def cable(m,P,r,sides=30):
    E=[]
    for j,(x,y,z) in enumerate(P):
        p,q=P[max(0,j-1)],P[min(len(P)-1,j+1)]
        a,b,c=[u-v for u,v in zip(q,p)]
        n=math.sqrt(a*a+b*b+c*c)
        a,b,c=a/n,b/n,c/n
        if abs(c)<.93:
            d=math.hypot(a,b)
            U=(-b/d,a/d,0.)
            V=(-a*c/d,-b*c/d,d)
        else:
            d=math.hypot(b,c)
            U=(0.,-c/d,b/d)
            V=(d,-a*b/d,-a*c/d)
        E.append([(x+r*(U[0]*math.cos(t)+V[0]*math.sin(t)),y+r*(U[1]*math.cos(t)+V[1]*math.sin(t)),
                   z+r*(U[2]*math.cos(t)+V[2]*math.sin(t)))
                  for t in (i*math.tau/sides for i in range(sides))])
    m.add(E)

def beater(steel):
    m=Mesh()
    P=((191.43,0.),(191.43,10.08),(193.29,11.79),(197.21,12.14),(202.66,11.82),(205.73,9.95),
       (207.69,7.71),(209.58,6.31),(248.44,6.22),(253.78,6.30),(256.24,6.16),
       (265.32,6.12),(268.02,5.81),(269.41,5.09),(269.41,0.))
    m.add([circle(r,z,x=AX) for z,r in P])
    A=[]
    for t in (j*math.tau/192 for j in range(192)):
        c,s=math.cos(t),math.sin(t)
        r=54.36+13.88*(.5+.5*s)
        x=AX+r*c;z=128.39+65.32*s
        dx=6.94*c*c-r*s;dz=65.32*c;d=math.hypot(dx,dz)
        U=[]
        for a in (j*math.tau/56 for j in range(56)):
            g=(4.21-.48*c*s)*math.cos(a)
            U.append((x-dz/d*g,CY+3.68*math.sin(a)+.38*math.sin(2*t),z+dx/d*g))
        A.append(U)
    m.add(A,close=True)
    # Two independent welded lattice supports remain visible through the frame.
    for d in (-1.,1.):
        P=[]
        for j in range(44):
            t=j/43
            P.append((AX+d*(37.88*(1.-t)+32.39*t),CY+.17*math.sin(t*math.pi),80.89+105.9*t))
        cable(m,P,2.82,30)
    tilt_key(m.put("Paddle | true open curved flat-beater frame with shaft and two structural ribs",steel))

def spare_hook(steel):
    m=Mesh()
    X=-166.1
    pts=[]
    for j in range(119):
        t=j/118;theta=-.47+t*math.tau*.78
        r=25.76*(.42+.58*math.sin(math.pi*t)**.52)
        pts.append((X+r*math.cos(theta),-91.4+t*93.41,30.+r*.877*math.sin(theta)))
    j=0.;t=-.47;r=25.76*.42
    X0=X+r*math.cos(t);Z0=30.+r*.877*math.sin(t)
    m.add([ring_y(X0,y,Z0,u,n=104) for y,u in ((-121.04,0.),(-121.04,4.93),(-119.66,5.68),
                 (-109.43,6.16),(-97.21,6.19),(-89.46,5.66),(-89.27,0.))])
    cable(m,pts,5.59,42)
    m.put("DoughHook | separate spiral kneading attachment with matching stem",steel)

def spare_whisk(steel):
    m=Mesh()
    X=157.22
    m.add([ring_y(X,y,23.42,r,n=112) for y,r in ((29.36,0.),(29.36,5.86),(28.18,6.57),(15.23,6.48),
        (8.35,7.58),(3.48,12.29),(-4.76,12.38),(-9.31,10.21),(-9.51,0.))])
    for j in range(6):
        phi=j*math.pi/6
        T=[]
        for i in range(115):
            a=math.pi*i/114
            s=math.sin(a)
            u=28.31*math.sin(2.*a)*s**.24+2.13*math.cos(a)*(1.-s)**4
            X0=X+u*math.cos(phi)
            y=-5.61-82.87*s**1.04
            z=23.42+u*.82*math.sin(phi)+.83*s
            T.append((X0,y,z))
        # Move the central wire apex slightly along Y and X/Z per loop
        # so all six real spring loops meet without duplicate mesh points.
        T=[(x+.37*math.cos(j+.6),y+.38*j/5,z+.31*math.sin(j+.46)) for x,y,z in T]
        cable(m,T,1.02,22)
    m.put("Whisk | six continuous balloon loops and removable steel hub",steel)

def product(root,out):
    steel,wood,flax,olive,bronze,rubber=pbr(root,out)
    supports(flax,olive,bronze,rubber);vessel(steel,bronze)
    hinge(steel,olive,bronze);motor(olive,bronze,steel);control(wood,bronze,rubber)
    beater(steel);spare_hook(steel);spare_whisk(steel)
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
          export_extras=True,export_morph=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H180 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and cherry controls")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        animated=[o for o in doc["nodes"] if o["name"].split(" ")[1] in MOVING]
        check(len(animated)==len(MOVING) and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB preserves the full head lift action")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual turned metal and walnut microtexture inputs")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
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
def coords(o):
    return [tuple(1000.*u for u in (o.matrix_world@v.co)) for v in o.data.vertices]

def read_key(o):
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Separate editable motor head service pose is present")
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-6,"Archived native and GLB reopen closed")
    for q,w in zip(a.data,b.data):
        p=tuple(1000.*u for u in (o.matrix_world@q.co))
        k=tuple(1000.*u for u in (o.matrix_world@w.co))
        check(max(abs(x-y) for x,y in zip(k,tilt(*p)))<.011,"Actual head pivots around real transverse axle")
    return len(a.data)

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Feet":4,"BowlHandle":3,"Studs":3,"HingeFixed":2,"HingeMoving":2,"Paddle":4,
           "DoughHook":2,"Whisk":7,"Marks":9}.get(k,1)
        e={"Seat":0,"BowlHandle":4,"HingeFixed":0,"HingeMoving":0,"Drive":0,"Paddle":6}.get(k,2*n)
        check(s["euler"]==e and s["bodies"]==n,f"{k}: actual different closed components")
    base,seat,B,HF,HM,Pin,Drive,Hub,P=[D[k][0] for k in
               ("Plinth","Seat","Bowl","HingeFixed","HingeMoving","Pin","Drive","Spindle","Paddle")]
    cap=0.
    for z in (46.47+(i+.5)*124.18/100 for i in range(100)):
        r=hit(B,0.,CY,z,(1,0,0))
        cap+=math.pi*r*r*124.18/100/1000.
    floor=199.-hit(B,0.,CY,199.,(0,0,-1))
    check(abs(floor-45.90)<.017 and 3050.<cap<3625.,"Real deep removable mixing bowl")
    tabs=[]
    for i in range(3):
        a=i*math.tau/3-.06
        for b in (a,a+math.pi/3):
            c,s=math.cos(b),math.sin(b)
            tabs.append(hit(seat,0.,CY,36.25,(c,s,0.)))
    check(min(tabs[::2])-max(tabs[1::2])>2.10 and min(tabs[::2])>57.5,"True three key entry windows on bowl collar")
    check(min(s["lo_mm"][2] for k,(_,s) in D.items() if k=="Bowl")>33.45,
          "Independent bowl clears fixed base platform on assembly")
    axle=[]
    for x in (-53.73,-40.35,40.35,53.73):
        for j in range(16):
            a=(j+.135)*math.tau/16
            d=(0.,math.cos(a),math.sin(a))
            p=hit(Pin,x,HY,HZ,d)
            r=hit(HF if abs(x)>48. else HM,x,HY,HZ,d)
            check(.225<r-p<.257,"All four physical hinge bores fit the single solid axis")
            axle.append(r-p)
    inb=hit(Hub,AX,CY,263.81,(0,1,0))
    tool=hit(P,AX,CY,263.81,(0,1,0))
    rest=246.87+hit(Hub,AX,CY,246.87,(0,0,1))
    stem=279.18-hit(P,AX,CY,279.18,(0,0,-1))
    check(.47<inb-tool<.59 and 2.18<rest-stem<2.27,"Beater mounts in an actual offset keyed holder with blind stop")
    check(clear(Drive,(.25,CY+.35,269.96),(0,0,1),23.),"Motor carrier includes genuine broad central opening")
    toolpath=coords(part(sc,"Paddle"))
    Bm=[]
    for x,y,z in toolpath[::11]:
        if z<180.1:
            r=hit(B,0.,CY,z,(1,0,0))
            g=r-AX-math.hypot(x-AX,y-CY)
            check(g>5.1,"Full conservative planetary envelope clears bowl with the offset shaft")
            Bm.append(g)
    C=[]
    for j in range(17):
        a=LIFT*j/16
        for p in toolpath[::11]:
            x,y,z=tilt(*p,a=a)
            if 47.<z<181.58:
                r=hit(B,0.,CY,z,(1,0,0))
                g=r-math.hypot(x,y-CY)
                check(g>2.25,"Actual installed beater clears the inner bowl while the head raises")
                C.append(g)
    stand_max=D["Pillar"][1]["hi_mm"][2]
    motor_points=coords(part(sc,"Head"))
    rise_min=min(tilt(*p,a=LIFT*j/18)[2] for j in range(19) for p in motor_points[::7])
    check(rise_min>stand_max+9.5,"Moving motor shell clears the top of the stationary pillar")
    hook=hit(D["DoughHook"][0],-155.91,-112.32,25.74,(0.,0.,1.))
    whisk=hit(D["Whisk"][0],157.22,20.39,23.42,(0.,0.,1.))
    check(whisk<6.62 and abs(whisk-tool)<.5 and hook<6.62,
          "Two additional real shanks use the actual drive diameter")
    people=sum(read_key(part(sc,k)) for k in MOVING)
    check(min(Bm)>5.1 and min(C)>2.25,"Continuous tool access verified at geometric samples")
    return dict(measured_bowl_usable_volume_ml=round(cap,4),rim_slot_true_depth_mm=round(min(tabs[::2])-max(tabs[1::2]),4),
                pivot_rise_degrees=34,paired_hinge_min_radial_clearance_mm=round(min(axle),5),
                tool_offset_mm=AX,tool_socket_end_play_mm=round(rest-stem,5),
                checked_planetary_clearance_mm=round(min(Bm),5),min_tilt_pass_clearance_mm=round(min(C),5),
                minimum_motor_to_pillar_z_clearance_mm=round(rise_min-stand_max,5),
                edited_pose_points=people,parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.001,-.006,.178),(.207,-.391,.243),.656),
    "detail":((.005,-.010,.201),(.230,-.356,.249),.701),
    "use":((.047,-.037,.165),(.190,-.364,.278),.709),
    "drive":((.021,-.068,.321),(.144,-.214,-.029),.332),
}

def stage_pose(sc,view):
    if view in ("detail","drive"):
        for k in MOVING:
            part(sc,k).data.shape_keys.key_blocks[1].value=1.
    if view=="use":
        for k in ("Whisk","DoughHook"):
            part(sc,k).hide_render=True
        staging_food()

def batter(mat):
    m=Mesh()
    A=((46.81,0.),(46.81,48.41),(47.93,54.91),(53.4,68.12),(62.54,77.92),(76.4,85.87),
       (91.78,91.36),(100.84,93.46),(105.89,94.08),(106.56,93.92),(107.44,91.62),
       (106.77,84.77),(106.10,76.46),(106.19,61.13),(106.27,45.33),(107.03,27.19),(104.86,0.))
    Q=[]
    for z,r in A:
        if not r:
            Q.append([(0.,CY,z)]);continue
        P=[]
        for t in (j*math.tau/232 for j in range(232)):
            f=min(1.,max(0.,(z-96.)/11.))
            w=r+.36*f*math.sin(13.8*t)
            k=f*(.52*math.cos(23.7*t+.23*r)+1.79*math.sin(5.*t-.14*r)+.45*math.cos(9.2*t))
            P.append((w*math.cos(t),CY+w*math.sin(t),z+k))
        Q.append(P)
    m.add(Q)
    m.put("TMP whipped golden cake batter contained in true mixing bowl",mat)

def staging_food():
    cake=plain("TMP warm raw cake batter",(.573,.426,.232),.76)
    board=plain("TMP smoked maple prep board",(.184,.090,.039),.75)
    folded=plain("TMP fermented dough samples",(.566,.384,.195),.83)
    n=cake.node_tree.nodes;l=cake.node_tree.links
    z=n.new("ShaderNodeTexNoise");z.inputs["Scale"].default_value=78.
    b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.35
    b.inputs["Distance"].default_value=.00049
    l.new(z.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    batter(cake)
    m=Mesh()
    A=((.10,0.),(.10,.967),(.91,.997),(2.88,1.),(5.06,.994),(5.71,.978),(5.71,0.))
    P=[]
    for z,r in A:
        P.append([(186.04+a,-131.11+b,z) for t in (i*math.tau/144 for i in range(144))
                  for a,b in (xy(66.2*r,45.39*r,t,.63),)] if r else [(186.04,-131.11,z)])
    m.add(P);m.put("TMP little maple baking preparation board",board)
    m=Mesh()
    for j,(x,y,s) in enumerate(((169.47,-152.1,21.21),(211.45,-137.1,24.03),(177.78,-112.68,18.91))):
        P=[]
        for z,r in ((5.72,0.),(5.72,.64),(6.44,.79),(8.83,.98),(12.46,1.),(18.17,.87),
                     (23.36,.73),(27.68,.51),(29.23,.24),(29.57,0.)):
            if r:
                P.append([(x+d*math.cos(t),y+.62*d*math.sin(t),z+r*(.82*math.sin(6*t+j)+.45*math.cos(11.3*t)))
                          for t in (i*math.tau/112 for i in range(112))
                          for d in (s*r*(1.+.10*math.cos(4.8*t+.5*j)+.042*math.sin(13*t+j)),)])
            else:P.append([(x,y,z)])
        m.add(P)
    m.put("TMP finished portions of dough on prep board",folded)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h180-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H180 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary chestnut-brown worktop",(.078,.058,.048),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.361,-.409,.464),67.9,.344,.282,(1,.944,.867)),
        ((.306,.234,.433),34.1,.282,.204,(.914,.952,1)),
        ((.264,-.248,.236),13.9,.144,.197,(1,.958,.898))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.008,-.013,.125))-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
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
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h180-render-",dir=out) as tmpdir:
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
    print("H180 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","drive","use"),nargs="?",default="hero")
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


# END H180 RECIPE
