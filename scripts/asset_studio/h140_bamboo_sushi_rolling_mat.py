"""H140 - "Auburn Weft": an original split-bamboo makisu.
Forty-one separately editable split bamboo slats, five paired burgundy cotton
bindings (each one continuous U-return with two free ends). Flat canonical
asset, plus an unsaved geometric roll demonstration with temporary makizushi.
Reference for traditional bamboo/cotton construction and square size:
https://toirokitchen.com/products/makisu
Independent manufacturer reference for the rolling function:
https://hasegawakagaku.com/products/makisu-sushi-roll-mat/
No food, stage, pose or copied imagery in the .blend/.glb.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
"""
import argparse
import json
import math
import random
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H140"
PITCH=5.75
COUNT=41
HEIGHT=3.0
BINDINGS=(-101.0,-52.0,0.0,52.0,101.0)
CORD_R=.46
CORD_AMP=2.48
LENGTH=240.0
SHAPE=(2.185,1.91)
ZSTART=19.6
ROLL_R=33.7
CORD_SAMPLE=18
SIDES=12
ROLES=tuple(f"Slat{i+1:02d}" for i in range(COUNT))+tuple(f"Binding{i+1:02d}" for i in range(len(BINDINGS)))
MATS=("H140 amber split bamboo","H140 smoked-burgundy cotton")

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
    long=.55*np.sin(t*(3*x+58*y+.16*np.sin(t*(3*x+2*y))))+.31*np.cos(t*(5*x+118*y))
    fine=.55*np.sin(t*(6*x+427*y+.16*long))+.32*np.cos(t*(5*x+319*y))
    locks=(.5+.5*np.sin(t*(8*x+28*y+.39*long)))**8
    joints=(.5+.5*np.cos(t*(3*x+.094*np.sin(t*(2*y+x)))))**70
    tint=.58*np.cos(t*(2*x+9*y))+.27*np.sin(t*(3*x-17*y))
    bamboo=material(out,MATS[0],np.array((.437,.239,.104),dtype=np.float32)*
                    (1+(.146*tint+.156*long+.079*fine-.149*locks-.14*joints)[...,None]),
                    .493+.039*long+.063*locks,.011*(.46*long+.42*fine-.24*locks),58.)
    bamboo.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.10
    p=.5+.5*np.cos(t*(39*x+4*y))
    lint=.53*np.sin(t*(127*x+89*y))+.23*np.cos(t*(229*x-173*y))
    fluff=.56*np.sin(t*(32*x+12*y))+.34*np.cos(t*(46*x+17*y))
    cotton=material(out,MATS[1],np.array((.168,.047,.042),dtype=np.float32)*
                   (1+(.26*p+.10*lint+.048*fluff)[...,None]),.68+.057*p+.033*lint,
                   .014*(.53*p+.21*lint),61.)
    return bamboo,cotton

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
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        uv=me.uv_layers.new(name="Split bamboo and cotton charts")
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




def sp(x,p):
    return math.copysign(abs(x)**p,x)

def smooth(q):
    q=min(1.,max(0.,q))
    return q*q*(3.-2.*q)

def slat_y(i):
    return (i-(COUNT-1)*.5)*PITCH

def posture(y):
    a=max(y-ZSTART,0.)/ROLL_R
    if a==0.:return y,HEIGHT,0.
    return ZSTART+ROLL_R*math.sin(a),HEIGHT+ROLL_R*(1.-math.cos(a)),a

def posed_point(p,ys=None):
    x,y,z=p
    c=y if ys is None else ys
    y0,z0,a=posture(c)
    dy,dz=y-c,z-HEIGHT
    return x,y0+dy*math.cos(a)-dz*math.sin(a),z0+dy*math.sin(a)+dz*math.cos(a)

