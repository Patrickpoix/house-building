"""H318 external washing-machine discharge fiber collector, a static asset.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view detail
-- render r01 --project <project> --format glb --view service

A translucent shell, paired true hollow elbows, and an original removable
perforated basket. No filtration grade, efficiency, drainage, fit, pressure,
leakage, plumbing or safety claim. Service is an illustrative display pose.
"""
import argparse
import json
from math import cos,pi,sin
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H318"
S=128
ROWS=44
COLS=80
LO=.069
HI=.210
M={}

def tube(prof,x=0.,y=0.,n=S,flutter=0.):
    def radius(q,t):
        return q+flutter*(.5+.5*cos(14*t))**3
    v=[(x+radius(r,t)*cos(t),y+radius(r,t)*sin(t),z)
       for r,z in prof for j in range(n) for t in (2*pi*j/n,)]
    return connect(v,n,True)

def connect(v,n,close):
    f=[]
    rows=len(v)//n
    for i in range(rows if close else rows-1):
        a,b=i*n,((i+1)%rows)*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not close:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def solid(prof,x=0.,y=0.,n=96):
    v=[(x+r*cos(t),y+r*sin(t),z) for r,z in prof for j in range(n) for t in (2*pi*j/n,)]
    return connect(v,n,False)

def rr(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
            ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
            for j in range(16) for t in ((i+j/15)*pi/2,)]

def box(x,y,z,a,b,d,r,axis="z"):
    k=min(.2*d,.4*r)
    v=[]
    for h,s in ((-d/2,k),(-d/2+k,0.),(d/2-k,0.),(d/2,k)):
        for u,v1 in rr(a/2-s,b/2-s,r-s):
            v.append((x+u,y+v1,z+h) if axis=="z" else (x+u,y+h,z+v1))
    return connect(v,64,False)

def cup():
    return tube([(.0137,.039),(.0190,.039),(.0225,.044),(.0350,.047),
        (.045,.050),(.052,.057),(.0568,.068),(.0578,.105),(.0584,.154),
        (.0582,.185),(.0586,.209),(.0607,.216),(.0609,.2215),(.058,.224),
        (.0555,.224),(.0546,.2213),(.0545,.219),(.05215,.2182),
        (.05205,.2153),(.0545,.2132),(.0543,.202),(.0543,.181),
        (.0545,.150),(.0539,.104),(.0527,.070),(.0483,.062),(.0410,.056),
        (.035,.054),(.020,.051),(.0115,.050),(.0115,.039)])

def neck():
    # Wide top collar, actual hole through both lid web and inlet spigot.
    return tube([(.057,.216),(.062,.217),(.064,.221),(.0656,.229),(.064,.236),
        (.058,.242),(.051,.246),(.019,.248),(.016,.251),(.0129,.251),
        (.0121,.247),(.0121,.226),(.018,.226),(.033,.2285),(.044,.229),
        (.058,.227),(.058,.218)],flutter=.0018)

def gasket():
    p=[(.0565+.00125*cos(t),.2219+.00105*sin(t)) for j in range(24) for t in (2*pi*j/24,)]
    return tube(p,n=144)

def bend_axis(inlet):
    seq=[]
    if inlet:
        seq.extend((x,.277,0.) for x in (-.113,-.111,-.093,-.068,-.027))
        seq.extend((-.027+.027*sin(t),.277-.027*(1.-cos(t)),t)
                   for t in np.linspace(0.,pi/2,56)[1:])
        seq.extend(((0.,.247,pi/2),(0.,.233,pi/2),(0.,.225,pi/2)))
    else:
        seq.extend((0.,z,0.) for z in (.046,.042,.038,.034))
        seq.extend((.021*(1.-cos(t)),.034-.021*sin(t),t)
                   for t in np.linspace(0.,pi/2,56)[1:])
        seq.extend((x,.013,pi/2) for x in (.023,.044,.073,.087,.098))
    return seq

def bend(inlet):
    seq=bend_axis(inlet)
    n=96;v=[]
    for inside in (False,True):
        r=.0090 if inside else (.0122 if inlet else .0119)
        for x,z,t in (list(reversed(seq)) if inside else seq):
            for j in range(n):
                a=2*pi*j/n
                v.append((x+r*(sin(t) if inlet else cos(t))*cos(a),
                          r*sin(a),z+r*(cos(t) if inlet else sin(t))*cos(a)))
    return connect(v,n,True)

