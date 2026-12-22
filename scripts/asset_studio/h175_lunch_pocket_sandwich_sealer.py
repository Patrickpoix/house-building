"""H175 | 'Lunch Pocket': double-slice sandwich cutter and sealer.
Original axial two-step bread press: an outer open trim ring takes off
crust, whilst a guided concentric plunger pinches the two bread layers
over a perimeter anvil. Its deep filling chamber is not a cookie stamp.
The pressed display state is editable; food props are not included.
https://www.pamperedchef.com/shop/kitchen-tools/specialty-cutting-tools/cut-n-seal/100130
https://walfosbrand.com/products/sandwich-cutter-and-sealer-crustless-sandwich-maker-cut-and-seal-lunch-box-and-bento-box-boys-girls-kids-lunch-sandwich-cutters-for-kids-triangle-circle-square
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

ASSET="H175"
N=360
CRIMPS=36
STROKE=19.0
ROLES=("Anvil","Feet","Carrier","Trim","Plunger","Knob")
MATS=("H175 fine satin stainless rim","H175 oiled American walnut","H175 muted eucalyptus base","H175 biscuit nylon body")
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
    steel=material(out,MATS[0],np.array((.538,.515,.479),dtype=np.float32)*(1+(.041*a+.032*metal+.026*grit)[...,None]),
                   .371+.042*metal+.028*a,.008*(.53*metal+.21*grit),83.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    oak=material(out,MATS[1],np.array((.306,.143,.070),dtype=np.float32)*(1+(.18*wood+.119*a-.124*pores)[...,None]),
                 .471+.043*wood+.057*pores,.0103*(.34*wood-.21*pores+.18*grit),78.)
    oak.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    moss=plain(MATS[2],(.140,.198,.135),.52)
    dough=plain(MATS[3],(.447,.313,.184),.495)
    dough.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.18
    dough.node_tree.nodes["Principled BSDF"].inputs["Coat Roughness"].default_value=.40
    return steel,oak,moss,dough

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
        uv=me.uv_layers.new(name="Molded satin and walnut grain UV")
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












def rnd(a,b,th,p=.59):
    c,s=math.cos(th),math.sin(th)
    return a*math.copysign(abs(c)**p,c),b*math.copysign(abs(s)**p,s)

def seal(t):
    return (.5+.5*math.cos(CRIMPS*t))**3.2

def wings(t):
    return max(0.,abs(math.cos(t))-.67)**2/(.33**2)

def square(r,z,p=.59,w=0.,f=0.,n=N):
    V=[]
    for t in (j*math.tau/n for j in range(n)):
        x,y=rnd(r,r,t,p)
        V.append((x+math.copysign(w*wings(t),x),y,z-f*seal(t)))
    return V if r else [(0.,0.,z)]

def round_z(r,z,n=136):
    return [(r*math.cos(t),r*math.sin(t),z) for t in (j*math.tau/n for j in range(n))] if r else [(0.,0.,z)]

def moving(ob):
    if ob is not None:
        ob.shape_key_add(name="Basis")
        k=ob.shape_key_add(name="Press bread seam down")
        for x,y in zip(ob.data.vertices,k.data):
            a,b,c=x.co
            y.co=(a,b,c-.001*STROKE)
        k.value=0.

def base(moss):
    m=Mesh()
    P=((0.,2.86,.62,0.),(55.84,2.86,.62,1.65),(57.19,3.63,.63,1.85),(58.02,5.29,.63,1.90),
       (58.21,8.66,.63,2.12),(58.19,11.96,.63,2.11),(57.83,13.51,.63,1.91),(57.09,14.68,.63,1.82),
       (55.87,15.19,.63,1.48),(54.12,14.79,.62,1.02),(52.77,13.18,.61,.53),(51.08,11.19,.595,.19),
       (49.48,10.11,.59,0.),(47.71,10.13,.59,0.),(43.54,10.16,.59,0.),(41.58,10.31,.59,0.),
       (40.21,10.51,.59,0.),(37.29,10.46,.59,0.),(35.03,10.12,.59,0.),(32.92,9.39,.59,0.),
       (29.19,8.39,.59,0.),(24.89,8.09,.59,0.),(0.,8.02,.59,0.))
    m.add([square(r,z,p,w=w) for r,z,p,w in P])
    m.put("Anvil | rounded bread tray with opposed annular seat and filling recess",moss)
    m=Mesh()
    for x in (-40.11,40.11):
        for y in (-40.11,40.11):
            m.add([[(x+u*math.cos(t),y+v*math.sin(t),z) for t in (j*math.tau/72 for j in range(72))]
                  if u else [(x,y,z)] for z,u,v in ((.04,0.,0.),(.04,6.85,5.60),(.48,7.63,6.26),
                              (2.02,7.77,6.31),(2.91,7.09,5.88),(3.11,5.86,5.02),(3.11,0.,0.))])
    m.put("Feet | four low broad countertop pads",moss)

def trim(steel,cream):
    m=Mesh()
    P=((16.95,50.14,.62,.72),(18.53,51.96,.61,1.46),(20.08,53.15,.60,2.16),
       (23.41,53.46,.60,2.41),(32.68,52.95,.61,2.69),(40.03,51.59,.61,2.71),
       (44.49,49.96,.60,2.34),(46.83,48.46,.59,1.81),(47.36,47.01,.59,1.23),
       (47.52,46.04,.59,.41),(46.83,45.52,.59,0.),(45.77,45.27,.59,0.),
       (41.41,45.18,.59,0.),(30.52,45.12,.59,0.),(23.67,45.12,.59,0.),
       (20.67,45.26,.59,0.),(17.92,45.82,.59,0.),(16.95,46.17,.59,0.))
    m.add([square(r,z,p,w=w) for z,r,p,w in P],close=True)
    m.put("Carrier | removable biscuit-toned hand guide with open work bore",cream)
    m=Mesh()
    P=((10.33,48.49),(10.33,48.81),(10.61,49.02),(11.38,49.21),(15.42,49.29),
       (18.43,49.34),(19.76,49.21),(20.48,48.91),(20.62,48.22),(20.61,46.36),
       (20.09,45.96),(19.52,46.08),(18.31,46.34),(16.92,46.62),(14.71,46.96),
       (12.46,47.51),(11.37,47.99),(10.57,48.37))
    m.add([square(r,z) for z,r in P],close=True)
    m.put("Trim | actual stiff open stainless perimeter cuts the crust outside the seal",steel,
          lambda _,x,y,z,p,me:(.48+x*8.44+z*14.18,.49+y*7.74+z*5.23))

def plunger(cream,wood):
    m=Mesh()
    P=((0.,50.36,.64,0.),(15.74,50.24,.63,0.),(21.83,49.63,.62,0.),(26.75,48.24,.61,0.),
       (30.89,46.06,.602,0.),(34.11,42.34,.593,0.),(36.19,38.42,.59,.03),
       (37.89,35.34,.59,.14),(38.91,33.80,.59,.54),(39.98,33.19,.59,.94),
       (41.36,33.13,.59,1.041),(42.43,33.66,.59,.84),(43.14,34.60,.59,.42),
       (43.61,36.24,.59,.12),(43.89,39.08,.59,0.),(43.83,43.38,.59,0.),
       (43.59,46.21,.59,0.),(43.11,48.09,.59,0.),(41.99,49.25,.60,0.),
       (38.66,50.79,.63,0.),(32.41,52.33,.64,0.),(25.63,54.24,.68,0.),
       (18.18,55.27,.76,0.),(12.36,55.91,.94,0.),(9.40,56.21,.991,0.),
       (7.39,56.87,1.,0.),(7.01,58.29,1.,0.),(7.00,64.45,1.,0.),(6.66,67.14,1.,0.),(0.,67.14,1.,0.))
    m.add([square(r,z,p,f=f) for r,z,p,f in P])
    moving(m.put("Plunger | deep food chamber, one continuous thirty-six crest sealing ring",cream))
    m=Mesh()
    P=((0.,70.71),(7.28,70.71),(7.42,69.55),(7.43,59.52),(7.61,57.92),(9.38,57.92),
       (12.19,58.51),(14.93,60.06),(19.42,62.23),(22.47,64.31),(23.51,67.38),(23.39,70.54),
       (22.24,73.42),(19.63,75.76),(16.19,77.02),(11.28,77.79),(5.97,78.02),(0.,78.08))
    m.add([round_z(r,z) for r,z in P])
    moving(m.put("Knob | warm walnut palm and deep blind mounting socket",wood,
                 lambda _,x,y,z,p,me:(.49+x*13.23+z*4.32,.50+y*7.31+z*3.89)))

def product(root,out):
    steel,wood,moss,cream=pbr(root,out)
    base(moss);trim(steel,cream);plunger(cream,wood)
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
    print("H175 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and walnut")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        animated=[o for o in doc["nodes"] if "Plunger |" in o["name"] or "Knob |" in o["name"]]
        check(len(animated)==2 and all(any(len(p.get("targets",[]))==1 for p in doc["meshes"][o["mesh"]]["primitives"])
                                     for o in animated),"Local GLB retains the vertical bread clamping stroke")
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
def press_motion(o):
    K=o.data.shape_keys
    check(K and len(K.key_blocks)==2,"Each deliverable preserves the physical press stroke")
    a,b=K.key_blocks[0],K.key_blocks[1]
    check(abs(b.value)<1.e-6,"Archived product starts at rest")
    d=[]
    for v,w in zip(a.data,b.data):
        n=o.matrix_world@v.co;f=o.matrix_world@w.co
        x,y,z=[1000.*(k-j) for j,k in zip(n,f)]
        check(abs(x)<.001 and abs(y)<.001 and abs(z+STROKE)<.004,
              "H175 real vertical and non-rotating press movement")
        d.append(z)
    check(len(d)>50,"All pressed vertices remain editable")
    return min(d)

def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        expected=4 if k=="Feet" else 1
        e=0 if k in ("Trim","Carrier") else 2*expected
        check(s["bodies"]==expected and s["euler"]==e,f"{k} closed solid and open-guide topology")
    A,E,C,B,P,W=[D[k][0] for k in ROLES]
    low=(0,0,-1);up=(0,0,1)
    for x,y in ((0.,0.),(-20.6,17.3),(24.7,.14),(-31.15,-31.27),(37.8,29.17)):
        for t in (C,B):
            check(clear(t,(x,y,7.2),up,45.),"Trim head and sleeve really are open at both ends")
    slide=[];trim_span=[];depth=[];floor=[]
    for j in range(36):
        th=j*math.tau/36
        x,y=rnd(41.36,41.36,th)
        vx,vy=rnd(41.36,41.36,th+.5*math.tau/CRIMPS)
        a=22.+hit(P,x,y,22.,up)
        b=22.+hit(P,vx,vy,22.,up)
        wa=22.-hit(A,x,y,22.,low)
        wb=22.-hit(A,vx,vy,22.,low)
        check(.982<b-a<1.077,"All thirty-six raised crimp ribs actually deform the edge shape")
        check(2.47<a-STROKE-wa<2.95 and 3.48<b-STROKE-wb<3.99,
              "Bread can be pressed as a discrete seam between opposed lands")
        depth.append((a-STROKE-wa,b-STROKE-wb,b-a))
        rr=math.hypot(x,y)
        c,s=x/rr,y/rr;v=(c,s,0)
        tip=hit(B,0.,0.,10.54,v)
        check(tip-rr>6.83,"Exterior continuous cutting edge is separated from interior seal land")
        tipx,tipy=.9995*(tip+.23)*c,.9995*(tip+.23)*s
        z=20.-hit(A,tipx,tipy,20.,low)
        trim_span.append(tip-rr)
        floor.append(D["Trim"][1]["lo_mm"][2]-z)
    check(min(floor)>.155 and max(floor)<.26,"Trim edge nearly meets, but never intersects, the bread board")
    for th in (j*math.tau/36+.027 for j in range(36)):
        c,s=math.cos(th),math.sin(th)
        for local_z in (36.62,39.34,42.15,44.41):
            outer=90.-hit(P,90.*c,90.*s,local_z,(-c,-s,0))
            for q in (0.,.19,.41,.62,.84,1.0):
                z=local_z-STROKE*q
                shell=hit(C if z>=17.08 else B,0.,0.,z,(c,s,0.))
                g=shell-outer
                check(g>1.13,"Centered face clears both outer casing guides and trim through full stroke")
                slide.append(g)
    roof=21.19+hit(P,0.,0.,21.19,up)
    anvil=20.12-hit(A,0.,0.,20.12,low)
    clear_height=roof-STROKE-anvil
    check(23.31<clear_height<23.39,"Deep surviving filling chamber is not stamped solid")
    # The lower and upper food limits never cross the flat bread-plunge plane.
    a=54.7+hit(W,0.,0.,54.7,up)
    b=79.66-hit(P,0.,0.,79.66,low)
    check(3.54<a-b<3.60 and clear(W,(.03,.10,55.9),up,14.73),
          "Real blind palm socket and its separate molded stem")
    pull=[press_motion(part(sc,k)) for k in ("Plunger","Knob")]
    check(abs(pull[0]-pull[1])<.003,"Palm and pinching disk move as one stack")
    return dict(pressed_stroke_mm=round(-pull[0],5),actual_crimps=len(depth),
                functional_seam_gaps_mm=[round(min(x[0] for x in depth),5),round(max(x[1] for x in depth),5)],
                independent_trim_to_seal_min_mm=round(min(trim_span),5),
                anvil_clearance_mm=round(min(floor),5),filling_depth_mm=round(clear_height,5),
                casing_motion_min_clearance_mm=round(min(slide),5),
                parts={k:v for k,(_,v) in D.items()})
SHOTS={
    "hero":((.001,.000,.038),(.116,-.146,.165),.210),
    "detail":((.038,-.010,.047),(.128,-.171,.204),.263),
    "use":((.002,-.002,.021),(.105,-.161,.193),.311),
}

def prep_board(mat):
    m=Mesh()
    P=((-12.,0.),(-12.,.951),(-11.61,.976),(-9.49,.998),(-7.61,1.),
       (-1.41,.993),(-.38,.983),(0.,.967),(0.,0.))
    G=[]
    for z,k in P:
        G.append([(*rnd(k*130.,k*93.,t,.59),z) for t in (i*math.tau/204 for i in range(204))] if k else [(0.,0.,z)])
    m.add(G)
    m.put("TMP smoked walnut lunch preparation board",mat)

def sandwich(cx,cy,m,crumb,toast,jam):
    # Two soft raised faces pinch together around the central pocket. These
    # separate foods are shown only to explain the dedicated bread tool.
    def loaf_rows(P,phase):
        G=[]
        for z,r,h,sm in P:
            if not r:
                G.append([(cx,cy,z)])
                continue
            H=[]
            for t in (k*math.tau/288 for k in range(288)):
                n=.39*math.sin(11.3*t+phase)+.20*math.cos(23.9*t+.33)+.13*math.sin(47.9*t+phase)
                x,y=rnd(r+h*n,r+h*n,t,.59)
                H.append((cx+x,cy+y,z+.35*n*h-sm*seal(t)))
            G.append(H)
        return G
    m.add(loaf_rows(((.13,0.,0.,0.),(.13,31.26,.7,0.),(.38,36.33,1.,0.),(.63,41.65,1.,0.),
                     (1.43,43.02,1.14,0.),(2.10,42.78,1.13,.12),(2.68,41.77,1.04,.22),
                     (3.18,39.08,1.13,.21),(5.31,36.87,1.44,.08),(9.22,34.77,1.52,0.),
                     (11.70,28.40,1.39,0.),(13.80,20.83,.88,0.),(14.58,0.,0.,0.)),.67))
    m.put("TMP rounded square crustless top with actual compressed seams",crumb)
    m=Mesh()
    m.add(loaf_rows(((.47,0.,0.,0.),(.47,33.81,.73,0.),(1.01,39.19,1.18,0.),
                     (1.67,43.17,1.01,0.),(2.24,43.38,1.11,0.),(2.67,43.17,1.13,.15),
                     (3.01,42.43,1.03,.38),(3.34,41.09,1.00,.57),(3.05,39.58,.86,.50),
                     (2.96,37.20,.74,.48),(2.75,34.11,.65,.38),(2.56,0.,0.,0.)),.32))
    m.put("TMP compressed lower bread face seam",toast)
    # A tidied line of berry filling just inside the crustless pocket.
    m=Mesh()
    m.add(loaf_rows(((2.64,0.,0.,0.),(2.66,31.90,.75,.0),(3.15,34.02,.51,.0),
                    (3.64,32.47,.48,.0),(4.22,29.34,.46,0.),(4.33,0.,0.,0.)),.5))
    m.put("TMP thin berry filling inside pocket",jam)

def stage_use():
    board=plain("TMP dark end-grain lunch board",(.162,.079,.039),.784)
    crumb=plain("TMP white fluffy bread with baked tone",(.608,.460,.308),.854)
    toast=plain("TMP warm tan pressed bread seam",(.499,.338,.206),.835)
    jam=plain("TMP subdued berry jam",(.311,.070,.051),.628)
    for k,s,f in ((board,77.,.22),(crumb,127.,.46),(toast,139.,.44)):
        n=k.node_tree.nodes;l=k.node_tree.links
        a=n.new("ShaderNodeTexNoise");a.inputs["Scale"].default_value=s
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=f;b.inputs["Distance"].default_value=.00037
        l.new(a.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    prep_board(board);sandwich(-57.02,-25.04,Mesh(),crumb,toast,jam)
    m=Mesh()
    for j in range(49):
        x=-58.1+48.*math.cos(j*2.4)*(.75+.25*((j*.43)%1.))
        y=-26.5+51.*math.sin(j*2.4)*(.83+.17*((j*.39)%1.))
        z=.14
        r=.41+1.05*((j*.563+.23)%1.)**2
        m.add([[(x+r*f*math.cos(t),y+.75*r*f*math.sin(t),z+h*r)
                 for t in (k*math.tau/9 for k in range(9))] if f else [(x,y,z+h*r)]
               for h,f in ((0.,0.),(0.,.75),(.31,1.),(.76,.52),(1.04,0.))])
    m.put("TMP crumbs from lunch preparation",toast)

def stage_pose(sc,view):
    if view=="detail":
        X=Matrix.Translation((.110,-.020,.048))@Matrix.Rotation(math.radians(151.),4,"X")@Matrix.Translation((0.,0.,-.052))
        for k in ("Plunger","Knob"):
            o=part(sc,k);o.matrix_world=X@o.matrix_world
        T=Matrix.Translation((0.,.022,.010))
        for k in ("Carrier","Trim"):
            o=part(sc,k);o.matrix_world=T@o.matrix_world
    elif view=="use":
        T=Matrix.Translation((.057,.032,.00003))
        for k in ROLES:
            o=part(sc,k);o.matrix_world=T@o.matrix_world
        for k in ("Plunger","Knob"):
            part(sc,k).data.shape_keys.key_blocks[1].value=1.
        stage_use()

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h175-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H175 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.01226 if view=="use" else -.00006
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary soft burnt-umber counter",(.082,.058,.054),.845))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.183,-.209,.231),23.8,.171,.168,(1,.941,.868)),
        ((.190,.143,.227),16.3,.149,.142,(.908,.949,1)),
        ((.151,-.111,.136),5.9,.116,.137,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.012,-.004,.042))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    with tempfile.TemporaryDirectory(prefix=".h175-render-",dir=out) as tmpdir:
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
    print("H175 PNG SAVED",dest,flush=True)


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


# END H175 RECIPE
