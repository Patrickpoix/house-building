"""H118 - "Harbour Pinch": short shellfish-leg cracking tongs.
Original kitchen utensil for table service: two dedicated blunt-grip
channels for narrow legs and wider shell sections, warm satin metal,
brick matte grip inserts, a lapped eye hinge and champagne-bronze rivet.
No blade, branding, seafood, hands or stage in either editable asset.
Reference of use only: https://www.oxo.com/oxo-gg-seafood-and-nut-cracker.html
and https://us.zyliss.com/products/seafood-cracker . Original construction.
Blender -- build r01; -- audit r01 blend|glb; -- render r01 blend hero|detail.
"""
import argparse
import bisect
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

ASSET="H118"
XJOIN=6.38
EYE=8.10
BORE=3.693
REST=7.6
JAW=[
 (XJOIN,-math.sqrt(EYE*EYE-XJOIN*XJOIN),2*math.sqrt(EYE*EYE-XJOIN*XJOIN)),
 (6.73,-4.16,10.06),(7.25,-3.24,9.64),(8.06,-1.89,9.02),(8.95,.16,7.98),
 (9.95,1.79,6.97),(11.1,2.77,6.20),(13.3,3.40,5.79),(15.8,4.30,5.51),
 (18.4,5.21,5.21),(21.50,5.76,5.0),(24.30,5.93,4.94),(27.40,5.65,4.83),
 (30.30,4.67,4.89),(33.17,3.19,4.94),(35.83,3.27,5.04),(39.21,5.38,5.04),
 (43.46,7.40,5.02),(49.0,8.21,4.99),(54.5,7.85,4.85),(59.0,6.18,4.84),
 (62.8,4.50,4.90),(66.6,3.03,5.01),(71,2.93,5.10),(80,3.70,5.62),
 (95,4.64,5.95),(109,4.81,6.42),(123,4.67,6.82),(136,4.93,7.10),
 (146,5.75,6.71),(151,6.90,6.18),(154,8.00,4.57),(155.1,9.35,2.39)]
FLUTES=[(18.0,.52),(20.42,.59),(22.87,.64),(25.35,.61),(27.8,.54),(30.1,.44),
         (40.0,.61),(43.2,.72),(46.45,.75),(49.68,.75),(52.9,.71),(56.1,.64),
         (59.3,.58),(62.1,.54)]
GRIP=[
 (73.55,6.21,2.83,1.10,11.62),(74.01,6.34,3.09,.64,12.16),
 (75.03,6.51,3.42,.27,12.43),(77.8,6.68,3.78,0,12.68),
 (85,7.31,4.12,0,12.87),(99,7.99,4.32,0,12.93),(113,8.25,4.24,0,12.95),
 (126,8.22,4.30,0,12.95),(138,8.67,4.42,0,12.89),(146,9.26,4.37,0,12.86),
 (151,10.18,4.12,.08,12.75),(154.3,10.97,3.52,.33,12.55),
 (156.23,11.25,2.08,1.36,11.55),(156.66,11.30,.71,2.64,10.45)]
PIN=[(0,0),(4.79,0),(5.51,.16),(5.81,.49),(5.63,.78),(4.84,.94),
     (3.52,.96),(3.52,12.14),(4.91,12.23),(5.67,12.47),(5.83,12.80),
     (5.63,13.10),(5.00,13.19),(0,13.19)]

def check(ok,m):
    if not ok:
        raise RuntimeError(m)

def write_new(p,t):
    with p.open("x",encoding="utf-8",newline="\n") as f:
        f.write(t)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(*rgb,1)
    bs.inputs["Roughness"].default_value=rough
    return m

def finish(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None]
    t=math.tau
    grind=.52*np.sin(t*(1.9*x+180*y))+.27*np.cos(t*(.79*x+258*y))+.19*np.sin(t*(2.0*x+91*y))
    haze=.50*np.cos(t*(4*x+9*y))+.32*np.sin(t*(x*2.2-y*4.1))
    steel=material(out,"H118 champagne brushed steel",np.array((.535,.496,.423),dtype=np.float32)*
                   (1+(.063*haze+.07*grind)[...,None]),.314+.035*haze+.039*grind,
                   .009*(.33*grind+.16*haze),171.)
    steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.79
    dimple=.47*np.cos(t*(167*x+117*y))+.35*np.sin(t*(194*x-157*y))+.14*np.sin(t*(88*x+129*y))
    pits=(.5+.5*np.cos(t*(127*x+207*y)))**10
    nice=material(out,"H118 brick suede-touch grip",np.array((.418,.134,.116),dtype=np.float32)*
                  (1+(.059*dimple+.057*haze-.11*pits)[...,None]),.641+.06*dimple+.029*haze,
                  .018*(.31*dimple-.23*pits),100.)
    bronze=plain("H118 slightly darker rivet bronze",(.395,.276,.16),.345)
    bronze.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.72
    return steel,nice,bronze

