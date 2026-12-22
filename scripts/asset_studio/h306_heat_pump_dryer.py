"""H306 original front-load heat-pump dryer, portable scene asset.

Run -- build r01 --project <actual project>; then -- render r01 --project
<root> --view hero|open|service|panel [--format blend|glb].
No plumbing, active heat-pump simulation, appliance certification, or assembly
into existing house scenes. Render poses do not save into exported assets.
"""
import argparse
import json
from math import pi, sin, cos, sqrt
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H306"
CZ=.449
W=.596
BACK=.295
FRONT=-.298
TOP=.847
N=144
HINGE=Vector((-.251,-.350,CZ))
M={}

def new_material(key, name, col, rough, metal=0., trans=0.):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*col,1.)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["Metallic"].default_value=metal
    p.inputs["Transmission Weight"].default_value=trans
    p.inputs["IOR"].default_value=1.46 if trans else 1.49
    M[key]=m
    return p

def mats(out):
    for row in [
        ("paint","Warm oat powder enamel",(.52,.451,.374),.43,.04),
        ("chalk","Oat top enamel",(.643,.570,.477),.42,.03),
        ("dark","Graphite warm polymer",(.067,.062,.055),.46),
        ("black","Fine charcoal dryer gasket",(.028,.026,.023),.70),
        ("brass","Muted champagne PVD hardware",(.52,.383,.226),.29,.79),
        ("filter","Slate gray filter weave",(.14,.146,.145),.71),
        ("glass","Clear smoke door glazing",(.72,.746,.721),.23,0.,.84),
        ("window","Dark control-panel glass",(.035,.037,.038),.24,.09),
        ("ink","Warm white legends",(.79,.734,.613),.65),
        ("lights","Dryer readout ivory",(.83,.88,.72),.32),
    ]: new_material(*row)
    p=new_material("metal","Micro-brushed drum stainless",(.48,.468,.45),.36,.85)
    M["lights"].node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(.65,.72,.56,1.)
    M["lights"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=.39
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    v=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    cut=.018*np.sin(2*pi*(357*u+.73*v+.048*np.cos(25*v)))+.006*np.sin(2*pi*689*u)
    cut+=.007*np.cos(2*pi*(86*u-.16*np.sin(51*v)))
    rr=np.clip(.34+cut+.016*np.cos(8*u+7*v),.26,.43)
    textures=out/"textures";textures.mkdir()
    im=image_from_values("H306 drum brush roughness",rr,textures/"H306_drum_roughness.png","Non-Color")
    nt=M["metal"].node_tree;tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im
    nt.links.new(tex.outputs["Color"],p.inputs["Roughness"])

def box(name, loc, dim, material, fillet=.007):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=loc)
    ob=bpy.context.object;ob.name=name
    ob.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    ob.data.materials.append(M[material])
    if fillet:
        m=ob.modifiers.new("Stamped rounded edge","BEVEL")
        m.width=fillet;m.segments=4;m.limit_method="ANGLE"
        bpy.ops.object.modifier_apply(modifier=m.name)
    return ob

