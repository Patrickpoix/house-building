"""H017 • Sere, original surface-mounted scissor-arm door closer.

First-party configuration references:
https://www.dormakaba.com/gb-en/offering/products/door-hardware/door-closers/ts-83--do_329
https://asia.allegion.com/en/products/all/lcn-4040xp-series-door-closers.html

A separate cabinet and spindle, two arms, three physical pivot assemblies,
and fixed frame shoe. Sampled rigid linkage only; no hydraulics, return force,
rate, anti-pinch, fire or installation compliance is claimed.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,mat,solid
from h002_boot_jack import blank,close,flat,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle,punch,upright
from h005_raincoat_valet import sweep

ID="H017"
REFS=("https://www.dormakaba.com/gb-en/offering/products/door-hardware/door-closers/ts-83--do_329",
      "https://asia.allegion.com/en/products/all/lcn-4040xp-series-door-closers.html")
HINGE=(-225.,-17.)
BASE=(-84.,38.)
SHOE=(48.,15.)
L1=143.
L2=155.
BODYSHELL="Removable_shell"
PLATE="Slotted_cast_mount_plate"
ZMAIN=(59.4,67.2)
ZLINK=(68.15,75.25)
BODY_PARTS=("Slotted_cast_mount_plate", "Cast_closer_working_body", "Removable_shell",
            "Right_removable_adjuster_end_cap", "Recessed_end_service_plug_1", "Recessed_end_service_plug_2",
            "Door_plate_screw_1", "Door_plate_screw_2", "Door_plate_screw_3",
            "Door_plate_screw_4", "Thin_lower_shell_closure_seam", "Upper_pin_cast_boss",
            "Lower_pin_cast_boss", "Long_spindle_shaft", "Spindle_top_thrust_washer")
MAIN_PARTS=("Spline_top_retaining_bolt", "Swaged_main_arm", "Knuckle_lower_washer",
            "Knuckle_inter_arm_spacer", "Full_depth_knuckle_pin", "Knuckle_top_head")
LINK_PARTS=("Swaged_secondary_arm", "Elbow_link_bush", "Shoe_link_bush")
EXPECTED=31

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","installed","open"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def r2(p,h,a):
    k=math.radians(a);c,s=math.cos(k),math.sin(k);x=p[0]-h[0];y=p[1]-h[1]
    return (h[0]+c*x-s*y,h[1]+s*x+c*y)

def angle(P,Q):return math.atan2(Q[1]-P[1],Q[0]-P[0])

def solve(a):
    A=r2(BASE,HINGE,a);B=SHOE
    dx,dy=B[0]-A[0],B[1]-A[1];d=math.hypot(dx,dy)
    if not abs(L1-L2)<d<L1+L2:raise ValueError("closed linkage outside sampled reach")
    t=(L1*L1-L2*L2+d*d)/(2.*d)
    h=math.sqrt(L1*L1-t*t);u,v=dx/d,dy/d
    P=(A[0]+t*u-h*v,A[1]+t*v+h*u)
    return A,P,B

def part(c,n,vfu,m,ed=0.):
    o=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(o,ed,.50)
    return o

def xz(c,n,xz,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(xz,flat(-y1),flat(-y0))),m,ed)

def yz(c,n,yz,x0,x1,m,ed=0.):
    v,f,u=blank(yz,flat(x0),flat(x1))
    return part(c,n,([(d,y,z) for y,z,d in v],f,u),m,ed)

def cyl(c,n,xy,d,z0,z1,m,ed=0.,steps=56):
    out=part(c,n,blank(circle(*xy,d,steps),flat(z0),flat(z1)),m,ed)
    for p in out.data.polygons:p.use_smooth=len(p.vertices)==4
    return out

def collar(c,n,xy,r,b,z0,z1,m,ed=.31):
    o=part(c,n,annulus(*xy,r,b,z0,z1,56),m,ed)
    for f in o.data.polygons:f.use_smooth=True
    return o

def facebody(c,n,segments,m):
    all=[]
    for y,x0,x1,z0,z1,r in segments:
        all.append([(x,y,z) for x,z in rounded(x0,x1,z0,z1,r)])
    return sweep(n,all,c,m,False)

def hood_shell(c,n,sections,m):
    """Separate thin skin with a genuine open rear and closed domed nose."""
    nxy=36
    v=[];f=[]
    for inside in (False,True):
        for j,(y,x0,x1,z0,z1,r) in enumerate(sections):
            t=1.4 if inside else 0.
            dy=-.18*j if inside else 0.
            if inside and j==len(sections)-1:dy=-1.4
            v.extend((x,y+dy,z) for x,z in rounded(x0+t,x1-t,z0+t,z1-t,r-t))
    k=len(sections)*nxy
    for base in (0,k):
        for j in range(len(sections)-1):
            for i in range(nxy):
                b=base+j*nxy;q=(i+1)%nxy
                f.append((b+i,b+q,b+q+nxy,b+i+nxy))
        f.append(tuple(base+(len(sections)-1)*nxy+i for i in range(nxy)))
    for i in range(nxy):
        j=(i+1)%nxy;f.append((i,j,j+k,i+k))
    u=[[(.5+v[i][0]/320.,.11+v[i][1]/140.+v[i][2]/160.) for i in face] for face in f]
    return part(c,n,(v,f,u),m)

def bent_outline(L,width,ring,arch):
    p=[]
    # Collar-matched formed ends and gently deflected waist.
    for j in range(19):
        a=math.pi/2.+math.pi*j/18.
        p.append((ring*math.cos(a),ring*math.sin(a)))
    for i in range(1,13):
        t=i/13.
        p.append((L*t,arch*math.sin(math.pi*t)**1.46-(ring*(1-t)+width*t)))
    for j in range(19):
        a=-math.pi/2.+math.pi*j/18.
        p.append((L+width*math.cos(a),width*math.sin(a)))
    for i in range(12,0,-1):
        t=i/13.
        p.append((L*t,arch*math.sin(math.pi*t)**1.46+(ring*(1-t)+width*t)))
    return p

def arm(c,n,A,B,z,th,r0,r1,arch,matl,bores=(6.85,5.52)):
    t=angle(A,B);co,si=math.cos(t),math.sin(t)
    out=[]
    for x,y in bent_outline(math.dist(A,B),r1,r0,arch):
        out.append((A[0]+co*x-si*y,A[1]+si*x+co*y))
    o=part(c,n,blank(out,flat(z),flat(z+th)),matl,.61)
    for xy,rd in zip((A,B),bores):
        cut=cyl(c,"Temporary_pivot_bore",xy,rd,z-3.,z+th+3.,matl)
        punch(o,cut)
    return o

def plate_with_cutout(c,n,outline,d0,d1,m,sites,rad=2.4):
    ob=xz(c,n,outline,d0,d1,m,.61)
    for x,z in sites:
        q=xz(c,"Temporary_fastener_recess",rounded(x-rad,x+rad,z-1.87,z+1.87,1.48),d0-1.7,d1+1.7,m)
        punch(ob,q)
    return ob

def make_head(c,n,x,z,y0,y1,m):
    ob=xz(c,n,circle(x,z,2.9,44),y0,y1,m,.28)
    cut=xz(c,"Temporary_screw_drive",rounded(x-1.8,x+1.8,z-.39,z+.39,.26),
           y1-.58,y1+.71,m)
    punch(ob,cut)
    return ob

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H017 Sere • hinged-arm door closer",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original door-face closer, fixed frame shoe, two jointed arms. Geometry only, no force, hydraulic, speed, fire or mounting claim."
    body=collection("01 Door-mounted closer case and spindle",c)
    main=collection("02 Driven broad blade and knuckle pin",c)
    link=collection("03 Return link and yoke rings",c)
    shoe=collection("04 Fixed frame shoe and support pins",c)
    putty,_=mat("Champagne putty • fine enamelled closer shell",.415,(.388,.335,.263),.26)
    graphite,_=mat("Dusty graphite • cast internal case and adjusters",.462,(.136,.123,.106),.44)
    bron,_=mat("Antique sand bronze • satin stamped steel arms",.398,(.405,.302,.186),.56)
    steel,_=mat("Quiet nickel • shoulder bolts and screw caps",.342,(.413,.406,.378),.71)
    polymer,_=mat("Smoked almond • isolating nylon",.650,(.141,.102,.075))
    A,K,B=solve(0.)
    plate_with_cutout(body,PLATE,rounded(-146.,146.,3.,54.,6.75),-1.2,2.6,graphite,
                      ((-137.,16.),(-137.,42.),(137.,16.),(137.,42.)),3.25)
    facebody(body,"Cast_closer_working_body",[(1.,-121.,128.,6.,51.,8.1),
             (4.,-124.,129.,6.,52.,8.5),(34.,-124.,129.,6.,52.,8.5),
             (47.,-124.,129.,8.,50.,8.2)],graphite)
    hood_shell(body,BODYSHELL,[(6.3,-130.,134.,3.85,54.3,7.3),(8.1,-135.,139.,3.2,55.2,8.8),
             (39.8,-135.,139.,3.2,55.2,8.8),(48.8,-133.,137.,4.8,53.5,9.3),
             (52.7,-130.4,134.6,7.6,50.7,10.3),(55.,-126.,131.,11.,47.5,9.5)],putty)
    # Warm recessed end cap edge and plugged adjustments. No safety-control simulation.
    yz(body,"Right_removable_adjuster_end_cap",[(8.,11.3),(8.,45.4),(39.,45.4),(44.,41.),
       (44.,17.),(40.,11.3)],138.2,142.2,graphite,.81)
    for k,(y,z) in enumerate(((18.,24.),(32.,33.)),1):
        v,f,u=blank(circle(y,z,4.05,52),flat(141.7),flat(143.2))
        ob=part(body,"Recessed_end_service_plug_"+str(k),([(w,a,b) for a,b,w in v],f,u),steel,.23)
        v,f,u=blank(rounded(y-1.9,y+1.9,z-.48,z+.48,.40),flat(142.62),flat(144.5))
        cut=part(body,"Temporary_end_plug_drive",([(w,a,b) for a,b,w in v],f,u),steel)
        punch(ob,cut)
    for i,(x,z) in enumerate(((-137.,16.),(-137.,42.),(137.,16.),(137.,42.)),1):
        make_head(body,"Door_plate_screw_"+str(i),x,z,2.28,4.28,steel)
    coat_rect(body,"Thin_lower_shell_closure_seam",-120.,126.,54.3,55.25,13.2,14.04,polymer,r=.29,ed=.11)
    collar(body,"Upper_pin_cast_boss",A,14.8,8.4,53.6,58.6,graphite,.48)
    collar(body,"Lower_pin_cast_boss",A,13.4,7.8,.88,4.3,graphite,.46)
    cyl(body,"Long_spindle_shaft",A,6.70,.57,74.7,steel,.41)
    collar(body,"Spindle_top_thrust_washer",A,11.5,6.92,57.9,59.45,polymer,.19)
    cyl(main,"Spline_top_retaining_bolt",A,6.53,66.0,72.8,steel,.32,12)
    arm(main,"Swaged_main_arm",A,K,ZMAIN[0],ZMAIN[1]-ZMAIN[0],14.,12.,3.2,bron)
    collar(main,"Knuckle_lower_washer",K,11.,5.48,56.9,59.52,graphite,.26)
    collar(main,"Knuckle_inter_arm_spacer",K,9.3,5.53,67.12,68.25,polymer,.18)
    cyl(main,"Full_depth_knuckle_pin",K,5.34,55.3,78.7,steel,.20)
    cyl(main,"Knuckle_top_head",K,7.9,76.0,80.4,steel,.34)
    arm(link,"Swaged_secondary_arm",K,B,ZLINK[0],ZLINK[1]-ZLINK[0],12.1,11.2,-3.6,bron,(9.02,8.38))
    collar(link,"Elbow_link_bush",K,9.0,5.45,68.1,75.42,graphite,.25)
    collar(link,"Shoe_link_bush",B,8.35,5.41,68.1,75.42,graphite,.25)
    coords=((SHOE[0]-26,78.5),(SHOE[0]+26,78.5))
    plate_with_cutout(shoe,"Frame_shoe_slotted_face",rounded(B[0]-35.,B[0]+35.,62.,89.1,5.1),
                      -.65,3.92,bron,coords)
    for s,n in ((-1.,"L"),(1.,"R")):
        make_head(shoe,n+"_fixed_shoe_screw",B[0]+s*26.,78.5,3.7,5.83,steel)
    for z,n in ((62.2,"lower"),(76.3,"upper")):
        coat_rect(shoe,"Shoe_yoke_"+n+"_clevis",B[0]-12.3,B[0]+12.3,-.42,26.6,z,z+3.8,
                  bron,r=3.8,ed=.62)
    cyl(shoe,"Frame_shoe_through_pin",B,5.11,60.8,82.4,steel,.32)
    cyl(shoe,"Frame_shoe_top_nut",B,6.5,80.1,84.1,steel,.30,12)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def move(A,B,theta):
    p=Vector((*A,0.))*.001;q=Vector((*B,0.))*.001
    return Matrix.Translation(q)@Matrix.Rotation(theta,4,"Z")@Matrix.Translation(-p)

def pose(c):
    orig,k0,s0=solve(0.);A,K,S=solve(c)
    data=((BODY_PARTS,move(HINGE,HINGE,math.radians(c))),
          (MAIN_PARTS,move(orig,A,angle(A,K)-angle(orig,k0))),
          (LINK_PARTS,move(k0,K,angle(K,S)-angle(k0,s0))))
    for names,m in data:
        for n in names:
            o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def bound(o,i,fn):
    return 1000.*fn((o.matrix_world@v.co)[i] for v in o.data.vertices)

def top(o,xy):
    return ray(o,(*xy,93.),(0,0,-1)).z

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} meshes; got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            vol=bm.calc_volume(signed=True)
            if op or not o.data.uv_layers or vol<=0 or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={op}, volume={vol}")
            rows.append((n,raw,op,round(vol,11)))
        finally:bm.free()
    close(bound(obs[BODYSHELL],1,max),55.,.11,"low-domed shell front datum")
    close(ray(obs[BODYSHELL],(0,3.,31.),(0,1,0)).y,53.6,.14,"genuine open-backed casing cavity")
    close(bound(obs["Knuckle_top_head"],2,max),80.4,.12,"accessible knuckle retainer")
    pose_parts=BODY_PARTS+MAIN_PARTS+LINK_PARTS
    orig={n:obs[n].matrix_world.copy() for n in pose_parts}
    checks=[]
    try:
        for a in (0.,22.,43.,57.):
            for n,m in orig.items():obs[n].matrix_world=m
            pose(a)
            A,K,B=solve(a)
            close(math.dist(A,K),L1,.01,"driven arm invariant pin spacing")
            close(math.dist(K,B),L2,.01,"return arm invariant pin spacing")
            for n,xy,z in (("Long_spindle_shaft",A,74.7),("Knuckle_top_head",K,80.4),
                           ("Frame_shoe_top_nut",B,84.1)):
                close(top(obs[n],xy),z,.08,"coaxial hinge pin sample")
            checks.append({"door_degrees":a,"elbow_mm":[round(x,2) for x in K]})
    finally:
        for n,m in orig.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    bounds=[[min(bound(o,i,min) for o in obs.values()) for i in range(3)],
            [max(bound(o,i,max) for o in obs.values()) for i in range(3)]]
    return {"format":label,"passed":True,"parts":rows,"independent_meshes":len(rows),
            "bounds_mm":bounds,"linkages_checked":checks,
            "scope":"Rigid poses only. No valve function, force, fire, door rating or mechanical certification."}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("materials",[]))!=5:
            raise ValueError("discrete PBR meshes expected")
        if any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("UV unavailable")
        d["glb_pbr_materials"]=len(q["materials"])
    print("H017 QA "+json.dumps(d),flush=True)

def stage(sc,a):
    p=collection("Photo only • plain timber jamb and sectional door leaf",sc.collection)
    oak,b=mat("Photo only • muted taupe timber grain",.635,(.316,.241,.161))
    nt=oak.node_tree;N=nt.nodes;L=nt.links
    t=N.new("ShaderNodeTexCoord"); mul=N.new("ShaderNodeVectorMath");mul.operation="MULTIPLY"
    mul.inputs[1].default_value=(5.,73.,97.);L.new(t.outputs["Generated"],mul.inputs[0])
    noise=N.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=4.8
    noise.inputs["Detail"].default_value=2.2;L.new(mul.outputs[0],noise.inputs["Vector"])
    ramp=N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position=.15;ramp.color_ramp.elements[0].color=(.200,.140,.088,1.)
    ramp.color_ramp.elements[1].position=.89;ramp.color_ramp.elements[1].color=(.380,.288,.203,1.)
    L.new(noise.outputs["Fac"],ramp.inputs[0]);L.new(ramp.outputs[0],b.inputs["Base Color"])
    frame,_=mat("Photo only • neutral putty door head",.66,(.287,.255,.232))
    coat_rect(p,"Photo stationary header",-236.,371.,-52.,-.70,57.6,139.,frame,r=3.5,ed=1.38)
    leaf=coat_rect(p,"Photo hinged crop of door leaf",-221.5,350.,-40.8,-1.32,-104.1,54.4,oak,
                   r=3.8,ed=1.1)
    leaf.matrix_world=move(HINGE,HINGE,math.radians(a))@leaf.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view in ("installed","open"):
        d=57. if a.view=="open" else 0.
        pose(d);stage(sc,d)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pr=bpy.context.preferences.addons["cycles"].preferences;pr.compute_device_type="OPTIX";pr.refresh_devices()
        if not any(d.type=="OPTIX" for d in pr.devices):raise RuntimeError("OptiX unavailable")
        for d in pr.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.76);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.23
    z=-.111 if a.view in ("installed","open") else .000045
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,z))
    m,_=mat("Photo only • concrete near-gray",.83,(.31,.286,.252))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • diffuse window");sc.world.use_nodes=True
    r=sc.world.node_tree.nodes["Background"];r.inputs["Color"].default_value=(.461,.511,.551,1.)
    r.inputs["Strength"].default_value=.43
    for pos,power,sz,col in (((-.37,.49,.56),58.,.55,(1.,.947,.879)),
                              ((.37,-.285,.491),47.,.41,(1.,.974,.925)),
                              ((.378,.441,.268),31.,.32,(.900,.938,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0,.048,.045))
    if a.view=="hero":pos,focus,scale=(.331,.522,.484),(0,.060,.036),.397
    elif a.view=="installed":pos,focus,scale=(.467,.663,.635),(-.031,.035,.043),.504
    elif a.view=="open":pos,focus,scale=(.218,.521,.664),(-.090,.081,.051),.462
    else:pos,focus,scale=(.241,.349,.336),(-.017,.108,.059),.202
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
