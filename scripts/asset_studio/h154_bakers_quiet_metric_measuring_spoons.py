"""H154 | "Baker's Quiet", four precision-volume spoons in satin nickel and warm walnut.
Each spoon is an independent round-ended scoop with a continuous drawn bowl and
steel tang, fitted wooden grip with a blind tang pocket, and geometric metric marks.
Volumes are geometric references for the asset, not certified real food instruments.
Functional references only: https://www.oxo.com/stainless-steel-measuring-spoons.html
https://dreamfarm.com/levoons/ (four capacities; original form and storage-free layout).
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail|use.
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

ASSET="H154"
# ml, text, permanent centre X/Y in mm and clear inside ellipse semiaxes.
SPECS=((1.25,"1.25",-56.,16.,8.15,10.89),(2.5,"2.5",-30.,19.,10.39,13.71),
       (5.,"5",2.,20.,13.12,17.53),(15.,"15",44.,18.,18.63,25.23))
N=144
R=tuple(math.sin(j*math.pi/64) for j in range(33))
ROLES=tuple(k+str(j) for j in range(1,5) for k in ("Cup","Grip","Mark"))
MATS=("H154 softly brushed warm stainless steel","H154 red walnut and nut oil","H154 pale oat metric inlay")
GLYPH={"1":("00100","01100","00100","00100","00100","00100","01110"),
       "2":("01110","10001","00001","00010","00100","01000","11111"),
       "5":("11111","10000","11110","00001","00001","10001","01110"),
       ".":("0","0","0","0","0","1","1"),
       "M":("10001","11011","10101","10101","10001","10001","10001"),
       "L":("100","100","100","100","100","100","111")}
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
    wash=.49*np.cos(t*(4.46*x-3.72*y))+.31*np.sin(t*(7.14*x+9.86*y))
    streak=.65*np.sin(t*(391*x+2.82*y+.23*wash))+.24*np.sin(t*(621*x+4.71*y))
    fleck=.52*np.sin(t*(167*x-297*y))+.38*np.cos(t*(379*x+223*y))
    alloy=material(out,MATS[0],np.array((.464,.405,.323),dtype=np.float32)*
                   (1+(.069*wash+.034*streak+.024*fleck)[...,None]),
                   .431+.047*streak+.028*wash,.009*(.56*streak+.22*fleck),88.)
    alloy.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.79
    g=.54*np.sin(t*(38.9*x+2.6*y+.35*wash))+.28*np.cos(t*(83.1*x+4.5*y+.21*wash))
    slit=(.5+.5*np.sin(t*(158*x+31*y+.48*g)))**12
    grain=material(out,MATS[1],np.array((.242,.111,.054),dtype=np.float32)*
                   (1+(.23*wash+.19*g+.04*fleck-.12*slit)[...,None]),
                   .474+.041*g+.041*slit,.014*(.41*g+.1*fleck-.18*slit),84.)
    grain.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    bone=plain(MATS[2],(.739,.599,.391),.412)
    return alloy,grain,bone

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
        uv=me.uv_layers.new(name="Directional steel and walnut UV")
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

def bottom_factor(r):
    return 1.-math.sqrt(max(0.,1.-r**3.3))

def integral(heights,a,b):
    # Exact for the radial faceted cavity, irrespective of its quad diagonals.
    return sum((r1-r0)*(r1*(2*h1+h0)+r0*(h1+2*h0))
               for r0,r1,h0,h1 in zip(R,R[1:],heights,heights[1:]))*N*a*b*math.sin(math.tau/N)/6.

def level(spec):
    ml,_,_,_,a,b=spec
    depth=1000*ml/integral(tuple(1-bottom_factor(r) for r in R),a,b)
    return .92+depth

def circle(x,y,a,b,z):
    return [(x+a*math.cos(i*math.tau/N),y+b*math.sin(i*math.tau/N),z) for i in range(N)]

def tang_space(spec):
    _,_,x,y,a,b=spec
    top=level(spec)-.42
    return x,y-b,top,a

def cup(metal,spec,index):
    _,_,x,y,a,b=spec
    z=level(spec); d=z-.92
    m=Mesh()
    P=[m.loop([(x,y,.92)])]
    P.extend(m.loop(circle(x,y,a*r,b*r,.92+d*bottom_factor(r))) for r in R[1:])
    P.extend(m.loop(circle(x,y,a+ax,b+ax,z+dz)) for ax,dz in ((.28,.054),(.58,-.10),(.73,-.42)))
    for A,B in zip(P,P[1:]):m.join(A,B)
    top=P[-1]
    low=m.loop(circle(x,y,a+.73,b+.73,z-1.51))
    ii=tuple(range(102,115)) # centre is i=108 (back / -Y)
    m.join(top,low,ii[:-1])
    outer=[low]
    outer.extend(m.loop(circle(x,y,(a+.73)*r,(b+.73)*r,.14+(z-.777)*bottom_factor(r)))
                 for r in reversed(R[1:-2]))
    outer.append(m.loop([(x,y,.14)]))
    for A,B in zip(outer,outer[1:]):m.join(A,B)
    T=[top[k] for k in ii];U=[low[k] for k in ii]
    for advance,hw,dz,thick in ((3.6,3.0,-.06,1.08),(8.8,2.44,-.14,1.035),
                                (16.8,2.13,-.13,.99),(23.9,2.13,-.13,.99),
                                (25.1,1.77,-.19,.85)):
        q=y-b-.73-advance
        H=z-.42+dz
        A=m.loop([(x+hw*(i/6.-1),q,H) for i in range(13)])
        B=m.loop([(x+hw*(i/6.-1),q,H-thick) for i in range(13)])
        for i in range(12):
            m.f.append((T[i],T[i+1],A[i+1],A[i]))
            m.f.append((U[i+1],U[i],B[i],B[i+1]))
        m.f.append((T[0],A[0],B[0],U[0]))
        m.f.append((T[-1],U[-1],B[-1],A[-1]))
        T,U=A,B
    for i in range(12):m.f.append((T[i],T[i+1],U[i+1],U[i]))
    return m.put("Cup"+str(index)+" | one-piece brushed drawn bowl and neck",metal,
                 lambda _,X,Y,Z,p,me:(.4+X*10.,.6+Y*8.+Z*2.))

def rounded_xz(x,y,z,hw,h,r):
    pts=[]
    # Traverse counter-clockwise from the lower right corner of this section.
    for xc,zc,first in ((hw-r,r,-90), (hw-r,h-r,0),(-hw+r,h-r,90),(-hw+r,r,180)):
        for j in range(7):
            t=math.radians(first+15*j)
            pts.append((x+xc+r*math.cos(t),y,z+zc+r*math.sin(t)))
    return pts

def grip(mwood,spec,index):
    x,shoulder,_,a=tang_space(spec)
    face=shoulder-.73-15.8
    roof=level(spec)+1.43
    heel=face-(57+index*2.1)
    m=Mesh()
    sections=((face,4.03,a-1.66,roof-.68,.81),(face-1.28,4.26,a-1.91,roof,.98),
              (face-6.7,5.33,a-2.80,roof,1.13),(face-14.,5.77,.72,roof,1.18),
              (face-29.22,5.77,.18,roof,1.23),(heel+5.2,5.66,.18,roof,1.22),
              (heel+1.22,5.1,.18,roof-.72,1.10),(heel,4.17,.62,roof-1.51,1.02))
    # Short measures need enough head thickness but also the same 0.18 mm two-point heel datum.
    outer=[m.loop(rounded_xz(x,y,min(floor,z-3.6),w,z-min(floor,z-3.6),r)) for y,w,floor,z,r in sections]
    for A,B in zip(outer,outer[1:]):m.join(A,B)
    m.flat.add(len(m.f));m.f.append(tuple(outer[-1]))
    t=level(spec)-.42
    inner=[m.loop(rounded_xz(x,face-k,t-1.26,hw,h,.20))
           for k,hw,h in ((0.,2.37,1.31),(.94,2.28,1.28),(10.18,2.28,1.28),(11.25,2.23,1.24))]
    m.join(inner[0],outer[0])
    for A,B in zip(inner,inner[1:]):m.join(B,A)
    m.flat.add(len(m.f));m.f.append(tuple(inner[-1][::-1]))
    return m.put("Grip"+str(index)+" | walnut heel support and blind metal socket",mwood,
                 lambda _,X,Y,Z,p,me:(.49+X*36.+Z*1.7,.5+Y*5.5))

def glyph_positions(word):
    pos=[]
    u=0.
    for letter in word:
        g=GLYPH[letter]
        pos.extend((u+k,j) for j,ln in enumerate(g) for k,ch in enumerate(ln) if ch=="1")
        u+=len(g[0])+1
    return pos

def pixels(spec):
    _,label,x,_,_,_=spec
    _,q,_,_=tang_space(spec)
    face=q-.73-15.8
    for word,base,step in ((label,face-38.,.73),("ML",face-19.,.54)):
        P=glyph_positions(word)
        mid=(min(p[0] for p in P)+max(p[0] for p in P))*.5
        for u,v in P:
            yield x+(v-3)*step,base+(u-mid)*step,step

def marking(bone,spec,index):
    m=Mesh(); top=level(spec)+1.43
    for x,y,step in pixels(spec):
        p=.38*step
        m.add([[(x-p,y-p,z),(x+p,y-p,z),(x+p,y+p,z),(x-p,y+p,z)] for z in (top-.028,top+.13)])
    return m.put("Mark"+str(index)+" | light recessed-style metric characters",bone)

def product(root,out):
    metal,wood,bone=pbr(root,out)
    for j,spec in enumerate(SPECS,1):
        cup(metal,spec,j);grip(wood,spec,j);marking(bone,spec,j)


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
    print("H154 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Exactly six packed 2K steel and walnut PBR maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual steel and walnut PBR inputs")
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

def fit(sc):
    out={}
    for k in ROLES:
        out[k]=surface(part(sc,k))
    q={}
    for j,spec in enumerate(SPECS,1):
        target,lb,x,y,a,b=spec
        C,cs=out["Cup"+str(j)]
        G,gs=out["Grip"+str(j)]
        L,ls=out["Mark"+str(j)]
        check(cs["euler"]==gs["euler"]==2 and cs["bodies"]==gs["bodies"]==1,
              "Each drawn scoop and pocketed finger grip is one genuine closed body")
        dcount=len(tuple(pixels(spec)))
        check(ls["bodies"]==dcount and ls["euler"]==2*dcount,"Metric measurements preserved as all intended inlay pixels")
        down=(0,0,-1);up=(0,0,1)
        zz=32.-hit(C,x+a+.28,y,32.,down)
        lip=zz-.054
        check(abs(lip-level(spec))<.0025 and abs(.92-(32.-hit(C,x,y,32.,down)))<.005,
              "Recovered actual cross section and flat fill line")
        xx=[];yy=[]
        for r in R[:-1]:
            xx.append(lip-(32.-hit(C,x+a*r,y,32.,down)))
            yy.append(lip-(32.-hit(C,x,y+b*r,32.,down)))
        check(max(abs(h-k) for h,k in zip(xx,yy))<.005,"Actual well agrees along both ellipse axes")
        section=lip-xx[25]
        ax=hit(C,x,y,section,(1,0,0))/R[25]
        by=hit(C,x,y,section,(0,1,0))/R[25]
        check(max(abs(ax-a),abs(by-b))<.007,"Actual cast interior ellipse semiaxes")
        ml=integral(tuple(xx)+(0.,),ax,by)/1000.
        check(abs(ml-target)<.007 and xx[0]>3.5,"Actual full geometrics, not simply scaled labels")
        check(abs(hit(C,x,y,-2.,up)-2.14)<.006 and gs["lo_mm"][2]>.165 and gs["lo_mm"][2]<.194,
              "Both the press-drawn bowl and flattened walnut heel have resting witnesses")
        _,shoulder,top,_=tang_space(spec)
        face=shoulder-.73-15.8
        center=top-.64
        pocket=hit(G,x,face+.055,center,(0,-1,0))-.055
        stem_end=hit(C,x,face-14.,center,(0,1,0))
        check(abs(pocket-11.25)<.014 and abs(stem_end-4.70)<.014,
              "A true blind pocket houses the integral steel tang with 1.95 mm end allowance")
        for xx in (-2.19,2.19):
            check(clear(G,(x+xx,face-.07,center),(0,-1,0),9.43),"Tang side within wood socket, not blocked by overlap")
        for px,py,_ in tuple(pixels(spec))[::7]:
            hit(L,px,py,32.,down)
            oz=32.-hit(G,px,py,32.,down)
            check(abs(oz-(level(spec)+1.43))<.002,"Metric embossing seats flush on actual continuous walnut crown")
        q[lb+" mL"]={"fill_ml":round(ml,5),"floor_to_fill_mm":round(lip-.92,3),
                     "cavity_semiaxes_mm":[round(ax,3),round(by,3)],"blind_socket_mm":round(pocket,3),"tang_end_clearance_mm":round(pocket-9.30,3),
                     "metric_inlay_pixels":dcount}
    for j in range(1,4):
        hi=max(out[k+str(j)][1]["hi_mm"][0] for k in ("Cup","Grip","Mark"))
        lo=min(out[k+str(j+1)][1]["lo_mm"][0] for k in ("Cup","Grip","Mark"))
        check(lo-hi>5.8,"Aligned permanent display must have genuine separation")
    return {"measured_volumes":q,"parts":{k:d for k,(_,d) in out.items()},
            "resting_support":"Aligned bowl floor and low heel; independent spoons"}

def usage():
    ground=((.449,.206,.093),(.104,.116,.064),(.637,.408,.173),(.461,.143,.049))
    for j,(spec,rgb) in enumerate(zip(SPECS,ground),1):
        _,_,x,y,a,b=spec
        lip=level(spec)
        r=.969
        top=tuple((px,py,lip-.37+.19*math.sin(1.9*px+.61*py)*math.cos(.73*px-.24*py))
                  for px,py,_ in circle(x,y,r*a,r*b,0.))
        m=Mesh()
        m.add([[(x,y,lip-1.17)],circle(x,y,r*a*.87,r*b*.87,lip-.79),top,[(x,y,lip-.21)]])
        obj=m.put("TMP spice "+str(j),plain("Temporary ground ingredient "+str(j),rgb,.84))
        # Micro powder bumps remain stage-only, not baked into any delivery material.
        nodes=obj.data.materials[0].node_tree.nodes
        links=obj.data.materials[0].node_tree.links
        tex=nodes.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=88.
        tex.inputs["Detail"].default_value=1.8
        bump=nodes.new("ShaderNodeBump");bump.inputs["Strength"].default_value=.39
        bump.inputs["Distance"].default_value=.000065
        links.new(tex.outputs["Fac"],bump.inputs["Height"])
        links.new(bump.outputs["Normal"],nodes["Principled BSDF"].inputs["Normal"])

def stage_pose(scene,view):
    if view=="use":
        usage()


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h154-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H154 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00004
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary muted moss and charcoal kitchen counter",(.105,.115,.095),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.137,-.178,.264),21,.236,.159,(1,.951,.892)),
        ((.102,.128,.235),18,.154,.122,(.912,.951,1)),
        ((.125,-.106,.093),2.6,.129,.093,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,-.032,.008))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((-.004,-.035,.006),(.184,-.041,.313),.196),
        "detail": ((-.038,-.027,.008),(.190,-.030,.277),.147),
        "use": ((-.002,-.026,.006),(.161,-.031,.364),.207),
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
    with tempfile.TemporaryDirectory(prefix=".h154-render-",dir=out) as tmpdir:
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
    print("H154 PNG SAVED",dest,flush=True)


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


# END H154 RECIPE