def mesh(name,v,f,m,uv_mode="round"):
    vv=np.asarray(v)
    tri=np.array([(ff[0],i,j) for ff in f for i,j in zip(ff[1:-1],ff[2:])])
    a,b,c=np.swapaxes(vv[tri],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:
        f=[tuple(reversed(ff)) for ff in f]
    mm=bpy.data.meshes.new(name);mm.from_pydata(v,[],f);mm.update()
    mm.materials.append(M[m])
    uvs=mm.uv_layers.new(name="Dryer hard-surface UV")
    for p in mm.polygons:
        xyz=[mm.vertices[mm.loops[i].vertex_index].co for i in p.loop_indices]
        a=[float(np.arctan2(z-CZ,x)/(2*pi)%1.) for x,y,z in xyz]
        seam=max(a)-min(a)>.5
        for i,li in enumerate(p.loop_indices):
            x,y,z=xyz[i]
            if uv_mode=="round" and abs(p.normal.y)<.75:
                uv=(a[i]+(1 if seam and a[i]<.5 else 0),.5+y/1.3)
            else:
                uv=(.5+x/1.2,.1+z/1.35)
            uvs.data[li].uv=uv
        p.use_smooth=(len(p.vertices)==4)
    o=bpy.data.objects.new(name,mm);bpy.context.scene.collection.objects.link(o)
    return o

def profile_ring(name,p,mat,centre=(0,CZ),count=N):
    # Closed section sampled around the true drum axis Y.
    X,Z=centre
    v=[(X+r*cos(a),y,Z+r*sin(a)) for r,y in p for a in np.arange(count)*2*pi/count]
    f=[(i*count+j,i*count+(j+1)%count,((i+1)%len(p))*count+(j+1)%count,
        ((i+1)%len(p))*count+j) for i in range(len(p)) for j in range(count)]
    return mesh(name,v,f,mat)

def disk(name,profile,mat,centre=(0,CZ),count=N):
    # Solid disc; polar fan ends rather than overlaid planes.
    X,Z=centre
    v=[(X+r*cos(a),y,Z+r*sin(a)) for r,y in profile for a in np.arange(count)*2*pi/count]
    n=len(v)
    v.extend(((X,profile[0][1],Z),(X,profile[-1][1],Z)))
    f=[(n,(j+1)%count,j) for j in range(count)]
    for i in range(len(profile)-1):
        for j in range(count):
            k=(j+1)%count
            f.append((i*count+j,i*count+k,(i+1)*count+k,(i+1)*count+j))
    f.extend((n+1,n-count+j,n-count+(j+1)%count) for j in range(count))
    return mesh(name,v,f,mat)

def rounded_rect_rad(a,wp,hp,rounded):
    c,s=abs(cos(a)),abs(sin(a))
    r1=wp/max(1e-9,c);r2=hp/max(1e-9,s);r=min(r1,r2)
    if r*c<=wp-rounded or r*s<=hp-rounded:return r
    ox=wp-rounded;oz=hp-rounded
    dot=c*ox+s*oz
    return dot+sqrt(max(0.,rounded**2-ox*ox-oz*oz+dot*dot))

def facial_ring():
    # An oven-like dark plastic bezel alone would obscure the machine's
    # construction. This is genuine pierced enamel fascia behind the seal.
    z0=.438
    a=np.arange(N)*2*pi/N
    def rect(x,z,y,r):
        return [(rr*cos(v),y,z0+rr*sin(v))
                for v in a for rr in (rounded_rect_rad(v,x,z,r),)]
    def circle(r,y):
        return [(r*cos(v),y,CZ+r*sin(v)) for v in a]
    rr=[rect(.292,.342,-.293,.012),rect(.295,.345,-.289,.013),
        rect(.295,.345,-.275,.013),rect(.291,.341,-.271,.012),
        circle(.235,-.271),circle(.232,-.275),circle(.231,-.290),
        circle(.234,-.293)]
    f=[(i*N+j,i*N+(j+1)%N,((i+1)%len(rr))*N+(j+1)%N,
        ((i+1)%len(rr))*N+j) for i in range(len(rr)) for j in range(N)]
    return mesh("Pierced enamel front fascia",sum(rr,[]),f,"paint")

def airflow_plate():
    # Actual holes in the back air return. Three staggered rectangular-arc
    # bands use alternating bridges. They are not painted dots.
    n=216
    rs=[.012,.034,.047,.060,.076,.089,.107,.122,.140,.155,.175,.195,.214,.232]
    slots={2:0,4:3,6:0,8:3,10:0}
    vt=[];ff=[];up={};down={};bd={}
    for i,r in enumerate(rs):
        for j,a in enumerate(np.arange(n)*2*pi/n):
            z=CZ+r*sin(a);x=r*cos(a)
            y=.244-.012*(1-(r/.232)**2)
            up[i,j]=len(vt);vt.append((x,y,z))
            down[i,j]=len(vt);vt.append((x,y+.004,z))
    for i in range(len(rs)-1):
        for j in range(n):
            if i in slots and 2<=(j+slots[i])%12<9:continue
            k=(j+1)%n
            q=((i,j),(i+1,j),(i+1,k),(i,k))
            ff += [tuple(up[t] for t in q),tuple(down[t] for t in q[::-1])]
            for a,b in zip(q,q[1:]+q[:1]):
                e=tuple(sorted((a,b)))
                if e in bd:del bd[e]
                else:bd[e]=(a,b)
    for a,b in bd.values():ff.append((up[b],up[a],down[a],down[b]))
    return mesh("Perforated rear air return",vt,ff,"metal")

def lifter():
    # Unequal-height linear vanes anchored to the drum along a real contact
    # strip. Lofts almost flush at both ends; round-shouldered in section.
    for k in range(3):
        a=pi/3+k*2*pi/3
        Y=[(-.207,.006),(-.187,.021),(-.154,.027),(.131,.027),(.186,.017),(.202,.006)]
        pattern=[(-.013,.246),(-.018,.244),(-.019,.241),(-.015,0.),(-.010,-.002),(.010,-.002),
                 (.015,0.),(.019,.241),(.018,.244),(.013,.246)]
        v=[]
        for y,h in Y:
            for t,r in pattern:
                R=r if r>.0 else .245-h+r
                v.append((R*cos(a)-t*sin(a),y,CZ+R*sin(a)+t*cos(a)))
        n=len(pattern);f=[tuple(range(n-1,-1,-1))]
        for i in range(len(Y)-1):
            for j in range(n):f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
        f.append(tuple(range((len(Y)-1)*n,len(Y)*n)))
        mesh(f"Drum lifting vane {k+1}",v,f,"metal")

def led_code(name, text, start, s=.006):
    # Render-safe 7-segment glyphs. Each segment is a thin closed insert,
    # no font dependency, no secrets or appliance claims encoded.
    digits={"0":"abcedf","1":"bc","2":"abged","3":"abgcd","4":"fgbc",
            "5":"afgcd","6":"afgecd","7":"abc","8":"abgdefc","9":"abgfdc"}
    X,Y,Z=start
    layout={"a":(0,1.05,1.34,.16),"b":(.71,.54,.16,.85),
            "c":(.71,-.54,.16,.85),"d":(0,-1.05,1.34,.16),
            "e":(-.71,-.54,.16,.85),"f":(-.71,.54,.16,.85),
            "g":(0,0,1.34,.16)}
    for k,ch in enumerate(text):
        off=X+k*2.05*s
        if ch==":":
            for j,z in enumerate((-.38,.38)):
                box(f"{name} : {j}",(off,Y,Z+z*s),(.20*s,.0007,.22*s),"lights",.00013)
            continue
        for seg in digits[ch]:
            x,z,w,h=layout[seg]
            box(f"{name} {k} {seg}",(off+x*s,Y,Z+z*s),(w*s,.0007,h*s),"lights",.00013)

def cabinet():
    box("Powder enamel side left",(-.293,0,.443),(.010,.589,.766),"paint",.003)
    box("Powder enamel side right",(.293,0,.443),(.010,.589,.766),"paint",.003)
    box("Closed rolled top panel",(0,0,.834),(.598,.596,.026),"chalk",.008)
    box("Pressed back panel",(0,.292,.443),(.575,.014,.765),"dark",.006)
    box("Lower chassis pan",(0,0,.052),(.571,.567,.028),"dark",.006)
    for x in (-.240,.240):
        for y in (-.232,.232):
            box(f"Level foot {x:.2f} {y:.2f}",(x,y,.018),(.044,.050,.036),"black",.006)
    facial_ring()
    box("Lower front graphite kickplate",(0,-.277,.068),(.577,.025,.055),"dark",.004)
    # Negative-space gap beneath the actual condensation pull flange.
    box("Upper dryer control fascia",(.121,-.277,.798),(.340,.027,.064),"chalk",.004)
    box("Condensate pocket left edge",(-.282,-.282,.801),(.024,.020,.049),"dark",.003)
    box("Condensate pocket right edge",(-.060,-.282,.801),(.014,.020,.049),"dark",.0025)
    box("Condensate pocket top",(-.172,-.281,.825),(.201,.026,.008),"dark",.002)
    box("Condensate pocket lower rail",(-.172,-.267,.782),(.196,.069,.005),"dark",.0015)
    box("TANK top condensate pull shell",(-.172,-.312,.800),(.190,.030,.041),"paint",.005)
    box("TANK angled finger ledge",(-.172,-.329,.790),(.176,.013,.008),"brass",.0028)
    box("TANK frosted tank side",(-.173,-.181,.801),(.149,.230,.029),"glass",.005)
    box("TANK drain cover",(-.173,-.185,.816),(.058,.035,.008),"dark",.003)
    disk("Drying selector knob",[(.007,-.314),(.023,-.314),(.025,-.313),(.027,-.310),(.028,-.288),(.026,-.282),(.007,-.282)],
         "brass",centre=(.026,.796),count=80)
    box("Selector notch",(.026,-.316,.812),(.0025,.0009,.009),"dark",.00025)
    for j in range(9):
        a=(j-4)*pi/10
        x=.026+.035*sin(a);z=.796+.034*cos(a)
        box(f"Selector program dot {j}",(x,-.291,z),(.0032,.0012,.0016),"ink",.00042)
    box("Smoked time and humidity control glass",(.173,-.295,.797),(.213,.014,.052),"window",.012)
    led_code("Drying display","1:18",(.132,-.303,.803),.0064)
    for j in range(5):
        x=.135+j*.024
        box(f"Tactile drying control {j}",(x,-.302,.784),(.009,.002,.0035),"ink",.0008)
    box("Humidity row dust separation",(.149,-.002,.030),(.210,.196,.013),"dark",.004)
    # Lower real access door with independent pull lip; hidden internals not claimed.
    box("Heat exchange service recess",(.172,-.294,.159),(.190,.012,.093),"dark",.008)
    box("SERVICE condenser hatch",(.171,-.304,.158),(.176,.019,.080),"paint",.009)
    box("SERVICE recessed pull insert",(.174,-.314,.176),(.088,.003,.011),"dark",.004)
    for j in range(6):
        box(f"Hatch relief flute {j}",(.107+.022*j,-.314,.141),(.014,.002,.004),"brass",.0011)
    # Distinct lint-cassette architecture immediately below the dry drum.
    box("LINT upper slip handle",(-.009,-.296,.274),(.124,.035,.018),"dark",.005)
    box("LINT felt filter mesh backing",(-.009,-.250,.279),(.115,.084,.006),"filter",.0022)
    for j in range(14):
        x=-.058+.0076*j
        box(f"LINT mesh rib {j}",(x,-.252,.284),(.0016,.081,.003),"black",.00053)
    for x in (-.064,.046):
        box(f"LINT cassette slide {x:.3f}",(x,-.239,.270),(.005,.104,.018),"dark",.0021)
    for j in range(7):
        box(f"Rear service hatch stiffener {j}",(.020,.300,.178+j*.050),(.180,.006,.020),"dark",.002)

def vessel():
    profile_ring("Compliant dry drum front collar",[
        (.202,-.296),(.205,-.300),(.213,-.302),(.223,-.301),(.228,-.297),
        (.231,-.292),(.232,-.284),(.226,-.270),(.216,-.260),(.210,-.259),
        (.204,-.266),(.201,-.275)
    ],"black")
    profile_ring("Rolled drum throat and stainless wall",[
        (.207,-.277),(.212,-.277),(.218,-.269),(.228,-.252),(.242,-.233),
        (.244,-.220),(.244,.229),(.242,.239),(.233,.243),
        (.232,.248),(.246,.247),(.250,.239),(.252,.224),(.252,-.224),
        (.250,-.239),(.235,-.253),(.222,-.269),(.215,-.277),(.210,-.280)
    ],"metal")
    airflow_plate()
    disk("Dished drum rear hub",[(.003,.225),(.036,.225),(.046,.231),(.047,.240),(.035,.244),(.003,.244)],"metal")
    lifter()
    # Rear space receiving light through the real perforations.
    disk("Darker backing behind perforation plate",[(.003,.258),(.22,.258),(.241,.260),(.243,.273),(.235,.281),(.003,.281)],"dark")

def door():
    profile_ring("DOOR warm powdered outer frame",[
        (.207,-.332),(.209,-.340),(.214,-.350),(.229,-.356),(.243,-.357),
        (.251,-.355),(.255,-.349),(.256,-.342),(.256,-.331),(.253,-.322),
        (.249,-.317),(.235,-.316),(.222,-.320),(.214,-.323),(.208,-.327)
    ],"paint")
    profile_ring("DOOR graphite inner lens liner",[
        (.194,-.333),(.197,-.340),(.207,-.345),(.216,-.345),
        (.220,-.337),(.220,-.328),(.214,-.323),(.204,-.322),(.197,-.326)
    ],"dark")
    disk("DOOR formed low-smoke lens",[
        (.025,-.344),(.089,-.344),(.150,-.345),(.186,-.346),(.193,-.345),(.198,-.341),
        (.199,-.338),(.196,-.334),(.191,-.333),(.152,-.333),(.092,-.332),(.025,-.332)
    ],"glass")
    box("DOOR bronze open-finger hook ledge",(.220,-.359,.454),(.052,.024,.089),"brass",.008)
    box("DOOR hinge left upper ear",(-.226,-.323,.544),(.079,.046,.038),"dark",.006)
    box("DOOR hinge left lower ear",(-.226,-.323,.351),(.079,.046,.038),"dark",.006)
    box("Door hinge fixed upper socket",(-.260,-.293,.542),(.034,.030,.057),"metal",.005)
    box("Door hinge fixed lower socket",(-.260,-.293,.350),(.034,.030,.057),"metal",.005)

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    mats(out);cabinet();vessel();door()
    obs=[o for o in sc.objects if o.type=="MESH"]
    ob=next(o for o in obs if o.name.startswith("Pierced"))
    ob["reference"]="Bosch WQG245A0GB typical 842x598x613 mm chassis; Miele T1 heat-pump appliance official panel/drum photos. Original unbranded fascia, selector, louvers, filter and tank geometry."
    ob["scope"]="External and visible working geometry only, no active motor, refrigeration loop, electrical, appliance installation, airflow or drying-performance claim."
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active=ob
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        data=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
        print("H306 "+fmt+" "+json.dumps(data),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    return sc,[o for o in sc.objects if o.type=="MESH"]

def move_door(ob,angle):
    t=Matrix.Translation(HINGE)@Matrix.Rotation(-angle*pi/180,4,"Z")@Matrix.Translation(-HINGE)
    ob.matrix_world=t@ob.matrix_world

def bvh(ob):
    return BVHTree.FromPolygons([ob.matrix_world @ v.co for v in ob.data.vertices],
                               [tuple(p.vertices) for p in ob.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);bpy.context.view_layer.update()
    if len(obs)<56:
        raise ValueError("major cabinet parts missing")
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1e-13 for f in bm.faces) or bm.calc_volume(signed=True)<=0:
            raise ValueError(f"invalid part {o.name}")
        bm.free()
    pts=np.array([tuple(o.matrix_world@v.co) for o in obs for v in o.data.vertices])
    lo,hi=pts.min(0),pts.max(0)
    if abs(lo[2])>3e-5 or not (.590<hi[0]-lo[0]<.611 and .630<hi[1]-lo[1]<.690 and .843<hi[2]<.851):
        raise ValueError(f"dimensions/ground drift {lo} {hi}")
    lookup={o.name:o for o in obs}
    plate=bvh(lookup["Perforated rear air return"])
    for lo,hi,off in [(.047,.060,0),(.076,.089,3),(.107,.122,0),(.140,.155,3),(.175,.195,0)]:
        r=(lo+hi)*.5
        for j in range(0,216,12):
            for on,pos in ((True,5),(False,10)):
                a=(j+pos-off+.25)*2*pi/216
                p=(r*cos(a),.17,CZ+r*sin(a))
                hit=plate.ray_cast(p,(0,1,0))[0]
                if on!=(hit is None):
                    raise ValueError("a rear air passage or bridge is not present")
    face=bvh(lookup["Pierced enamel front fascia"])
    for x,z in [(0,CZ),(.14,CZ),(-.12,CZ),(.02,CZ-.16)]:
        if face.ray_cast((x,-.355,z),(0,1,0))[0] is not None:
            raise ValueError("front loading aperture is not open")
    # Swept door materials remain on the cabinet-front side throughout the
    # open arc. Hinge ears excluded because they intentionally seat in sockets.
    dxdy=np.array([(p.x-HINGE.x,p.y-HINGE.y) for o in obs
                   if o.name.startswith("DOOR ") and "hinge" not in o.name.lower()
                   for p in [o.matrix_world@v.co for v in o.data.vertices]])
    yt=[]
    for a in np.linspace(0,105,36)*pi/180:
        yt.append(HINGE.y + max(-dxdy[:,0]*sin(a)+dxdy[:,1]*cos(a)))
    if max(yt)>-.278:
        raise ValueError(f"visible door crosses front plane: {max(yt):.4f}")
    if fmt=="glb":
        path=out/(ID+".glb")
        with path.open("rb") as fp:
            hdr=struct.unpack("<4sIIII",fp.read(20))
            if hdr[0]!=b"glTF" or hdr[2]!=path.stat().st_size:
                raise ValueError("invalid GLB header")
            doc=json.loads(fp.read(hdr[3]))
        if any("bufferView" not in i for i in doc.get("images",[])) or not doc.get("images"):
            raise ValueError("brushed drum texture not embedded")
        optical=[m.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0) for m in doc["materials"]]
        if max(optical)<.80:
            raise ValueError("portable door transmission lost")
    return dict(format=fmt,meshes=len(obs),dimensions_mm=((pts.max(0)-pts.min(0))*1000).round(2).tolist(),
                rear_open_rays=90,rear_bridge_rays=90,loading_probes=4,
                sampled_door_poses=36,door_frontmost_clear_of_fascia_m=round(-.278-max(yt),5),
                notes="Apertures, presentation pose and basic sweep tested; no functional drying or real appliance certification.")

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    if view in ("open","service"):
        for o in obs:
            if o.name.startswith("DOOR "):move_door(o,101.)
    if view=="service":
        for o in obs:
            if o.name.startswith("TANK "):o.location.y-=.142
            if o.name.startswith("LINT "):o.location.y-=.084
    cam=studio(sc)
    for o in list(sc.objects):
        if o.type=="LIGHT":
            o.data.energy*=.79
            o.data.color=(1.,.935,.850) if o.location.x<0 else (.9,.934,1.)
            orient(o,(0,0,.385))
        elif o.type=="MESH" and o not in obs:
            matte=o.data.materials[0]
            matte.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.161,.132,.108,1.)
    if view in ("open","service"):
        l=bpy.data.lights.new("Inspection bounce in open door","AREA")
        l.energy=14;l.shape="DISK";l.size=.36;l.color=(1,.951,.894)
        ob=bpy.data.objects.new("Inspection bounce in open door",l);sc.collection.objects.link(ob)
        ob.location=(.235,-.575,.63);orient(ob,(0,.029,.42))
    choices=dict(hero=((1.18,-1.56,1.185),(0,-.008,.428),1.136),
                 open=((.93,-1.71,1.026),(-.147,-.187,.453),1.25),
                 service=((.69,-1.66,.989),(-.117,-.208,.548),1.20),
                 panel=((.54,-1.24,1.234),(.038,-.289,.751),.81))
    loc,focus,scale=choices[view]
    cam.location=loc;orient(cam,focus);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.89)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=5
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","open","service","panel"),default="hero")
    ap.add_argument("--size",type=int,default=1440);ap.add_argument("--samples",type=int,default=72)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive revision rNN")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file() or not (project/"assets"/"Studio").is_dir():
        raise ValueError("pass the actual project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid size or samples")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
