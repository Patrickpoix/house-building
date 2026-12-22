"""H315 perforated press-through textile shoe for existing virtual iron A196.

-- build r01 --project <actual project>
-- render r01 --project <actual project> --format blend --view hero
-- render r01 --project <actual project> --format blend --view steam
-- render r01 --project <actual project> --format glb --view fit

The existing A196 is read only and is never packed into H315.
Reference mechanism only: Laurastar Lift+/Xtra and BSH Protect soleplate.
This is a textile accessory scene asset, not a thermal or product claim.
"""
import argparse
import json
from math import cos,pi,sin,sqrt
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

ID="H315"
YMIN,YMAX=-.137,.121
TOP=.00240
IRON_LIFT=.00205
VENT_ROWS=(-.039,-.015,.010,.035,.061,.084)
VENTS=[(sgn*(.025+(y+.04)*.11),y) for y in VENT_ROWS for sgn in (-1,1)]
YVAL=(-.137,-.1335,-.128,-.120,-.108,-.092,-.078,-.063,-.051,
      -.027,-.0025,.0225,.048,.0725,.096,.105,.113,.118,.121)
WVAL=(.0025,.0071,.0103,.0137,.0184,.0272,.0340,.0403,.0450,
      .0535,.0613,.0675,.0732,.0764,.0769,.0734,.0686,.0580,.0465)
CROSS=4
M={}

def width(y):
    return float(np.interp(y,YVAL,WVAL))

def die_edges(y):
    w=width(y)
    c=min(.025+(y+.04)*.11,w*.62)
    r=min(.008,w*.21)
    return [-w,-c-r,-c+r,c-r,c+r,w]

def sheet():
    verts=[]; faces=[]; indices={}
    def index(x,y,z):
        k=round(x,10),round(y,10),z
        if k not in indices:
            indices[k]=len(verts);verts.append((x,y,z))
        return indices[k]
    def quad(b,t):
        faces.extend((b,tuple(reversed(t))))
    for row,(ya,yb) in enumerate(zip(YVAL,YVAL[1:])):
        b0,b1=die_edges(ya),die_edges(yb)
        yc=(ya+yb)/2
        vrow=min(VENT_ROWS,key=lambda v:abs(v-yc))
        for k in range(5):
            corners=((b0[k],ya),(b0[k+1],ya),(b1[k+1],yb),(b1[k],yb))
            perimeter=[]
            for side,(a,b) in enumerate(zip(corners,corners[1:]+corners[:1])):
                for j in range(CROSS):
                    t=j/CROSS;perimeter.append(((1-t)*a[0]+t*b[0],(1-t)*a[1]+t*b[1]))
            lower=[index(x,y,0.) for x,y in perimeter]
            upper=[index(x,y,TOP) for x,y in perimeter]
            for edge in ([0] if row==0 else [])+([1] if k==4 else [])+([2] if row==len(YVAL)-2 else [])+([3] if k==0 else []):
                for j in range(edge*CROSS,(edge+1)*CROSS):
                    n=(j+1)%(CROSS*4)
                    faces.append((lower[n],lower[j],upper[j],upper[n]))
            if 8<=row<14 and k in (1,3):
                vx=(-1 if k==1 else 1)*(.025+(vrow+.04)*.11)
                inner=[]
                for x,y in perimeter:
                    dx=(x-vx)/.008;dy=(y-vrow)/.012
                    norm=sqrt(dx*dx+dy*dy)
                    inner.append((vx+.00285*dx/norm,vrow+.00490*dy/norm))
                # The bevel at each end is geometry, not texture.
                rings=[]
                for z,scale in ((0.,1.),(.00032,.84),(TOP-.00032,.84),(TOP,1.)):
                    rings.append([index(vx+(x-vx)*scale,vrow+(y-vrow)*scale,z) for x,y in inner])
                for j in range(len(lower)):
                    n=(j+1)%len(lower)
                    quad((lower[j],lower[n],rings[0][n],rings[0][j]),
                         (upper[j],upper[n],rings[-1][n],rings[-1][j]))
                    for lo,hi in zip(rings,rings[1:]):
                        faces.append((lo[j],lo[n],hi[n],hi[j]))
            else:
                mx=sum(x for x,y in corners)*.25;my=yc
                s=index(mx,my,0.);t=index(mx,my,TOP)
                for j in range(len(lower)):
                    n=(j+1)%len(lower)
                    quad((s,lower[j],lower[n]),(t,upper[j],upper[n]))
    return verts,faces

