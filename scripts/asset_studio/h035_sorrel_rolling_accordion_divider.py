"""H035 • Sorrel, original four-leaf rolling accordion divider.

First-party configuration references, not copied forms or hinge design:
https://www.hermanmiller.com/products/accessories/decor/eames-molded-plywood-folding-screen/
https://www.versare.com/quick-wall-folding-portable-partition/

Warm wood frames, tightly woven inset faces, seven casters and offset
interleaved pivot leaves. Pure scale model, with sampled hinge poses only:
no strength, obstruction, anti-pinch or balance certification.
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,finish_edges,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,material_beech,ray,rounded
from h003_mailbox import coat_rect
from h004_house_number import annulus,circle,upright
from h009_city_stroller import cyl_x,tire

ID="H035"
REFS=("https://www.hermanmiller.com/products/accessories/decor/eames-molded-plywood-folding-screen/",
      "https://www.versare.com/quick-wall-folding-portable-partition/")
P=459.
MAIN=(13.,-17.,15.,-12.)
FOLD=(-56.,58.,-58.,57.)
WIDE=(9.,-10.,9.,-8.)
HITS=(246.,841.,1436.)
MARGIN=21.9
EXPECTED=133

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"]);p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path);p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","folded","extended"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN; size 320–3000; samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("expected project checkout")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must remain in local asset folder")
    return a

def part(c,n,vfu,m,ed=0.):
    ob=solid(n,*vfu,m,c,(0.,0.))
    if ed:finish_edges(ob,ed,.48)
    return ob

def front(c,n,p,y0,y1,m,ed=0.):
    return part(c,n,upright(blank(p,flat(-y1),flat(-y0))),m,ed)

def textile(out):
    n=2048;q=np.arange(n,dtype=np.float32)/n
    x,y=q[None,:],q[:,None];rng=np.random.default_rng(350115)
    a=lattice(rng,92,n);b=lattice(rng,191,n)
    u=(.5+.5*np.cos(math.tau*(158*x+.22*np.sin(math.tau*111*y))))**3
    v=(.5+.5*np.cos(math.tau*(198*y+.18*np.sin(math.tau*97*x))))**4
    cross=.5+.5*np.cos(math.tau*(79*x+99*y))
    h=.49*u*(.64+.30*cross)+.41*v*(.59+.38*(1.-cross))+.07*a+.03*b
    rye=np.array((.574,.349,.279),dtype=np.float32)
    rib=.023*np.sin(math.tau*(4*x))+.023*np.sin(6.*math.tau*y)
    albedo=rye*(1.+(.048*a+.037*b+.107*(h-.345)+rib)[...,None])
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.58
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.58
    r=np.sqrt(1.+dx*dx+dy*dy)
    norm=np.stack((.5-.5*dx/r,.5+.5*dy/r,.5+.5/r),axis=-1)
    rough=.735+.039*a+.057*(h-.340)
    m,bs=mat("Smoked sorrel • taut open linen weave",.747,(.304,.148,.099))
    bs.inputs["Sheen Weight"].default_value=.161
    nt=m.node_tree;pack={}
    with tempfile.TemporaryDirectory(prefix="_h035",dir=out) as tmp:
        for label,data in (("BaseColor",albedo),("Roughness",np.broadcast_to(rough[...,None],norm.shape)),("Normal",norm)):
            p=Path(tmp)/("H035 linen "+label+".png");png(p,data)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H035 Linen "+label
            if label!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            node=nt.nodes.new("ShaderNodeTexImage");node.image=im;pack[label]=node
    sep=nt.nodes.new("ShaderNodeSeparateColor")
    nn=nt.nodes.new("ShaderNodeNormalMap");nn.uv_map="UVMap";nn.inputs["Strength"].default_value=.66
    nt.links.new(pack["BaseColor"].outputs["Color"],bs.inputs["Base Color"])
    nt.links.new(pack["Roughness"].outputs["Color"],sep.inputs[0]);nt.links.new(sep.outputs["Green"],bs.inputs["Roughness"])
    nt.links.new(pack["Normal"].outputs["Color"],nn.inputs["Color"]);nt.links.new(nn.outputs[0],bs.inputs["Normal"])
    return m

def arch(x,z):
    top=max(0.,(z-138.)/1515.)
    return z+27.*(1.-((2.*x-P)/(P-40.0))**2)*top**3

def arch_frame(c,n,m):
    conf=[(MARGIN,P-MARGIN,103.,1632.,13.3,-12.0),(MARGIN,P-MARGIN,103.,1632.,13.3,12.0),
          (44.1,P-44.1,126.6,1608.2,10.3,12.0),(44.1,P-44.1,126.6,1608.2,10.3,-12.0)]
    v=[];f=[];u=[];N=36
    for a,b,z0,z1,r,y in conf:v.extend((x,y,arch(x,z)) for x,z in rounded(a,b,z0,z1,r))
    for i in range(len(conf)):
        j=(i+1)%len(conf)
        for k in range(N):
            h=(k+1)%N
            pp=(i*N+k,i*N+h,j*N+h,j*N+k)
            f.append(pp);u.append([((v[t][0]/443.+v[t][1]/270.) if k//9 in (1,3) else v[t][2]/1640.,
                                     v[t][2]/486. if k//9 in (1,3) else v[t][0]/487.) for t in pp])
    return part(c,n,(v,f,u),m,.83)

def linen(c,n,m):
    a=35;b=62;k=a*b
    v=[];f=[];u=[]
    for side in (-1.,1.):
        for j in range(b):
            s=j/(b-1);z=123.7+s*(1610.45-123.7)
            for i in range(a):
                h=i/(a-1);x=42.1+h*(P-84.2)
                sag=2.07*math.sin(math.pi*h)*math.sin(math.pi*s)**1.23
                surface=3.9+sag+.56*math.sin(math.tau*(2.7*h+.15*s))*math.cos(math.pi*(s-.25))
                v.append((x,side*surface,arch(x,z)))
    for p in (0,k):
        for j in range(b-1):
            for i in range(a-1):
                l=p+j*a+i;f.append((l,l+1,l+1+a,l+a))
    for d in (0,b-1):
        for i in range(a-1):
            p=d*a+i;f.append((p,p+1,p+1+k,p+k))
    for i in (0,a-1):
        for j in range(b-1):
            p=j*a+i;f.append((p,p+a,p+a+k,p+k))
    u=[[(v[i][0]/331.,v[i][2]/593.) for i in l] for l in f]
    o=part(c,n,(v,f,u),m)
    for p in o.data.polygons:p.use_smooth=p.index<2*(a-1)*(b-1)
    return o

def pivot_ring(c,n,x,z0,z1,m):
    return part(c,n,annulus(x,0.,6.12,2.98,z0,z1,52),m,.34)

def hinge(c,s,side,e,z,m,steel):
    # One panel owns the pin and higher segment; the other owns the lower hinge segment.
    s0,s1=sorted((e+side*.2,e+side*38.4))
    if side==-1.:
        coat_rect(c,s+"_upper_hinge_leaf",s0,s1,-5.75,5.75,z+.56,z+11.6,m,r=3.8,ed=.48)
        pivot_ring(c,s+"_actual_upper_hinge_bush",e,z+.35,z+12.0,steel)
        ob=part(c,s+"_through_pivot_pin",blank(circle(e,0.,2.74,56),flat(z-12.5),flat(z+13.3)),steel,.30)
    else:
        coat_rect(c,s+"_lower_hinge_leaf",s0,s1,-5.75,5.75,z-11.71,z-.51,m,r=3.8,ed=.48)
        pivot_ring(c,s+"_actual_lower_hinge_bush",e,z-11.85,z-.365,steel)

def caster(c,n,x,y,r,seal,steel,m):
    tire(c,n+"_tyre",x,y,r,r,17.5,seal)
    cyl_x(c,n+"_sidecap_left",x-9.33,x-8.16,y,r,10.3,steel,.27)
    cyl_x(c,n+"_sidecap_right",x+8.16,x+9.33,y,r,10.3,steel,.27)
    cyl_x(c,n+"_axle",x-10.24,x+10.24,y,r,4.58,m,.35)
    for q,side in ((-1.,"L"),(1.,"R")):
        xx=x+q*13.46
        coat_rect(c,n+"_fork_"+side,xx-2.65,xx+2.65,y-8.4,y+8.6,r-4.2,57.12,m,r=2.10,ed=.48)
    coat_rect(c,n+"_fork_crown",x-15.98,x+15.98,y-8.1,y+8.1,53.2,58.2,m,r=3.51,ed=.63)
    ob=part(c,n+"_swivel_top_bearing",annulus(x,y,10.8,5.18,57.4,65.,56),steel,.36)
    coat_rect(c,n+"_decorative_foot_release",x-6.8,x+6.8,y-19.8,y-3.4,48.3,53.4,m,r=3.01,ed=.56)

def arrangement(angles):
    q=[(0.,0.)]
    for ang in angles:
        a=math.radians(ang);x,y=q[-1]
        q.append((x+P*math.cos(a),y+P*math.sin(a)))
    mx=(q[0][0]+q[-1][0])*.5
    my=(min(y for x,y in q)+max(y for x,y in q))*.5
    return [(x-mx,y-my,ang) for (x,y),ang in zip(q,angles)]

def pt(a,xyz):
    x,y,z=xyz;a0,b0,aa=a
    t=math.radians(aa);co,si=math.cos(t),math.sin(t)
    return (a0+x*co-y*si,b0+x*si+y*co,z)

def posemat(a):
    x,y,d=a
    return Matrix.Translation(Vector((x,y,0.))*.001)@Matrix.Rotation(math.radians(d),4,"Z")

def apply_setup(sc,angles):
    q=arrangement(angles);old=arrangement(MAIN)
    for i,v in enumerate(q,1):
        m=posemat(v)@posemat(old[i-1]).inverted()
        for o in sc.objects:
            if o.name.startswith(f"P{i}_"):o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def build(cfg):
    cfg.asset.mkdir(parents=True,exist_ok=True);ig=cfg.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    cfg.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H035 Sorrel • four folding room-divider leaves",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original indoor screen on wheels, rigid frame and cloth parts, illustrative accordion poses; no actual anti-tip, migration, acoustic or pinch protection."
    m=material_beech(cfg.out);m.name="Honey wood • long grain interior frames"
    for x in bpy.data.images:
        if x.name.startswith("H002 Beech "):x.name=x.name.replace("H002 Beech ","H035 Ash ")
    cloth=textile(cfg.out)
    bron,_=mat("Dark cinnamon • warm painted feet and hinge leaves",.471,(.182,.129,.087),.47)
    steel,_=mat("Champagne brown • subdued hinge pin surfaces",.397,(.379,.291,.187),.62)
    seal,_=mat("Matte charcoal • quiet caster running compound",.711,(.086,.069,.055))
    er,_=mat("Russet taupe • twin upholstery bead edge",.683,(.279,.161,.106))
    for i in range(4):
        s=f"P{i+1}_";q=collection(s+"Complete independent leaf",c)
        arch_frame(q,s+"Rounded_oak_shallow_perimeter",m)
        linen(q,s+"Closed_tensioned_linen_diaphragm",cloth)
        front(q,s+"Lower_ribbon_strap_a",rounded(48.,P-48.,389.,410.3,8.1),-7.3,-4.14,er,.28)
        front(q,s+"Lower_ribbon_strap_b",rounded(48.,P-48.,423.3,430.05,2.8),-7.1,-4.12,er,.28)
        coat_rect(q,s+"Footed_lower_rail",-8.0 if i>0 else 36.,P-39 if i<3 else P-36.,
                  -13.2,13.2,68.1,109.3,bron,r=6.11,ed=.91)
        if i in (0,3):
            x=87. if i==0 else P-87.
            coat_rect(q,s+"Wide_end_caster_outrigger",x-23.25,x+23.25,-110.2,110.2,64.55,78.2,
                      bron,r=10.4,ed=1.39)
            for y,n in ((-98.2,"Forward"),(98.2,"Rear")):caster(q,s+n,x,y,23.,seal,steel,bron)
        if i>0:
            coat_rect(q,s+"Under_joint_central_caster_bracket",-14.5,41.81,-12.5,12.5,62.5,78.7,
                      bron,r=5.1,ed=.69)
            caster(q,s+"Joint",4.2,0.,23.,seal,steel,bron)
        for n,z in enumerate(HITS,1):
            if i>0:hinge(q,s+"Begin_"+str(n),1.,0.,z,bron,steel)
            if i<3:hinge(q,s+"End_"+str(n),-1.,P,z,bron,steel)
        h=posemat(arrangement(MAIN)[i])
        for o in q.objects:o.matrix_world=h@o.matrix_world
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(cfg.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(cfg.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def points_of(a):
    return [pt(a,(x,y,0.)) for x,y in ((MARGIN,-12.0),(P-MARGIN,-12.0),(P-MARGIN,12.),(MARGIN,12.))]

def margin(a,b):
    p=points_of(a);q=points_of(b)
    gaps=[]
    for _,_,t in (a,b):
        f=math.radians(t)
        for dx,dy in ((math.cos(f),math.sin(f)),(-math.sin(f),math.cos(f))):
            w=[x*dx+y*dy for x,y,z in p];v=[x*dx+y*dy for x,y,z in q]
            gaps.append(max(min(w)-max(v),min(v)-max(w)))
    return max(gaps)

def caster_rows():
    for i in range(4):
        if i in (0,3):
            x=87. if i==0 else P-87.
            for y,s in ((-98.2,"Forward"),(98.2,"Rear")):
                yield i,f"P{i+1}_{s}_tyre",x,y
        if i>0:yield i,f"P{i+1}_Joint_tyre",4.2,0.

def verify(label):
    sc=bpy.context.scene;obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in sc.objects):
        raise ValueError(f"{len(obs)} parts, expected {EXPECTED}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            bad=sum(not e.is_manifold for e in bm.edges);v=bm.calc_volume(signed=True)
            if bad or v<=0 or not o.data.uv_layers or any(f.calc_area()<1.e-14 for f in bm.faces):
                raise ValueError(f"{n}: open={bad}; volume={v}")
            rows.append((n,raw,bad,round(v,11)))
        finally:bm.free()
    original={n:o.matrix_world.copy() for n,o in obs.items()}
    checks=[]
    try:
        for tag,angles in (("main",MAIN),("extended",WIDE),("gathered",FOLD)):
            for n,m in original.items():obs[n].matrix_world=m
            apply_setup(sc,angles)
            q=arrangement(angles)
            m=min(margin(q[i],q[j]) for i in range(4) for j in range(i+1,4))
            if m<=1.3:raise ValueError(f"{tag}: frame-rectangle clearance {m:.3f} mm")
            for i,n,x,y in caster_rows():
                xx,yy,_=pt(q[i],(x,y,0.))
                close(ray(obs[n],(xx,yy,-9.),(0,0,1)).z,0.,.12,"positive caster contact")
            for i in range(3):
                x,y,_=pt(q[i],(P,0.,0.))
                r,s,_=pt(q[i+1],(0.,0.,0.))
                close(math.hypot(x-r,y-s),0.,.07,"coaxial adjoining frame hinge")
                for j,z in enumerate(HITS,1):
                    close(ray(obs[f"P{i+1}_End_{j}_through_pivot_pin"],(x,y,z+20.),(0,0,-1)).z,
                          z+13.3,.13,"real hinge pin stays at joint reference")
            span=pt(q[-1],(P,0.,0.))[0]-q[0][0]
            checks.append((tag,round(span,3),round(m,3)))
    finally:
        for n,m in original.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    return {"format":label,"passed":True,"parts":rows,"sampled_end_span_and_frame_margin_mm":checks,
            "independent_wheel_observations_per_pose":7,"scope":"No load or stability claims"}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="blend":
        i=[x for x in bpy.data.images if x.name.startswith(("H035 Linen ","H035 Ash "))]
        if len(i)!=6 or any(not x.packed_file or tuple(x.size)!=(2048,2048) for x in i):
            raise ValueError("six packed 2K maps expected")
        d["native_packed_maps"]=len(i)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("GLB header")
            data=json.loads(p.read(k))
        ims=data.get("images",[])
        if len(data.get("meshes",[]))!=EXPECTED or len(ims)<6 or any("bufferView" not in i for i in ims):
            raise ValueError("separate parts or embedded wood/fabric maps missing")
        d["glb_embedded_maps"]=len(ims)
    print("H035 QA "+json.dumps(d),flush=True)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    if a.view=="folded":apply_setup(sc,FOLD)
    if a.view=="extended":apply_setup(sc,WIDE)
    c=collection("Photo only • warm smoke cyclorama",sc.collection)
    floor,_=mat("Photo only • matte warm stone floor",.848,(.143,.117,.086))
    backdrop,_=mat("Photo only • deep walnut gray wall",.857,(.102,.078,.057))
    coat_rect(c,"Photo flat stand",-4999.,4999.,-4210.,3999.,-33.,-.14,floor,r=20.,ed=1.1)
    coat_rect(c,"Photo distant wall",-4000.,4000.,631.,655.,-86.,2900.,backdrop,r=20.,ed=1.7)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for d in p.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.82);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.44
    sc.world=bpy.data.worlds.new("Photo only • daylight moderated");sc.world.use_nodes=True
    k=sc.world.node_tree.nodes["Background"];k.inputs["Color"].default_value=(.427,.455,.489,1.)
    k.inputs["Strength"].default_value=.37
    for pos,power,sz,col in (((-1.47,-2.00,2.53),325.,1.24,(1.,.929,.843)),
                              ((1.71,-1.31,2.2),230.,1.57,(1.,.971,.918)),
                              ((.664,-.659,1.29),63.,.86,(.898,.941,1.))):
        bpy.ops.object.light_add(type="AREA",location=pos)
        l=bpy.context.object;l.data.energy=power;l.data.shape="DISK";l.data.size=sz;l.data.color=col
        aim(l,(0.,0.,.835))
    if a.view=="hero":pos,focus,scale=(1.369,-3.005,1.84),(0.,0.,.803),2.42
    elif a.view=="extended":pos,focus,scale=(.465,-3.141,1.698),(0.,.007,.803),2.42
    elif a.view=="folded":pos,focus,scale=(1.308,-2.14,2.121),(0.,.005,.743),2.139
    else:pos,focus,scale=(.461,-.943,.396),(.448,.04,.157),.537
    bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=scale
    cam.data.clip_start=.001;aim(cam,focus)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