def eas(v):
    v=max(0.,min(1.,v))
    return v*v*(3-2*v)

def jaw_xy(x):
    idx=max(0,min(len(JAW)-2,bisect.bisect_right([k[0] for k in JAW],x)-1))
    a,b=JAW[idx:idx+2]
    t=(x-a[0])/(b[0]-a[0])
    # Linear interpolation plus smooth rounded individual ridges.
    yi=(1-t)*a[1]+t*b[1]
    width=(1-t)*a[2]+t*b[2]
    tooth=sum(h*(.5+.5*math.cos(math.pi*(x-u)/.68)) for u,h in FLUTES if abs(x-u)<.68)
    return yi-tooth,yi+width

def station_heights(x,sign):
    q=eas((x-9.15)/11.)
    upper=.98+(12.04-.98)
    l0,h0=(6.48,12.02) if sign>0 else (1.14,6.21)
    return (1-q)*l0+q*1.02,(1-q)*h0+q*upper

def steel_frame(sign):
    a=math.acos(XJOIN/EYE)
    Nc,Na=22,108
    theta=[-a+2*a*i/Nc for i in range(Nc+1)]+[a+(math.tau-2*a)*i/Na for i in range(1,Na)]
    trace=[]
    for i,t in enumerate(theta):
        if i<=Nc:trace.append((XJOIN,XJOIN*math.tan(t)))
        else:trace.append((EYE*math.cos(t),EYE*math.sin(t)))
    lo,hi=station_heights(XJOIN,sign)
    nb=len(trace)
    V=[(x,sign*y,z) for z in (lo,hi) for x,y in trace]+[
         (BORE*math.cos(t),sign*BORE*math.sin(t),z) for z in (lo,hi) for t in theta]
    F=[]
    for i in range(nb):
        j=(i+1)%nb
        F.extend(((i,j,2*nb+j,2*nb+i),(nb+i,3*nb+i,3*nb+j,nb+j),
                  (2*nb+i,2*nb+j,3*nb+j,3*nb+i)))
        if i>=Nc:
            F.append((i,nb+i,nb+j,j))
    l=list(range(Nc+1)); h=[i+nb for i in l]
    eta=[(y-trace[0][1])/(trace[Nc][1]-trace[0][1]) for x,y in trace[:Nc+1]]
    X=[r[0] for r in JAW[1:]]+[a+(155.1-a)*i/400 for a in (XJOIN,) for i in range(1,400)]+[
           x+j*.17 for x,h in FLUTES for j in range(-4,5)]
    xs=[XJOIN]
    for x in sorted(set(X)):
        if x-xs[-1]>.025 and x<155.07:
            xs.append(x)
    xs.append(155.1)
    for x in xs[1:]:
        y0,y1=jaw_xy(x)
        zl,zh=station_heights(x,sign)
        d=eas((x-XJOIN)/6.)
        l1=[];h1=[]
        for f in eta:
            t=min(f,1-f)
            edge=.52*d*(1-eas(t/.142))
            y=y0+(y1-y0)*f
            l1.append(len(V));V.append((x,y*sign,zl+edge))
            h1.append(len(V));V.append((x,y*sign,zh-edge))
        for j in range(Nc):
            F.extend(((l[j],l[j+1],l1[j+1],l1[j]),(h[j],h1[j],h1[j+1],h[j+1])))
        F.extend(((l[0],l1[0],h1[0],h[0]),(l[-1],h[-1],h1[-1],l1[-1])))
        l,h=l1,h1
    for j in range(Nc):
        F.append((l[j],l[j+1],h[j+1],h[j]))
    return V,F

def round_pol(width,height,r):
    out=[]
    for j,(x,y) in enumerate(((width-r,height-r),(-width+r,height-r),(-width+r,-height+r),(width-r,-height+r))):
        for k in range(6):
            t=(j+k/5)*math.pi/2
            out.append((x+r*math.cos(t),y+r*math.sin(t)))
    return out

def grip_form(sign):
    def row(x,y,r,a,b):
        rad=min(1.93,r*.91,(b-a)*.31)
        E=round_pol(r,(b-a)*.5,rad)
        return [(x,(y+w)*sign,.5*(a+b)+z) for w,z in E]
    return ring_mesh([row(*v) for v in GRIP])

def spindle():
    n=144
    return ring_mesh([[(r*math.cos(t),r*math.sin(t),z) for t in (math.tau*i/n for i in range(n))]
                      if r else [(0,0,z)] for r,z in PIN])

