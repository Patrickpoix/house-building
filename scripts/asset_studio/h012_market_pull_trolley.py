"""H012 • Market two-wheel pull trolley: visual model in an upright park pose.
Photo/structure references, not copied geometry or branding:
https://www.rolser.com/en/producto/i-max-logos-2-wheel/
https://www.andersen-shopper.de/media/euroshopper.pdf
Original low satin-olive chassis, warm corded textile, real open bag,
separate rain lid, washable boot and tabletop-scale physical details.
No operating limits, load, waterproofing or folding certification.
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
from mathutils import Matrix, Vector
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim, collection, lattice, mat, png, solid
from h002_boot_jack import blank, close, flat, ray, rounded
from h003_mailbox import coat_rect
from h004_house_number import circle
from h005_raincoat_valet import sweep
from h009_city_stroller import catm, cyl_x, panel_grid, pipe, ring_rim, tire, wheel_spokes

ID="H012"
EXPECTED=50
R=101.
AXLE_Y=-84.
FOLD_Y=-80.
FOLD_Z=758.
LID=("Separate_rain_lid","Lid_front_binding","Lid_left_binding","Lid_right_binding",
     "Front_lid_webbing_strap","Moveable_lid_buckle")
REFS=("https://www.rolser.com/en/producto/i-max-logos-2-wheel/","https://www.andersen-shopper.de/media/euroshopper.pdf")

def args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["build","audit","render"])
    p.add_argument("revision")
    p.add_argument("--project-root",required=True,type=Path)
    p.add_argument("--format",choices=["blend","glb"],default="blend")
    p.add_argument("--view",choices=["hero","detail","open","back"],default="hero")
    p.add_argument("--device",choices=["OPTIX","CPU"],default="OPTIX")
    p.add_argument("--size",type=int,default=1560)
    p.add_argument("--samples",type=int,default=48)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        p.error("revision rNN/rNNN, size 320–3000, samples 4–256")
    root=a.project_root.resolve(strict=True)
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets").is_dir():p.error("actual project checkout required")
    a.asset=root/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=root/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        p.error("output must stay in local Studio")
    return a

def pallet():
    # Bag formed by a restrained structural cut with deterministic limited bow,
    # not duplicated filled inner and outer bags. Pressed base is a planar U-shell.
    dims=[(157,-72,127,20,168),(164,-77,134,21,178),(170,-84,143,24,241),
          (173,-86,149,26,346),(174,-88,151,27,473),(173,-86,149,26,610),
          (170,-83,141,24,711),(165,-79,135,22,749),(161,-76,131,22,758),
          (156,-71,126,21,757.6),(153,-70,125,21,747),(157,-74,130,22,705),
          (159,-77,134,23,609),(159,-78,136,24,472),(158,-75,135,24,345),
          (154,-71,131,22,236),(150,-67,125,21,186),(146,-64,119,19,178)]
    rows=[]
    for k,(w,y0,y1,r,z) in enumerate(dims):
        row=[]
        for i,(x,y) in enumerate(rounded(-w,w,y0,y1,r)):
            wave=(math.sin(math.tau*i/36)+.35*math.sin(math.tau*i/12))*1.5
            wave*=max(0.,1.-abs(z-550)/267.)
            row.append((x,y,z+wave))
        rows.append(row)
    return rows

def lid_grid():
    out=[]
    for j in range(34):
        t=j/33;y=-82.+222.*t
        w=167.+7.*math.sin(math.pi*t)
        row=[]
        for i in range(-19,20):
            u=i/19
            lip=max(0.,(t-.91)/.09)
            d=749. + 15.*math.sin(math.pi*t)+7.*(1.-u*u)*math.sin(math.pi*t)
            d-=18.*lip*lip+2.1*abs(u)**6
            row.append((w*u, y+4.*lip*(1-u*u),d))
        out.append(row)
    return out

def material_bag(out):
    # Soft asymmetric fiber crossings from a single physical-scale tiling field.
    mat_,bs=mat("Moss walnut • woven market cloth",.72,(.292,.322,.244))
    n=2048
    q=np.arange(n,dtype=np.float32)/n;X=q[None,:];Y=q[:,None]
    mottling=lattice(np.random.default_rng(36951),73,n)
    u=(.5+.5*np.sin(math.tau*237*X))**2.2
    v=(.5+.5*np.sin(math.tau*263*Y))**2.2
    pickup=.5+.5*np.sin(math.tau*(118*X+132*Y))
    weave=u*(.52+.36*pickup)+v*(.54+.34*(1.-pickup))
    rgb=np.array((.471,.495,.379),dtype=np.float32)*(1.+.051*mottling+.087*(weave-.56))[...,None]
    h=.23*weave+.025*mottling
    dx=(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1))*.36
    dy=(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))*.36
    l=np.sqrt(1.+dx*dx+dy*dy)
    normal=np.stack((.5-.5*dx/l,.5+.5*dy/l,.5+.5/l),axis=-1)
    rough=.691+.052*(weave-.57)+.022*mottling
    nt=mat_.node_tree
    tex={}
    with tempfile.TemporaryDirectory(prefix="_h012",dir=out) as tmp:
        for key,arr in (("BaseColor",rgb),("Roughness",np.broadcast_to(rough[...,None],normal.shape)),("Normal",normal)):
            p=Path(tmp)/("H012_Bag_"+key+".png")
            png(p,arr)
            im=bpy.data.images.load(str(p),check_existing=False)
            im.name="H012 Woven "+key
            if key!="BaseColor":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            node=nt.nodes.new("ShaderNodeTexImage");node.image=im;tex[key]=node
    sep=nt.nodes.new("ShaderNodeSeparateColor")
    nm=nt.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap"
    nt.links.new(tex["BaseColor"].outputs["Color"],bs.inputs["Base Color"])
    nt.links.new(tex["Roughness"].outputs["Color"],sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"],bs.inputs["Roughness"])
    nt.links.new(tex["Normal"].outputs["Color"],nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"],bs.inputs["Normal"])
    return mat_

def rough_tape(c,n,points,width,material):
    line=catm(points)
    sec=[]
    for i,p in enumerate(line):
        t=(Vector(line[min(i+1,len(line)-1)])-Vector(line[max(i-1,0)])).normalized()
        r=Vector((1.,0.,0.))
        u=(r-t*t.dot(r)).normalized();v=t.cross(u).normalized()
        sec.append([tuple(Vector(p)+width*math.cos(math.tau*j/24)*u+1.35*math.sin(math.tau*j/24)*v) for j in range(24)])
    return sweep(n,sec,c,material)

def closed_bead(c,n,loop,r,m):
    nrad=18
    verts=[]
    for i,p in enumerate(loop):
        t=(Vector(loop[(i+1)%len(loop)])-Vector(loop[i-1])).normalized()
        u=Vector((0,0,1));u=(u-t*t.dot(u)).normalized()
        v=t.cross(u).normalized()
        verts.extend(tuple(Vector(p)+r*(math.cos(math.tau*j/nrad)*u+math.sin(math.tau*j/nrad)*v)) for j in range(nrad))
    faces=[];uvs=[]
    for i in range(len(loop)):
        ii=(i+1)%len(loop)
        for j in range(nrad):
            jj=(j+1)%nrad
            faces.append((i*nrad+j,i*nrad+jj,ii*nrad+jj,ii*nrad+j))
            uvs.append(((j/nrad,i/len(loop)),((j+1)/nrad,i/len(loop)),
                        ((j+1)/nrad,(i+1)/len(loop)),(j/nrad,(i+1)/len(loop))))
    o=solid(n,verts,faces,uvs,m,c,(0,0))
    for f in o.data.polygons:f.use_smooth=True
    return o

def pocket_grid():
    rows=[]
    for iz in range(26):
        t=iz/25
        z=286.+195.*t
        width=119.+11.*math.sin(math.pi*t)+1.*t
        row=[]
        for j in range(-16,17):
            u=j/16
            row.append((u*width,145.2+(.8+13.*math.sin(math.pi*t)**1.5)*(1.-u*u),z-7.*(abs(u)**3)*math.sin(math.pi*t)))
        rows.append(row)
    return rows

def pocket_solid(c,grid,m):
    n=len(grid[0]);q=len(grid);k=n*q
    v=[p for row in grid for p in row]
    v += [(x,y-1.9,z) for x,y,z in v]
    f=[]
    for layer in (0,k):
        for j in range(q-1):
            for i in range(n-1):
                a=layer+j*n+i
                f.append((a,a+1,a+n+1,a+n))
    for j in (0,q-1):
        for i in range(n-1):
            a=j*n+i
            f.append((a,a+1,a+1+k,a+k))
    for i in (0,n-1):
        for j in range(q-1):
            a=j*n+i
            f.append((a,a+n,a+n+k,a+k))
    uv=[[(.5+v[i][0]/485.,.15+v[i][2]/485.) for i in face] for face in f]
    o=solid("Front_accessible_pouch_panel",v,f,uv,m,c,(0,0))
    for face in o.data.polygons:face.use_smooth=True
    return o

def zipper(c,n,centers,material):
    verts=[];faces=[];uvs=[]
    for i,x in enumerate(centers):
        d=147.3 + .52*(i%2)
        v,f,u=blank(rounded(x-1.02,x+1.02,d-1.83,d+1.83,.70),flat(480.8),flat(483.0))
        k=len(verts);verts+=v;faces.extend(tuple(k+j for j in vv) for vv in f);uvs+=u
    return solid(n,verts,faces,uvs,material,c,(0,0))

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True)
    ig=a.asset/".gitignore"
    if not ig.exists():
        with ig.open("x",encoding="ascii") as f:f.write("*\n")
    if ig.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H012 Market • two-wheel pull trolley",sc.collection)
    c["references"]=list(REFS)
    c["scope"]="Original scale model; flat panel straps, removable market bag, two axle wheels and ground stand. No load or physical fit standard."
    under=collection("01 Axle, frame and standing hinge",c)
    bag=collection("02 Bag and abrasion base",c)
    flap=collection("03 Rain lid, pocket and pulls",c)
    olive,_=mat("Warm graphite olive • matte anodized chassis",.419,(.232,.258,.199),.32)
    skin=material_bag(a.out)
    trim,_=mat("Darker reed • shoulder piping",.682,(.174,.178,.117))
    liner,_=mat("Cocoa fern • abrasion boot and lined trim",.627,(.082,.095,.064))
    rubber,_=mat("Iron bark • wheel and foot compounds",.711,(.065,.060,.053))
    metal,_=mat("Warm bronze • quick release hardware",.368,(.403,.329,.203),.64)
    web,_=mat("Clay flax • woven hold-down webbing",.675,(.286,.235,.155))
    cyl_x(under,"Axle_cross_tube",-211,211,AXLE_Y,R,12.,olive,.74)
    for side,sg in (("L",-1.),("R",1.)):
        x=sg*206.
        tire(under,side+"_traction_tire",x,AXLE_Y,R,R,39.,rubber)
        ring_rim(under,side+"_rim_ring",x,AXLE_Y,R,R,39.,olive)
        wheel_spokes(under,side+"_cast_spoke_set",x,AXLE_Y,R,R,39.,liner)
        cyl_x(under,side+"_bearing_hub",x-16.,x+16.,AXLE_Y,R,21.5,olive,1.12)
        a0,b0=sorted((x+sg*15.8,x+sg*20.4))
        cyl_x(under,side+"_release_cap",a0,b0,AXLE_Y,R,12.,metal,.72)
        pipe(under,side+"_tall_pull_frame",[(sg*133,-83,104),(sg*133,-90,161),(sg*124,-100,445),
             (sg*123,-109,747),(sg*114,-139,938),(sg*98,-147,1003)],12.1,olive)
        pipe(under,side+"_deployed_base_rail",[(sg*132,-82,151),(sg*132,-57,151),
             (sg*133,131,150),(sg*124,144,147),(sg*114,147,146)],9.6,olive,True,(0,0,1))
        a0,b0=sorted((sg*115.,sg*147.))
        cyl_x(under,side+"_folding_platform_pivot",a0,b0,-82,151,16.1,liner,.9)
        pipe(under,side+"_standing_strut",[(sg*114,147,148),(sg*116,151,96),
             (sg*117,155,31),(sg*117,154,9.)],9.7,olive)
        coat_rect(under,side+"_stationary_floor_foot",sg*117-15.,sg*117+15.,140,168,0.,9.0,rubber,r=6.7,ed=1.2)
    pipe(under,"Ergonomic_pull_handle",[(-98,-147,1003),(-81,-156,1021),(0,-159,1024),
         (81,-156,1021),(98,-147,1003)],15.5,liner,True,(0,0,1))
    pipe(under,"Front_deck_bridge",[(-113,147,146),(0,148,145),(113,147,146)],9.,olive,True,(0,0,1))
    coat_rect(under,"Solid_platform_insert",-155.,155.,-74,139.,158.,168.,olive,r=18.2,ed=1.15)
    for i,z in enumerate((765.,590.,295.),1):
        yy=-116. if i==1 else -104.
        pipe(under,"Rear_frame_crosstie_"+str(i),[(-127,yy,z),(0,yy+.6,z),(127,yy,z)],8.2,olive,True,(0,0,1))
    outer=pallet()
    sweep("True_open_market_bag",outer,bag,skin,False)
    for i,row in enumerate((outer[0],outer[2],outer[8]),1):
        closed_bead(bag,f"Bag_round_cord_binding_{i}",row,2.25 if i!=3 else 3.4,trim)
    # Bottom apron, sewn as a separate hem on the bag body.
    apron=[[(x,y,z) for x,y in rounded(-w,w,a,b,r)] for w,a,b,r,z in [
      (157,-72,127,20,168),(164,-78,135,22,180),(168,-83,141,24,215),
      (167,-82,140,21,215),(162,-78,136,20,182),(153,-68,123,17,171)]]
    sweep("Separate_sacrificial_bottom_boot",apron,bag,liner,False)
    for sg,side in ((-1.,"L"),(1.,"R")):
        rough_tape(bag,side+"_upper_frame_web_loop",[(sg*108,-82,713),(sg*126,-110,732),
              (sg*122,-116,743),(sg*103,-86,749)],13.4,web)
        rough_tape(bag,side+"_lower_frame_web_loop",[(sg*117,-82,232),(sg*132,-104,244),
              (sg*120,-104,252),(sg*108,-80,260)],12.3,web)
    gr=lid_grid()
    panel_grid(flap,LID[0],gr,6.3,skin)
    p=[(x,y+.4,z+.8) for x,y,z in gr[-1]]
    pipe(flap,LID[1],p,3.0,trim,False,(0,1,0))
    for ix,n in ((0,LID[2]),(-1,LID[3])):
        pipe(flap,n,[row[ix] for row in gr],2.85,trim,False,(1,0,0))
    rough_tape(flap,LID[4],[(0,111,753),(0,136,736),(0,146,705),(0,148,674)],12.4,web)
    coat_rect(flap,LID[5],-16,16,143.5,151.8,664,687,liner,r=3.8,ed=.78)
    coat_rect(bag,"Fixed_webbing_buckle_mate",-15,15,144.,151.,650,666,liner,r=4.2,ed=.80)
    pocket=pocket_grid();pocket_solid(bag,pocket,skin)
    for i,j in enumerate((0,-1),1):
        pipe(bag,"Pouch_edge_binding_"+str(i),[row[j] for row in pocket],2.35,trim,False,(1,0,0))
    pipe(bag,"Zipper_reinforcing_welt",[(-120,146,482),(0,148,482),(120,146,482)],2.35,trim,True,(0,0,1))
    zipper(bag,"Small_interlocking_zipper_coil",[-113.4+i*2.5 for i in range(92)],metal)
    coat_rect(bag,"Independent_zip_slider",92,106,146.4,153.2,479.1,485.2,liner,r=2.4,ed=.61)
    rough_tape(bag,"Corded_zip_pull",[(101,152,481),(110,156,475),(113,156,462)],2.6,web)
    bpy.context.view_layer.update()
    verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,
                             export_materials="EXPORT",export_image_format="AUTO")

def load(a):
    f=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
    bpy.context.view_layer.update()

def pose(degrees):
    p=Vector((0,FOLD_Y,FOLD_Z))*.001
    m=Matrix.Translation(p)@Matrix.Rotation(math.radians(degrees),4,"X")@Matrix.Translation(-p)
    for n in LID:
        o=bpy.context.scene.objects[n];o.matrix_world=m@o.matrix_world
    bpy.context.view_layer.update()

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type in {"LIGHT","CAMERA"} for o in bpy.context.scene.objects):
        raise ValueError(f"Expected {EXPECTED} independent parts; got {len(obs)}")
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
            op=sum(not e.is_manifold for e in bm.edges)
            invalid=sum(f.calc_area()<1e-14 for f in bm.faces)
            vol=bm.calc_volume(signed=True)
            if op or invalid or vol<=0 or not o.data.uv_layers:
                raise ValueError(f"{n} open {op}, invalid {invalid}, volume {vol}")
            rows.append({"part":n,"raw_open":raw,"checked_open":op,"m3":vol})
        finally:bm.free()
    contacts=[]
    for side,sign in (("L",-1.),("R",1.)):
        low=ray(obs[side+"_traction_tire"],(sign*206,AXLE_Y,-10),(0,0,1)).z
        close(low,0.,.09,"left/right rolling ground")
        top=ray(obs[side+"_traction_tire"],(sign*206,AXLE_Y,223),(0,0,-1)).z
        close(top,2*R,.10,"wheel diameter")
        rest=ray(obs[side+"_stationary_floor_foot"],(sign*117,154,-10),(0,0,1)).z
        close(rest,0.,.04,"positive standing support")
        contacts.append([side,round(top-low,2),round(rest,3)])
    bag=obs["True_open_market_bag"]
    bottom=[]
    for x in (-96.,0.,96.):
        for y in (-45.,27.,79.):
            base=ray(bag,(x,y,192.),(0,0,-1)).z
            close(base,178.,.25,"internal sewn base below open bag")
            bottom.append(round(base,3))
    seat=ray(obs["Solid_platform_insert"],(0,0,206),(0,0,-1)).z
    exterior=ray(bag,(0,0,151.),(0,0,1)).z
    close(seat,exterior,.065,"load bag sits on platform")
    lid=obs[LID[0]]
    closed=ray(lid,(0,43,786),(0,0,-1)).z
    if not 756.<closed<781.:raise ValueError("bag lid profile mismatch")
    saves={n:obs[n].matrix_world.copy() for n in LID}
    clear=[]
    try:
        pose(78.)
        for x in (-100.,0.,100.):
            for y in (18.,78.,115.):
                inv=lid.matrix_world.inverted()
                hit,_,_,_=lid.ray_cast(inv@(Vector((x,y,1030.))*.001),
                                      (inv.to_3x3()@Vector((0,0,-1))).normalized(),distance=.286)
                if hit:raise ValueError(f"open lid occludes load mouth {x}/{y}")
                clear.append((x,y))
    finally:
        for n,m in saves.items():obs[n].matrix_world=m
        bpy.context.view_layer.update()
    return {"format":label,"passed":True,"independent_parts":rows,"two_wheels_and_two_supports":contacts,
            "bag_cavity_probe_mm":bottom,"bag_platform_bearing_mm":round(seat,3),
            "open_loading_path_sample":clear,"scope":"Geometry only; no rated loads, waterproofing, formal pivot or release test"}

def audit(a):
    load(a)
    d=verify(a.format)
    if a.format=="blend":
        imgs=[i for i in bpy.data.images if i.name.startswith("H012 Woven")]
        if len(imgs)!=3 or any(not i.packed_file or tuple(i.size)!=(2048,2048) for i in imgs):
            raise ValueError("three packed 2K maps expected")
        d["packed"]=len(imgs)
    else:
        f=a.out/(ID+".glb")
        with f.open("rb") as t:
            h,v,n=struct.unpack("<4sII",t.read(12))
            k,j=struct.unpack("<I4s",t.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("GLB header failure")
            data=json.loads(t.read(k))
        ims=data.get("images",[])
        if len(data.get("meshes",[]))!=EXPECTED or len(ims)<3 or any("bufferView" not in im for im in ims):
            raise ValueError("individual parts and inlined cloth PBR expected")
        d["embedded"]=len(ims)
    print("H012 QA "+json.dumps(d),flush=True)

def render(a):
    p=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if p.exists():raise FileExistsError(p)
    load(a)
    sc=bpy.context.scene
    if a.view=="open":pose(78.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    if a.device=="OPTIX":
        pref=bpy.context.preferences.addons["cycles"].preferences;pref.compute_device_type="OPTIX";pref.refresh_devices()
        if not any(d.type=="OPTIX" for d in pref.devices):raise RuntimeError("OptiX unavailable")
        for d in pref.devices:d.use=d.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*.75);sc.render.resolution_percentage=100
    sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.20
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,-.00004))
    m,_=mat("Photo only • warm mid-gray terrazzo",.79,(.355,.320,.272))
    bpy.context.object.data.materials.append(m)
    sc.world=bpy.data.worlds.new("Photo only • soft skylight");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.424,.484,.533,1.);bg.inputs["Strength"].default_value=.41
    for loc,power,sz,col in (((-.73,1.06,1.66),170.,1.09,(1.,.945,.859)),
                              (( .85,-.73,1.19),107.,.92,(1.,.977,.910)),
                              (( .81,.9,.81),57.,.72,(.90,.940,1.))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        o=bpy.context.object;o.data.energy=power;o.data.shape="DISK";o.data.size=sz;o.data.color=col;aim(o,(0,0,.56))
    bpy.ops.object.camera_add()
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.clip_start=.001
    if a.view=="hero":pos,focus,scale=(.78,1.45,1.09),(0.,-.006,.524),1.526
    elif a.view=="open":pos,focus,scale=(.53,1.18,1.23),(0.,.016,.711),1.03
    elif a.view=="back":pos,focus,scale=(-.78,-1.50,1.10),(0.,-.045,.53),1.52
    else:pos,focus,scale=(.43,.92,.91),(.016,.050,.538),.863
    cam.location=pos;cam.data.ortho_scale=scale;aim(cam,focus)
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=args()
    {"build":build,"audit":audit,"render":render}[a.action](a)