def slat(i,m,posed=False):
    bg=slat_y(i)
    ends=(120.+.205*math.sin(i*1.273),120.+.192*math.cos(i*.794))
    waist=1.+.021*math.sin(i*.827)+.007*math.cos(2.91*i)
    face=1.+.014*math.cos(i*.527)
    rings=((-ends[0],.72),(-ends[0]+.23,.89),(-ends[0]+.66,.973),(-ends[0]+1.38,1.),
           (-ends[0]+3.1,1.),(-62.,1.),(-14.,1.),(38.,1.),(87.,1.),
           (ends[1]-3.1,1.),(ends[1]-1.38,1.),(ends[1]-.66,.973),(ends[1]-.23,.89),(ends[1],.72))
    S=Mesh()
    def path(x,q,a):
        v=SHAPE[0]*waist*q*sp(math.cos(a),.83)
        z=SHAPE[1]*face*q*sp(math.sin(a),.78)
        v*=1.+.014*math.cos(.052*x+i*.41)
        z*=1.+.011*math.sin(.064*x+i*.81)
        return (x,bg+v,HEIGHT+z)
    grid=[[path(x,q,j*math.tau/32) for j in range(32)] for x,q in rings]
    if posed:
        grid=[[posed_point(p,bg) for p in line] for line in grid]
    S.add(grid)
    def uv(k,x,y,z,p,mesh):
        ring,j=divmod(k,32)
        angle=j*math.tau/32
        if p.index in S.flat:
            return .055+.024*math.cos(angle),.134+.061*math.sin(angle)
        if j==0 and any(mesh.loops[l].vertex_index%32==31 for l in p.loop_indices):
            j=32
        return .496+(.00367*rings[ring][0])+.026*math.sin(2.92*i), (.891*i/COUNT+.074*(j/32))%1.
    ob=S.put(f"Slat{i+1:02d} | individually sanded split bamboo",m,uv)
    if not posed:
        q=Vector((0,.001*bg,.001*HEIGHT))
        ob.data.transform(Matrix.Translation(-q))
        ob.location=q
    return ob

def weave(y):
    edge=slat_y(COUNT-1)
    if abs(y)>edge:
        return 1.-smooth((abs(y)-edge-1.42)/3.64)
    a=math.pi*(y-edge)/PITCH
    return math.tanh(3.47*math.cos(a))/math.tanh(3.47)

def cord_axis(x,idx=0,posed=False):
    end=slat_y(COUNT-1)+6.15
    start=-end-(1.06+.29*math.sin(idx*1.75))
    width=.685
    stations=[start+(end-start)*j/round((end-start)*CORD_SAMPLE/PITCH)
              for j in range(round((end-start)*CORD_SAMPLE/PITCH)+1)]
    def twig(s,y):
        u=smooth((-y+edge_start)/4.35)
        return x+s*(width+.42*u),y,HEIGHT+s*(CORD_AMP*weave(y)+.24*u)
    edge_start=-slat_y(COUNT-1)-2.1
    pts=[twig(-1,y) for y in stations]
    pts += [(x-width*math.cos(math.pi*j/20),end+width*math.sin(math.pi*j/20),HEIGHT)
            for j in range(1,20)]
    pts += [twig(1,y) for y in stations[::-1]]
    return [posed_point(q) for q in pts] if posed else pts

def cord(idx,m,posed=False):
    pts=cord_axis(BINDINGS[idx],idx,posed)
    C=Mesh()
    R=[]
    prev=(1.,0.,0.)
    for i,p in enumerate(pts):
        b=pts[max(0,i-1)];e=pts[min(len(pts)-1,i+1)]
        dx,dy,dz=(q-v for q,v in zip(e,b))
        k=math.sqrt(dx*dx+dy*dy+dz*dz)
        tx,ty,tz=dx/k,dy/k,dz/k
        projection=prev[0]*tx+prev[1]*ty+prev[2]*tz
        ux,uy,uz=(v-projection*u for u,v in zip((tx,ty,tz),prev))
        f=math.sqrt(ux*ux+uy*uy+uz*uz)
        ux,uy,uz=ux/f,uy/f,uz/f
        prev=(ux,uy,uz)
        vx,vy,vz=ty*uz-tz*uy,tz*ux-tx*uz,tx*uy-ty*ux
        loop=[]
        for j in range(SIDES):
            a=j*math.tau/SIDES
            h=CORD_R*(1.+.023*math.sin(.421*i+3*a))
            v=tuple(q+h*(u*math.cos(a)+w*math.sin(a)) for q,u,w in zip(p,(ux,uy,uz),(vx,vy,vz)))
            loop.append(v)
        R.append(loop)
    C.add(R)
    def uv(k,x,y,z,p,mesh):
        i,j=divmod(k,SIDES)
        a=j*math.tau/SIDES
        if p.index in C.flat:
            return .25+.034*math.cos(a),.52+.047*math.sin(a)
        if j==0 and any(mesh.loops[l].vertex_index%SIDES==SIDES-1 for l in p.loop_indices):
            j=SIDES
        return i/(len(pts)-1),j/SIDES
    return C.put(f"Binding{idx+1:02d} | continuous paired cotton U-return",m,uv)