def hose_band(inlet):
    x=-.102 if inlet else .091;z=.277 if inlet else .013
    n=96;p=((-0.008,.0115),(-.008,.0127),(-.0065,.0140),(-.003,.0140),
             (.000,.0134),(.001,.0134),(.002,.0140),(.006,.0140),
             (.008,.0130),(.008,.0115))
    return connect([(x+u,r*cos(t),z+r*sin(t)) for u,r in p
                    for j in range(n) for t in (2*pi*j/n,)],n,True)

def mount_tab(x,z):
    n=64
    def R(y,a,b,r):
        return [(x+u,y,z+w) for u,w in rr(a,b,r)]
    def C(y,r):
        return [(x+r*cos(t),y,z+.002+r*sin(t)) for j in range(n) for t in (2*pi*j/n,)]
    v=sum((R(.047,.012,.014,.0045),R(.051,.013,.0148,.0055),
           R(.069,.013,.0148,.0055),R(.072,.011,.013,.0045),
           C(.072,.0035),C(.0705,.0032),C(.0485,.0032),C(.047,.0035)),[])
    return connect(v,n,True)

def cage():
    # Each visible opening goes through both surfaces, with 4 geometric
    # aperture walls. Four full-height spars are continuous with the lattice.
    V=[];F=[];seen={}
    def idx(a,z,out):
        r=.0348+.00305*(z-LO)/(HI-LO)-(.00086 if not out else 0.)
        v=(r*cos(a),r*sin(a),z)
        key=tuple(round(q,10) for q in v)
        if key not in seen:seen[key]=len(V);V.append(v)
        return seen[key]
    for j in range(ROWS):
        u=LO+(HI-LO)*j/ROWS;w=LO+(HI-LO)*(j+1)/ROWS
        for k in range(COLS):
            a=2*pi*k/COLS;b=2*pi*(k+1)/COLS;m=.24
            E=((a,u),(b,u),(b,w),(a,w))
            h=((a+(b-a)*m,u+(w-u)*m),(b-(b-a)*m,u+(w-u)*m),
               (b-(b-a)*m,w-(w-u)*m),(a+(b-a)*m,w-(w-u)*m))
            A=[idx(r,z,True) for r,z in E];B=[idx(r,z,False) for r,z in E]
            if j==0:F.append((A[1],A[0],B[0],B[1]))
            if j==ROWS-1:F.append((A[2],A[3],B[3],B[2]))
            if k%20==0:
                F.extend((tuple(A),tuple(reversed(B))))
                continue
            C=[idx(r,z,True) for r,z in h];D=[idx(r,z,False) for r,z in h]
            for i in range(4):
                c=(i+1)%4
                F.extend(((A[i],A[c],C[c],C[i]),(B[i],D[i],D[c],B[c]),
                          (C[i],C[c],D[c],D[i])))
    return V,F

def parts():
    return [
       ("H318 tea-clear discharge collector bowl",cup(),"clear"),
       ("H318 sage twist grip head with central throat",neck(),"head"),
       ("H318 warm slate gasket band",gasket(),"dark"),
       ("H318 upward discharge side inlet bend",bend(True),"metal"),
       ("H318 downstream return outlet bend",bend(False),"metal"),
       ("H318 inlet feather-grip hose union",hose_band(True),"metal"),
       ("H318 outlet feather-grip hose union",hose_band(False),"metal"),
       ("H318 left wall mounting keywing",mount_tab(-.055,.234),"dark"),
       ("H318 right wall mounting keywing",mount_tab(.055,.234),"dark"),
       ("H318 rear molded suspension spine",box(0,.058,.230,.102,.025,.030,.009,"y"),"dark"),
       ("H318 service cartridge formed porous cage",cage(),"mesh"),
       ("H318 service cartridge rolled bowl end cap",solid([(.0280,.059),(.033,.060),
              (.0362,.063),(.0369,.067),(.0359,.071),(.032,.072)]),"mesh"),
       ("H318 service cartridge ceramic-look edge collar",tube([(.0350,.205),(.040,.205),
            (.042,.209),(.044,.215),(.0531,.2188),(.0533,.224),(.049,.225),(.014,.225),
            (.012,.224),(.012,.216),(.020,.214),(.035,.213)]),"basket"),
    ]

