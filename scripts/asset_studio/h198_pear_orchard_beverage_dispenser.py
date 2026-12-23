"""H198 | 'Pear Orchard': gravity tabletop beverage dispenser.
Original large softly lobed clear reservoir, wide removable walnut lid,
shaped stand, real side-wall bore and elbow, and visible off/on lever.
Geometry and nominal cavity only, not a flow, seal, food, load or
durability certification. Display beverage and glass are render props.
Primary type reference, no shape replica or branding:
https://www.kilnerjar.co.uk/0025405-clip-top-round-drinks-dispenser-5-litre/
https://www.kilnerjar.co.uk/stainless-steel-tap/
https://www.ikea.com/gb/en/p/vardagen-jar-with-tap-80452639/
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

ASSET="H198"
MATS=("H198 saddle walnut oil","H198 warm machined champagne valve","H198 dark brown silicone",
      "H198 pale smoke colored reservoir glass")
ROLES=("Stand","Feet","Cradle","Jar","Lid","Knob","Tap","Washers","Lock","Disk","Journal","Lever","Grip")
POSE=("Disk","Lever","Grip")
Z=177.8
AXY=-121.2
TURN=math.radians(84.5)
N=224
J=12
HEIGHTS=tuple(Z+j*2.1 for j in range(-9,10))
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
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=a[None,:],a[:,None];t=math.tau
    swamp=.55*np.sin(t*(4.52*x-2.11*y))+.29*np.cos(t*(11.75*x+9.11*y))
    grain=.56*np.sin(t*(42.53*x+2.33*y+.32*swamp))+.29*np.cos(t*(122.2*x-8.35*y+.72*swamp))
    metal=.53*np.cos(t*(143.11*y+9.35*x+.27*swamp))+.27*np.sin(t*(321.47*y+4.21*x))
    rubber=.68*np.sin(t*(149.1*x+285.3*y))+.27*np.cos(t*(275.2*x-137.5*y))
    def mk(i,k,r,h,density,mtl=0.):
        g=material(out,MATS[i],np.array(k,dtype=np.float32)*(1.+density[...,None]),r,h,38.)
        sh=g.node_tree.nodes["Principled BSDF"]
        sh.inputs["Metallic"].default_value=mtl
        sh.inputs["Coat Weight"].default_value=.137
        return g
    wood=mk(0,(.255,.116,.052),.431+.059*grain+.041*swamp,.0098*(.66*grain+.24*swamp),.18*swamp+.147*grain)
    bronze=mk(1,(.481,.356,.248),.318+.076*metal+.045*swamp,.0094*(.87*metal+.12*swamp),.118*metal+.04*swamp,.918)
    soft=mk(2,(.053,.036,.027),.538+.05*rubber+.03*swamp,.0076*(.75*rubber+.2*swamp),.089*swamp+.076*rubber)
    glass=plain(MATS[3],(.816,.866,.824),.117)
    sh=glass.node_tree.nodes["Principled BSDF"]
    sh.inputs["Transmission Weight"].default_value=.915
    sh.inputs["IOR"].default_value=1.468
    return wood,bronze,soft,glass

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
        uv=me.uv_layers.new(name="Drawn wood grain and warm shaped metal")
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

def ring(z,r,w=0.,n=N,x0=0.,y0=0.,flat=False):
    if not r:return [(x0,y0,z)]
    def q(i):
        a=math.tau*i/n
        b=r+w*math.cos(16.*a)
        if flat:
            c=math.cos(a);s=math.sin(a)
            return x0+r*math.copysign(abs(c)**.85,c),y0+.97*r*math.copysign(abs(s)**.85,s),z
        return x0+b*math.cos(a),y0+b*math.sin(a),z
    return [q(i) for i in range(n)]

def legs():
    m=Mesh()
    for g in (-1,1):
        R=[]
        for z,x,y,rx,ry in (
            (3.9,83.,32.,0.,0.),(3.99,83.,32.,15.,73.),(5.68,83.,32.,17.,75.1),
            (11.93,83.08,31.55,17.36,75.28),(21.9,82.03,31.01,16.82,71.12),
            (35.53,79.29,31.62,15.92,65.1),(56.85,74.69,35.58,15.3,53.3),
            (82.39,72.44,37.03,14.5,39.3),(103.4,69.33,34.86,15.7,36.1),
            (117.81,66.2,31.34,17.9,41.27),(124.68,65.18,27.37,18.7,44.39),
            (127.7,64.3,24.68,17.25,43.53),(128.41,64.3,24.68,0.,0.)):
            if not rx:R.append([(g*x,y,z)]);continue
            R.append([(g*x+rx*math.copysign(abs(math.cos(a))**.83,math.cos(a)),
                       y+ry*math.copysign(abs(math.sin(a))**.86,math.sin(a)),z)
                      for a in (i*math.tau/144 for i in range(144))])
        m.add(R)
    m.add([ring(z,r,0,96,0,61.,True) if not r else [(x,y*.31+61.,z) for x,y,z in ring(z,r,0,96,0,0.,True)]
           for z,r in ((22.12,0),(22.12,63.5),(23.21,69.36),(26.23,72.15),(40.18,72.15),
                       (43.4,69.68),(44.26,64.1),(44.35,0))])
    return m

def feet():
    m=Mesh()
    for x in (-83.,83.):
        for y in (-16.,78.):
            m.add([ring(z,r,0.,64,x,y) for z,r in ((0.,0),(0.,8.53),(.49,10.84),(1.19,11.31),(3.8,11.31),(4.65,0))])
    return m

def cradle():
    m=Mesh()
    m.add([ring(z,r,w) for z,r,w in ((117.25,0,0),(117.25,90.3,.04),(118.1,96.61,.06),
        (120.59,103.18,.09),(124.27,105.88,.12),(128.61,106.65,.13),(133.79,105.68,.13),
        (137.46,103.33,.13),(138.48,100.46,.09),(138.39,98.21,.07),(136.82,96.03,.05),
        (132.63,94.28,.04),(129.42,92.39,.023),(128.64,89.73,.02),(128.38,0,0))])
    return m

def row(z,r,w=0.):
    return [(0.,0.,z)] if not r else [((r+w*math.cos(16*a))*math.sin(a),-(r+w*math.cos(16*a))*math.cos(a),z)
      for a in (j*math.tau/N for j in range(N))]

def jar():
    # Vertex-paired outer and inner turned wall patches; true machined side aperture
    # replaces an entire parameter rectangle, not a transparent/hidden stand-in.
    m=Mesh()
    O=[(130.96,0,0),(130.97,70.5,0),(130.98,78.6,0),(131.04,81.7,0),(131.77,86.2,0),
       (133.38,90.98,.02),(136.96,94.87,.04),(144.13,96.09,.04),(153.71,98.78,0)]
    E=[(200.2,98.78,0),(206.33,99.56,.24),(226.65,100.98,.75),(255.2,101.44,1.14),
       (286.47,101.76,1.17),(313.41,101.36,1.16),(337.38,100.23,.85),
       (353.71,96.8,.43),(366.65,91.35,.17),(374.01,87.18,.07),
       (378.62,86.47,0),(382.62,87.3,0),(385.59,87.61,0),(387.83,86.77,0),
       (388.76,84.65,0),(388.37,82.81,0),(387.48,81.55,0)]
    Q=[(386.34,81.26,0),(381.71,81.04,0),(378.5,81.02,0),(374.09,81.25,0),
       (366.86,85.98,.01),(353.78,91.8,.04),(337.23,95.18,.05),(313.82,96.07,.055),
       (285.63,96.45,.053),(254.66,96.04,.041),(226.3,95.61,.031),(207.09,94.17,0),(200.11,93.38,0)]
    B=[(153.54,93.38,0),(149.44,92.8,0),(144.76,91.48,0),(141.55,87.11,0),(139.74,80.82,0),
       (138.97,71.12,0),(138.91,34.11,0),(138.88,0,0)]
    op=[];ip=[]
    no=range(len(HEIGHTS))
    for vals,out in (([(z,98.78,0) for z in HEIGHTS],op),
                     ([(z,93.38,0) for z in HEIGHTS[::-1]],ip)):
        out.extend([m.loop(row(*t)) for t in vals])
    before=[m.loop(row(*t)) for t in O];after=[m.loop(row(*t)) for t in E+Q]
    bot=[m.loop(row(*t)) for t in B]
    skip=tuple(i%N for i in range(-J,J))
    for rs in (before+[op[0]],[op[-1]]+after+[ip[0]],[ip[-1]]+bot):
        for a,b in zip(rs,rs[1:]):m.join(a,b)
    for rr in (op,ip):
        for a,b in zip(rr,rr[1:]):m.join(a,b,skip)
    L=len(HEIGHTS)-1
    def border(rows):
        return ([rows[0][j%N] for j in range(-J,J)]+[rows[k][J] for k in range(L)]+
                [rows[L][j%N] for j in range(J,-J,-1)]+[rows[k][-J%N] for k in range(L,0,-1)])
    A=border(op);F=border(ip[::-1])
    angles=[math.atan2(m.v[j][2]-Z,m.v[j][0]) for j in A]
    def chamfer(a,ri,shell,shift):
        x=ri*math.cos(a);z=Z+ri*math.sin(a)
        return x,-math.sqrt(shell*shell-x*x)+shift,z
    loops=[A]
    for r,v,g in (
        (14.31,98.78,0.),(12.48,98.78,0.),(11.75,98.78,.14),(11.23,98.78,.58),
        (10.97,98.78,1.13),(10.94,98.78,1.79),(10.94,93.38,-1.39),
        (11.18,93.38,-.66),(11.73,93.38,-.14),(12.39,93.38,0.),(14.51,93.38,0.)):
        loops.append(m.loop([chamfer(k,r,v,g) for k in angles]))
    loops.append(F)
    for a,b in zip(loops,loops[1:]):m.join(a,b)
    used=sorted({i for f in m.f for i in f})
    remap={old:new for new,old in enumerate(used)}
    m.v=[m.v[i] for i in used]
    m.f=[tuple(remap[i] for i in f) for f in m.f]
    return m

def lid():
    m=Mesh();m.add([ring(z,r,w) for z,r,w in ((384.36,0,0),(384.52,53.2,0),(384.67,76.4,0),
       (385.21,79.98,0),(386.7,80.06,0),(387.12,80.69,0),(388.64,81.24,0),
       (389.07,85.96,.018),(389.52,89.32,.02),(390.93,90.8,.023),(393.63,90.36,.024),
       (396.58,88.36,.024),(398.93,85.03,.028),(401.05,79.04,.027),(403.34,65.82,.021),
       (404.93,48.01,0),(406.32,21.83,0),(406.58,0,0))])
    return m

def knob():
    m=Mesh();m.add([ring(z,r,w,112) for z,r,w in ((405.01,0,0),(405.05,10.6,0),
      (405.44,12.84,0),(406.81,13.46,.023),(408.35,12.08,.03),(411.07,9.43,.018),
      (413.84,9.38,.02),(417.06,12.33,.038),(420.08,17.6,.07),
      (424.0,19.91,.09),(427.4,20.01,.074),(430.8,17.56,.06),(432.47,14.25,.034),
      (433.36,8.18,0),(433.78,0,0))])
    return m

def axis(s):
    run=49.0;rr=25.5
    a=min(math.pi/2.,max(0.,(s-run)/rr))
    ext=max(0.,s-run-.5*math.pi*rr)
    y=-86.1-min(run,s)-rr*math.sin(a)
    z=Z+rr*(math.cos(a)-1.)-ext
    return y,z,a

def elbow_ring(s,r,sc=0.,n=144):
    y,z,b=axis(s)
    return [(r*(1.+sc*math.cos(12*a))*math.cos(a),y-r*math.sin(b)*(1.+sc*math.cos(12*a))*math.sin(a),
             z+r*math.cos(b)*(1.+sc*math.cos(12*a))*math.sin(a))
            for a in (j*math.tau/n for j in range(n))]

def tap():
    m=Mesh()
    S=[(.0,9.46,0),(.52,9.64,0),(4.08,9.92,0),(12.14,9.92,0),(15.1,10.01,0),
       (16.05,12.33,.012),(17.68,13.67,.018),(20.11,13.91,.019),(24.6,13.56,.016),
       (26.7,12.5,.008),(28.65,12.38,0),(34.71,12.67,0),(38.66,12.3,0),(44.52,11.51,0),(49.,11.34,0)]
    inv=[(.05,7.6,0),(.75,7.73,0),(7.3,7.83,0),(14.61,7.84,0),(22.78,7.91,0),
         (31.3,7.95,0),(39.75,7.95,0),(44.52,7.8,0),(49.,7.61,0)]
    b=[49.+25.5*j*math.pi/54. for j in range(1,28)]
    for j,k in enumerate(b):
        h=j/26.
        S.append((k,11.34-1.7*h,.02*h**8))
        inv.append((k,7.61-1.41*h,0))
    S.extend(((91.26,9.57,.022),(94.76,9.52,.022),(98.2,9.57,.029),
              (102.79,9.7,.033),(106.3,9.68,.033),(107.71,9.32,.02),(108.12,8.60,.012)))
    inv.extend(((91.26,6.18,0),(94.63,6.12,0),(102.59,6.11,0),
                (106.82,6.12,0),(107.74,6.24,0),(108.14,6.7,0),(108.25,7.45,0),(108.25,8.11,.003)))
    rs=[elbow_ring(s,r,v) for s,r,v in S+inv[::-1]]
    m.add(rs,True)
    return m

def end_ring(y,r,w=0,n=96):
    return [(0.,y,Z)] if not r else [(r*(1.+w*math.cos(6.*a))*math.cos(a),y,Z+r*(1.+w*math.cos(6.*a))*math.sin(a))
                             for a in (j*math.tau/n for j in range(n))]

def annula(profiles):
    m=Mesh()
    for group in profiles:
        m.add([end_ring(*r) for r in group[::-1]],True)
    return m

def washers():
    return annula((
      ((-99.7,10.09),(-99.83,11.96),(-99.70,14.31),(-99.02,14.84),(-97.9,14.49),
       (-97.72,13.61),(-98.07,10.63),(-98.52,10.1)),
      ((-94.1,10.12),(-93.89,12.45),(-93.51,13.96),(-92.79,14.23),(-91.99,13.91),
       (-91.48,12.84),(-91.39,10.82),(-91.90,10.12)),
       ))

def lock():
    return annula((((-91.36,10.02),(-91.42,11.9,.053),(-90.77,13.05,.062),
                    (-89.97,13.64,.076),(-88.17,13.64,.076),(-86.99,13.02,.062),
                    (-86.61,11.77,.043),(-86.62,10.42),(-87.28,10.02)),))

def disk():
    m=Mesh()
    m.add([end_ring(AXY-y,r) for y,r in ((-.62,0.),(-.61,5.8),(-.56,7.23),(-.38,7.59),(-.12,7.68),
      (.12,7.70),(.36,7.60),(.55,7.37),(.59,6.8),(.62,0.))])
    return m

def xring(x,y,z,r,w=0,n=96):
    return [(x,y,z)] if not r else [(x,y+r*(1+w*math.cos(24.*a))*math.cos(a),z+r*(1+w*math.cos(24.*a))*math.sin(a))
                                   for a in (j*math.tau/n for j in range(n))]

def journal():
    m=Mesh()
    m.add([xring(x,AXY,Z,r,w) for x,r,w in ((11.1,6.37,0),(11.7,7.89,0),(12.78,8.43,.01),
       (14.43,8.61,.012),(16.0,8.37,.014),(17.7,7.8,.006),(18.03,6.49,0),
       (17.96,4.17,0),(17.11,4.1,0),(11.3,4.07,0),(11.1,4.23,0))],True)
    return m

def lever():
    m=Mesh()
    m.add([xring(x,AXY+y,Z+z,r,w) for x,y,z,r,w in ((14.28,0.,0.,0.,0.),(14.42,0.,0.,3.76,0.),
       (16.1,0.,0.,3.81,0.),(18.27,0.,0.,3.83,0.),(19.93,.3,.6,4.67,0.),
       (21.16,.6,1.46,5.84,.013),(22.94,1.,2.2,6.14,.013),(24.3,1.,2.62,5.91,.013),
       (25.13,1.,2.71,5.23,.01),(25.26,1.,2.74,0.,0.))])
    S=[]
    for z,x,y,rx,ry in ((4.1,22.9,.61,0,0),(4.61,22.86,.42,4.81,2.91),(6.32,22.73,.31,4.88,3.71),
      (12.01,22.98,.45,4.12,3.35),(21.17,23.71,1.2,3.42,2.88),(28.35,24.1,2.3,3.31,2.76),
      (31.77,24.73,2.9,3.74,3.36),(33.39,24.84,3.45,3.71,3.4),(34.56,25.14,3.77,0,0)):
        S.append([(x,AXY+y,z+Z)] if not rx else [(x+rx*math.cos(j*math.tau/80),AXY+y+ry*math.sin(j*math.tau/80),z+Z)
                                         for j in range(80)])
    m.add(S)
    return m

def grip():
    m=Mesh()
    m.add([ring(Z+z,r,w,120,24.61,AXY+4.8,True) for z,r,w in (
      (29.36,0,0),(29.47,4.32,0),(30.23,5.65,0),(32.13,7.4,0),(36.02,9.24,0),
      (40.82,10.59,0),(45.65,10.28,0),(50.11,8.5,0),(52.31,5.12,0),(53.41,0,0))])
    return m

def open_pose():
    q=Vector((0.,AXY*.001,Z*.001))
    return Matrix.Translation(q)@Matrix.Rotation(TURN,4,"X")@Matrix.Translation(-q)

def product(root,out):
    w,m,s,g=pbr(root,out)
    for k,o,a,n in (
        ("Stand",legs(),w,"two arched walnut feet and independent rear crossbar"),
        ("Feet",feet(),s,"four rubber feet clear of receiving glass"),
        ("Cradle",cradle(),w,"continuous supporting dish with recessed jar register"),
        ("Jar",jar(),g,"continuous chamber with wide fill mouth and a real round side port"),
        ("Lid",lid(),w,"independent matching lift-off lid with mouth fit"),
        ("Knob",knob(),m,"smooth machined lid pull"),
        ("Tap",tap(),m,"genuinely hollow continuous gravity elbow outlet"),
        ("Washers",washers(),s,"two washer seats around the pierced glass"),
        ("Lock",lock(),m,"internal annular six-lobed retaining nut"),
        ("Disk",disk(),m,"independent pivoted throttling disk, positional geometry only"),
        ("Journal",journal(),m,"external open axle carrier"),
        ("Lever",lever(),m,"visible axis sleeve and served-position metal paddle"),
        ("Grip",grip(),w,"wood thumb pad with coffee-bean silhouette"),
    ):
        ob=o.put(k+" | "+n,a,lambda _,x,y,z,p,v:(.56+x*4.13+z*.81,.46+(y+.229*z)*4.77))
        if k in POSE:
            ob.shape_key_add(name="Basis")
            K=ob.shape_key_add(name="Serving position")
            p=open_pose()
            for q,v in zip(K.data,ob.data.vertices):q.co=p@v.co
            K.value=0.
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
    print("H198 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==9 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Three packed 2K walnut, valve, and silicone materials")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
        clear=[m for m in doc["materials"] if m["name"]==MATS[3]]
        check(len(clear)==1 and clear[0]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.83,
              "Actual transmitting jar rather than opaque filler")
        check(sum("weights" in m for m in doc["meshes"])==3,"Exactly three intentionally editable pose parts")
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
def motion(sc):
    p=open_pose()
    err=0.
    for k in POSE:
        o=part(sc,k)
        K=o.data.shape_keys
        check(K is not None and len(K.key_blocks)==2,k+" independent service position")
        for x,y in zip(K.key_blocks[0].data,K.key_blocks[1].data):
            err=max(err,((p@(o.matrix_world@x.co))-(o.matrix_world@y.co)).length)
    check(err<.000025,f"Checked actual round-tripped control pose error {err:.7f}")
    return round(1000*err,6)

def fit(sc):
    A={k:surface(part(sc,k)) for k in ROLES};S={k:v for k,(_,v) in A.items()}
    for k,j in S.items():
        n={"Stand":3,"Feet":4,"Washers":2,"Lever":2}.get(k,1)
        e={"Stand":6,"Feet":8,"Jar":0,"Tap":0,"Washers":0,"Lock":0,"Journal":0,"Lever":4}.get(k,2)
        check(j["bodies"]==n and j["euler"]==e,k+" intended single closed domain or known subcomponents")
    G,T,B,W,L,U,F,P,K,D=(A[k][0] for k in ("Jar","Tap","Cradle","Washers","Lid","Lock","Feet","Disk","Journal","Lever"))
    up=(0.,0.,1.);down=(0.,0.,-1.)
    rear=(0.,1.,0.);front=(0.,-1.,0.)
    through=0;port=[];elbow=[];rot=[];cover=[];nests=[];area=[]
    for rad in (0.,2.41,4.55,5.83,6.73,7.38):
        for j in range(16):
            a=j*math.tau/16.+.069;x=rad*math.cos(a);z=Z+rad*math.sin(a)
            q=(x,-82.7,z)
            check(all(clear(p,q,front,48.) for p in (G,T,W,U)),"True jar bore aligned to the actual tubular path, not a solid fitting")
            through+=1
    for y in (-96.34,-95.74,-95.13):
        for j in range(36):
            f=.061+j*math.tau/36.;v=(math.cos(f),0.,math.sin(f))
            a=hit(G,0.,y,Z,v)
            r=10.77-hit(T,10.77*v[0],y,Z+10.77*v[2],tuple(-w for w in v))
            check(.92<a-r<1.37,"Real metal inlet locates inside glass-wall port")
            port.append(a-r)
    for j in range(33):
        s=.31+j*(107.33-.31)/32
        y,z,alpha=axis(s)
        for i in range(16):
            a=i*math.tau/16.+.039
            n=(math.cos(a),-math.sin(alpha)*math.sin(a),math.cos(alpha)*math.sin(a))
            d=hit(T,0.,y,z,n)
            check(6.08<d<8.035,"Continuous actual faucet lumen measured along curved outlet")
            elbow.append(d)
    # The independent round disk really occupies its throat at rest. With its
    # eased geometric pose it clears lower and upper model flow witnesses.
    for x in (-3.62,-2.47,-.62,1.5,3.35):
        for z in (-3.86,3.88):
            q=(x,AXY+4.91,Z+z)
            check(not clear(P,q,front,9.82),"Visible closed disk obstructs matched test chords")
            h=Vector([.001*i for i in q]);d=Vector(front)
            qinv=tuple(1000*i for i in open_pose().inverted()@h)
            dinv=tuple(open_pose().to_3x3().inverted()@d)
            check(clear(P,qinv,dinv,9.82),"Real geometric serving pose clears the strand in two halves")
            rot.append(z)
    for j in range(32):
        a=j*math.tau/32.+.033;c=math.cos(a);s=math.sin(a)
        for z in (385.42,386.15,386.93):
            dr=hit(G,0.,0.,z,(c,s,0.))
            rl=82.1-hit(L,82.1*c,82.1*s,z,(-c,-s,0.))
            check(.75<dr-rl<1.81,f"Liftable lid is fitted inside (rather than through) jar lip: {dr-rl:.5f}")
            cover.append(dr-rl)
        for z in (133.43,135.09,136.71):
            r0=hit(B,0.,0.,z,(c,s,0.))
            r1=100.-hit(G,100.*c,100.*s,z,(-c,-s,0.))
            check(1.1<r0-r1<4.61,f"Recessed supporting cradle has real joint tolerance {r0-r1:.5f}")
            nests.append(r0-r1)
    # Adjacent large radial sections are measured from the actual inner mesh;
    # integrate their polar areas to report nominal modeled volume (not fill rating).
    for j in range(44):
        z=142.+.5*5.05+j*5.05
        a=[]
        for i in range(42):
            t=(i+.198)*math.tau/42.
            n=(math.cos(t),math.sin(t),0.)
            if clear(G,(0.,0.,z),n,108.):
                check(165.5<z<190.1 and abs(n[0])<.185 and n[1]<-.98,"Only the intentional side port interrupts the measured wall")
                n=(-n[0],-n[1],0.)
            r=hit(G,0.,0.,z,n)
            check(79.<r<103.,"Real open reservoir profile")
            a.append(r)
        area.append(sum(.5*r*r*math.tau/42. for r in a))
    litres=sum(area)*5.05/1.e6
    check(5.7<litres<6.7,f"Large gravity-dispenser modeled cavity {litres:.5f} L")
    for x in (-83.,83.):
        for y in (-16.,78.):
            check(abs(1.15-hit(F,x,y,1.15,down))<.0008,"Each independent foot reaches the ground plane")
    for y,z in ((-5.43,342.9),(30.8,349.7),(-36.57,361.14)):
        check(clear(G,(y,0.,z),up,52.0),"Wide fill mouth open above actual model chamber")
    return dict(geometry=S,nominal_cavity_litres=round(litres,5),through_real_jar_and_inlet_rays=through,
      port_to_spigot_radial_gap_mm=round(min(port),5),spigot_effective_bore_min_diameter_mm=round(2.*min(elbow),5),
      proven_closed_vs_open_chords=len(rot),lid_inside_fill_mouth_min_radial_gap_mm=round(min(cover),5),
      jar_cradle_min_radial_gap_mm=round(min(nests),5),geometry_only_not_a_leak_seal_flow_or_load_claim=True)
def mock_drink():
    m=Mesh()
    m.add([ring(z,r,w) for z,r,w in ((140.52,0.,0),(140.59,69.05,0),(141.27,80.4,0),
         (142.01,86.34,0),(144.37,88.89,0),(150.18,91.06,0),(154.9,92.61,0),
         (198.38,92.63,0),(216.26,93.24,0),(254.17,94.62,0),(287.08,95.15,0),
         (316.33,94.66,0),(319.05,94.54,0),(320.12,93.92,0),
         (319.69,91.99,0),(319.32,82.43,0),(319.27,44.72,0),(319.26,0.,0))])
    return m

def cup():
    m=Mesh()
    m.add([ring(z,r,w,144,0.,-160.6) for z,r,w in ((.31,0,0),(.30,25.73,0),(.29,28.54,0),(.93,30.68,.033),
       (4.71,31.23,.04),(12.81,31.8,.12),(20.24,32.25,.26),(53.55,33.45,.53),
       (85.02,35.28,.67),(102.56,36.1,.38),(105.74,36.21,.04),(107.94,35.64,0),
       (108.73,34.75,0),(108.81,33.79,0),(107.69,33.04,0),(103.07,32.96,0),
       (84.36,32.23,0),(53.72,30.53,0),(24.13,29.25,0),(14.5,28.57,0),
       (12.49,25.64,0),(11.9,17.06,0),(11.7,0,0))])
    return m

def in_cup():
    m=Mesh()
    m.add([ring(z,r,0,144,0.,-160.6) for z,r in ((12.8,0.),(13.1,13.1),(13.6,23.14),
       (14.19,26.14),(17.16,27.45),(24.16,28.49),(49.06,29.44),(69.59,30.31),
       (74.35,30.64),(75.92,30.45),(75.41,28.98),(75.01,23.94),(74.92,0.))])
    return m

def stream():
    m=Mesh()
    S=[]
    for k in range(30):
        a=k/29.;z=axis(108.)[1]*(1.-a)+74.52*a
        x=.59*a*a+.08*math.sin(k*.773)*a
        y=-160.6+.63*a*a+.13*math.sin(k*.194)*a
        r=2.08-.5*a+.16*math.sin(7.65*a)
        S.append(ring(z,r,0,48,x,y))
    m.add(S[::-1])
    return m

def citrus():
    m=Mesh()
    for x,y,z,g,r in ((32.1,-48.5,303.6,.16,23.7),(-43.5,-44.8,312.7,-.22,21.2),(46.,19.3,306.2,.49,24.1)):
        R=[]
        for h,d in ((-.81,0.),(-.79,.78),(-.42,.96),(-.14,1.),(.22,1.),(.69,.87),(.72,0.)):
            L=[]
            for j in range(80):
                t=math.tau*j/80.
                u=r*d*math.cos(t);v=r*d*math.sin(t)
                L.append((x+u,y+v*math.cos(g)-h*2.25*math.sin(g),z+v*math.sin(g)+h*2.25*math.cos(g)))
            R.append(L if d else L[:1])
        m.add(R)
    return m

SHOTS={
 "hero":((.003,-.021,.215),(.316,-.482,.18),.637),
 "detail":((.009,-.123,.160),(.196,-.206,.025),.238),
 "use":((.007,-.044,.212),(.245,-.488,.161),.691),
 "lid":((.049,-.007,.236),(.240,-.479,.258),.700),
}

def stage_pose(sc,view):
    if view in ("detail","use"):
        for k in POSE:part(sc,k).data.shape_keys.key_blocks[1].value=1.
    if view=="use":
        drink=plain("TMP floral pear juice",(.708,.333,.104),.177)
        q=drink.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.64
        q.inputs["IOR"].default_value=1.336
        mock_drink().put("TMP liquid color demonstration only",drink)
        in_cup().put("TMP sample receiving drink",drink)
        stream().put("TMP gravity-drop shape",drink)
        glass=plain("TMP plain receiving cup",(.629,.805,.747),.114)
        q=glass.node_tree.nodes["Principled BSDF"];q.inputs["Transmission Weight"].default_value=.844
        q.inputs["IOR"].default_value=1.476
        cup().put("TMP tumbler for serving clearance",glass)
        c=plain("TMP pale candied citrus",(.694,.514,.138),.559)
        q=c.node_tree.nodes["Principled BSDF"];q.inputs["Subsurface Weight"].default_value=.078
        citrus().put("TMP citrus peel ellipses",c)
    elif view=="lid":
        for k in ("Lid","Knob"):
            o=part(sc,k);o.matrix_world=Matrix.Translation((.177,.037,.038))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc),"actual_pose_max_error_mm":motion(sc)}
    if record:
        write_new(out/f"h198-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H198 QA",json.dumps(q),flush=True)
    return sc,q
def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.091,.082,.069),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.349,-.374,.477),103.28,.325,.400,(1,.940,.859)),
        ((.356,.327,.499),115.21,.318,.448,(.908,.949,1)),
        ((.214,-.315,.256),36.78,.258,.317,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.001,-.031,.229) if view!="detail" else (.019,-.141,.168))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.cycles.max_bounces=12
    scene.cycles.transmission_bounces=9
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-1.02
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h198-render-",dir=out) as tmpdir:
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
    print("H198 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","lid"),nargs="?",default="hero")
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


# END H198 RECIPE