def product(root,out):
    wood,cotton=pbr(root,out)
    for i in range(COUNT):
        slat(i,wood)
    for j in range(len(BINDINGS)):
        cord(j,cotton)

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
    print("H140 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed bamboo and cotton 2K maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked split grain and cotton PBR")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    for i,k in enumerate(ROLES[:COUNT]):
        ob=part(sc,k)
        check((ob.matrix_world.translation-Vector((0.,.001*slat_y(i),.001*HEIGHT))).length<.000020,
              "Actual native and GLB preservation of all independently editable slat origins")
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
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(240.28<dims[0]<240.44 and 244.70<dims[1]<244.89 and 5.82<dims[2]<5.94 and
          -.02<lo[2]<.13 and all(v["bodies"]==1 and v["euler"]==2 for v in V.values()),
          f"One bamboo mat, ground plane, 41 disjoint bamboo slats and 5 closed continuous folded threads {dims,lo}")
    gaps=[]
    for i in range(COUNT-1):
        y=.5*(slat_y(i)+slat_y(i+1))
        for x in (-114.,-63.,-26.,19.,77.,115.):
            a=hit(T[ROLES[i]],x,y,HEIGHT,(0,-1,0))
            b=hit(T[ROLES[i+1]],x,y,HEIGHT,(0,1,0))
            gaps.append(a+b)
    check(1.07<min(gaps) and max(gaps)<1.55,"240 actual unobstructed bamboo articulation lanes")
    cotton_gap=[]
    cotton_diam=[]
    u_returns=[]
    for idx,x in enumerate(BINDINGS):
        key=ROLES[COUNT+idx]
        obj=T[key]
        u_returns.append(129.-hit(obj,x,129.,HEIGHT,(0,-1,0)))
        check(clear(obj,(x,-126.,HEIGHT),(0,1,0),242.),"Open free ends; single terminal U is on opposite edge")
        for i in range(COUNT):
            y0=slat_y(i)
            s=-1. if i%2==0 else 1.
            for dx,sign in ((-.685,s),(.685,-s)):
                for dy in (-1.10,.25,1.19):
                    yy=y0+dy
                    zwood=HEIGHT+sign*(7.-hit(T[ROLES[i]],x+dx,yy,HEIGHT+sign*7.,(0,0,-sign)))
                    zouter=HEIGHT+sign*(7.-hit(obj,x+dx,yy,HEIGHT+sign*7.,(0,0,-sign)))
                    zinner=HEIGHT+sign*hit(obj,x+dx,yy,HEIGHT,(0,0,sign))
                    cotton_gap.append(sign*(zinner-zwood))
                    cotton_diam.append(sign*(zouter-zinner))
                    check(clear(obj,(x+dx,yy,HEIGHT),(0,0,-sign),3.6),
                          "Complementary crossing; no phantom strand on wrong side")
    check(min(cotton_gap)>.015 and max(cotton_gap)<.82 and .75<min(cotton_diam) and max(cotton_diam)<1.05 and
          all(122.19<y<122.37 for y in u_returns),
          f"Real alternating cotton crossings, genuine paired-return contact and strand thickness {min(cotton_gap),max(cotton_gap),min(cotton_diam),max(cotton_diam),u_returns}")
    _,_,end_angle=posture(slat_y(COUNT-1))
    check(160.<math.degrees(end_angle)<165. and 2*(ROLL_R-SHAPE[1]-.05)>2*28.3,
          "Forming pose surrounds actual Ø56.6 mm temporary food without interpenetration")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(instance_slats=COUNT,fully_continuous_return_cords=len(BINDINGS),sampled_articulation_lanes=len(gaps),
                           slat_clear_gaps_mm=[round(min(gaps),4),round(max(gaps),4)],
                           cotton_crossing_samples=len(cotton_gap),
                           bamboo_to_cotton_clear_mm=[round(min(cotton_gap),4),round(max(cotton_gap),4)],
                           cotton_local_section_mm=[round(min(cotton_diam),4),round(max(cotton_diam),4)],
                           u_return_y_mm=[round(v,4) for v in u_returns],
                           forming_arc_deg=round(math.degrees(end_angle),4),form_axis_witness_mm=56.6),
                limitations="Geometric pose study; no claim of fabric elasticity, knot strength, food certification or practice.")
