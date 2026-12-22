"""H157 | "Sunday Ridges": an original hand-rolled gnocchi paddle.
26 real rounded channels milled across a cherrywood slope, a solid handgrip,
an actual edge chamfered peg hole and dark replaceable cork supports.
The shaped dumpling witnesses appear only in photographs.
Functional references: https://www.marcato.it/products/rigagnocchi
https://www.eppicotispai.it/upload/pages/21/eppicotispai-welovepasta2023.pdf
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

ASSET="H157"
GH=-38.82
PITCH=3.97
N_GROOVES=26
DEPTH=1.37
TOOL_HALF=1.56
OPEN_Y=-99.7
OPEN_R=4.26
G=tuple(GH+j*PITCH for j in range(N_GROOVES))
STATIONS=((-117.55,5.3),(-116.2,8.73),(-111.2,11.98),(-106.6,13.04),(-79.3,12.52),
          (-67.1,14.18),(-58.8,20.16),(-50.3,27.8),(-41.8,32.19),(-31.8,34.3),
          (50.3,34.05),(65.4,31.92),(74.8,27.79),(81.7,21.99),(84.7,14.3),(85.35,9.45))
ROLES=("Paddle","Pads")
MATS=("H157 oiled heart cherry longitudinal grain","H157 dark russet cork support")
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
    slow=.52*np.cos(t*(4.25*x-4.82*y))+.30*np.sin(t*(8.22*x+8.9*y))
    fall=.60*np.sin(t*(39.4*x+3.46*y+.37*slow))+.27*np.cos(t*(76.7*x+5.36*y))
    pore=(.5+.5*np.sin(t*(139.6*x+27.2*y+.41*fall)))**13
    fleck=.51*np.cos(t*(331*x+219*y))+.28*np.sin(t*(311*x-459*y))
    wood=material(out,MATS[0],np.array((.423,.207,.088),dtype=np.float32)*
         (1+(.184*slow+.167*fall-.105*pore+.024*fleck)[...,None]),
         .431+.045*fall+.046*pore,.014*(.49*fall-.26*pore+.17*fleck),93.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.11
    speck=.50*np.sin(t*(113*x+199*y))+.34*np.cos(t*(233*x-315*y))
    cork=material(out,MATS[1],np.array((.128,.061,.037),dtype=np.float32)*
         (1+(.122*slow+.154*speck-.07*pore)[...,None]),
         .702+.051*speck+.063*pore,.021*(.41*speck-.24*pore+.17*fleck),81.)
    return wood,cork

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
        uv=me.uv_layers.new(name="Cherry long grain and cork pore charts")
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




def clamp01(v):
    return max(0.,min(1.,v))

def eased(v):
    v=clamp01(v);return v*v*(3-2*v)

def width(y):
    for (a,w),(b,h) in zip(STATIONS,STATIONS[1:]):
        if a<=y<=b:
            return w+(h-w)*eased((y-a)/(b-a))
    return STATIONS[0 if y<STATIONS[0][0] else -1][1]

def cut(y):
    j=int(round((y-GH)/PITCH))
    if not 0<=j<N_GROOVES:return 0.
    d=abs(y-G[j])
    return DEPTH*(.5+.5*math.cos(math.pi*d/TOOL_HALF)) if d<TOOL_HALF else 0.

def plane(y):
    return 17.83-.0457*(y+40.)-.58*eased((y-77.)/8.35)-1.45*eased((-109.-y)/8.55)

def top(x,y):
    w=width(y)
    rim=1.42*eased((abs(x)-(w-3.1))/3.1)
    stop=1.-eased((abs(x)-w+7.9)/3.4)
    return plane(y)-rim-cut(y)*stop

def bottom(x,y):
    w=width(y)
    return 1.40+.72*eased((abs(x)-w+3.2)/3.2)+.78*eased((y-78.)/7.35)+.57*eased((-110.-y)/7.55)

def work_rows():
    points={p[0] for p in STATIONS}
    h=OPEN_R+.43
    # Subpixel but stable hole rim samples. Mouth endpoints are also row joins.
    points.update(OPEN_Y+h*math.cos(math.pi*j/40) for j in range(41))
    points.update(p+i*TOOL_HALF/7 for p in G for i in range(-7,8))
    points.update(-117.55+i*.92 for i in range(221) if abs(-117.55+i*.92-OPEN_Y)>h+.19 and
                  all(abs(-117.55+i*.92-p)>TOOL_HALF+.12 for p in G))
    return sorted({round(min(STATIONS[-1][0],j),8) for j in points})

def woodwork(wood):
    m=Mesh()
    ys=work_rows()
    r=OPEN_R+.43
    frac=tuple(i/24 for i in range(25))
    T=[];B=[];I=[]
    for i,y in enumerate(ys):
        w=width(y);dy=y-OPEN_Y
        h=math.sqrt(max(0.,r*r-dy*dy)) if abs(dy)<r-1.e-7 else 0.
        if abs(dy)<=r+1.e-7:I.append(i)
        pp=[];qq=[]
        shared=None
        for s in (-1,1):
            a=[];b=[]
            for j,f in enumerate(frac):
                if shared and j==0 and h==0.:
                    a.append(shared[0]);b.append(shared[1])
                    continue
                x=s*(h+(w-h)*f)
                a.append(len(m.v));m.v.append((x,y,top(x,y)))
                b.append(len(m.v));m.v.append((x,y,bottom(x,y)))
                if j==0 and h==0.:shared=(a[-1],b[-1])
            pp.append(a);qq.append(b)
        T.append(pp);B.append(qq)
    for k in range(len(ys)-1):
        for s in (0,1):
            for j in range(len(frac)-1):
                a,b,c,d=T[k][s][j],T[k][s][j+1],T[k+1][s][j+1],T[k+1][s][j]
                e,f,g,h=B[k][s][j],B[k][s][j+1],B[k+1][s][j+1],B[k+1][s][j]
                if s:
                    m.f.append((a,b,c,d));m.f.append((h,g,f,e))
                else:
                    m.f.append((d,c,b,a));m.f.append((e,f,g,h))
    def perimeter(K):
        return list(reversed(K[0][0]))+K[0][1][1:]+[a[1][-1] for a in K[1:]]+list(reversed(K[-1][1][:-1]))+K[-1][0][1:]+[q[0][-1] for q in K[-2:0:-1]]
    def bore(K):
        return [K[i][0][0] for i in I]+[K[i][1][0] for i in I[-2:0:-1]]
    bottom_loop=perimeter(B);top_loop=perimeter(T)
    P=[];Q=[]
    for v,w in zip(bottom_loop,top_loop):
        x,y,z=m.v[v];h=m.v[w][2]
        # Tiny proud skirt rounds the panel outside, not the work surface.
        scale=math.sqrt((x/34.4)**2+((y+16)/102)**2)
        ex=.53*x/max(9.,34.4*scale)
        ey=.49*(y+16)/max(16.,102*scale)
        P.append((x+ex,y+ey,z+.73));Q.append((x+ex,y+ey,h-.80))
    L=m.loop(P);R=m.loop(Q)
    m.join(bottom_loop,L);m.join(L,R);m.join(R,top_loop)
    A=bore(B);C=bore(T)
    P=[];Q=[]
    for a,c in zip(A,C):
        x,y,z=m.v[a];t=m.v[c][2]
        f=OPEN_R/(OPEN_R+.43)
        P.append((f*x,OPEN_Y+f*(y-OPEN_Y),z+.49))
        Q.append((f*x,OPEN_Y+f*(y-OPEN_Y),t-.63))
    U=m.loop(P);V=m.loop(Q)
    m.join(A,U);m.join(U,V);m.join(V,C)
    return m.put("Paddle | continuous cherry body with 26 milled grooves and peg hole",wood,
                 lambda _,x,y,z,p,me:(.49+x*7.83+z*.79,.51+y*3.9))

def sg(x,p):
    return math.copysign(abs(x)**p,x)

def pad_mesh(x,y,dx,dy):
    return [[(x+dx*a*sg(math.cos(t),.45),y+dy*a*sg(math.sin(t),.45),z) for t in
            (i*math.tau/64 for i in range(64))] for z,a in ((.14,.83),(.37,.94),(1.26,1.),(1.53,.95))]

PAD_POS=((0.,-74.3,8.5,8.3),(-19.5,58.7,9.2,7.05),(19.5,58.7,9.2,7.05))

def product(root,out):
    wood,cork=pbr(root,out);woodwork(wood)
    p=Mesh()
    for x,y,dx,dy in PAD_POS:p.add(pad_mesh(x,y,dx,dy))
    p.put("Pads | three coplanar cork heel rests",cork)

def dumpling(cx,cy,rotation,style,board=False):
    # Soft curled potato pillow. Twelve circumferential flute bands stop at
    # a real concave thumbprint, leaving a visible unpressed interior patch.
    m=Mesh()
    d0=style*.18
    P=[(-13.1-d0,0.,0.)]
    for j in range(1,45):
        u=-math.cos(math.pi*j/45.)
        f=(1-u*u)**.58
        for i in range(112):
            t=math.tau*i/112
            d=(t-1.36+math.pi)%math.tau-math.pi
            bowl=math.exp(-(d/.66)**4-(u/.76)**4)
            rib=(.5+.5*math.cos(12*t+.46*math.sin(math.pi*u)))**2
            wrinkle=.068*math.cos(17*t+1.6*u)+.04*math.sin(9*t-10*u)
            r=(7.93+.18*style+.61*rib*(1-.94*bowl)-4.48*bowl+wrinkle)*f
            P.append(((13.1+d0)*u,r*math.cos(t)+.16*u,r*.86*math.sin(t)+.32*u*u))
    P.append((13.1+d0,0.,0.))
    a=math.radians(rotation)
    W=[(cx+x*math.cos(a)-y*math.sin(a),cy+x*math.sin(a)+y*math.cos(a),z) for x,y,z in P]
    lift=max((top(x,y) if board else 0.)-z for x,y,z in W)+(.089 if board else .065)
    Q=[(x,y,z+lift) for x,y,z in W]
    m.add([Q[:1]]+[Q[1+i*112:1+(i+1)*112] for i in range(44)]+[Q[-1:]])
    return m

def food_plan():
    return ((-8.,-5.,-11.,0,True),(7.,32.8,15.,1,True),
            (54.,9.3,21.,0,False),(58.4,40.4,-21.,1,False),
            (85.4,27.7,51.,1,False),(80.6,63.3,-17.,2,False),(47.,66.4,28.,0,False))

def stage_pose(sc,view):
    if view=="use":
        mat=plain("Temporary uncooked potato gnocchi",(.641,.405,.150),.762)
        n=mat.node_tree.nodes
        l=mat.node_tree.links
        grain=n.new("ShaderNodeTexNoise");grain.inputs["Scale"].default_value=47.
        b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.29;b.inputs["Distance"].default_value=.00009
        l.new(grain.outputs["Fac"],b.inputs["Height"])
        l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
        for j,p in enumerate(food_plan(),1):
            dumpling(*p).put("TMP shaping witness "+str(j),mat)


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
    print("H157 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed cherry and cork 2K maps")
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
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual cherry and cork PBR inputs")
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
    w,ws=surface(part(sc,"Paddle"));p,ps=surface(part(sc,"Pads"))
    check(ws["euler"]==0 and ws["bodies"]==1 and ps["euler"]==6 and ps["bodies"]==3,
          "Single closed wood body with real loop opening plus three independent cork supports")
    d=(0,0,-1);u=(0,0,1)
    v=[]
    for y in G:
        for x in (-19.3,0.,19.3):
            z0=32.-hit(w,x,y,32.,d)
            zl=32.-hit(w,x,y-PITCH/2,32.,d)
            zr=32.-hit(w,x,y+PITCH/2,32.,d)
            h=(zl+zr)*.5-z0
            check(abs(h-DEPTH)<.026,"Both crest and groove exist across the board width")
            zz=32.-hit(w,x,y+TOOL_HALF*.5,32.,d)
            check(abs(zz-(plane(y+TOOL_HALF*.5)-DEPTH*.5))<.02,"True radiused machining band instead of texture")
            v.append(h)
    wall=[]
    for i in range(16):
        t=math.tau*i/16
        c,s=math.cos(t),math.sin(t)
        r=hit(w,0,OPEN_Y,6.,(c,s,0))
        check(abs(r-OPEN_R)<.02,"Actual through bore cylindrical throat")
        check(clear(w,(.91*r*c,OPEN_Y+.91*r*s,28.),d,29.),"Actual top-to-bottom hanging peg clearance")
        wall.append(r)
    contacts=[]
    for x,y,_,_ in PAD_POS:
        g=-3.+hit(p,x,y,-3.,u)
        check(abs(g-.14)<.006,"Three non-slip feet in genuine same support plane")
        contacts.append(g)
    zfar=32.-hit(w,0.,72.,32.,d)
    znear=32.-hit(w,0.,-44.,32.,d)
    check(znear-zfar>5.15 and ws["hi_mm"][0]-ws["lo_mm"][0]>68.,"Original long, useful board ramp")
    return dict(count=N_GROOVES,pitch_mm=PITCH,usable_width_witness_mm=38.6,
           measured_groove_depth_mm=[round(min(v),4),round(max(v),4)],
           peg_hole_min_diameter_mm=round(2*min(wall),4),slope_drop_over_116_mm=round(znear-zfar,5),
           foot_datum_mm=[round(z,4) for z in contacts],paddle=ws,pads=ps)

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h157-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H157 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary mulberry-black countertop",(.087,.064,.070),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.124,-.191,.239),18,.178,.119,(1,.951,.892)),
        ((.153,.093,.194),13.3,.124,.086,(.912,.951,1)),
        ((.097,-.143,.077),2.6,.092,.067,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,-.010,.008))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.001,-.015,.009),(.169,-.035,.201),.246),
        "detail": ((-.001,.011,.014),(.122,-.042,.170),.149),
        "use": ((.023,-.010,.009),(.154,-.039,.207),.263),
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
    with tempfile.TemporaryDirectory(prefix=".h157-render-",dir=out) as tmpdir:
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
    print("H157 PNG SAVED",dest,flush=True)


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


# END H157 RECIPE