def mats(out):
    rows=[
      ("clear","H318 honey haze semitransparent sump",(.807,.639,.416),.113,0.0),
      ("head","H318 softened eucalyptus powder shell",(.182,.242,.205),.49,.08),
      ("dark","H318 charcoal olive gasket and mount",(.101,.108,.088),.62,.07),
      ("metal","H318 champagne muted machined unions",(.443,.339,.203),.36,.72),
      ("mesh","H318 champagne micro grid support",(.373,.285,.169),.56,.44),
      ("basket","H318 light biscuit removable cartridge lip",(.572,.461,.320),.53,.04)]
    for key,name,c,r,m in rows:
        M[key]=bpy.data.materials.new(name);m0=M[key];m0.diffuse_color=(*c,1.)
        m0.use_nodes=True;p=m0.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=m0.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.35
        if key=="clear":
            p.inputs["Transmission Weight"].default_value=.91
            p.inputs["IOR"].default_value=1.47
    tex=out/"textures";tex.mkdir()
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:];v=u.T
    grain=.50+.022*np.sin(2*pi*(435*u-187*v))*np.sin(2*pi*(291*u+343*v))
    grain+=.015*np.sin(2*pi*(814*u+385*v))
    satin=.36+.031*np.sin(2*pi*(617*u+.25*np.sin(11*v)))+.021*np.sin(2*pi*(907*u+v))
    for k,desc,val in (("head","H318 powdered resin roughness",grain),
                        ("metal","H318 brushed union roughness",satin)):
        im=image_from_values(desc,val,tex/(k+"_rough.png"),"Non-Color")
        nt=M[k].node_tree;texnode=nt.nodes.new("ShaderNodeTexImage");texnode.image=im
        nt.links.new(texnode.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,geo,k):
    v,f=geo;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[k])
    uv=d.uv_layers.new(name="Physically scaled texture UV")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4 and (k!="mesh" or "end cap" in name)
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.30+.48*y*p.normal.x,.05+z/.313+.38*y*p.normal.z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o)
    return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    mats(out);objs=[mesh(*g) for g in parts()]
    objs[0]["reference"]="External wet-discharge collector informed by Filtrol and PlanetCare official images. Original cylindrical amber bowl, gasket, geometric apertures, supplier bends and service cage."
    objs[0]["scope"]="Static representation. No claims of filtration grade, efficiency, flow, leakage, pressure, compatible drain system, safety, or manufacture."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H318 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=13:raise ValueError(f"unexpected component count {len(obs)}")
    return sc,obs

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                              [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt)
    n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        v=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or v<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"invalid solid: {name}, signed volume {v}")
        n+=len(bm.verts);bm.free()
    find=lambda s:next(o for k,o in obs.items() if s in k)
    P=find("tea-clear")
    verts=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(verts,axis=0)*1000
    if not (211.<dim[0]<216. and 138.<dim[1]<141. and 290.<dim[2]<293.):
        raise ValueError(f"overall geometry size {dim}")
    C=bvh(P);L=bvh(find("twist grip"));K=bvh(find("porous cage"));H=bvh(find("edge collar"))
    clearance=[]
    for z in (.078,.103,.129,.154,.181,.203,.208):
        for j in range(16):
            a=2*pi*j/16.;d=(cos(a),sin(a),0.)
            p=C.ray_cast((0.,0.,z),d,.063)[0]
            if p is None or not .0524<(p.x*p.x+p.y*p.y)**.5<.055:
                raise ValueError(f"cup inner wall wrong at {z,a}")
            q=.0348+.00305*(z-LO)/(HI-LO)
            clearance.append((p.x*p.x+p.y*p.y)**.5-q)
    for r in (0.,.007,.010,.033,.048):
        if C.ray_cast((r,0.,.231),(0.,0.,-1.),.019)[0] is not None:
            raise ValueError(f"blocked removable cup top at r={r}")
    for x,y in ((0.,0.),(.006,0.),(-.006,0.),(0.,.006),(0.,-.006)):
        if C.ray_cast((x,y,.032),(0.,0.,1.),.025)[0] is not None:
            raise ValueError("bowl bottom drain shoulder not open")
        if L.ray_cast((x,y,.254),(0.,0.,-1.),.036)[0] is not None or H.ray_cast(
                          (x,y,.231),(0.,0.,-1.),.029)[0] is not None:
            raise ValueError("top feed or removable cartridge throat not open")
    seated=[]
    for j in range(16):
        a=2*pi*j/16.;x,y=.0526*cos(a),.0526*sin(a)
        h=H.ray_cast((x,y,.212),(0.,0.,1.),.016)[0]
        b=C.ray_cast((x,y,.2239),(0.,0.,-1.),.020)[0]
        if h is None or b is None or not -.00005<h.z-b.z<.00160:
            raise ValueError("actual removable cartridge rim or molded support seat missing")
        seated.append(h.z-b.z)
    swept=[];bend_wall=[]
    for tag,x,z,sgn in (("inlet",-0.120,.277,1),("outlet",.107,.013,-1)):
        A=bvh(find(tag+" bend"));B=bvh(find(tag+" feather"))
        for y,dz in ((0.,0.),(.006,0.),(-.006,0.),(0.,.006),(0.,-.006)):
            for T in (A,B):
                if T.ray_cast((x,y,z+dz),(sgn,0.,0.),.041)[0] is not None:
                    raise ValueError(f"hose end {tag} obstructs the lumen")
            swept.append(tag)
        inlet=(tag=="inlet")
        for xc,zc,t in bend_axis(inlet)[6:55:8]:
            for a in (0.,pi/2,pi,3*pi/2):
                d=((sin(t) if inlet else cos(t))*cos(a),sin(a),
                   (cos(t) if inlet else sin(t))*cos(a))
                q,_,_,r=A.ray_cast((xc,0.,zc),d,.017)
                if q is None or not .00890<r<.00913:raise ValueError("actual elbow inner radius invalid")
                bend_wall.append(r)
    open_count=0;closed_count=0
    allz=(HI-LO)/ROWS
    for j in range(ROWS):
        z=LO+allz*(j+.5)
        for k in range(COLS):
            a=2*pi*(k+.5)/COLS;d=(cos(a),sin(a),0.)
            hit=K.ray_cast((0.,0.,z),d,.042)[0]
            if k%20==0:
                if hit is None:raise ValueError(f"missing continuous screen rib {j,k}")
                closed_count+=1
            else:
                if hit is not None:raise ValueError(f"blocked true screen aperture {j,k}")
                open_count+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            gltf=json.loads(f.read(n0))
        if len(gltf.get("images",[]))!=2 or any("bufferView" not in k for k in gltf["images"]):
            raise ValueError("portable finish textures missing")
        Pm=next(m for m in gltf["materials"] if "honey haze" in m["name"])
        ext=Pm.get("extensions",{}).get("KHR_materials_transmission",{})
        if ext.get("transmissionFactor",0.)<.88:raise ValueError("portable translucent chamber missing")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=n,
                measured_through_apertures=open_count,support_web_probes=closed_count,
                independent_hose_entry_probes=len(swept),bent_bore_radius_probes=len(bend_wall),
                minimum_bore_radius_mm=round(min(bend_wall)*1000,3),
                wall_and_removal_probes=len(clearance),seated_removable_rim_probes=len(seated),
                minimum_radial_wall_to_cage_mm=round(min(clearance)*1000,3),
                bowl_mouth_probes=5,bowl_drain_probes=5,cartridge_inlet_path_probes=5,
                notes="Geometric representations only, not filtration or operational performance.")

