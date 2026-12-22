"""H317 modern two-port floor shoe dryer, an original static scene asset.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view ports
-- render r01 --project <project> --format glb --view fitted

A166 slippers are checked and instanced temporarily in memory; they are not
included in exports. No fan, heating, electrical, airflow or safety claims.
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
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H317"
X=(-.074,.074)
THROAT_Y=.031
ROOF=.2698
FIT_Y=-.009
FIT_APEX_Y=-.019
N=96
M={}

def rounded(a,b,r):
    return [(x+r*cos(t),y+r*sin(t))
            for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
            for j in range(24) for t in ((i+j/23)*pi/2,)]

def rings(layers,close=False):
    n=len(layers[0]);v=sum(layers,[]);f=[]
    for i in range(len(layers) if close else len(layers)-1):
        a,b=i*n,((i+1)%len(layers))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not close:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def box(x,y,z,a,b,h,r):
    k=min(.22*h,.35*r)
    return rings([[(x+u,y+v,Z) for u,v in rounded(a/2-d,b/2-d,r-d)]
                  for Z,d in ((z-h/2,k),(z-h/2+k,0.),(z+h/2-k,0.),(z+h/2,k))])

def spinner(x,y,sec,side="z",closed=False,n=96,flute=0.,flute_n=20):
    def one(z,r,t):
        r+=flute*cos(flute_n*t)
        if side=="z":return x+r*cos(t),y+r*sin(t),z
        return x+r*cos(t),z,y+r*sin(t)
    return rings([[one(z,r,2*pi*j/n) for j in range(n)] for z,r in sec],closed)

def plinth():
    # The bottom is a true open underbody, 8mm up on its four feet.
    p=((.149,.090,.007,.024),(.156,.096,.009,.026),
       (.162,.102,.014,.030),(.163,.103,.024,.031),
       (.160,.100,.036,.029),(.153,.094,.046,.026),
       (.148,.089,.0475,.024),(.146,.087,.0455,.023),
       (.148,.090,.038,.023),(.150,.092,.027,.024),
       (.150,.092,.015,.024),(.145,.087,.009,.023))
    return rings([[(a,b-.006,z) for a,b in rounded(x,y,r)] for x,y,z,r in p],True)

def top(x):
    # Two resin landings join at the control strip; each proper inner
    # geometry has a passage for a duct, rather than a textured socket.
    offset=.004 if x>0. else -.004
    def R(a,b,r,z):return [(x+offset+u,v-.005,z) for u,v in rounded(a,b,r)]
    def C(a,b,z):
        return [(x+a*cos(t),THROAT_Y+b*sin(t),z) for j in range(N) for t in (2*pi*j/N,)]
    return rings([R(.074,.089,.022,.042),R(.076,.093,.023,.045),
                  R(.076,.093,.023,.049),R(.071,.088,.022,.0545),
                  C(.0270,.0275,.0545),C(.0238,.0250,.0517),
                  C(.0234,.0240,.0470),C(.0237,.0245,.042)],True)

def trace():
    path=[(THROAT_Y,z,0.,r,r*.98) for z,r in ((.039,.0228),(.043,.0232),
                 (.051,.023),(.070,.0216),(.088,.0208),(.113,.0202),(.140,.0197),
                 (.168,.0199),(.190,.0203),(.204,.0208))]
    path.append((THROAT_Y,.209,0.,.0208,.0204))
    for a in np.linspace(0.,pi/2,45)[1:]:
        y=THROAT_Y-.050*(1.-cos(a));z=.209+.050*sin(a)
        path.append((y,z,a,.0208-.0021*(a/(pi/2)),.0204-.0096*(a/(pi/2))))
    start=len(path)-1
    for j in range(1,31):
        t=j/30
        path.append((-.019-.057*t,.259-.0028*t,pi/2,.0187-.0051*t,.0108-.00165*t))
    return path,start

def duct(x):
    path,start=trace();n=len(path)
    V=[]
    for inward in (False,True):
        for y,z,a,A,B in path:
            d=.00255 if inward else 0.
            V.extend((x+(A-d)*cos(t),y+(B-d)*cos(a)*sin(t),z+(B-d)*sin(a)*sin(t))
                     for j in range(N) for t in (2*pi*j/N,))
    slots=((3,6),(9,12),(15,18),(21,24))
    skipped={(start+k,j) for a,b in slots for k in range(a,b)
             for j in range(N) if j<5 or j>=N-5 or N//2-5<=j<N//2+5}
    W=n*N;f=[]
    for i in range(n-1):
        for j in range(N):
            if (i,j) in skipped:continue
            k=(j+1)%N;q=(i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j)
            f.extend((q,tuple(v+W for v in reversed(q))))
            edges=((i-1,j),(i,k),(i+1,j),(i,(j-1)%N))
            for e,(a,b) in zip(edges,zip(q,q[1:]+q[:1])):
                if e in skipped:f.append((b,a,a+W,b+W))
    for r in (0,n-1):
        j0=r*N
        for j in range(N):
            a=j0+j;b=j0+(j+1)%N;f.append((a,b,b+W,a+W))
    # A few interior nodes lie fully inside the omitted panels. Keep
    # only nodes used by shell and perimeter, including within the bore.
    used=sorted({p for q in f for p in q});d={g:j for j,g in enumerate(used)}
    return [V[j] for j in used],[tuple(d[j] for j in q) for q in f]

def rear_intake():
    # A physically opened stem of inlet air between the floor and
    # hanging vanes. Each vane is rooted in the support crossrail.
    return [box(-.089+.0127*j,.067,.022,.0040,.026,.021,.0015)
            for j in range(15)]

def parts():
    o=[
      ("H317 oat undercarriage continuous open skirt",plinth(),"body"),
      ("H317 left baked clay deck with real mounting aperture",top(X[0]),"clay"),
      ("H317 right baked clay deck with real mounting aperture",top(X[1]),"clay"),
      ("H317 inset slim control island",box(0,-.028,.0552,.045,.106,.009,.008),"dark"),
      ("H317 tactile rotary face",spinner(0,-.057,((.059,.014),(.061,.019),
                       (.069,.019),(.073,.018),(.074,.0155)),flute=.00059),"brass"),
      ("H317 marker insert",box(0,-.050,.0749,.00145,.0072,.0017,.00051),"ivory"),
      ("H317 non-emitting recessed indicator pearl",spinner(0,.006,((.059,.004),(.060,.005),
                       (.062,.005),(.063,.004)),n=48),"ivory"),
      ("H317 rear intake hanging crossrail",box(0,.069,.034,.219,.022,.010,.004),"dark"),
      ("H317 rear inset round connector housing",spinner(.112,.022,((.089,.0077),
            (.089,.012),(.090,.014),(.097,.014),(.100,.013),(.100,.0062),(.091,.0062)),"y",True),"dark")
    ]
    o.extend((f"H317 intake vane {j+1:02}",g,"dark") for j,g in enumerate(rear_intake()))
    for i,x in enumerate(X):
        side=("left","right")[i]
        o.append((f"H317 {side} continuous bent shoe support duct",duct(x),"sage"))
        o.append((f"H317 {side} terracotta collar ring",spinner(x,THROAT_Y,
                  ((.0522,.022),(.0522,.029),(.054,.030),(.059,.029),(.062,.025),
                   (.061,.022)),closed=True),"clay"))
        for s in (-1,1):
            o.append((f"H317 {side} silicone floor foot {s:+d}",
                       box(x*1.55,s*.065-.006,.0047,.036,.028,.0094,.0072),"dark"))
    for j in range(17):
        t=j/16*1.63*pi+.685*pi
        x,y=.0205*cos(t),-.057+.0205*sin(t)
        if abs(x)>.0204:continue
        o.append((f"H317 dial graduation {j+1:02}",box(x,y,.0601,.0011,.0022,.00125,.0004),"ivory"))
    return o

def mats(out):
    for key,label,c,rough,metal in (
         ("body","H317 warm oat molded body",(.592,.509,.402),.53,.04),
         ("clay","H317 dusty clay port platform",(.374,.203,.146),.52,.06),
         ("sage","H317 soft gray-sage satin ducts",(.178,.237,.199),.51,.07),
         ("dark","H317 smoked olive detail",(.100,.109,.089),.65,.05),
         ("brass","H317 warm brushed pewter dial",(.430,.364,.256),.44,.63),
         ("ivory","H317 chalk white engraved markings",(.687,.609,.474),.59,.02)):
        m=bpy.data.materials.new(label);m.diffuse_color=(*c,1.0);m.use_nodes=True
        P=m.node_tree.nodes["Principled BSDF"];P.inputs["Base Color"].default_value=m.diffuse_color
        P.inputs["Metallic"].default_value=metal;P.inputs["Roughness"].default_value=rough
        P.inputs["Specular IOR Level"].default_value=.32;M[key]=m
    d=out/"textures";d.mkdir()
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:];v=u.T
    A=.51+.030*np.sin(2*pi*(397*u+191*v)+.08*np.sin(17*u))*np.sin(2*pi*(217*u-511*v))
    B=.53+.032*np.sin(2*pi*(113*u+477*v))*np.sin(2*pi*(572*u-112*v))+.015*np.cos(2*pi*(17*u+682*v))
    for key,title,data in (("sage","H317 baked duct satin pores",A),("body","H317 baked clamshell matte pores",B)):
        im=image_from_values(title,data,d/(key+"_rough.png"),"Non-Color")
        nt=M[key].node_tree;node=nt.nodes.new("ShaderNodeTexImage");node.image=im
        nt.links.new(node.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,key):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[key])
    uv=d.uv_layers.new(name="Calibrated PBR UV")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4 and not ("Marker" in name or "graduation" in name)
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.36+.45*z*p.normal.x,.5+y/.29+.56*z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o)
    return o

def build(out,project):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    mats(out);objs=[mesh(*g) for g in parts()]
    objs[0]["reference"]="PEET footwear DryPorts and DryGuy Footwear Dryer suggest two genuinely entering vented nozzles. Original curved head, palette, molding and local geometry."
    objs[0]["scope"]="Static household model. No heating, airflow, electricity, use safety, timing, or real footwear compatibility claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,project,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print("H317 "+fmt+" "+json.dumps(d),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=47:raise ValueError(f"unexpected individual assembly count {len(obs)}")
    return sc,obs

def tree(o,W=None):
    if W is None:W=o.matrix_world
    return BVHTree.FromPolygons([W @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def original_pair(project):
    before=set(bpy.context.scene.objects)
    p=project/"assets"/"A166"/"A166.glb"
    if not p.is_file():raise FileNotFoundError(p)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    obs=[o for o in bpy.context.scene.objects if o not in before]
    return obs

def fit_positions(project,ducts,pose=False):
    obs=original_pair(project)
    results=[]
    for label,x,D in zip(("左鞋","右鞋"),X,ducts):
        shoes=[o for o in obs if o.type=="MESH" and o.name.startswith(label)]
        U=next(o for o in shoes if "整毡鞋面" in o.name)
        B=next(o for o in shoes if "压实鞋床" in o.name)
        N=next(o for o in shoes if "成型防滑外底" in o.name)
        L=U.matrix_world.inverted()
        B0=tree(B,L @ B.matrix_world)
        local_y=FIT_APEX_Y-FIT_Y
        p=B0.ray_cast((0.,local_y,.085),(0.,0.,-1.),.095)[0]
        if p is None:raise ValueError("actual A166 footbed missing expected contact")
        # The crown offset keeps both curved A166 footbeds above every
        # part of the elbow, allowing the support sample without clipping.
        lift=ROOF+p.z+.00110
        T=Matrix.Translation((x,FIT_Y,lift))@Matrix.Rotation(pi,4,"Y")
        S=tree(U,T @ L @ U.matrix_world);F=tree(B,T @ L @ B.matrix_world)
        G=tree(N,T @ L @ N.matrix_world)
        surface_crossings=len(D.overlap(S))+len(D.overlap(F))+len(D.overlap(G))
        if surface_crossings:raise ValueError(f"actual A166 shoe and supply duct intersect at {x}: {surface_crossings}")
        small=[]
        for dx in (-.0055,0.,.0055):
            for y in (-.024,-.021,-.018):
                lim=D.ray_cast((x+dx,y,.319),(0.,0.,-1.),.080)[0]
                bed=F.ray_cast((x+dx,y,.231),(0.,0.,1.),.085)[0]
                if lim is None or bed is None or not .00002<bed.z-lim.z<.0030:
                    raise ValueError(f"actual A166 rest/chamber separation incorrect: {x,dx,y,lim,bed}")
                small.append((bed.z-lim.z)*1000)
        # A forward outlet is inserted past the vamp opening, not merely
        # pointing at the exterior. That ray meets the inverted inner felt.
        ey=FIT_Y-.055
        entry=D.ray_cast((x,ey,.308),(0.,0.,-1.),.070)[0]
        cover=S.ray_cast((x,ey,.247),(0.,0.,-1.),.070)[0]
        if entry is None or cover is None or not entry.z>cover.z+.010:
            raise ValueError("supply nozzle not aligned inside actual A166 forefoot")
        results.append(dict(side=label,real_seat_samples=len(small),
                            minimum_geometric_air_gap_mm=round(min(small),4),
                            measured_inside_vamp_depth_mm=round((entry.z-cover.z)*1000,3),
                            actual_upper_footbed_sole_intersections=surface_crossings))
        if pose:
            source={o:o.matrix_world.copy() for o in shoes}
            for o in shoes:o.matrix_world=T @ L @ source[o]
    bpy.context.view_layer.update()
    return results

def audit(out,project,fmt):
    sc,obs=load(out,fmt)
    n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        a=min(p.calc_area() for p in bm.faces);v=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or a<1.e-14 or v<=0 or any(not e.is_manifold for e in bm.edges):
            raise ValueError(f"closed mesh failure {name}: {a},{v}")
        n+=len(bm.verts);bm.free()
    V=np.array([tuple(o.matrix_world @ p.co) for o in obs.values() for p in o.data.vertices])
    dim=np.ptp(V,axis=0)*1000
    if not (325.<dim[0]<327. and 205.<dim[1]<215. and 269.<dim[2]<271.):
        raise ValueError(f"unexpected dimensions {dim}")
    find=lambda tag:next(o for k,o in obs.items() if tag in k)
    ducts=[];count=0;closed=0;paths0=0;feet=0
    for side,x in zip(("left","right"),X):
        h=tree(find(side+" continuous bent"));ducts.append(h)
        top=tree(find(side+" baked clay deck"));collar=tree(find(side+" terracotta collar"))
        for dx,dy in ((0.,0.),(.012,0.),(-.012,0.),(0.,.011),(0.,-.011)):
            for source in (h,top,collar):
                if source.ray_cast((x+dx,THROAT_Y+dy,.030),(0.,0.,1.),.165)[0] is not None:
                    raise ValueError(f"blocked vertical duct path at {x,dx,dy}")
            paths0+=1
        for dx,dz in ((0.,0.),(.006,0.),(-.006,0.),(0.,.003),(0.,-.003)):
            if h.ray_cast((x+dx,-.083,.2562+dz),(0.,1.,0.),.036)[0] is not None:
                raise ValueError(f"blocked forward outlet {side,dx,dz}")
            paths0+=1
        # Only travel along one side at a time from the lumen centre.
        P,s=trace()
        for lo,hi in ((3,6),(9,12),(15,18),(21,24)):
            k=(lo+hi)//2+s
            y,z,a,A,B=P[k]
            p=h.ray_cast((x,y,z),(1.,0.,0.),.025)[0]
            q=h.ray_cast((x,y,z),(-1.,0.,0.),.025)[0]
            if p is not None or q is not None:raise ValueError(f"side vent closed at {side,k}")
            count+=2
            y,z,*_=P[s+hi+1]
            if h.ray_cast((x,y,z),(1.,0.,0.),.025)[0] is None:raise ValueError("vent bridge missing")
            closed+=1
        for s in (-1,1):
            F=tree(find(f"{side} silicone floor foot {s:+d}"))
            p=F.ray_cast((x*1.55,s*.065-.006,-.006),(0.,0.,1.),.013)[0]
            if p is None or abs(p.z)>1.e-5:raise ValueError("product rests on wrong plane")
            feet+=1
    fits=fit_positions(project,ducts)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            gltf=json.loads(f.read(n0))
        if len(gltf.get("images",[]))!=2 or any("bufferView" not in k for k in gltf["images"]) or not any(
              "metallicRoughnessTexture" in m.get("pbrMetallicRoughness",{}) for m in gltf.get("materials",[])):
            raise ValueError("duct and base finishes not embedded")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),
                welded_vertices=n,independent_hollow_ducts=2,clear_inlet_or_tip_rays=paths0,
                actual_open_side_vents=count,side_bridge_checks=closed,feet_touching_reference=feet,
                actual_A166_fit=fits,notes="Display geometry only; no airflow, thermal, electrical or safety claims.")

def render(out,project,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.130,.098,.075,1.)
    if view=="fitted":
        D=[tree(next(o for k,o in obs.items() if side+" continuous bent" in k)) for side in ("left","right")]
        fit_positions(project,D,True)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.26
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.232,.215,.197,1.)
    bg.inputs["Strength"].default_value=.19
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.331,-.270,.423);o.data.energy=29.;o.data.size=.317;o.data.size_y=.160
        elif o.location.y>0:
            o.location=(.300,.235,.393);o.data.energy=20.;o.data.size=.312;o.data.size_y=.081
        else:
            o.location=(.252,-.321,.243);o.data.energy=5.;o.data.size=.241;o.data.size_y=.174
        orient(o,(.014,-.023,.156))
    opts={
      "hero":((.382,-.469,.383),(.005,-.012,.144),.451),
      "ports":((.271,-.310,.316),(.009,-.002,.225),.301),
      "fitted":((.387,-.460,.368),(.007,-.011,.150),.463),
    }
    loc,focus,scale=opts[view];cam.location=loc;orient(cam,focus)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","ports","fitted"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=64)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve();out=p/"assets"/"Studio"/ID/a.revision
    if not (p/"DOT_TASK.md").is_file() or not out.parent.parent.is_dir():raise ValueError("pass actual project")
    if a.action=="build":build(out,p)
    elif a.action=="audit":print(json.dumps(audit(out,p,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,p,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