def perimeter():
    ys=sorted({*(float(y) for y in np.linspace(YMIN,YMAX,123)),*YVAL})
    p=[(width(y),y) for y in ys]+[(-width(y),y) for y in reversed(ys)]
    # Subdivide the flat toe and rounded-rectangle heel closing edges.
    full=[]
    for (x,y),(X,Y) in zip(p,p[1:]+p[:1]):
        n=15 if Y==y else 1
        for j in range(n):
            t=j/n;full.append((x+(X-x)*t,y+(Y-y)*t))
    return full

def rolled_lip():
    p=perimeter();v=[];n=len(p)
    # Circumferential return seam. The folded lip encroaches only at the
    # bottom edge; its rectangular inner rim leaves the A196 sole free.
    for dx,dy,z in ((-.0018,.998,.0018),(.0014,1.010,.0019),
                    (.0031,1.014,.0035),(.00315,1.013,.0059),
                    (.00225,1.007,.0079),(.00065,1.003,.0087),
                    (-.0002,1.000,.0072),(-.00015,1.001,.0043)):
        for x,y in p:
            # Smooth outside offset over each end segment, to avoid a
            # duplicated center point where the two heel halves meet.
            v.append((x*(1+dx/max(width(y),.003)),y*dy,z))
    f=[]
    for i in range(8):
        for j in range(n):
            f.append((i*n+j,i*n+(j+1)%n,((i+1)%8)*n+(j+1)%n,((i+1)%8)*n+j))
    return v,f

def rounded_profile(pts,r=.16,steps=6):
    # Percentage-radius round corner; compatible with asymmetric cross-sections.
    out=[]
    for i,b in enumerate(pts):
        a,c=pts[i-1],pts[(i+1)%len(pts)]
        for k in range(steps):
            t=k/(steps-1)
            out.append(tuple(b[k]+r*((1-t)**2*(a[k]-b[k])+t*t*(c[k]-b[k]))
                             for k in range(len(b))))
    return out

def shell_sections(rings):
    n=len(rings[0]);v=sum(rings,[]);f=[]
    for i in range(len(rings)-1):
        for j in range(n):
            f.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
    # Nonplanar quad strip end caps use authored ear-like fan only for these
    # convex ribbons. The S-latch uses an actual polygon end cap instead.
    f.append(tuple(reversed(range(n))))
    f.append(tuple((len(rings)-1)*n+j for j in range(n)))
    return v,f

def toe():
    # Stamped wrap-up foot, undercut pocket and rounded holding brow.
    # Shell front curve is broader at the working edge than at its stem.
    poly=rounded_profile([(-.1385,.003),(-.1395,.0108),(-.1374,.0189),
             (-.1292,.0228),(-.1082,.0222),(-.1051,.0205),
             (-.1084,.01765),(-.1250,.0180),(-.1344,.0151),
             (-.1354,.0095),(-.1340,.0034)],.19,7)
    # The A196 polymer shoulder starts behind the short pop-over catch.
    return shell_sections([[(q*(.0117+.0109*(y+.1385)/.0334),
                             (y if y<=-.135 else -.135+.214*(y+.135))+.0032*q*q,
                             z-.00115*q*q) for y,z in poly]
                           for q in np.linspace(-1.,1.,29)])