def move_part(o,x=0.,y=0.,z=0.):
    W=o.matrix_world.copy();W.translation.x+=x;W.translation.y+=y;W.translation.z+=z
    o.matrix_world=W

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.location.z=-.003
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.126,.099,.076,1.)
    if view=="service":
        for n,o in obs.items():
            if "service cartridge" in n:
                move_part(o,x=-.108,y=-.045,z=-.061)
            elif "bowl" in n or "outlet" in n:
                move_part(o,x=.126,y=-.012)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.18
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.230,.215,.203,1.)
    bg.inputs["Strength"].default_value=.17
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.268,-.167,.359);o.data.energy=27.;o.data.size=.235;o.data.size_y=.115
        elif o.location.y>0:
            o.location=(.227,.197,.317);o.data.energy=19.;o.data.size=.281;o.data.size_y=.073
        else:
            o.location=(.220,-.272,.181);o.data.energy=3.00;o.data.size=.170;o.data.size_y=.195
        orient(o,(0.,0.,.146))
    opts={
      "hero":((.268,-.440,.301),(-.001,.012,.146),.381),
      "detail":((.202,-.378,.225),(-.013,.009,.176),.239),
      "service":((.231,-.463,.288),(.037,-.007,.132),.469),
    }
    loc,focus,scale=opts[view];cam.location=loc;orient(cam,focus)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=7
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","detail","service"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=64)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve();out=p/"assets"/"Studio"/ID/a.revision
    if not (p/"DOT_TASK.md").is_file() or not out.parent.parent.is_dir():raise ValueError("pass actual project")
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