def ring_mesh(rows):
    v=[];f=[];bounds=[]
    for row in rows:
        start=len(v)
        v.extend(row)
        bounds.append(list(range(start,len(v))))
    n=max(map(len,bounds))
    for a,b in zip(bounds,bounds[1:]):
        for i in range(n):
            j=(i+1)%n
            if len(a)==1:f.append((a[0],b[j],b[i]))
            elif len(b)==1:f.append((a[i],a[j],b[0]))
            else:f.append((a[i],a[j],b[j],b[i]))
    for ring in (bounds[0][::-1],bounds[-1]):
        if len(ring)>1:f.append(tuple(ring))
    return v,f

def mesh(role,P,F,mat):
    name=ASSET+" "+role
    m=bpy.data.meshes.new(name)
    m.from_pydata([tuple(w*.001 for w in p) for p in P],[],F)
    check(not m.validate(),name+" invalid mesh")
    m.update()
    m.materials.append(mat)
    uv=m.uv_layers.new(name="Longitudinal grip and tool brush")
    for p in m.polygons:
        p.use_smooth=abs(p.normal.z)<.9994
        for i in p.loop_indices:
            x,y,z=m.vertices[m.loops[i].vertex_index].co
            uv.data[i].uv=(.13+x/.188,.5+(y+.23*(z-.006))/.032)
    bm=bmesh.new()
    try:
        bm.from_mesh(m)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m)
    finally:
        bm.free()
    ob=bpy.data.objects.new(name,m)
    bpy.context.scene.collection.objects.link(ob)
    return ob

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
    steel,nice,bronze=finish(root,out)
    for side,sign in (("Upper",1),("Lower",-1)):
        ob=mesh(side+" frame | one-piece steel",*steel_frame(sign),steel)
        grip=mesh(side+" grip | brick overmold",*grip_form(sign),nice)
        grip.parent=ob
        ob.rotation_euler.z=sign*math.radians(REST)
        ob["Manual articulation"]="Local +Z axis at rivet; test 0 through 15 degrees per side."
        ob["Jaws"]="Two radiused non-cutting shell-grip channels; no blade."
    mesh("Pin | bronze hinge rivet",*spindle(),bronze)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H118 built; verify both formats and jaw motion",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K grip and steel PBR maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["materials"])==3 and len(doc["images"])>=5 and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Embedded PBR")
        tex=[m for m in doc["materials"] if "rivet bronze" not in m["name"]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
            for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual GLB PBR")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==5 and all(ob.type=="MESH" for ob in sc.objects),
          "Only independently editable frames, grips and pin")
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
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),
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

def polar(r,t):
    return r*math.cos(t),r*math.sin(t)

def moved(ob,theta):
    angle=math.atan2(ob.matrix_world[1][0],ob.matrix_world[0][0])
    M=Matrix.Rotation(theta-angle,4,"Z")@ob.matrix_world
    W=[M@v.co for v in ob.data.vertices]
    return BVHTree.FromPolygons(W,[tuple(p.vertices) for p in ob.data.polygons],all_triangles=False)

def aperture(tree,x,y):
    _,_,_,d=tree.ray_cast(Vector((x*.001,y*.001,-.003)),Vector((0,0,1)),.022)
    return d is None

