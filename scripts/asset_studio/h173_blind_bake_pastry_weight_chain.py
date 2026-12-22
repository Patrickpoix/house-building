"""H173 | 'Blind Bake': reusable domestic pastry shell weight chain.
One continuous flexible core through 194 separate, axially bored rounded
stainless baking weights. A broad flattened lift tab is at the outer end,
and a terminal stop at the inner end. The mat and pie shell are temporary
presentation witnesses. Geometric asset, not food-contact or oven testing.
https://www.surlatable.com/product/sur-la-table-stainless-steel-pie-weight-chain-6/6746036
https://www.talismandesigns.com/products/pie-weight-chain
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

ASSET="H173"
LEAD=13.40
TURN=2.27
TOTAL=1798.6
CZ=4.30
COUNT=194
SPACING=9.20
FIRST=11.50
ROLES=("Weights","Cord","EndStops","LiftTab")
MATS=("H173 warm satin stainless weights","H173 champagne turned end steel","H173 graphite metal cord")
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
    drift=.52*np.cos(t*(4.28*x-6.79*y))+.32*np.sin(t*(8.3*x+11.26*y))
    scratch=.56*np.sin(t*(329*x+5.24*y+.31*drift))+.31*np.cos(t*(608*x+9.39*y))
    nickel=.43*np.sin(t*(311*x-237*y))+.30*np.cos(t*(263*x+297*y))
    ash=.57*np.sin(t*(216*x+1.83*y+.36*drift))+.27*np.sin(t*(384*x+17.11*y))
    metal=material(out,MATS[0],np.array((.503,.468,.406),dtype=np.float32)*
                  (1+(.043*drift+.026*scratch+.022*nickel)[...,None]),
                  .365+.036*scratch+.031*drift,.0075*(scratch*.44+nickel*.24),83.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.88
    end=material(out,MATS[1],np.array((.353,.293,.219),dtype=np.float32)*
                  (1+(.045*drift+.039*ash+.025*nickel)[...,None]),
                  .406+.026*ash+.031*drift,.008*(.42*ash+.15*nickel),83.)
    end.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.78
    cord=plain(MATS[2],(.199,.178,.149),.422)
    cord.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.84
    return metal,end,cord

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
        uv=me.uv_layers.new(name="Turned satin steel charts")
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












def length_primitive(r):
    return .5*(r*math.hypot(r,TURN)+TURN**2*math.asinh(r/TURN))/TURN

L0=length_primitive(LEAD)

def route(s):
    r=math.sqrt(LEAD*LEAD+2.*TURN*s)
    for _ in range(5):
        r-=(length_primitive(r)-L0-s)*TURN/math.hypot(r,TURN)
    t=(r-LEAD)/TURN+.65
    a,b=math.cos(t),math.sin(t)
    n=math.hypot(r,TURN)
    u,v=(TURN*a-r*b)/n,(TURN*b+r*a)/n
    return (r*a,r*b,CZ,u,v)

def vec(q,a,b,z):
    x,y,oz,u,v=q
    return (x+a*u-v*b,y+a*v+u*b,oz+z)

def ring(q,a,r,n=32):
    return [vec(q,a,r*math.cos(t),r*math.sin(t)) for t in (i*math.tau/n for i in range(n))] if r else [vec(q,a,0.,0.)]

def weights(steel):
    m=Mesh()
    P=((-3.98,1.48),(-3.83,1.34),(-3.58,1.286),(3.58,1.286),(3.83,1.34),(3.98,1.48),
       (3.98,1.73),(3.83,2.15),(3.58,2.64),(3.11,3.18),(2.45,3.66),
       (1.59,4.00),(.64,4.181),(0.,4.22),(-.64,4.181),(-1.59,4.00),(-2.45,3.66),
       (-3.11,3.18),(-3.58,2.64),(-3.83,2.15),(-3.98,1.73))
    # Both ends have a genuine deburred circular mouth.
    for i in range(COUNT):
        q=route(FIRST+i*SPACING)
        m.add([ring(q,a,r) for a,r in P],close=True)
    m.put("Weights | 194 turned solid weights with actual axial through-bores",steel,
          lambda _,x,y,z,p,me:(.49+x*8.32+z*19.50,.52+y*7.32+z*11.87))

def cord(metal):
    m=Mesh()
    L=[]
    for j in range(1207):
        s=TOTAL*j/1206
        q=route(s)
        L.append([vec(q,0.,r*math.cos(t),r*math.sin(t)) for i in range(16)
                  for t in (i*math.tau/16,) for r in (.548+.020*math.cos(4.*t+s*math.tau/9.65),)])
    m.add(L)
    m.put("Cord | one continuous satin metal cord from stop to lift tab",metal)

def ends(end):
    m=Mesh()
    Q0=route(1.31)
    S0=((-2.28,0.),(-2.28,1.73),(-2.1,2.28),(-1.53,2.71),(-.61,2.92),
        (.53,2.71),(1.76,2.64),(2.78,2.52),(3.48,2.31),(3.77,1.68),(3.77,0.))
    m.add([ring(Q0,a,r,92) for a,r in S0])
    Q=route(TOTAL-1.4)
    S=((-4.48,0.),(-4.48,1.15),(-4.27,1.54),(-3.46,1.88),(-2.64,1.92),(-2.02,1.96),
       (-1.82,2.38),(-1.06,2.57),(.24,2.57),(1.04,2.33),(2.09,2.28),(3.19,2.52),
       (4.68,2.57),(5.91,2.08),(6.54,1.57),(6.54,0.))
    m.add([ring(Q,a,r,100) for a,r in S])
    m.put("EndStops | low inner keeper and longer swaged outer collar",end)
    q=route(TOTAL)
    L=[]
    for rz,u,v in ((.994,5.80,3.40),(1.16,6.29,3.91),(1.18,8.36,5.60),(.958,8.96,6.21),
                   (-.958,8.96,6.21),(-1.18,8.36,5.60),(-1.16,6.29,3.91),(-.994,5.80,3.40)):
        L.append([vec(q,11.57+u*math.cos(t),-1.90+v*math.sin(t),rz-.67+.09*math.cos(t))
                  for t in (j*math.tau/148 for j in range(148))])
    m=Mesh()
    m.add(L,close=True)
    m.put("LiftTab | flattened oval retrieval tab with completely open centre",end,
          lambda _,x,y,z,p,me:(.46+x*10.63+z*17.31,.49+y*10.1+z*18.15))

def product(root,out):
    steel,end,core=pbr(root,out)
    weights(steel);cord(core);ends(end)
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
    print("H173 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K cold-rolled end and bead maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual microtexture maps for bead steel and turned terminal steel")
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
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        n={"Weights":COUNT,"EndStops":2}.get(k,1)
        e=0 if k in ("Weights","LiftTab") else 2*n
        check(s["bodies"]==n and s["euler"]==e,f"{k} genuine separate closed shells and open eye topology")
    B,C,E,H=[D[k][0] for k in ROLES]
    core_clear=[];axes=[];gaps=[];visible=[]
    for i in range(COUNT):
        s=FIRST+i*SPACING
        q=route(s)
        x,y,z,u,v=q
        X=(u,v,0.)
        N=(-v,u,0.)
        p=vec(q,-4.31,0.,0.)
        check(clear(B,p,X,8.62),"Every weight has a real axial through bore")
        b=hit(B,x,y,z,N)
        check(abs(b-1.286)<.009,"Actual individually bored weights, not painted caps")
        high=10.2-hit(B,x,y,10.2,(0,0,-1))
        check(abs(high-(CZ+4.22))<.015, "Actual heavy round section")
        axes.append(b)
        for d in (-3.41,-1.93,0.,2.17,3.41):
            w=route(s+d)
            a=abs((w[0]-x)*N[0]+(w[1]-y)*N[1])
            rd=hit(C,w[0],w[1],w[2],N)
            check( .505<rd<.600 and b-(a+rd)>.24,"Continuous metallic path passes physically through bored weights")
            core_clear.append(b-(a+rd))
        if i+1<COUNT:
            R=route(s+SPACING)
            change=(R[0]-x,R[1]-y)
            norm=math.hypot(*change)
            p=((x+R[0])*.5,(y+R[1])*.5,z+2.05)
            a,b2=change[0]/norm,change[1]/norm
            w1=hit(B,*p,(a,b2,0.));w2=hit(B,*p,(-a,-b2,0.))
            check(1.25<w1+w2<1.51,"Visible hinge gap between each adjacent pair")
            qg=route(s+SPACING*.5)
            vmin=8.0-hit(C,qg[0],qg[1],8.0,(0,0,-1))
            check(4.811<vmin<4.885,"Real exposed metallic connector in every small gap")
            gaps.append(w1+w2);visible.append(vmin)
    tail=route(TOTAL)
    p=vec(tail,11.57,-1.90,-3.35)
    check(clear(H,p,(0.,0.,1.),7.2),"Flattened terminal lifting eye is truly open")
    fu=(tail[3],tail[4],0.)
    fv=(-tail[4],tail[3],0.)
    eye=vec(tail,11.57,-1.90,-.67)
    u=hit(H,*eye,fu);v=hit(H,*eye,fv)
    check(abs(u-5.80)<.024 and abs(v-3.40)<.018,"Actual oval clearance for retrieval")
    area=D["Weights"][1]["volume_cm3"]
    check(area>40.,"Solid metal weights provide appreciable modelled volume")
    return dict(closed_weights=COUNT,open_axial_weight_bores=len(axes),centerline_arc_length_mm=TOTAL,
                active_weighted_length_mm=round((COUNT-1)*SPACING,4),
                measured_bore_diameter_mm=round(2*min(axes),5),
                gaps_mm=[round(min(gaps),5),round(max(gaps),5)],actual_cord_thread_checks=len(core_clear),
                min_cord_clearance_mm=round(min(core_clear),5),coherent_bead_volume_cm3=area,
                lift_eye_opening_mm=[round(2*u,5),round(2*v,5)],parts={k:v for k,(_,v) in D.items()})
def pie_surface(material,P,n=240,kind=0):
    m=Mesh();Q=[]
    for z,r in P:
        if not r:Q.append([(0.,0.,z)]);continue
        V=[]
        for a in (i*math.tau/n for i in range(n)):
            if kind==1:
                k=min(1.,max(0.,(r-100.9)/11.49))
                d=r+k*(1.40*math.cos(23*a)+.43*math.sin(47*a+.7))
                h=z+k*(1.03*math.cos(23*a+.21)+.28*math.cos(49*a))
            elif kind==2:
                k=min(1.,max(0.,(r-100.7)/11.19))
                d=r+k*(2.86*math.sin(10*a+.7)+2.14*math.cos(17*a-.4)+1.18*math.sin(29*a))
                h=z+k*(2.94*math.sin(9*a+.81)+1.69*math.cos(21*a-.65)+.42*math.sin(33*a))
            else:
                d=r;h=z
            V.append((d*math.cos(a),d*math.sin(a),h))
        Q.append(V)
    m.add(Q)
    names=("TMP modern clay pie pan","TMP hand-fluted pastry shell","TMP folded warm white baking parchment")
    return m.put(names[kind],material)

def use_stage():
    dish=plain("TMP muted salmon stoneware pie pan",(.308,.135,.097),.461)
    rim=plain("TMP raw pie crust shortbread tone",(.478,.279,.119),.839)
    sheet=plain("TMP parchment pale oat paper",(.596,.501,.375),.89)
    for ma,scale,force in ((dish,126.,.18),(rim,77.,.46),(sheet,139.,.17)):
        n=ma.node_tree.nodes;l=ma.node_tree.links
        noise=n.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=scale
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=force
        b.inputs["Distance"].default_value=.00029
        l.new(noise.outputs["Fac"],b.inputs["Height"])
        l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    pie_surface(dish,((.13,0.),(.13,83.52),(.74,85.57),(2.2,86.12),(4.12,91.95),(7.66,98.41),
                      (13.05,105.48),(20.28,112.73),(26.39,118.62),(29.76,121.34),
                      (30.35,123.49),(31.48,124.83),(32.29,124.81),(33.25,123.60),
                      (33.32,119.87),(32.56,117.69),(29.48,115.79),(24.04,110.65),
                      (18.03,105.71),(13.65,101.10),(11.05,95.13),(10.02,91.48),(9.64,80.08),(9.61,0.)))
    pie_surface(rim,((9.59,0.),(9.59,88.84),(10.34,94.89),(12.55,100.26),(16.59,105.47),
                     (23.48,111.44),(29.33,115.39),(32.42,117.21),(33.88,117.76),(35.57,116.96),
                     (36.77,115.03),(36.21,113.5),(34.67,112.16),(30.33,108.64),(25.29,105.14),
                     (20.63,102.22),(17.28,100.84),(16.01,96.66),(15.65,88.64),(15.55,0.)),kind=1)
    pie_surface(sheet,((16.25,0.),(16.30,100.69),(19.44,102.75),(24.83,104.51),(31.79,108.22),
                       (37.57,111.03),(38.68,112.61),(38.89,112.63),(37.72,111.07),(25.02,104.53),
                       (19.66,102.77),(16.52,100.69),(16.45,0.)),n=264,kind=2)

def stage_pose(sc,view):
    if view=="use":
        T=Matrix.Translation((0.,0.,.01647))
        for role in ROLES:
            o=part(sc,role);o.matrix_world=T @ o.matrix_world
        use_stage()
    else:
        T=Matrix.Translation((0.,0.,-.00005))
        for role in ROLES:
            o=part(sc,role);o.matrix_world=T @ o.matrix_world

tx,ty,tz,tu,tv=route(TOTAL)
SHOTS={
    "hero":((.001,-.001,.005),(.077,-.142,.237),.254),
    "detail":((.001*(tx+tu*2.1),.001*(ty+tv*2.1),.004),(.090,-.081,.143),.074),
    "use":((.000,-.008,.021),(.078,-.166,.313),.348),
}

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h173-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H173 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00006
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary chestnut clay counter",(.084,.061,.052),.86))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.151,-.193,.228),24.7,.181,.172,(1,.941,.862)),
        ((.182,.086,.205),16.7,.151,.129,(.908,.949,1)),
        ((.167,-.131,.113),5.7,.112,.127,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.004,-.021,.011))-ob.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-1.12
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h173-render-",dir=out) as tmpdir:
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
    print("H173 PNG SAVED",dest,flush=True)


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


# END H173 RECIPE