def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h140-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H140 QA",json.dumps(q),flush=True)
    return sc,q


def stage_pbr(name,dark,light,rough,scale):
    m=plain(name,dark,rough)
    nt=m.node_tree
    n=nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value=scale
    n.inputs["Detail"].default_value=3.
    n.inputs["Roughness"].default_value=.62
    ramp=nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.22
    ramp.color_ramp.elements[0].color=(*dark,1)
    ramp.color_ramp.elements[1].position=.82
    ramp.color_ramp.elements[1].color=(*light,1)
    bump=nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value=.29
    bump.inputs["Distance"].default_value=.00091
    sh=nt.nodes["Principled BSDF"]
    for u,v in ((n.outputs["Fac"],ramp.inputs["Fac"]),(n.outputs["Fac"],bump.inputs["Height"]),
                (ramp.outputs["Color"],sh.inputs["Base Color"]),(bump.outputs["Normal"],sh.inputs["Normal"])):
        nt.links.new(u,v)
    return m

def roll_witness():
    sea=stage_pbr("Temporary makizushi | satin dark nori",(.019,.031,.014),(.082,.100,.036),.64,61.)
    starch=stage_pbr("Temporary makizushi | opaque warm short-grain rice",(.469,.387,.249),(.783,.727,.553),.64,58.)
    cultivar=stage_pbr("Temporary makizushi | toasted tamago",(.643,.335,.051),(.780,.509,.136),.59,35.)
    fruit=stage_pbr("Temporary makizushi | cucumber flesh",(.155,.237,.052),(.352,.460,.128),.61,36.)
    rind=stage_pbr("Temporary makizushi | cucumber skin",(.026,.077,.025),(.103,.176,.041),.62,42.)
    carrot=stage_pbr("Temporary makizushi | carrot ribbon",(.402,.107,.025),(.704,.199,.052),.59,46.)
    Y,Z=ZSTART,HEIGHT+ROLL_R
    roll=Mesh()
    def ring(x,r):
        return [(x+.27*math.sin(j*math.tau*2/144)+.13*math.sin(j*math.tau*3/144),
                 Y+(r+.29*math.sin(j*math.tau*7/144+x*.156))*math.cos(j*math.tau/144),
                 Z+(r+.36*math.sin(j*math.tau*8/144-x*.119))*math.sin(j*math.tau/144)) for j in range(144)]
    axes=(-89.1,-88.4,-75.,-50.,-25.,0.,25.,50.,75.,88.4,89.1)
    roll.add([ring(x,27.8 if abs(x)>88.9 else 27.95) for x in axes]+
             [ring(89.1,27.16),*[ring(x,27.16) for x in axes[-2::-1]]],close=True)
    roll.put("Set nori wrapper | temporary",sea)
    rice=Mesh()
    rice.add([ring(x,r) for x,r in ((-88.44,26.7),(-87.68,27.12),(-66.,27.12),(-33.,27.12),(0.,27.12),
                                   (33.,27.12),(66.,27.12),(87.68,27.12),(88.44,26.7))])
    rice.put("Set pressed rice core | temporary",starch)
    toppings=((-4.65,-1.83,6.64,4.96,-.27,1.85,cultivar),(7.20,.78,4.82,5.85,.19,2.48,fruit),
              (7.96,3.47,5.14,1.15,.19,2.45,rind),(1.38,6.63,6.87,1.48,-.25,1.75,carrot),
              (2.92,-6.5,4.27,1.17,-.33,1.69,carrot))
    for j,(y,z,u,v,a,e,m) in enumerate(toppings):
        top=Mesh()
        def Q(x,s):
            return [(x,
                     Y+y+s*(u*sp(math.cos(t*math.tau/44),1/e)*math.cos(a)-v*sp(math.sin(t*math.tau/44),1/e)*math.sin(a)),
                     Z+z+s*(u*sp(math.cos(t*math.tau/44),1/e)*math.sin(a)+v*sp(math.sin(t*math.tau/44),1/e)*math.cos(a)))
                    for t in range(44)]
        top.add([Q(-89.25,.95),Q(-88.7,1.),Q(88.82,1.),Q(89.39-.058*j,.96)])
        top.put(f"Set filling strip {j+1} | temporary",m)
    # Tiny, staggered cooked grains only along the two cut sections. A gap over
    # each filling prevents loose rice geometry from masking the cross-section.
    g=random.Random(14081)
    G=Mesh()
    grain=plain("Temporary makizushi | individually lit cut grains",(.688,.593,.432),.57)
    for s in (-1.,1.):
        placed=[]
        for _ in range(1200):
            y,z=g.uniform(-26,26),g.uniform(-26,26)
            if y*y+z*z>26.05**2 or any(((y-f[0])/(f[2]+1.6))**2+((z-f[1])/(f[3]+1.4))**2<1 for f in toppings):
                continue
            if any(math.hypot(y-p,z-q)<1.84 for p,q in placed):
                continue
            placed.append((y,z))
            a=g.random()*math.tau
            w=g.uniform(.92,1.51);h=g.uniform(.44,.73)
            xn=g.uniform(88.34,88.86)
            U=[]
            for k in range(1,7):
                t=math.pi*k/7
                V=[]
                for j in range(12):
                    b=j*math.tau/12
                    p=w*math.sin(t)*math.cos(b)
                    q=h*math.sin(t)*math.sin(b)
                    V.append((s*(xn+.60*math.cos(t)),Y+y+p*math.cos(a)-q*math.sin(a),Z+z+p*math.sin(a)+q*math.cos(a)))
                U.append(V)
            G.add([[(s*(xn+.60),Y+y,Z+z)],*U,[(s*(xn-.60),Y+y,Z+z)]])
            if len(placed)>=182:
                break
    G.put("Set cut individual grains | temporary",grain)