def spring():
    # Independently curved heel tongue with positive underhook and spring tail.
    # The last rear section touches the heel rim, but never the groove interior.
    p=rounded_profile([(.1176,.0050),(.1228,.0052),(.1260,.0194),(.1243,.0287),
           (.1200,.0321),(.1135,.0318),(.1074,.0258),(.1049,.0227),
           (.1030,.0198),(.1069,.0180),(.1150,.0219),(.1181,.0248),
           (.1213,.0247),(.1217,.0192)],.16,7)
    return shell_sections([[(q*(.021+.0015*sin(pi*(y-.103)/.023)),
                             .1121+(y-.103)*.30 if y<.116 else y,
                             z-.00065*q*q) for y,z in p]
                           for q in np.linspace(-1.,1.,21)])

def tab():
    p=rounded_profile([(.1158,.0278),(.1314,.0278),(.1350,.0303),
                       (.1338,.0341),(.1303,.0371),(.1176,.0366),(.1140,.0338)],.2,8)
    return shell_sections([[(q*(.022+.0024*cos((y-.122)*50)),y-.0014*q*q,z-.0017*q*q)
                             for y,z in p] for q in np.linspace(-1.,1.,17)])

def make_mats(out):
    for key,name,c,r,m in (
        ("face","H315 graphite ceramic-look garment glide face",(.111,.126,.123),.43,.18),
        ("rim","H315 warm cocoa flared shoulder",(.274,.163,.110),.43,.26),
        ("clip","H315 champagne spring metal",(.352,.286,.210),.37,.65),
        ("tab","H315 driftwood thumb tab",(.352,.210,.134),.59,.07)):
        mat=bpy.data.materials.new(name);mat.diffuse_color=(*c,1.)
        mat.use_nodes=True;node=mat.node_tree.nodes["Principled BSDF"]
        node.inputs["Base Color"].default_value=mat.diffuse_color
        node.inputs["Roughness"].default_value=r
        node.inputs["Metallic"].default_value=m
        node.inputs["Specular IOR Level"].default_value=.34
        M[key]=mat
    tex_dir=out/"textures";tex_dir.mkdir()
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:];y=x.T
    grit=.43+.034*np.sin(2*pi*(479*x+322*y)+.12*np.sin(71*x))*np.sin(2*pi*(349*x-461*y))
    grit+=.014*np.sin(2*pi*(925*x+31*y))
    im=image_from_values("H315 pressed glide face roughness",grit,tex_dir/"H315_pressed_roughness.png","Non-Color")
    nt=M["face"].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
    nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,geo,key):
    v,f=geo;me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free();me.update()
    me.materials.append(M[key])
    uv=me.uv_layers.new(name="Surface UV")
    for face in me.polygons:
        face.use_smooth=abs(face.normal.z)<.95 and len(face.vertices)<=4
        for k in face.loop_indices:
            x,y,z=me.vertices[me.loops[k].vertex_index].co
            uv.data[k].uv=(.5+x/.18+.24*z*face.normal.x,.5+y/.30+.8*z*face.normal.y)
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o

def build(out,project):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    make_mats(out)
    face=mesh("H315 12-vent garment glide face",sheet(),"face")
    mesh("H315 folded perimeter shoulder",rolled_lip(),"rim")
    mesh("H315 forward toe pocket",toe(),"rim")
    mesh("H315 formed rear latch spring",spring(),"clip")
    mesh("H315 thumb release tab",tab(),"tab")
    face["reference"]="Laurastar Lift+/Xtra official protective shoe photo and BSH Protect manual for toe / spring sequence; original shape, warm colorway, and stagger boundary-fit around A196."
    face["use"]="Clip-on textile shoe worn during pressing; not a parking rest; geometric display only, no real compatibility, thermal or steam-performance claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=face
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,project,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print("H315 "+fmt+" "+json.dumps(report),flush=True)

