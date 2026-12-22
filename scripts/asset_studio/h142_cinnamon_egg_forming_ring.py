"""H142 - "Breakfast Cove": an original open-base egg forming ring.
Soft-horizon, rounded-square silicone wall; true planar seal; fixed, offset
bent-steel lifting bail and a separate full-thickness sleeve grip.
Only an egg and pan in temporary use photography, never in either deliverable.
Official functional reference (geometry, handle and finishes are original):
https://www.lodgecastiron.com/products/silicone-egg-ring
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
from mathutils import Matrix, Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H142"
N=192
ROLES=("Ring","Bail","Grip")
MATS=("H142 cinnamon silicone matte","H142 straw cork grip","H142 satin brass-tinted stainless bail")
E={"Ring":0,"Grip":0,"Bail":2}
X0=56.2
Z0=59.6
P=.845
# Cross-section, ordered from the formed inner edge over the top of the ring;
# live lower seal has 2.5 mm of actual planar contact around the complete rim.
SECTION=((43.92,.36,.0),(43.87,.91,.0),(44.16,2.54,.0),(44.47,4.78,.0),(44.79,8.20,.0),
         (45.04,11.57,.0),(45.33,15.64,.0),(45.48,17.84,.0),(45.63,18.61,.03),
         (46.02,19.09,.05),(46.61,19.28,.11),(47.28,19.22,.18),(47.84,18.91,.36),
         (48.33,18.50,.67),(48.53,17.98,.91),(48.61,16.75,1.),
         (48.53,14.86,1.),(48.12,13.70,.94),(48.16,12.84,.87),(48.91,11.89,.77),
         (49.36,10.91,.62),(49.49,8.83,.43),(49.33,6.57,.25),(49.60,3.85,.13),
         (49.84,2.16,.05),(49.83,1.09,.0),(49.57,.43,.0),(49.15,.10,.0),
         (48.56,0.,.0),(47.09,0.,.0),(45.49,0.,.0),(44.53,0.,.0),(44.14,.11,.0))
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
    a=.48*np.sin(t*(3*x+8*y))+.34*np.cos(t*(8*x+3*y))
    b=.52*np.cos(t*(151*x+211*y))+.28*np.sin(t*(236*x-271*y))+.17*np.cos(t*(419*x+317*y))
    finish=material(out,MATS[0],np.array((.344,.104,.068),dtype=np.float32)*
                    (1+(.093*a+.048*b)[...,None]),.554+.050*a+.032*b,
                    .009*(.43*b+.16*a),71.)
    u1=np.cos(t*(59*x+44*y+.46*a))*np.sin(t*(61*x-52*y-.47*a))
    u2=np.sin(t*(124*x+79*y+.52*b))*np.sin(t*(107*x-131*y))
    corkle=(.5+.5*u1)**5+(0.5+.5*u2)**7*.67
    texture=.13*a+.065*b-.23*corkle
    cork=material(out,MATS[1],np.array((.478,.288,.126),dtype=np.float32)*(1+texture[...,None]),
                  .622+.034*a+.11*corkle,.016*(.34*b-.54*corkle),47.)
    metal=plain(MATS[2],(.48,.393,.277),.329)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    return finish,cork,metal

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
        uv=me.uv_layers.new(name="Cinnamon elastomer and cork charts")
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

def shaped(r,t):
    return r*sp(math.cos(t),P),r*sp(math.sin(t),P)

def ring(m):
    M=Mesh()
    R=[]
    for r,z,a in SECTION:
        C=[]
        for j in range(N):
            t=(j/N-.5)*math.tau
            q=abs(t)
            shoulder=math.exp(-(q/.64)**4)
            knuckles=math.exp(-((q-.37)/.21)**2)
            lift=2.39*knuckles+1.25*shoulder
            rib=.093*math.sin(36*t+.13)*math.sin(36*t+.13)*a
            x,y=shaped(r+rib,t)
            x+=a*(5.52*shoulder+1.57*knuckles)
            C.append((x,y,z+a*lift))
        R.append(C)
    M.add(R,close=True)
    def uv(k,x,y,z,p,mesh):
        i,j=divmod(k,N)
        if j==0 and any(mesh.loops[l].vertex_index%N==N-1 for l in p.loop_indices):
            j=N
        return j/N,.14+.71*i/len(SECTION)
    return M.put("Ring | one open-base rounded square elastomer seal",m,uv)

def bez(a,b,c,d,n,skip=False):
    return [tuple((1.-t)**3*l+3*(1-t)**2*t*j+3*(1-t)*t*t*w+t**3*q
                  for l,j,w,q in zip(a,b,c,d))
            for i in range(int(skip),n+1) for t in (i/n,)]

def bail_axis():
    left=bez((49.10,-18.04,11.90),(49.56,-18.22,14.37),
             (50.09,-18.04,19.39),(51.74,-17.82,27.85),17)
    left+=bez(left[-1],(53.00,-17.65,34.12),(54.50,-17.02,46.19),
              (55.38,-16.90,53.37),25,True)
    left+=bez(left[-1],(55.88,-16.81,57.40),(X0,-14.12,Z0),(X0,-11.90,Z0),25,True)
    return left+[(X0,11.90*j/7,Z0) for j in range(-6,7)]+[(x,-y,z) for x,y,z in left[::-1]]

def bail(m):
    M=Mesh()
    pts=bail_axis()
    rings=[]
    pre=(1.,0.,0.)
    for i,q in enumerate(pts):
        x,y,z=q
        a,b=pts[max(0,i-1)],pts[min(len(pts)-1,i+1)]
        dx,dy,dz=(w-v for w,v in zip(b,a))
        L=math.sqrt(dx*dx+dy*dy+dz*dz)
        t=(dx/L,dy/L,dz/L)
        s=sum(k*p for k,p in zip(t,pre))
        ux,uy,uz=(v-s*c for v,c in zip(pre,t))
        k=math.sqrt(ux*ux+uy*uy+uz*uz)
        ux,uy,uz=ux/k,uy/k,uz/k
        pre=(ux,uy,uz)
        vx,vy,vz=t[1]*uz-t[2]*uy,t[2]*ux-t[0]*uz,t[0]*uy-t[1]*ux
        radius=1.47 if 0<i<len(pts)-1 else 1.37
        rings.append([(x+radius*(ux*math.cos(t*math.tau/40)+vx*math.sin(t*math.tau/40)),
                       y+radius*(uy*math.cos(t*math.tau/40)+vy*math.sin(t*math.tau/40)),
                       z+radius*(uz*math.cos(t*math.tau/40)+vz*math.sin(t*math.tau/40))) for t in range(40)])
    M.add(rings)
    return M.put("Bail | continuous two-leg fixed metal lifting arch",m)

def grip(m):
    M=Mesh()
    seq=((-11.26,1.95),(-11.48,2.21),(-11.51,3.63),(-11.46,5.28),(-11.26,6.26),
         (-10.90,6.81),(-10.29,7.16),(-9.55,7.36),(-7.8,7.54),(-4.10,7.74),
         (0.,7.82),(4.10,7.74),(7.8,7.54),(9.55,7.36),(10.29,7.16),
         (10.90,6.81),(11.26,6.26),(11.46,5.28),(11.51,3.63),(11.48,2.21),
         (11.26,1.95),(10.69,1.84),(9.91,1.81),(-9.91,1.81),(-10.69,1.84))
    M.add([[(X0+r*math.cos(j*math.tau/120),y,Z0+r*.92*math.sin(j*math.tau/120))
            for j in range(120)] for y,r in seq],close=True)
    def uv(k,x,y,z,p,mesh):
        i,j=divmod(k,120)
        if j==0 and any(mesh.loops[l].vertex_index%120==119 for l in p.loop_indices):
            j=120
        return .5+y*42.,j/120
    return M.put("Grip | shaped natural cork sleeve",m,uv)

def product(root,out):
    finish,cork,metal=pbr(root,out)
    ring(finish)
    bail(metal)
    grip(cork)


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
    print("H142 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed silicone and cork 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual baked silicone and cork PBR")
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



def axis_hit(tree,theta,z):
    dx,dy=shaped(1.,theta)
    L=math.hypot(dx,dy)
    return hit(tree,0,0,z,(dx/L,dy/L,0))/L

def fit(sc):
    B={k:surface(part(sc,k)) for k in ROLES}
    T={k:b[0] for k,b in B.items()}
    V={k:b[1] for k,b in B.items()}
    lo=[min(v["lo_mm"][i] for v in V.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in V.values()) for i in range(3)]
    dims=[h-l for l,h in zip(lo,hi)]
    check(113.77<dims[0]<113.97 and 99.55<dims[1]<100.05 and 66.72<dims[2]<66.87 and abs(lo[2])<.008 and
          all(q["bodies"]==1 and q["euler"]==E[k] for k,q in V.items()),f"Editable seal/arch/cork geometry {dims,lo,hi}")
    R=T["Ring"]; B=T["Bail"]; G=T["Grip"]
    phase=[(i+.28)*math.tau/64 for i in range(64)]
    floor=[]
    release=[]
    walls=[]
    for theta in phase:
        base=axis_hit(R,theta,1.78)
        upper=axis_hit(R,theta,17.18)
        dx,dy=shaped(1.,theta)
        u,v=shaped(45.7,theta)
        w,z=shaped(47.7,theta)
        floor.extend([-1.+hit(R,u,v,-1.,(0,0,1)), -1.+hit(R,w,z,-1.,(0,0,1))])
        release.append(upper-base)
        for r in (0.,13.69,32.95,43.37):
            x,y=r*dx,r*dy
            check(clear(R,(x,y,-.50),(0,0,1),23.),"The pan itself must be the floor of the egg ring")
        walls.append((base,upper))
    check(max(map(abs,floor))<.009 and 1.23<min(release) and max(release)<1.43 and
          43.97<min(a for a,b in walls)<44.10 and 45.35<max(b for a,b in walls)<45.52,
          f"Real continuous zero-height sealing land and upward release taper {min(release),max(release),min(a for a,b in walls),max(b for a,b in walls)}")
    anchors=[]
    for s in (-1.,1.):
        for z in (12.64,13.82,15.12,16.89):
            y=s*18.10
            ri=hit(R,0.,y,z,(1,0,0))
            ro=ri+.07+hit(R,ri+.07,y,z,(1,0,0))
            bl=hit(B,0.,y,z,(1,0,0))
            br=82.-hit(B,82.,y,z,(-1,0,0))
            anchors.append(min(bl-ri,ro-br))
    check(.38<min(anchors) and max(anchors)<4.37,f"Both metal foot sections really embedded in wall {anchors}")
    gap=[]
    sizes=[]
    for y in (-10.6,-6.44,0.,6.47,10.62):
        for i in range(24):
            t=(i+.24)*math.tau/24
            u,v=math.cos(t),math.sin(t)
            d=hit(G,X0,y,Z0,(u,0,v))
            p=hit(B,X0,y,Z0,(u,0,v))
            gap.append(d-p);sizes.append(d)
    check(.171<min(gap) and max(gap)<.424 and 1.65<min(sizes) and max(sizes)<1.89,
          f"Continuous bar through real separate cork sleeve {min(gap),max(gap),min(sizes),max(sizes)}")
    anchor_x=(min(v[0] for v in bail_axis() if 14.8<abs(v[1])<16.4))
    axle_room=max(math.hypot(x-X0,z-Z0) for x,y,z in bail_axis() if 14.4<abs(y)<15.7)
    check(axle_room>1.28 and 55.3<anchor_x<56.3,"Tangential arch turns beyond sleeve retain the cork geometry")
    return dict(dimensions_mm=[round(v,4) for v in dims],mesh_parts=V,
                proof=dict(open_base_probe_count=len(phase)*4,flat_seal_sample_count=len(floor),
                           maximum_seal_gap_mm=round(max(map(abs,floor)),5),
                           minimum_formed_footprint_axis_diameter_mm=round(2*min(a for a,b in walls),4),
                           measured_released_inner_taper_radius_mm=[round(min(release),4),round(max(release),4)],
                           two_fully_embedded_arch_foot_margin_mm=[round(min(anchors),4),round(max(anchors),4)],
                           grip_clearance_to_steel_mm=[round(min(gap),4),round(max(gap),4)],
                           bend_offset_beyond_sleeve_mm=round(axle_room,4)),
                limitations="Geometry and staging study, not a claim about adhesion, cooking, or material temperature rating.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h142-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H142 QA",json.dumps(q),flush=True)
    return sc,q





def stage_finish(name,lighter,darker,rough,scale,bump):
    m=plain(name,darker,rough)
    no=m.node_tree.nodes; li=m.node_tree.links
    sh=no["Principled BSDF"]
    noise=no.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value=scale
    noise.inputs["Detail"].default_value=3.3
    noise.inputs["Roughness"].default_value=.67
    color=no.new("ShaderNodeValToRGB")
    color.color_ramp.elements[0].position=.21
    color.color_ramp.elements[0].color=(*darker,1)
    color.color_ramp.elements[1].position=.80
    color.color_ramp.elements[1].color=(*lighter,1)
    n=no.new("ShaderNodeBump")
    n.inputs["Strength"].default_value=.37
    n.inputs["Distance"].default_value=bump
    for a,b in ((noise.outputs["Fac"],color.inputs["Fac"]),(color.outputs["Color"],sh.inputs["Base Color"]),
                (noise.outputs["Fac"],n.inputs["Height"]),(n.outputs["Normal"],sh.inputs["Normal"])):
        li.new(a,b)
    return m

def temporary_pan():
    gray=stage_finish("SET egg pan | warm graphite seasoning",(.090,.088,.075),(.044,.044,.037),.52,87.,.00036)
    M=Mesh()
    points=((0.,.019),(40.,.019),(72.6,.019),(79.6,.04),(86.3,1.48),(90.3,3.38),(92.1,5.83),
            (95.2,11.48),(97.12,16.27),(97.49,19.83),(97.05,20.92),(96.17,21.20),
            (95.42,20.88),(94.91,19.90),(94.41,17.93),(93.51,15.23),
            (90.93,10.19),(87.83,7.22),(83.47,5.47),(78.42,4.87),(61.96,4.87),
            (23.45,4.87),(0.,4.87))
    M.add([[(0.,0.,z)] if r==0. else [(r*math.cos(k*math.tau/192),r*math.sin(k*math.tau/192),z)
             for k in range(192)] for r,z in points])
    M.put("Set pan with real flat cooking floor | temporary",gray)
    M=Mesh()
    M.add([[(x,b*sp(math.cos(k*math.tau/64),.621),z+h*sp(math.sin(k*math.tau/64),.82))
            for k in range(64)] for x,b,z,h in ((93.65,6.64,14.43,3.50),(96.18,8.22,16.32,3.48),
            (100.34,8.65,17.43,3.21),(112.96,10.05,19.27,3.44),(137.23,9.92,21.10,3.41),
            (158.18,8.63,21.73,3.19),(163.72,6.18,21.92,2.50),(166.64,2.82,21.98,1.18))])
    ob=M.put("Set graphite handle | temporary",gray)
    ob.rotation_euler.z=math.radians(142.0)

def temporary_egg():
    white=stage_finish("SET egg white | satin milky albumen",(.732,.657,.503),(.568,.500,.386),.46,27.,.00089)
    toast=stage_finish("SET egg edge | crispy ochre tint",(.367,.191,.055),(.194,.067,.022),.55,68.,.00078)
    yolk=stage_finish("SET yolk | golden-orange viscous top",(.899,.408,.033),(.683,.235,.012),.38,18.,.00026)
    yolk.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.16
    white.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value=.027
    yolk.node_tree.nodes["Principled BSDF"].inputs["Subsurface Weight"].default_value=.038
    # Mask-shaped white with a very small real wall clearance and a rippled
    # cooked edge; one warm-tinted minute toasted skirt below the white.
    S=Mesh()
    def white_ring(radius,z,amp):
        Q=[]
        for j in range(144):
            t=j*math.tau/144
            wave=.49*math.sin(7*t+.2)+.23*math.sin(17*t+.41)+.16*math.cos(29*t+.66)
            r=radius+amp*wave
            x,y=shaped(r,t)
            zz=z+amp*(.28*math.cos(4*t+.64)+.28*math.cos(11*t))
            Q.append((x,y,4.87+zz))
        return Q
    S.add([[(0.,0.,4.92)],white_ring(34.,.09,.14),white_ring(42.28,.25,.34),
           white_ring(42.87,.81,.59),white_ring(42.40,1.59,.68),white_ring(41.39,2.78,.65),
           white_ring(39.35,3.78,.78),white_ring(34.72,4.54,.82),white_ring(28.73,4.76,.79),
           white_ring(20.44,4.98,.69),white_ring(10.72,5.17,.33),[(0.,0.,10.05)]])
    S.put("Set one molded egg white | temporary",white)
    S=Mesh()
    S.add([white_ring(42.18,.37,.63),white_ring(42.84,.43,.69),white_ring(43.02,.55,.63),
           white_ring(42.97,.67,.62),white_ring(42.62,.78,.54),white_ring(42.1,.49,.47)],close=True)
    S.put("Set cooked white edge | temporary",toast)
    S=Mesh()
    Q=[]
    for r,z in ((0.,6.93),(10.43,6.96),(14.29,7.41),(15.84,8.33),(15.66,10.16),
                (15.06,12.25),(13.71,14.79),(11.56,16.67),(9.10,17.98),
                (6.88,18.83),(4.21,19.38),(2.34,19.67),(0.,19.78)):
        if r==0.:
            Q.append([(-8.7,6.13,z)])
        else:
            Q.append([(-8.7+r*math.cos(k*math.tau/96),6.13+r*.967*math.sin(k*math.tau/96),
                       z+.16*(r/15.84)*math.cos(3*k*math.tau/96+.13)) for k in range(96)])
    S.add(Q)
    S.put("Set opaque golden sunny yolk | temporary",yolk)

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="use":
        temporary_pan()
        temporary_egg()
        for k in ROLES:
            part(scene,k).location.z+=.00487

    table=-.00008
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary smoked grey plum studio background",(.097,.076,.083),.82))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.125,-.148,.222),25,.240,.156,(1,.950,.894)),
        ((.137,.099,.185),18,.215,.119,(.910,.952,1)),
        ((.077,-.104,.108),3.8,.120,.071,(1,.954,.907))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,0.,.022))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.008,0.,.025),(.121,-.142,.164),.177),
        "detail": ((.044,-.008,.028),(.072,-.122,.095),.116),
        "use": ((-.010,.013,.025),(.132,-.213,.266),.315),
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
        orient=orient @ Quaternion((0,0,1),math.radians(6.4))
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
    scene.view_settings.exposure=-1.12
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h142-render-",dir=out) as tmpdir:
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
    print("H142 PNG SAVED",dest,flush=True)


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




# END H142 RECIPE