def pose_for_stage(sc):
    # Only after actual source audit; transform loaded product geometry directly
    # and never save any stage changes or a second edition of the product.
    for i,k in enumerate(ROLES):
        ob=part(sc,k)
        m=ob.matrix_world.copy()
        inv=m.inverted()
        ref=slat_y(i) if i<COUNT else None
        for v in ob.data.vertices:
            xyz=tuple(1000.*d for d in (m@v.co))
            v.co=inv@Vector(tuple(.001*t for t in posed_point(xyz,ref)))
        ob.data.update()
    roll_witness()

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        pose_for_stage(scene)

    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00007))
    bpy.context.object.data.materials.append(plain("Temporary smoky mushroom studio paper",(.102,.086,.069),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.207,-.181,.285),30,.338,.195,(1,.945,.871)),
        ((.227,.104,.246),24,.240,.151,(.913,.959,1)),
        ((.102,-.129,.101),3.9,.135,.095,(1,.942,.888))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((0.,-.001,.008),(.182,-.276,.395),.407),
        "detail": ((.100,-.096,.004),(.105,-.098,.149),.107),
        "use": ((.001,-.011,.031),(.167,.226,.196),.377),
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
        orient=orient @ Quaternion((0,0,1),math.radians(5.0))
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
    scene.view_settings.exposure=-1.07
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h140-render-",dir=out) as tmpdir:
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
    print("H140 PNG SAVED",dest,flush=True)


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


# END H140 RECIPE