def open_asset(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obj={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obj)!=5:raise ValueError(f"unexpected part count {len(obj)}")
    return sc,obj

def tree(o,lift=0.):
    transform=Matrix.Translation((0.,0.,lift)) @ o.matrix_world
    return BVHTree.FromPolygons([transform @ v.co for v in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def import_iron(project):
    before=set(bpy.context.scene.objects)
    p=project/"assets"/"A196"/"A196.glb"
    if not p.is_file():raise FileNotFoundError(p)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    obs=[o for o in bpy.context.scene.objects if o not in before]
    sole=next(o for o in obs if o.type=="MESH" and "独立压合底板" in o.name)
    return obs,sole

def audit(out,project,fmt):
    sc,obs=open_asset(out,fmt)
    def find(s):return next(v for k,v in obs.items() if s in k)
    face,rim,nose,clip,tab=(find(s) for s in ("glide face","perimeter shoulder","toe pocket","latch spring","thumb release"))
    mesh_report={}
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        f=list(bm.faces);vol=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or vol<=0 or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1e-13 for p in f):
            raise ValueError(f"invalid part {name}: signed volume {vol}")
        mesh_report[name]=dict(vertices=len(bm.verts),volume_mm3=round(vol*1e9,2))
        bm.free()
    verts=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(verts,axis=0)*1e3
    if not (157.<dim[0]<162. and 271.<dim[1]<278. and 35.<dim[2]<37.5):
        raise ValueError(f"overall bound mismatch {dim}")
    S=tree(face);N=tree(nose);C=tree(clip);T=tree(tab)
    openings=0;seams=0
    for x,y in VENTS:
        for dx,dy in ((0.,0.),(.00125,0.),(-.00125,0.),(0.,.00260),(0.,-.00260)):
            if S.ray_cast((x+dx,y+dy,-.003),(0,0,1),.009)[0] is not None:
                raise ValueError(f"blocked shoe steam port at {x,y,dx,dy}")
            openings+=1
        for dx in (-.0034,.0034):
            if S.ray_cast((x+dx,y,.005),(0,0,-1),.008)[0] is None:
                raise ValueError(f"port surround is absent at {x,y}")
            seams+=1
    original,sole=import_iron(project);A=tree(sole)
    outer=next(o for o in original if o.type=="MESH" and "隔热外壳" in o.name)
    housing=tree(outer,IRON_LIFT)
    clip_intersections=sum(len(housing.overlap(s)) for s in (N,C,T))
    if clip_intersections:
        raise ValueError(f"catch has {clip_intersections} intersections with actual A196 outer housing")
    deck_seat=[]
    for y in (-.105,-.091,-.073,-.054,-.035,-.013,.010,.032,.052,.074,.092,.106):
        for x in (-width(y)*.31,0.,width(y)*.31):
            a=A.ray_cast((x,y,-.012),(0,0,1),.04)[0]
            b=S.ray_cast((x,y,.008),(0,0,-1),.010)[0]
            if a is None or b is None or not .0001<a.z+IRON_LIFT-b.z<.0012:
                raise ValueError(f"actual underside/glide face stand-off fails at {x,y}: {a}, {b}")
            deck_seat.append(a.z+IRON_LIFT-b.z)
    source_vents=[]
    for x,y in VENTS:
        recessed=A.ray_cast((x,y,-.012),(0,0,1),.04)[0]
        next_to=A.ray_cast((x*.81,y,-.012),(0,0,1),.04)[0]
        if recessed is None or next_to is None or recessed.z-next_to.z<.0024:
            raise ValueError(f"expected original A196 recessed steam port not located at {x,y}")
        source_vents.append(recessed.z-next_to.z)
    def clip_overlap(which,samples):
        result=[]
        for x,y in samples:
            ia=A.ray_cast((x,y,.045),(0,0,-1),.06)[0]
            pg=which.ray_cast((x,y,.0168),(0,0,1),.018)[0]
            if ia is None or pg is None or not .00012<pg.z-(ia.z+IRON_LIFT)<.014:
                raise ValueError(f"installed retaining overlap fails {(x,y,ia,pg)}")
            result.append((pg.z-(ia.z+IRON_LIFT))*1e3)
        return result
    forward=clip_overlap(N,((-.0013,-.1295),(0.,-.1300),(.0013,-.1295),(0.,-.1292)))
    rear=clip_overlap(C,((-.010,.113),(0.,.113),(.010,.113)))
    for x in (-.017,0.,.017):
        if C.ray_cast((x,.121,.006),(0,0,1),.036)[0] is None or T.ray_cast((x,.121,.025),(0,0,1),.014)[0] is None:
            raise ValueError("press tab or support tongue missing")
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            gltf=json.loads(f.read(n0))
        if not gltf.get("images") or any("bufferView" not in k for k in gltf["images"]) or not any(
              "metallicRoughnessTexture" in m.get("pbrMetallicRoughness",{}) for m in gltf.get("materials",[])):
            raise ValueError("glide finish not embedded")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),parts=mesh_report,
                open_steam_windows=len(VENTS),through_window_rays=openings,between_window_wall_rays=seams,
                actual_A196_sole_seat_probes=len(deck_seat),min_seat_gap_mm=round(min(deck_seat)*1e3,3),
                verified_alignment_with_actual_A196_port_recesses=len(source_vents),
                minimum_actual_A196_port_depth_mm=round(min(source_vents)*1e3,3),
                actual_A196_housing_clip_intersections=clip_intersections,
                front_hook_clearance_range_mm=[round(min(forward),3),round(max(forward),3)],
                rear_hook_clearance_range_mm=[round(min(rear),3),round(max(rear),3)],
                notes="Geometric evidence only; no thermal, mechanical retention, compatibility or steam-flow claim.")

