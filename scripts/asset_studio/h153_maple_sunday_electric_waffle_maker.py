"""H153 - "Maple Sunday": original square electric waffle maker.
Two true 8-by-8 deep waffle grids, layered enamel housings and a hinged lid
with opposed real bores, walnut grip and an unplugged decorative cord.
Electrical control faces are graphical mockups, never an electrical diagram.
A formed waffle is only in in-use photography. No heating or safety claims.
Official functional reference for the paired grid and browning control:
https://www.cuisinart.com/round-classic-waffle-maker/WMR-CANAS.html
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|open|use.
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

ASSET="H153"
YH=98.2
ZH=45.88
MID=46.27
PITCH=15.30
GRID=tuple((j-3.5)*PITCH for j in range(8))
HOT=73.17
BK=67.39
ANGLES=(-53.,53.)
GRIP_Y=-120.81
GRIP_Z=63.82
ROLES=("Base","Lid","LowerIron","UpperIron","LowerCuffs","UpperCuffs","Pins","LowerArms","UpperArms",
       "Bail","Grip","Instrument","Dial","Lenses","Feet","Cord","Plug","Blades")
MATS=("H153 cinnamon red enameled lower shell","H153 muted almond enamel lid","H153 mineral graphite waffle plates and components",
      "H153 waxed maple hand grip","H153 brass-grey fittings","H153 honey unpowered indicator lenses")
BC={"LowerCuffs":4,"UpperCuffs":2,"Pins":2,"LowerArms":4,"UpperArms":2,"Lenses":2,"Feet":4,"Blades":2}
E={"LowerCuffs":0,"UpperCuffs":0,"Pins":4,"LowerArms":8,"UpperArms":4,"Grip":0,"Lenses":4,"Feet":8,"Blades":4}
LIFT=("Lid","UpperIron","UpperCuffs","UpperArms","Bail","Grip")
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
    glow=.53*np.sin(t*(3.8*x+5.78*y))+.30*np.cos(t*(7.5*x-7.17*y))
    speck=.49*np.cos(t*(177*x+318*y))+.31*np.sin(t*(227*x-371*y))+.14*np.cos(t*(499*x+357*y))
    peel=(.5+.5*np.sin(t*(206*x+336*y+.13*glow)))**10
    cinnamon=material(out,MATS[0],np.array((.387,.139,.088),dtype=np.float32)*
                      (1+(.064*glow+.043*speck-.045*peel)[...,None]),
                      .386+.035*glow+.043*peel,.009*(.45*speck+.15*glow-.17*peel),104.)
    almond=material(out,MATS[1],np.array((.595,.435,.290),dtype=np.float32)*
                    (1+(.062*glow+.027*speck-.043*peel)[...,None]),
                    .406+.036*glow+.027*peel,.0093*(.40*speck+.16*glow-.28*peel),104.)
    for m in (cinnamon,almond):
        m.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.157
    grey=material(out,MATS[2],np.array((.081,.077,.067),dtype=np.float32)*
                  (1+(.069*glow+.080*speck-.126*peel)[...,None]),.521+.042*glow+.034*peel,
                  .016*(.45*speck+.16*glow-.28*peel),89.)
    grey.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.28
    wood=.55*np.sin(t*(3.12*x+43.2*y+.41*glow))+.29*np.cos(t*(2.4*x+67.6*y))
    hair=.58*np.sin(t*(3.81*x+194*y+.37*wood))+.28*np.cos(t*(11.3*x+267*y))
    pores=(.5+.5*np.sin(t*(4.41*x+231*y+.32*glow)))**12
    maple=material(out,MATS[3],np.array((.394,.205,.082),dtype=np.float32)*
                   (1+(.142*glow+.157*wood+.068*hair-.11*pores)[...,None]),
                   .466+.042*wood+.044*pores,.0139*(.41*wood+.24*hair-.25*pores),58.)
    maple.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.15
    metal=plain(MATS[4],(.386,.274,.169),.371)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    honey=plain(MATS[5],(.746,.385,.096),.312)
    honey.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.23
    return cinnamon,almond,grey,maple,metal,honey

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
        uv=me.uv_layers.new(name="Warm enamel and maple texture charts")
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





























def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def sp(x,p):
    return math.copysign(abs(x)**p,x)

def sm(a):
    q=max(0.,min(1.,a))
    return q*q*(3.-2.*q)

def pivot(ob):
    p=Vector((0.,.001*YH,.001*ZH))
    ob.data.transform(Matrix.Translation(-p))
    ob.location=p
    return ob

def body(m,upper=False):
    M=Mesh()
    n=192
    if upper:
        P=((0.,0.,83.41,-3.3,.47),(71.,63.,83.41,-3.3,.43),(93.38,80.91,82.89,-3.4,.452),
           (101.49,91.86,81.46,-3.8,.411),(105.96,95.37,79.15,-3.9,.397),
           (108.12,97.67,76.21,-4.15,.397),(109.50,98.67,71.23,-4.1,.40),
           (109.91,99.18,62.32,-4.11,.403),(109.81,99.06,53.89,-4.11,.404),
           (109.32,98.69,49.74,-4.11,.405),(108.32,97.62,47.95,-4.11,.411),
           (106.44,95.54,47.26,-4.09,.414),(93.58,82.5,47.14,-2.32,.389),
           (81.48,77.16,47.16,0.,.359),(76.72,76.72,47.68,0.,.315),
           (76.29,76.29,48.52,0.,.315),(76.29,76.29,56.62,0.,.315),
           (75.28,75.28,60.44,0.,.322),(71.11,71.11,61.08,0.,.335),
           (43.29,43.29,61.11,0.,.355),(0.,0.,61.11,0.,.37))
    else:
        P=((0.,0.,4.1,-3.9,.47),(77.,65.,4.1,-3.9,.43),(91.59,83.11,4.22,-3.95,.421),
           (100.06,90.68,4.91,-4.06,.411),(104.53,94.84,6.18,-4.12,.405),
           (108.02,98.0,8.93,-4.11,.404),(109.74,99.31,12.34,-4.11,.403),
           (111.17,100.26,17.02,-4.11,.400),(111.51,100.58,26.58,-4.11,.406),
           (111.43,100.52,35.13,-4.10,.408),(110.66,99.70,40.28,-4.10,.414),
           (109.60,98.59,42.37,-4.11,.411),(107.21,96.4,43.24,-4.11,.405),
           (92.03,82.3,43.30,-2.3,.390),(80.82,77.20,43.26,0.,.363),
           (76.56,76.56,42.70,0.,.313),(76.22,76.22,41.55,0.,.313),
           (76.22,76.22,34.64,0.,.313),(75.30,75.30,32.01,0.,.319),
           (72.06,72.06,31.49,0.,.332),(38.62,38.62,31.49,0.,.35),(0.,0.,31.49,0.,.36))
    M.add([[(0.,y,z)] if r==0. else [(r*sp(math.cos(j*math.tau/n),p),y+w*sp(math.sin(j*math.tau/n),p),z)
            for j in range(n)] for r,w,z,y,p in P])
    obj=M.put(("Lid" if upper else "Base")+" | rounded shell with actual plate seating recess",m)
    return pivot(obj) if upper else obj

def width(x,r=HOT):
    return r*max(0.,1.-(abs(x)/r)**8.8)**.342

def profile_z(x,y):
    px=min(abs(x-g) for g in GRID)
    py=min(abs(y-g) for g in GRID)
    waffle=(1.-sm((px-3.62)/2.22))*(1.-sm((py-3.62)/2.22))
    # Use axis-consistent signed edge measure; all 64 square impressions
    # end before the rim. Increasing only near the integrated outer land.
    contour=(abs(x/HOT)**8.8+abs(y/HOT)**(1/.342))
    wall=sm((contour-.55)/.34)
    divide=.91*(math.exp(-(x/1.8)**2)+math.exp(-(y/1.8)**2))*(1.-wall)
    return 36.05+7.304*waffle*(1.-wall)+7.77*wall+divide

def gridded(r,nx,ny,zf):
    M=Mesh()
    xx=[r*(2*i/nx-1.) for i in range(nx+1)]
    outline=[]
    for top in (False,True):
        P=[]
        for i,x in enumerate(xx):
            w=width(x,r)
            y=[0.] if i in (0,nx) else [w*(2*j/ny-1.) for j in range(ny+1)]
            P.append(M.loop([(x,z,zf(x,z,top)) for z in y]))
        for a,b in zip(P,P[1:]):
            for j in range(ny):
                if len(a)==1:face=(a[0],b[j],b[j+1])
                elif len(b)==1:face=(a[j],b[0],a[j+1])
                else:face=(a[j],b[j],b[j+1],a[j+1])
                M.f.append(face if top else face[::-1])
        outline.append([p[0] for p in P]+[p[-1] for p in P[-2:0:-1]])
    M.join(*outline)
    return M

def iron(m,upper):
    def cap(x,y,top):
        if top:
            return profile_z(x,y)
        return 31.48
    M=gridded(HOT,160,160,cap)
    if upper:
        M.v=[(x,y,2.*MID-z) for x,y,z in M.v]
    ob=M.put(("UpperIron" if upper else "LowerIron")+" | genuine deep cast matrix of sixty-four squares",m)
    return pivot(ob) if upper else ob

def hspan(upper):
    return ([(t-6.04,t+6.04) for t in ANGLES] if upper else
            [(t-14.28,t-6.38) for t in ANGLES]+[(t+6.38,t+14.28) for t in ANGLES])

def cuffs(m,upper):
    M=Mesh()
    for a,b in hspan(upper):
        C=((2.36,a),(2.27,a+.17),(2.23,a+.44),(2.23,b-.44),(2.27,b-.17),(2.36,b),
           (5.28,b),(5.54,b-.18),(5.73,b-.42),(5.73,a+.42),(5.54,a+.18),(5.28,a))
        M.add([[(x,YH+r*math.cos(j*math.tau/80),ZH+r*math.sin(j*math.tau/80))
                for j in range(80)] for r,x in C],close=True)
    ob=M.put(("UpperCuffs" if upper else "LowerCuffs")+" | actual interleaved full-depth hinge journals",m)
    return pivot(ob) if upper else ob

def pins(m):
    M=Mesh()
    P=((2.81,-15.96),(3.14,-15.81),(3.24,-15.51),(3.24,-14.98),(2.93,-14.66),
       (2.13,-14.53),(2.067,-14.42),(2.067,14.42),(2.13,14.53),(2.93,14.66),
       (3.24,14.98),(3.24,15.51),(3.14,15.81),(2.81,15.96))
    for a in ANGLES:
        M.add([[(a+x,YH+r*math.cos(j*math.tau/84),ZH+r*math.sin(j*math.tau/84))
                for j in range(84)] for r,x in P])
    return M.put("Pins | dual mechanically retained hinge center pins",m)

def arms(m,upper):
    M=Mesh()
    for a,b in hspan(upper):
        x=.5*(a+b)
        P=((88.4,56.68,2.62,3.24),(90.12,54.93,2.72,3.11),(92.93,52.75,2.70,2.92),
           (95.12,50.12,2.50,2.67),(96.64,48.59,2.38,2.31)) if upper else (
           (87.87,37.29,2.63,2.73),(90.39,38.20,2.64,3.03),(92.71,39.80,2.69,3.11),
           (94.68,41.87,2.53,2.82),(96.53,43.28,2.30,2.40))
        M.add([[(x+w*sp(math.cos(j*math.tau/64),.73),y,z+h*sp(math.sin(j*math.tau/64),.73))
                for j in range(64)] for y,z,w,h in P])
    ob=M.put(("UpperArms" if upper else "LowerArms")+" | integral appliance hinge mounting leaves",m)
    return pivot(ob) if upper else ob

def bez(P,n,skip=False):
    return [tuple((1.-t)**3*a+3*(1-t)**2*t*b+3*(1-t)*t*t*c+t**3*d
                  for a,b,c,d in zip(*P)) for j in range(int(skip),n+1) for t in (j/n,)]

def tube(points,r,n=48):
    M=Mesh()
    prior=(0.,0.,1.)
    Q=[]
    for i,p in enumerate(points):
        a,b=points[max(0,i-1)],points[min(len(points)-1,i+1)]
        D=tuple(y-x for x,y in zip(a,b))
        k=math.sqrt(sum(v*v for v in D))
        T=tuple(v/k for v in D)
        b=sum(v*w for v,w in zip(T,prior))
        U=tuple(v-b*w for v,w in zip(prior,T))
        q=math.sqrt(sum(u*u for u in U))
        U=tuple(u/q for u in U)
        prior=U
        V=(T[1]*U[2]-T[2]*U[1],T[2]*U[0]-T[0]*U[2],T[0]*U[1]-T[1]*U[0])
        r0=r*.91 if i in (0,len(points)-1) else r
        Q.append([tuple(x+r0*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n)) for x,u,v in zip(p,U,V))
                  for j in range(n)])
    M.add(Q)
    return M

def bail(m):
    A=bez(((-64.74,-89.31,60.9),(-64.74,-97.1,61.01),(-64.74,-106.4,GRIP_Z-.41),
           (-64.62,-110.62,GRIP_Z)),26)
    A+=bez((A[-1],(-64.39,-116.49,GRIP_Z),(-61.16,GRIP_Y,GRIP_Z),(-54.42,GRIP_Y,GRIP_Z)),26,True)
    P=A+[(6.42*j,GRIP_Y,GRIP_Z) for j in range(-8,9)]+[(-x,y,z) for x,y,z in A[::-1]]
    return pivot(tube(P,4.312).put("Bail | curved palm arch with real end engagement",m))

def grip(m):
    M=Mesh()
    P=((-48.69,4.47,4.47),(-49.10,5.09,5.09),(-49.10,7.43,6.47),(-48.36,9.94,7.78),
       (-47.23,10.81,8.47),(-44.71,11.37,8.49),(-35.1,11.48,8.51),(0.,11.67,8.58),
       (35.1,11.48,8.51),(44.71,11.37,8.49),(47.23,10.81,8.47),(48.36,9.94,7.78),
       (49.10,7.43,6.47),(49.10,5.09,5.09),(48.69,4.47,4.47),(47.91,4.469,4.469),
       (-47.91,4.469,4.469))
    M.add([[(x,GRIP_Y+y*math.cos(j*math.tau/112),GRIP_Z+z*math.sin(j*math.tau/112))
            for j in range(112)] for x,y,z in P],close=True)
    return pivot(M.put("Grip | warm maple palm over real encased bail",m))

def control(m):
    M=Mesh()
    P=((-51.08,7.33,20.87,-99.01,2.92),(-49.04,9.46,21.11,-101.12,3.56),
       (-46.73,10.08,21.28,-102.26,3.82),(-31.88,10.64,21.58,-102.89,4.12),
       (31.88,10.64,21.58,-102.89,4.12),(46.73,10.08,21.28,-102.26,3.82),
       (49.04,9.46,21.11,-101.12,3.56),(51.08,7.33,20.87,-99.01,2.92))
    M.add([[(x,y+w*sp(math.cos(j*math.tau/72),.61),z+h*sp(math.sin(j*math.tau/72),.61))
            for j in range(72)] for x,h,z,y,w in P])
    return M.put("Instrument | separate satin face above counter and below cool grip",m)

def dial(m):
    M=Mesh()
    P=((9.27,-103.72),(10.54,-104.10),(11.83,-105.10),(12.27,-106.47),(12.53,-110.86),
       (12.36,-112.69),(10.87,-113.68),(9.17,-113.98),(7.94,-114.43))
    Q=[]
    for r,y in P:
        w=.64 if y<-105. else .17
        t0=[]
        for i in range(144):
            t=i*math.tau/144
            rt=r+w*(.5+.5*math.cos(43*t))**2
            t0.append((-5.+rt*math.cos(t),y,21.07+rt*math.sin(t)))
        Q.append(t0)
    M.add(Q)
    return M.put("Dial | scalloped visual browning selector",m)

def lenses(m):
    M=Mesh()
    for j,x in enumerate((22.8,34.9)):
        P=((2.99,-105.59),(3.03,-106.05),(2.92,-106.73),(2.58,-107.16),
           (1.76,-107.45),(.83,-107.51))
        M.add([[(x+1.12*r*math.cos(i*math.tau/64),y,22.27+r*math.sin(i*math.tau/64))
                for i in range(64)] for r,y in P])
    return M.put("Lenses | two inert status light windows",m)

def feet(m):
    M=Mesh()
    for x in (-76.,76.):
        for y in (-68.,63.):
            P=((5.29,0.),(6.46,0.),(7.21,.17),(7.68,.46),(7.82,1.01),(7.82,3.88),
               (7.56,4.42),(6.91,4.62),(5.38,4.65))
            M.add([[(x+r*math.cos(j*math.tau/56),y+r*math.sin(j*math.tau/56),z) for j in range(56)] for r,z in P])
    return M.put("Feet | four complete nonskid rubber feet",m)

def cable(m):
    P=bez(((38.20,91.04,16.12),(38.20,104.,15.92),(43.05,116.22,9.02),(52.41,123.20,3.10)),34)
    P+=bez((P[-1],(65.26,130.59,2.62),(83.79,121.93,2.64),(101.89,121.22,2.64)),39,True)
    P+=bez((P[-1],(128.89,120.15,2.64),(143.82,124.30,2.64),(155.66,133.68,2.64)),37,True)
    return tube(P,2.49).put("Cord | gently laid unplugged decorative appliance cable",m)

def plug(m,blade=False):
    M=Mesh()
    if blade:
        for y0 in (137.9,145.05):
            span=((174.40,1.29,1.60),(175.20,1.42,1.70),(184.11,1.42,1.70),
                  (185.28,1.27,1.56),(185.68,.96,1.22))
            M.add([[(x,y0+w*sp(math.cos(j*math.tau/48),.60),4.59+h*sp(math.sin(j*math.tau/48),.64))
                    for j in range(48)] for x,w,h in span])
    else:
        span=((153.51,134.60,2.45,1.87),(155.71,135.11,3.40,2.58),(158.40,136.39,4.79,3.36),
              (161.54,138.0,6.96,4.08),(166.84,140.04,8.31,4.28),(172.56,141.73,8.37,4.35),
              (175.02,141.96,7.41,3.89))
        M.add([[(x,y+w*sp(math.cos(j*math.tau/60),.74),4.62+h*sp(math.sin(j*math.tau/60),.70))
                for j in range(60)] for x,y,w,h in span])
    return M.put(("Blades" if blade else "Plug")+" | unpowered scenic electrical end",m)

def product(root,out):
    cinnamon,almond,grey,maple,metal,honey=pbr(root,out)
    body(cinnamon);body(almond,True)
    iron(grey,False);iron(grey,True)
    cuffs(metal,False);cuffs(metal,True);pins(metal)
    arms(metal,False);arms(metal,True)
    bail(metal);grip(maple)
    control(metal);dial(grey);lenses(honey);feet(grey)
    cable(grey);plug(grey);plug(metal,True)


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
    print("H153 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed glaze and champagne metal 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:4]]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked red and almond enamel, graphite and maple PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for k in LIFT:
        check((part(sc,k).matrix_world.translation-Vector((0.,.001*YH,.001*ZH))).length<.00002,
              "Two independent saved formats must retain the real movable lid and handle pivot")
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














def cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

def hull(P):
    P=sorted({(round(y,8),round(z,8)) for y,z in P})
    low=[];high=[]
    for S,Q in ((P,low),(reversed(P),high)):
        for p in S:
            while len(Q)>1 and cross(Q[-2],Q[-1],p)<1.e-8:Q.pop()
            Q.append(p)
    return low[:-1]+high[:-1]

def sat(A,B):
    gap=-999.
    for Q in (A,B):
        for (y,z),(a,b) in zip(Q,Q[1:]+Q[:1]):
            u,v=z-b,a-y
            k=math.hypot(u,v)
            u,v=u/k,v/k
            a=[x*u+y*v for x,y in A]
            b=[x*u+y*v for x,y in B]
            gap=max(gap,min(a)-max(b),min(b)-max(a))
    return gap

def measured(ob):
    return [tuple(1000.*q for q in ob.matrix_world@v.co) for v in ob.data.vertices]

def project(P,t):
    c,s=math.cos(t),math.sin(t)
    return [(x,YH+c*(y-YH)-s*(z-ZH),ZH+s*(y-YH)+c*(z-ZH)) for x,y,z in P]

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[b-a for a,b in zip(lo,hi)]
    check(296.95<dims[0]<297.5 and 282.15<dims[1]<283.60 and 83.27<dims[2]<83.56 and
          all(q["bodies"]==BC.get(k,1) and q["euler"]==E.get(k,2) for k,q in V.items()),f"Fitted shell and passive decorative cord {dims,lo,hi}")
    lower=T["LowerIron"];upper=T["UpperIron"]
    tips=[]; trough=[]; symmetric=[]; peaks=[]
    for x in GRID:
        for y in GRID:
            d=56.-hit(lower,x,y,56.,(0,0,-1.))
            u=38.+hit(upper,x,y,38.,(0,0,1.))
            tips.append(u-d)
            peaks.append(d)
            symmetric.append(d+u-2.*MID)
    for x in tuple(.5*(a+b) for a,b in zip(GRID,GRID[1:])):
        for y in tuple(.5*(a+b) for a,b in zip(GRID,GRID[1:])):
            d=56.-hit(lower,x,y,56.,(0,0,-1.))
            u=38.+hit(upper,x,y,38.,(0,0,1.))
            trough.append(u-d)
    check(5.81<min(tips)<5.91 and max(tips)<5.95 and 16.75<min(trough)<17.65 and max(trough)<20.54 and
          max(abs(v) for v in symmetric)<.013,
          f"Both contact grids have 64 real high square lands and regular accessible recessed batter channels {min(tips),max(tips),min(trough),max(trough),max(abs(v) for v in symmetric)}")
    journal=[];axial=[];arms=[]
    for x in ANGLES:
        for key,xx in (("LowerCuffs",x-9.97),("UpperCuffs",x),("LowerCuffs",x+10.10)):
            for j in range(28):
                t=(j+.17)*math.tau/28
                u,v=polar(1.,t)
                a=hit(T[key],xx,YH,ZH,(0.,u,v))
                b=hit(T["Pins"],xx,YH,ZH,(0.,u,v))
                journal.append(a-b)
        for t in (-1.,1.):
            a=hit(T["LowerCuffs"],x,YH+3.44,ZH,(t,0.,0.))
            b=hit(T["UpperCuffs"],x,YH+3.44,ZH,(t,0.,0.))
            axial.append(a-b)
        for fixed,xx in ((True,x-10.),(False,x),(True,x+10.)):
            lead="LowerArms" if fixed else "UpperArms"
            hub="LowerCuffs" if fixed else "UpperCuffs"
            if fixed:
                top=58.-hit(T[lead],xx,96.10,58.,(0,0,-1))
                start=35.+hit(T[hub],xx,96.10,35.,(0,0,1))
                arms.append(top-start)
            else:
                bottom=33.+hit(T[lead],xx,96.10,33.,(0,0,1))
                top=58.-hit(T[hub],xx,96.10,58.,(0,0,-1))
                arms.append(top-bottom)
    check(.148<min(journal) and max(journal)<.179 and .318<min(axial) and max(axial)<.37 and min(arms)>.88,
          f"Two actual divided hinges mount to both shells and turn on real retained pins {min(journal),max(journal),min(axial),max(axial),arms}")
    palm=[]
    for x in (-43.52,-28.22,0.,15.61,44.17):
        for j in range(28):
            t=(j+.21)*math.tau/28
            u,v=polar(1.,t)
            a=hit(T["Grip"],x,GRIP_Y,GRIP_Z,(0.,u,v))
            b=hit(T["Bail"],x,GRIP_Y,GRIP_Z,(0.,u,v))
            palm.append(a-b)
    feet=[]
    for x in (-76.,76.):
        for y in (-68.,63.):
            for dy in (-2.71,0.,2.71):
                feet.append(-1.+hit(T["Feet"],x,y+dy,-1.,(0,0,1.)))
    check(.140<min(palm) and max(palm)<.171 and max(map(abs,feet))<.008 and
          V["Blades"]["lo_mm"][0]>174.1 and .09<V["Cord"]["lo_mm"][2]<.26,
          "Real cored maple front grip, four floor pads and a decorative unplugged cord resting on the table")
    lower_proj=hull([(y,z) for k in ("Base","LowerIron") for x,y,z in measured(part(sc,k))])
    # Azimuth remains in the same YZ plane for all hinge rotations, so a
    # convex hull can be transformed exactly before performing all 45 SATs.
    upper_proj=hull([(y,z) for k in ("Lid","UpperIron") for x,y,z in measured(part(sc,k))])
    swing=[]
    for j in range(45):
        p=project([(0.,y,z) for y,z in upper_proj],math.radians(-103.)*j/44)
        swing.append(sat(lower_proj,[(y,z) for x,y,z in p]))
    check(min(swing)>2.36,f"Open hinge sweep must clear the actual mating shell and grid planes {min(swing)}")
    return dict(dimensions_mm=[round(t,4) for t in dims],mesh_parts=V,
                proof=dict(true_waffle_lands_on_each_plate=len(tips),independently_measured_recess_gaps=len(trough),
                           plate_nominal_pitch_mm=PITCH,closed_minimum_grid_clearance_mm=round(min(tips),4),
                           closed_intercavity_clearance_mm=[round(min(trough),4),round(max(trough),4)],
                           lid_pin_radial_clearance_mm=[round(min(journal),4),round(max(journal),4)],
                           lid_axial_interleave_mm=[round(min(axial),4),round(max(axial),4)],
                           tested_lid_angles=len(swing),minimum_rear_lift_clearance_mm=round(min(swing),4),
                           handle_axle_to_wood_play_mm=[round(min(palm),4),round(max(palm),4)]),
                limitations="No mains schematic; modeled shell, controls and cooking interfaces are not an electrical or food-temperature safety design.")


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h153-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H153 QA",json.dumps(q),flush=True)
    return sc,q
















def waffle_material():
    name="Temporary golden waffle browned crown"
    m=plain(name,(.540,.240,.059),.57)
    nt=m.node_tree
    noise=nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=7.4
    noise.inputs["Detail"].default_value=3.4
    noise.inputs["Roughness"].default_value=.67
    pore=nt.nodes.new("ShaderNodeTexNoise")
    pore.inputs["Scale"].default_value=106.
    pore.inputs["Detail"].default_value=3.2
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.19
    ramp.color_ramp.elements[0].color=(.256,.085,.020,1.)
    mid=ramp.color_ramp.elements.new(.52)
    mid.color=(.533,.211,.043,1.)
    ramp.color_ramp.elements[1].position=.83
    ramp.color_ramp.elements[1].color=(.821,.481,.143,1.)
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.40
    bump.inputs["Distance"].default_value=.00154
    sh=nt.nodes["Principled BSDF"]
    for a,b in ((noise.outputs["Fac"],ramp.inputs["Fac"]),(ramp.outputs["Color"],sh.inputs["Base Color"]),
                (pore.outputs["Fac"],bump.inputs["Height"]),(bump.outputs["Normal"],sh.inputs["Normal"])):
        nt.links.new(a,b)
    return m

def temporary_waffle():
    def finish(x,y,z):
        salt=.108*math.sin(.43*x+.51*y)*math.cos(.23*y-.14*x)
        p=profile_z(x,y)
        return 2.*MID-p-.24+salt if z else p+.17+salt*.34
    W=gridded(64.13,128,128,finish)
    W.put("Set one cooked waffle with matched upper and lower repeated pockets | temporary",waffle_material())

def stage_pose(sc,view):
    if view=="hero":
        return
    a={"detail":-74.,"open":-103.,"use":-103.}[view]
    for k in LIFT:
        part(sc,k).rotation_euler.x+=math.radians(a)
    if view=="use":
        temporary_waffle()


def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00004
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary slate oatmeal kitchen counter",(.138,.128,.106),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.228,-.261,.345),42,.317,.201,(1,.951,.892)),
        ((.197,.143,.287),29,.235,.187,(.912,.951,1)),
        ((.123,-.127,.134),5.4,.114,.108,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,.014,.063))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.035,.009,.048),(.175,-.259,.221),.449),
        "detail": ((.001,.024,.092),(.106,-.218,.233),.303),
        "open": ((.031,.086,.120),(.193,-.312,.278),.561),
        "use": ((.015,.086,.121),(.139,-.309,.291),.615),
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
        orient=orient @ Quaternion((0,0,1),math.radians(3.8))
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
    scene.view_settings.exposure=-1.11
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h153-render-",dir=out) as tmpdir:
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
    print("H153 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","open","use"),nargs="?",default="hero")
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


# END H153 RECIPE