def fit(sc):
    roles=("Upper frame","Lower frame","Upper grip","Lower grip","Pin")
    objs={k:part(sc,k) for k in roles}
    G={k:surface(ob) for k,ob in objs.items()}
    m={k:v[1] for k,v in G.items()}
    upper,lower,u_grip,l_grip,pin=[G[k][0] for k in roles]
    check(all(v["bodies"]==1 for v in m.values()),"Must have five discrete closed parts")
    lo=[min(v["lo_mm"][i] for v in m.values()) for i in range(3)]
    hi=[max(v["hi_mm"][i] for v in m.values()) for i in range(3)]
    dims=[b-a for a,b in zip(lo,hi)]
    check(160.5<dims[0]<165. and 63.<dims[1]<72. and 13.17<dims[2]<13.21,
          f"Domestic utensil dimensions {dims}")
    check(abs(lo[2])<.015 and max(abs(m[q]["lo_mm"][2]) for q in ("Upper grip","Lower grip","Pin"))<.016,
          "Both grips and the pin have supporting surfaces")
    for role,sig in (("Upper",1),("Lower",-1)):
        a=objs[role+" frame"]; grip=objs[role+" grip"]
        check(grip.parent==a and abs(math.degrees(math.atan2(a.matrix_world[1][0],a.matrix_world[0][0]))-sig*REST)<.015,
              "Actual hinge origin and editable grip parenting survive reopen")
        check(a.matrix_world.translation.length<.00002,"Turn axis must be the hinge axis")
    R=[i*math.tau/48 for i in range(48)]
    gaps=[]
    for k,z in ((upper,8.3),(lower,3.5)):
        g=[hit(k,0,0,z,(*polar(1,t),0))-hit(pin,0,0,z,(*polar(1,t),0)) for t in R]
        check(.166<min(g) and max(g)<.181,"Open rivet bore with real running clearance")
        gaps.append(g)
    top_lower=6.30-hit(lower,5.1,0,6.30,(0,0,-1))
    bot_upper=6.30+hit(upper,5.1,0,6.30,(0,0,1))
    check(.265<bot_upper-top_lower<.275,"Separate lapped hinge leaves")
    angs=[0.,2.5,5.,7.5,10.,12.5,15.]
    zero={}
    for a in angs:
        t=math.radians(a)
        P=[moved(ob,t if k.startswith("Upper") else -t) for k,ob in objs.items() if k!="Pin"]
        for i,j in ((0,1),(0,3),(1,2),(2,3)):
            check(not P[i].overlap(P[j]),f"Opposing parts interfere at ±{a} degrees")
        for v in P:
            check(not v.overlap(pin),f"Moving part interferes with pin at ±{a} degrees")
        if a==0:
            zero["upper"],zero["lower"]=P[:2]
    up,down=zero["upper"],zero["lower"]
    seat=[]
    for x,r in ((22.5,4.34),(49.1,6.48)):
        throat=hit(up,x,0,6.40,(0,1,0))+hit(down,x,0,6.40,(0,-1,0))
        for b in (0.,.27,.52,.76,.98):
            for t in R:
                q,w=polar(b*r,t)
                check(aperture(up,x+q,w) and aperture(down,x+q,w),"The blunt circular shell gauge must fit into its pocket")
        seat.append(dict(position_mm=x,measured_closed_opening_mm=round(throat,4),
                         accommodated_round_gauge_diameter_mm=round(2*r,3)))
    check(seat[0]["measured_closed_opening_mm"]>10.3 and seat[1]["measured_closed_opening_mm"]>14.1,
          "Two genuinely different closed-position pockets")
    depths=[]
    for x,h in FLUTES:
        aa=hit(up,x-.75,0,6.5,(0,1,0))
        bb=hit(up,x+.75,0,6.5,(0,1,0))
        low=hit(up,x,0,6.5,(0,1,0))
        dep=.5*(aa+bb)-low
        check(max(.28,h-.19)<dep<h+.20,"Blunt rounded grip relief is actual geometry")
        depths.append(dep)
    return dict(dimensions_mm=[round(v,3) for v in dims],meshes=m,closed_jaw_channels=seat,
                opposed_angular_halfposes_degrees=angs,rivet_radial_running_gap_mm=[
                round(min(min(g) for g in gaps),4),round(max(max(g) for g in gaps),4)],
                lapped_hinge_plane_gap_mm=round(bot_upper-top_lower,4),
                measured_blunt_ridges_per_jaw=len(depths),
                measured_ridge_depth_range_mm=[round(min(depths),4),round(max(depths),4)],
                limitations="Static hand utensil geometry and rigid pose checks; not a crush-strength or food-contact qualification.")

def audit(out,mode,record=True):
    sc=load(out,mode)
    qa={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h118-fit-{mode}.json",json.dumps(qa,indent=2)+"\n")
    print("H118 QA",json.dumps(qa),flush=True)
    return sc,qa

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    if view=="detail":
        for key,sg in (("Upper frame",1.),("Lower frame",-1.)):
            part(scene,key).rotation_euler.z+=math.radians(sg*(13.5-REST))
        bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.000075))
    bpy.context.object.data.materials.append(plain("Temporary dusty marine clay",(.162,.204,.219),.86))
    world=bpy.data.worlds.new("Temporary diffuse studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.488,.495,.512,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.24
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.065,-.164,.205),20,.25,.14,(1,.944,.848)),
        ((.167,.156,.169),15,.18,.11,(.892,.952,1)),
        ((.175,-.116,.092),6,.12,.089,(1,.963,.904))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx
        ob.data.size_y=sy
        ob.data.color=tint
        ob.rotation_euler=(Vector((.054,0,.006))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.073,-.002,.006),(.108,-.217,.166),.197),
        "detail": ((.028,0,.006),(.013,-.151,.139),.097),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    camera.rotation_euler=(aim-camera.location).to_track_quat("-Z","Y").to_euler()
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
    scene.view_settings.exposure=-.93
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h118-render-",dir=out) as tmpdir:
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
    print("H118 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail"),nargs="?",default="hero")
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