def place_iron(project):
    obs,_=import_iron(project)
    for o in obs:
        if o.parent not in obs:
            mt=o.matrix_world.copy();mt.translation.z+=IRON_LIFT;o.matrix_world=mt
    bpy.context.view_layer.update()
    for o in obs:
        if o.type!="MESH":continue
        if "插头" in o.name:
            mt=o.matrix_world.copy();mt.translation.z-=IRON_LIFT;o.matrix_world=mt
        elif "盘绕" in o.name:
            W=o.matrix_world.copy();I=W.inverted()
            for v in o.data.vertices:
                p=W@v.co;p.z-=IRON_LIFT*min(1.,max(0.,(p.y-.123)/.065));v.co=I@p

def render(out,project,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=open_asset(out,fmt)
    if view=="fit":
        place_iron(project)
    if view=="steam":
        Q=Matrix.Rotation(2.68,4,"X")@Matrix.Rotation(-.13,4,"Z")
        bottom=min((Q @ o.matrix_world @ v.co).z for o in obs.values() for v in o.data.vertices)
        for o in obs.values():o.matrix_world=Matrix.Translation((0.,0.,.005-bottom))@Q@o.matrix_world
        bpy.context.view_layer.update()
    cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and not o.name.startswith(("H315","蒸汽熨斗")))
    m=stage.data.materials[0];m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.151,.118,.090,1.)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.27
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.239,.214,.193,1.)
    bg.inputs["Strength"].default_value=.18
    z=.055 if view in ("fit","steam") else .010
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.202,-.151,.255);o.data.energy=16.0;o.data.size=.20;o.data.size_y=.092
        elif o.location.y>0:
            o.location=(.144,.222,.190);o.data.energy=7.8;o.data.size=.25;o.data.size_y=.055
        else:
            o.location=(.146,-.175,.126);o.data.energy=2.0;o.data.size=.150;o.data.size_y=.120
        orient(o,(0.,0.,z))
    views={
      "hero":((.196,.291,.223),(-.001,-.002,.012),.325),
      "steam":((.185,-.265,.301),(.000,-.001,.087),.300),
      "fit":((.308,.348,.250),(.041,.031,.065),.383),
    }
    loc,focus,scale=views[view]
    cam.location=loc;orient(cam,focus);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.82)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=5
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","steam","fit"),default="hero")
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
