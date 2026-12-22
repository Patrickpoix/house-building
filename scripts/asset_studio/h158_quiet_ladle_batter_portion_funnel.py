"""H158 | "Quiet Ladle": hand-operated drip-stopping batter portion funnel.
Continuous conical reservoir, volumetric fill marks, an actual shutoff seat,
return spring, thumb lever and point-contact cradle. Equal fill/controlled flow;
not an automatic fixed-dose pump. Batter and paper cups are photograph-only.
Functional precedents only:
https://www.debuyer.com/en/stainless-steel-piston-funnel-with-stand-08l-kwik-black-605.html
https://www.oxo.com/more-oxo/most-loved/oxo-good-grips-precision-batter-dispenser.html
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H158"
AX=76.
AZ=160.
THETA=math.radians(4.5)
LIFT=AX*math.tan(THETA)
INNER=((24.35,4.45),(31.15,4.45),(33.96,4.45),(33.96,5.96),(35.63,6.56),(39.6,9.86),
       (43.83,14.76),(50.22,22.14),(58.82,30.71),(67.66,38.87),(76.25,45.81),(86.33,51.95),
       (96.47,56.5),(107.33,60.17),(119.39,62.75),(131.7,64.3),(143.70,65.20),(149.18,65.43),(150.12,65.62))
STOP_Z=33.96
ROLES=("Vessel","Stand","Feet","Cradle","Grip","Frame","Bearings","Axis","Lever","Button","Plunger",
       "Seal","Stud","PressureRing","Spring","InletRail","FillScale","StopDial")
C={"Feet":3,"Stand":3,"Frame":2,"Bearings":2}
E={"Vessel":0,"Stand":6,"Frame":4,"Feet":6,"Cradle":0,"Bearings":0,"Lever":-2,"Spring":2,
   "PressureRing":0,"InletRail":0}
MATS=("H158 warm bronze-tinted interior steel","H158 gingery sand enamel","H158 textured ash handle",
      "H158 deep desaturated olive cradle","H158 champagne fittings","H158 graphite silicone seat and feet",
      "H158 charcoal fill-scale graphics")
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
    x,y=u[None,:],u[:,None]
    t=math.tau
    aura=.52*np.cos(t*(4.42*x-4.51*y))+.32*np.sin(t*(8.21*x+9.13*y))
    brushing=.55*np.sin(t*(375*x+1.68*y+.28*aura))+.30*np.sin(t*(609*x+3.2*y))
    chip=.53*np.cos(t*(183*x+223*y))+.27*np.sin(t*(313*x-455*y))
    grain=.55*np.sin(t*(37.1*x+3.07*y+.41*aura))+.29*np.cos(t*(76.3*x+5.06*y))
    pore=(.5+.5*np.sin(t*(172.3*x+29.7*y+.41*grain)))**12
    steel=material(out,MATS[0],np.array((.462,.407,.321),dtype=np.float32)*
                   (1+(.061*aura+.043*brushing+.026*chip)[...,None]),
                   .445+.044*brushing+.025*aura,.009*(.49*brushing+.18*chip),91.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.76
    oat=material(out,MATS[1],np.array((.548,.292,.150),dtype=np.float32)*
                 (1+(.062*aura+.051*chip-.023*pore)[...,None]),.398+.035*aura+.032*chip,
                 .011*(.52*chip-.15*pore),89.)
    oat.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.21
    wood=material(out,MATS[2],np.array((.342,.144,.064),dtype=np.float32)*
                  (1+(.161*aura+.176*grain-.105*pore+.027*chip)[...,None]),
                  .456+.046*grain+.047*pore,.014*(.54*grain-.24*pore+.15*chip),88.)
    olive=plain(MATS[3],(.121,.148,.073),.478)
    brass=plain(MATS[4],(.352,.256,.143),.386)
    brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.65
    pad=plain(MATS[5],(.039,.045,.039),.623)
    char=plain(MATS[6],(.041,.028,.024),.68)
    return steel,oat,wood,olive,brass,pad,char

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
        uv=me.uv_layers.new(name="Vessel brush charts and wood grain")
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





def rad_profile(P,z):
    for (a,r),(b,s) in zip(P,P[1:]):
        if a<=z<=b and b>a:return r+(z-a)/(b-a)*(s-r)
    return P[0 if z<P[0][0] else -1][1]

def outer_r(z):
    return rad_profile(INNER,z)+1.16

def rotate_z(m,P,n=128,close=False,center=(0.,0.)):
    X,Y=center
    m.add([[(X+r*math.cos(t),Y+r*math.sin(t),z) for t in (i*math.tau/n for i in range(n))]
           if r else [(X,Y,z)] for z,r in P],close=close)

def rotate_y(m,x,z,P,n=88,close=False):
    m.add([[(x+r*math.cos(t),y,z+r*math.sin(t)) for t in (i*math.tau/n for i in range(n))]
           if r else [(x,y,z)] for y,r in P],close=close)

def mass(P,z):
    v=0.
    for (a,r),(b,s) in zip(P,P[1:]):
        h=min(b,z)-a
        if h>0 and b>a:
            s=r+h/(b-a)*(s-r)
            v+=math.pi*h*(r*r+r*s+s*s)/3.
    # Remove the modeled center guide spindle displacement below the scale.
    v-=math.pi*2.82**2*max(0.,z-44.)+433.
    return v/1000.

def mark_z(ml):
    a,b=48.,148.5
    for _ in range(29):
        t=(a+b)/2.
        if mass(INNER,t)<ml:a=t
        else:b=t
    return (a+b)*.5

def vessel(steel,enamel,black):
    ring=((150.73,65.74),(151.38,66.09),(151.79,66.64),(151.74,67.48),(151.17,68.01),(150.45,68.25),
          (149.60,67.77))
    outer=tuple((z,r+1.16) for z,r in reversed(INNER[6:-1]))
    nose=((38.94,11.25),(37.26,9.86),(35.18,8.22),(33.60,7.64),(32.44,6.28),(31.42,5.89),
          (25.38,5.89),(24.57,5.53),(24.35,5.22))
    m=Mesh()
    rotate_z(m,INNER+ring+outer+nose,160,True)
    # Keep the rolled crown bare; only the exterior mid-shell is enameled.
    idx=(len(INNER)+len(ring)-1)*160
    me=m.put("Vessel | drawn conical reservoir with natural rolled lip and nozzle",steel,
             lambda _,x,y,z,p,me:(.5+x*5.81+y*1.19,.4+z*3.78))
    me.data.materials.append(enamel)
    # BMesh write retains face list order for its unchanged input topology.
    for p in me.data.polygons:
        z=sum(me.data.vertices[k].co.z for k in p.vertices)/len(p.vertices)
        xy=math.hypot(me.data.vertices[p.vertices[0]].co.x,me.data.vertices[p.vertices[0]].co.y)
        expected=.001*rad_profile(INNER,1000*z)
        if p.index>=idx and z>.047 and z<.1496 and xy>expected+.00034:
            p.material_index=1
    marks(black)

DIG={"2":("111","001","111","100","111"),"4":("101","101","111","001","001"),
     "6":("111","100","111","101","111"),"0":("111","101","101","101","111")}

def ticks():
    for v in (200,400,600):
        z=mark_z(v)
        yield z,1.537,5.8,.39
        for q,c in enumerate(str(v)):
            for i,row in enumerate(DIG[c]):
                for j,f in enumerate(row):
                    if f=="1":
                        yield z+2.1+(2-i)*.86,1.67+(.042*q+.0126*j),.59,.59

def marks(black):
    m=Mesh()
    for z,t,sw,sh in ticks():
        rr=rad_profile(INNER,z)
        da=.5*sw/rr
        Q=[]
        for k in range(9):
            a=t+da*(k/4.-1.)
            P=[]
            for f,h in ((-.065,-sh*.5),(.046,-sh*.5),(.046,sh*.5),(-.065,sh*.5)):
                zz=z+h;r=rad_profile(INNER,zz)+f
                P.append((r*math.cos(a),r*math.sin(a),zz))
            Q.append(P)
        m.add(Q)
    return m.put("FillScale | discrete submerged nominal 200 400 600 mL inlay",black)

def arc(P,n,skip=False):
    return [tuple(sum(math.comb(3,i)*t**i*(1-t)**(3-i)*P[i][k] for i in range(4)) for k in range(3))
           for t in (j/n for j in range(1 if skip else 0,n+1))]

def tube(P,R,n=60,close=False):
    def unit(v):
        d=math.sqrt(sum(a*a for a in v));return tuple(a/d for a in v)
    def cross(u,v):
        return (u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
    Q=[];prev=None
    for j,p in enumerate(P):
        a,b=P[max(0,j-1)],P[min(len(P)-1,j+1)]
        d=unit(tuple(v-u for u,v in zip(a,b)))
        if prev is not None:
            h=sum(x*y for x,y in zip(prev,d))
            f=unit(tuple(x-h*y for x,y in zip(prev,d)))
        else:f=unit(cross(d,(0.,1.,0.) if abs(d[1])<.91 else (0.,0.,1.)))
        g=cross(d,f);prev=f
        Q.append([tuple(u+R*(v*math.cos(t)+w*math.sin(t)) for u,v,w in zip(p,f,g))
                  for t in (i*math.tau/n for i in range(n))])
    return Q

def stand(olive,brass,cap):
    m=Mesh();p=Mesh()
    for t in (0.,math.tau/3.,2*math.tau/3.):
        c,s=math.cos(t),math.sin(t)
        Q=arc(((73.,0.,4.21),(59.2,0.,4.21),(45.,0.,7.3),(37.3,0.,19.2)),21)
        Q+=arc(((37.3,0.,19.2),(34.5,0.,30.3),(34.3,0.,41.7),(34.3,0.,54.7)),22,True)
        m.add(tube([(c*r,s*r,z) for r,_,z in Q],3.66))
        rotate_z(p,((.17,0.),(.17,8.31),(.52,9.39),(2.29,9.70),(3.25,8.52),(3.25,0.)),
                 80,center=(c*72.,s*72.))
    m.put("Stand | three enameled flowing support ribs",olive)
    p.put("Feet | three compact worktop pads",cap)
    m=Mesh()
    rotate_z(m,((53.61,26.94),(53.61,34.48),(54.56,35.12),(58.24,35.1),(59.12,32.43),
                (58.78,outer_r(58.78)+.006),(57.47,30.81),(55.42,28.73)),128,True)
    m.put("Cradle | satin collar fitting taper with positive clearance",brass)

def ellipse_x(m,P,n=100):
    m.add([[(x,w*math.cos(t),z+h*math.sin(t)) for t in (math.tau*j/n for j in range(n))]
           if w else [(x,0.,z)] for x,z,w,h in P])

def frame(steel,brass,wood):
    m=Mesh()
    ellipse_x(m,((61.28,116.9,7.47,9.87),(65.83,117.0,8.54,12.1),(75.4,123.4,9.57,29.93),
                 (85.82,119.94,9.41,17.5),(100.91,116.22,8.66,9.15),(106.57,116.20,7.66,8.14)))
    ellipse_x(m,((4.83,147.31,3.65,2.45),(8.10,147.31,4.07,2.49),(52.72,147.31,4.12,2.54),
                 (67.24,147.31,4.32,2.74),(76.86,147.03,4.52,3.03)))
    m.put("Frame | welded side bracket and inboard shaft bridge",steel)
    m=Mesh()
    ellipse_x(m,((100.9,116.2,0.,0.),(100.9,116.2,8.1,9.1),(103.5,116.4,11.79,11.06),
           (114.21,116.8,13.23,12.92),(132.90,117.4,13.51,13.46),(149.29,117.8,12.82,13.01),
           (163.22,118.0,10.73,11.52),(168.41,117.8,8.11,9.07),(169.85,117.4,5.71,6.2),(170.14,117.4,0.,0.)))
    m.put("Grip | broad oiled ash wood fixed hand grip",wood,
          lambda _,x,y,z,p,me:(.5+y*9.1+z*3.2,.55+x*4.43))
    m=Mesh()
    for sign in (-1,1):
        rotate_y(m,AX,AZ,[(sign*y,r) for y,r in ((5.97,3.16),(5.97,6.79),(6.51,7.14),
                                 (10.45,7.14),(11.32,6.53),(11.32,3.38),(10.92,3.13),(6.33,3.13))],96,True)
    m.put("Bearings | twin cylindrical pivot cheeks with true bores",brass)
    m=Mesh()
    rotate_y(m,AX,AZ,((-12.43,0.),(-12.43,3.88),(-11.92,3.89),(-11.21,2.91),(11.17,2.91),
                      (11.88,3.88),(12.49,3.86),(12.49,0.)),80)
    m.put("Axis | actual shared brass side pin",brass)
    m=Mesh()
    rotate_z(m,((144.76,3.21),(144.76,5.7),(145.3,6.47),(149.62,6.47),(150.08,6.15),
                (150.20,3.29),(149.89,3.17),(145.16,3.17)),88,True)
    m.put("InletRail | replaceable annular valve-stem guide",brass)


def envelope(x):
    z=AZ-.029*max(0.,x-83.)
    hw=6.52+.20*math.cos(.11*x)
    if x< -8.:hw-=.61*(-8.-x)
    if x>137.:hw-=.82*(x-137.)
    return z,hw

def slot_bound(x):
    if abs(x)<=4.8:
        return 1.58,0
    if 4.8<abs(x)<6.38-1.e-7:
        return math.sqrt(max(0.,1.58**2-(abs(x)-4.8)**2)),0
    if AX-3.15+1.e-7<x<AX+3.15-1.e-7:
        return math.sqrt(max(0.,3.15**2-(x-AX)**2)),1
    return 0.,-1

def lever(steel,wood,brass):
    m=Mesh()
    X={-11.,-8.,-6.38,6.38,-4.8,4.8,141.5,137.,AX-3.15,AX+3.15}
    X.update(s*(4.8+1.58*math.cos(math.pi*k/68)) for s in (-1,1) for k in range(35))
    X.update(AX+3.15*math.cos(math.pi*k/68) for k in range(69))
    X.update(-10.2+i*1.23 for i in range(124) if -10.2+i*1.23<141.4 and
             abs(-10.2+i*1.23)>6.70 and abs(-10.2+i*1.23-AX)>3.43)
    X=sorted({round(x,8) for x in X})
    rows=[[],[]]
    for y,K in zip((-4.42,4.42),rows):
        for x in X:
            z,w=envelope(x)
            i,j=slot_bound(x)
            lo=len(m.v);m.v.append((x,y,z-w))
            low=len(m.v);m.v.append((x,y,AZ-i))
            high=low
            if i>0:
                high=len(m.v);m.v.append((x,y,AZ+i))
            hi=len(m.v);m.v.append((x,y,z+w))
            K.append((lo,low,high,hi))
    for side,K in enumerate(rows):
        for a,b in zip(K,K[1:]):
            for i,j in ((0,1),(2,3)):
                f=(a[i],b[i],b[j],a[j])
                m.f.append(tuple(reversed(f)) if side else f)
    def outline(K):
        return [r[0] for r in K]+[K[-1][1],K[-1][3]]+[r[3] for r in K[-2::-1]]+[K[0][1]]
    def hole(K,L,R):
        k=[i for i,x in enumerate(X) if L-1.e-7<=x<=R+1.e-7]
        return [K[j][1] for j in k]+[K[j][2] for j in k[-2:0:-1]]
    a,b=rows
    # First side faces point toward negative Y; seam loops complete the
    # negative space of both the pivot and rolling gate on the X-Z profile.
    m.join(outline(b),outline(a))
    for A,B in ((-6.38,6.38),(AX-3.15,AX+3.15)):
        m.join(hole(a,A,B),hole(b,A,B))
    o=m.put("Lever | one piece thumb lever with a real pivot and sliding fork",steel)
    p=Vector((AX*.001,0.,AZ*.001))
    o.data.transform(Matrix.Translation(-p));o.location=p
    m=Mesh()
    ellipse_x(m,((116.8,163.55,0.,0.),(116.8,163.55,5.15,2.04),(119.91,163.54,8.51,3.08),
                 (128.45,163.24,10.29,4.10),(139.86,162.62,10.68,4.08),
                 (144.12,162.2,8.37,3.63),(146.6,162.11,5.6,2.51),(147.3,162.02,0.,0.)))
    o=m.put("Button | smoothly widened ash thumb pad",wood)
    o.data.transform(Matrix.Translation(-p));o.location=p
    m=Mesh()
    rotate_z(m,((127.6,0.),(127.6,3.49),(128.4,3.9),(143.12,3.9),(143.12,6.52),(144.2,7.12),
                (146.18,7.08),(146.81,6.26),(146.81,0.)),96,center=(128.,0.))
    m.put("StopDial | polished aperture-stop knob",brass)

def spring_centerlines(low=132.7,high=144.4):
    return [(5.17*math.cos(t),5.17*math.sin(t),low+(high-low)*j/340)
            for j in range(341) for t in (j*math.tau*4.25/340,)]

def piston(steel,brass,cap):
    m=Mesh()
    rotate_z(m,((34.55,0.),(34.55,3.03),(37.54,3.54),(40.10,3.64),(42.63,3.14),
                (43.23,2.82),(164.63,2.82),(165.52,2.34),(165.52,0.)),96)
    m.put("Plunger | polished stepped axial shaft",steel)
    m=Mesh()
    rotate_z(m,((STOP_Z,0.),(STOP_Z,5.27),(34.25,5.59),(34.98,5.62),
                (36.13,5.34),(36.55,4.96),(36.62,0.)),112)
    m.put("Seal | molded graphite back-to-seat shutoff disc",cap)
    m=Mesh()
    rotate_y(m,0.,AZ,((-6.24,0.),(-6.24,1.81),(-5.10,1.55),(-4.83,1.36),(4.83,1.36),
                     (5.1,1.55),(6.24,1.81),(6.24,0.)),80)
    m.put("Stud | transverse follower pin through real X slot",brass)
    m=Mesh()
    rotate_z(m,((130.69,2.85),(130.69,5.60),(131.35,6.20),(132.16,6.19),(132.48,5.81),(132.48,2.86)),100,True)
    m.put("PressureRing | sliding rim of spring capture collar",brass)
    m=Mesh();m.add(tube(spring_centerlines(),.56,n=46))
    m.put("Spring | continuous 4.25-turn compression coil",steel)

def product(root,out):
    steel,oat,wood,olive,brass,cap,black=pbr(root,out)
    vessel(steel,oat,black);stand(olive,brass,cap);frame(steel,brass,wood)
    lever(steel,wood,brass);piston(steel,brass,cap)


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
    print("H158 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Nine packed steel, enamel and ash maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:3]]
        check(len(tex)==3 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual steel, enamel and ash PBR inputs")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k in ("Lever","Button"):
        check((part(sc,k).matrix_world.translation-Vector((AX*.001,0.,AZ*.001))).length<.00002,
              "Actual saved side lever axis "+k)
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
def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,v) in D.items():
        nb=len(tuple(ticks())) if k=="FillScale" else C.get(k,1)
        ec=2*nb if k=="FillScale" else E.get(k,2)
        check(v["bodies"]==nb and v["euler"]==ec,"Actual closed topology for "+k)
    V=D["Vessel"][0]; left=(0,-1,0);right=(0,1,0); up=(0,0,1);down=(0,0,-1)
    check(clear(V,(0,0,20.),up,137.),"True top-to-bottom open funnel when valve is removed")
    width=hit(V,0,0,28.,right)
    check(abs(width-4.45)<.008,"Open nozzle actual diameter 8.9 mm")
    z=19.72+hit(D["Seal"][0],0,0,19.72,up)
    z1=150.-hit(V,5.21,0,150.,down)
    check(abs(z-STOP_Z)<.007 and abs(z-z1)<.009,"Geometric valve closes flat against the real annular seat")
    for a in (0.,math.pi/6.,math.pi*.66,math.pi*1.33):
        v=(math.cos(a),math.sin(a),0)
        check(abs(hit(D["Seal"][0],0,0,STOP_Z+.68,v)-(5.59+.39/.73*.03))<.008,"Stopper covers annulus, not merely the centerline")
    measured=[]
    for (a,r),(b,s) in zip(INNER,INNER[1:]):
        if b>a:
            h=(a+b)*.5
            radius=hit(V,0,0,h,right)
            check(abs(radius-(r+s)*.5)<.009,"True tapered and open food reservoir")
            measured.append((h,radius))
    for v in (200,400,600):
        y=mark_z(v)
        r=hit(V,0,0,y,(math.cos(1.537),math.sin(1.537),0.))
        g=hit(D["FillScale"][0],0,0,y,(math.cos(1.537),math.sin(1.537),0.))
        check(.007<r-g<.077 and abs(mass(INNER,y)-v)<.009,
              "All three volume witnesses actually touch the real bowl interior")
    guide=hit(D["InletRail"][0],0,0,147.65,right)
    shaft=8.-hit(D["Plunger"][0],0,8.,143.,left)
    check(abs(shaft-2.82)<.015 and abs(guide-3.17)<.013,"Actual guided sliding clearance")
    feed=hit(D["Lever"][0],0,0,AZ,up); ax=hit(D["Lever"][0],AX,0,AZ,up)
    hub=hit(D["Bearings"][0],AX,8.4,AZ,up)
    check(abs(feed-1.58)<.01 and abs(ax-3.15)<.015 and abs(hub-3.13)<.013,
          "Long trigger channel and actual coaxial hinge bores")
    travel=AX-AX/math.cos(THETA)
    check(abs(travel)+1.36<4.8 and LIFT>5.8 and LIFT<6.1,"Gate stroke within fork; no idealized clipping")
    rest=hit(D["Cradle"][0],0,0,58.78,right)-(100.-hit(V,0,100.,58.78,left))
    check(abs(rest-.006)<.008,"Vessel naturally seats against a real rolled cradle crown")
    for i in (0,1,2):
        x,y=72.*math.cos(i*math.tau/3),72.*math.sin(i*math.tau/3)
        check(abs(hit(D["Feet"][0],x,y,-1.,up)-1.17)<.005,"Three planted cradle pads")
    return dict(nozzle_actual_diameter_mm=round(2*width,4),seal_face_mm=round(z,4),
                shaft_radial_play_mm=round(guide-shaft,4),lever_slot_usable_center_mm=[-4.8,4.8],
                stroke_mm=round(LIFT,4),slot_relative_travel_mm=round(travel,4),cradle_seat_mm=round(rest,4),
                nominal_fill_reference_levels_mm={str(v):round(mark_z(v),3) for v in (200,400,600)},
                modeled_headroom_ml=round(mass(INNER,143.7),3),actual_reservoir_ray_samples=measured,
                parts={k:v for k,(_,v) in D.items()})

def mold_cup(m,x,y):
    ZR=((.52,0.),(.52,13.42),(.98,14.36),(1.36,14.78),(18.43,20.03),(19.71,20.45),(20.54,20.18),
        (20.42,19.48),(19.43,19.81),(18.41,19.49),(1.89,14.10),(1.56,13.41),(1.56,0.))
    P=[]
    for z,r in ZR:
        P.append([(x+(r+.49*math.cos(42*a))*math.cos(a),y+(r+.49*math.cos(42*a))*math.sin(a),z)
                  for a in (math.tau*i/168 for i in range(168))] if r else [(x,y,z)])
    m.add(P)

def staged_filling():
    soft=plain("Temporary ginger pancake batter",(.643,.393,.125),.622)
    n=soft.node_tree.nodes;l=soft.node_tree.links
    tex=n.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=72.
    bump=n.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.16
    bump.inputs["Distance"].default_value=.000044
    l.new(tex.outputs["Fac"],bump.inputs["Height"])
    l.new(bump.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    cases=plain("Temporary dusky ochre pleated paper cups",(.274,.132,.065),.827)
    for j,(x,y) in enumerate(((0.,0.),(-48.,-22.),(-49.,29.),(4.,-52.))):
        m=Mesh();mold_cup(m,x,y)
        m.put("TMP paper cup "+str(j+1),cases)
        m=Mesh()
        rotate_z(m,((1.82,0.),(1.82,12.46),(2.12,13.42),(10.07,15.8),(11.2,15.54),
                    (11.66,14.65),(11.80,0.)),112,center=(x,y))
        m.put("TMP cup batter "+str(j+1),soft)
    m=Mesh()
    rotate_z(m,((11.71,0.),(11.71,4.51),(13.02,3.0),(21.61,2.67),(31.76,2.76),
                (47.11,3.06),(59.5,3.18),(66.47,3.61),(66.47,0.)),96)
    m.put("TMP falling batter stream reaches seated cup",soft)
    m=Mesh()
    h=mark_z(400.)
    P=[(52.,0.)]+[(a,rad_profile(INNER,a)-.61) for a,b in INNER if 52.<a<h-1.0]
    P.extend(((h-.35,rad_profile(INNER,h-.35)-.53),(h,rad_profile(INNER,h)-.77),
              (h-.30,rad_profile(INNER,h)-1.68),(h-.33,0.)))
    rotate_z(m,tuple((z+42,r) for z,r in P),128)
    m.put("TMP fill surface inside working funnel",soft)

def stage_pose(sc,view):
    if view=="hero":return
    for k in ("Lever","Button"):
        part(sc,k).rotation_euler.y+=THETA
    for k in ("Plunger","Seal","Stud","PressureRing"):
        part(sc,k).location.z+=.001*LIFT
    ob=part(sc,"Spring")
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        for v in bm.verts:
            f=min(1.,max(0.,(.1444-v.co.z)/(.1444-.1327)))
            v.co.z+=f*.001*LIFT
        bm.to_mesh(ob.data)
    finally:bm.free()
    if view=="use":
        for k in ROLES:
            if k in ("Stand","Feet","Cradle"):
                part(sc,k).hide_render=True
            else:
                part(sc,k).location.z+=.042
        staged_filling()


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h158-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H158 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary charcoal plum stone counter",(.093,.071,.079),.83))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.165,-.205,.286),27,.221,.153,(1,.951,.892)),
        ((.192,.147,.254),20.2,.157,.134,(.912,.951,1)),
        ((.127,-.148,.109),4.0,.114,.094,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.024,-.011,.083))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.030,-.004,.084),(.121,-.283,.162),.365),
        "detail": ((.032,.005,.136),(.119,-.168,.248),.285),
        "use": ((.032,-.012,.101),(.138,-.241,.144),.389),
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
        orient=orient @ Quaternion((0,0,1),math.radians(1.9))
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
    scene.view_settings.exposure=-1.21
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h158-render-",dir=out) as tmpdir:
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
    print("H158 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?",default="hero")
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


# END H158 RECIPE
