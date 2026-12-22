"""H323 airy single manual-toothbrush stand with fired glaze and drip passages.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view vent
-- render r01 --project <project> --format glb --view fitted

The existing A156 toothbrush is read-only, used only in memory for geometric
fit and the illustration. No electrical, hygiene, load or drying claim.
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

ID="H323"
N=144
K=67
LOW=.00765
TOP=.0516
REST=.0096
FIT_ANGLE=82.
M={}

def loft(r,close=False):
    v=sum(r,[]);n=len(r[0]);f=[]
    for i in range(len(r) if close else len(r)-1):
        a=i*n;b=((i+1)%len(r))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not close:f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def rr(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
        ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
        for j in range(20) for t in ((i+j/19)*pi/2,)]

def box(x,y,z,w,d,h,r):
    k=min(.21*h,.38*r)
    return loft([[(x+u,y+v,Z) for u,v in rr(w/2-a,d/2-a,r-a)]
                 for Z,a in ((z-h/2,k),(z-h/2+k,0.),(z+h/2-k,0.),(z+h/2,k))])

def section(z,ang,inside):
    cz=[LOW,.0087,.0107,.016,.022,.029,.036,.041,.046,.0488,.0506,TOP]
    if inside:
        A=[.0135,.0134,.0131,.0124,.0117,.0111,.0102,.0097,.0098,.0102,.0109,.0112]
        B=[.0092,.0090,.0086,.0084,.0081,.00825,.0084,.0084,.00865,.0089,.00935,.0100]
        a,b=(float(np.interp(z,cz,R)) for R in (A,B))
        x=a*cos(ang);y=b*sin(ang)+.083*(z-.010)
    else:
        A=[.0239,.0252,.0264,.0281,.0287,.0283,.0268,.0240,.0202,.0170,.0147,.0141]
        B=[.0209,.0218,.0229,.0245,.0251,.0251,.0238,.0215,.0181,.0151,.0132,.0125]
        a,b=(float(np.interp(z,cz,R)) for R in (A,B))
        flutter=.00079*cos(3*ang-.48)+.00050*sin(2*ang+.25)
        p=.91
        x=(a+flutter)*np.sign(cos(ang))*abs(cos(ang))**p
        y=(b+flutter*.71)*np.sign(sin(ang))*abs(sin(ang))**p+.0009*sin(z*64.)
    return x,y,z

def side_idx(j):
    return min(abs((j%N)-36),abs((j%N)-108))

def mantle():
    # Two real through-vents in the supported ceramic mantle. The denser
    # longitudinal grid allows each cut side to return into the bore wall.
    vs=[];fs=[]
    ts=np.linspace(LOW,TOP,K)
    for inside in (False,True):
        for i,z0 in enumerate(ts):
            for j in range(N):
                dist=side_idx(j)
                # Shift aperture corners into a gentle portal profile
                # by a local smooth edge lift shared by both surfaces.
                arm=max(0.,min(1.,(dist-5.)/10.))**2 if dist<16 else 0.
                low=max(0.,1.-abs(i-17)/6.)**2
                high=max(0.,1.-abs(i-48)/6.)**2
                z=z0+arm*(.0021*low-.0021*high)
                vs.append(section(z,j*2*pi/N,inside))
    W=len(vs)//2
    blank={(i,j) for i in range(17,48) for j in range(N)
           if (24<=j<48 or 96<=j<120)}
    for i in range(K-1):
        for j in range(N):
            if (i,j) in blank:continue
            k=(j+1)%N;q=(i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j)
            fs.extend((q,tuple(p+W for p in reversed(q))))
            for op,(a,b) in zip(((i-1,j),(i,k),(i+1,j),(i,(j-1)%N)),
                               zip(q,q[1:]+q[:1])):
                if op in blank:fs.append((b,a,a+W,b+W))
    for ring in (0,K-1):
        for j in range(N):
            a=ring*N+j;b=ring*N+(j+1)%N
            fs.append((a,b,b+W,a+W))
    used=sorted(set(q for f in fs for q in f));indices={v:i for i,v in enumerate(used)}
    return [vs[i] for i in used],[tuple(indices[v] for v in f) for f in fs]

def bridge():
    # Low, removable earthenware bridge under the exact manual handle
    # tail. Both parallel channels beside it are truly open vertically.
    return box(0.,0.,.00795,.0288,.0066,.0033,.00135)

def feet():
    return [box(x,y,.00425,.0145,.0110,.0085,.0035) for x,y in ((-.017,-.010),(.017,-.010),(0.,.017))]

def parts():
    return [
      ("H323 through-window sage glazed porcelain mantle",mantle(),"glaze"),
      ("H323 centered unglazed handle landing bridge",bridge(),"earth"),
      *((f"H323 one of three dry-trim ceramic feet {i+1}",g,"earth") for i,g in enumerate(feet())),
    ]

def materials(out):
    for k,n,c,r in (("glaze","H323 sea ash kiln glaze",(.343,.427,.346),.43),
                    ("earth","H323 lightly fired natural buff clay underside",(.462,.332,.232),.66)):
        m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
        p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["IOR"].default_value=1.48
        p.inputs["Specular IOR Level"].default_value=.35
        if k=="glaze":p.inputs["Coat Weight"].default_value=.24;p.inputs["Coat Roughness"].default_value=.31
        M[k]=m
    d=out/"textures";d.mkdir()
    U=np.linspace(0.,1.,2048,dtype=np.float32)[None,:];V=U.T
    g=.50+.06*np.sin(2*pi*(8*U+V+.83*np.sin(11*V)))+.038*np.sin(2*pi*(21*U+8*V))
    p=.5+.5*np.cos(2*pi*(265*U+221*V+.33*np.sin(47*U)))*np.cos(2*pi*(419*U-341*V))
    speck=np.maximum(0.,(p-.86)/.14)**3
    colors=np.stack((.263+.173*g-.072*speck,.344+.184*g-.091*speck,.270+.175*g-.056*speck),axis=-1)
    rough=.438+.028*np.sin(2*pi*(113*U+317*V))*np.sin(2*pi*(388*U-127*V))+.06*speck
    for n,data,space,pl in (("glaze_color",colors,"sRGB","Base Color"),
                             ("glaze_rough",rough,"Non-Color","Roughness")):
        im=image_from_values("H323 authored "+n,data,d/(n+".png"),space)
        nt=M["glaze"].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs[pl])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[k])
    uv=d.uv_layers.new(name="Baked stoneware UV")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.071+2.0*y*p.normal.x,.10+z/.060+.8*y*p.normal.z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out,project):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*s) for s in parts()]
    o[0]["reference"]="MUJI porcelain single-brush stand supports the general category; autonomous original porcelain mantle with paired cored side apertures and underside drainage passages."
    o[0]["scope"]="Passive manual brush stand geometry only. No charging, hygiene, drainage performance, force, safety, or real product compatibility claimed."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,project,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H323 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    bpy.context.view_layer.update()
    d={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(d)!=5:raise ValueError(f"unexpected component count {len(d)}")
    return sc,d

def tree(o,W=None):
    if W is None:W=o.matrix_world
    return BVHTree.FromPolygons([W@p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def load_brush(project):
    before=set(bpy.context.scene.objects)
    p=project/"assets"/"A156"/"A156.glb"
    if not p.is_file():raise FileNotFoundError(p)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    objs=[o for o in bpy.context.scene.objects if o not in before]
    base=next(o for o in objs if o.type=="MESH" and "一体注塑柄颈" in o.name)
    return objs,base

def fit(project,O,S,pose=False):
    objs,base=load_brush(project)
    turn=Matrix.Rotation(FIT_ANGLE*pi/180,4,"X")
    P=[turn@base.matrix_world@v.co for v in base.data.vertices]
    low=min(P,key=lambda v:v.z)
    M=Matrix.Translation((-low.x,-low.y,REST+.000055-low.z))@turn
    T=tree(base,M @ base.matrix_world)
    cross=len(T.overlap(O))+len(T.overlap(S))
    if cross:raise ValueError(f"real A156 original handle collides with its fixture ({cross})")
    pin=T.ray_cast((0.,0.,.004),(0.,0.,1.),.018)[0]
    seat=S.ray_cast((0.,0.,.015),(0.,0.,-1.),.012)[0]
    if pin is None or seat is None or not .000025<pin.z-seat.z<.00015:
        raise ValueError(f"actual A156 tail is not at its intended landing {pin,seat}")
    P=[M @ base.matrix_world @ v.co for v in base.data.vertices]
    above=[v for v in P if .014<v.z<.050]
    depths=[]
    for z in (.016,.025,.033,.043,.048):
        for side in (-1,1):
            y=.083*(z-.010)
            h=T.ray_cast((side*.018,y,z),(-side,0,0),.025)[0]
            m=O.ray_cast((0,y,z),(side,0,0),.035)[0]
            if h is None or m is None or not .0021<(m.x-h.x)*side<.010:
                raise ValueError(f"actual manual brush handle has no standing guide clearance at {z,side}")
            depths.append((m.x-h.x)*side)
    if pose:
        for o in objs:
            if o.parent not in objs:o.matrix_world=M @ o.matrix_world
        bpy.context.view_layer.update()
    return dict(actual_A156_read_only=True,brush_angle_from_counter_deg=FIT_ANGLE,
                tail_landing_gap_mm=round((pin.z-seat.z)*1e3,4),actual_handle_clearance_probes=len(depths),
                min_actual_handle_side_clearance_mm=round(min(depths)*1e3,4),
                sampled_actual_handle_vertices=len(above),actual_surface_collisions=cross)

def audit(out,project,fmt):
    sc,obs=load(out,fmt);w=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1.e-14 for p in bm.faces):
            raise ValueError(f"invalid closed solid {n}")
        w+=len(bm.verts);bm.free()
    pt=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(pt,axis=0)*1000
    if not (55<dim[0]<61 and 49<dim[1]<54 and 51.<dim[2]<52.):
        raise ValueError(f"invalid span {dim}")
    get=lambda s:next(o for k,o in obs.items() if s in k)
    O=tree(get("porcelain mantle"));S=tree(get("landing bridge"))
    air=0;outside=0
    for x in (-.0026,0.,.0026):
        for z in np.linspace(.022,.034,7):
            for y,d in ((-.036,1),(.036,-1)):
                if O.ray_cast((x,y,float(z)),(0,d,0),.071)[0] is not None:
                    raise ValueError(f"actual opposed side through windows not clear {x,y,z}")
                air+=1
        for z in (.014,.044):
            if O.ray_cast((x,-.035,z),(0,1,0),.065)[0] is None:
                raise ValueError(f"whole shell is missing below/above side window at {x,z}")
            outside+=1
    drain=0
    for y in (-.00425,.00630):
        for x in (-.0042,-.0021,0.,.0021,.0042):
            if any(t.ray_cast((x,y,.057),(0,0,-1),.060)[0] is not None for t in (O,S)):
                raise ValueError(f"brush matrix nominal drip passage blocked {x,y}")
            drain+=1
    land=0
    for x in (-.004,0.,.004):
        for y in (-.0011,0.,.0011):
            p=S.ray_cast((x,y,.016),(0,0,-1),.012)[0]
            if p is None or abs(p.z-REST)>.00003:raise ValueError("flat handle landing not present")
            land+=1
    stated=fit(project,O,S)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,typ=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(n0))
        if len(d.get("images",[]))!=2 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("packed kiln glaze colors or roughness missing")
    return dict(format=fmt,outer_mm=dim.round(3).tolist(),closed_assets=len(obs),welded_vertices=w,
                open_cross_window_rays=air,solid_arch_bridge_rays=outside,
                clear_paired_drip_rays=drain,ceramic_handle_landing_probes=land,
                actual_manual_brush_fit=stated,no_hygiene_or_water_shedding_claim=True)

def render(out,project,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    if view=="fitted":
        get=lambda s:next(o for k,o in obs.items() if s in k)
        fit(project,tree(get("porcelain mantle")),tree(get("landing bridge")),True)
    cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and not o.name.startswith(("H323","牙刷")))
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.124,.097,.073,1.)
    if view=="vent":
        rotation=Matrix.Rotation(-.92,4,"X")@Matrix.Rotation(.27,4,"Z")
        lo=min((rotation @ o.matrix_world @ v.co).z for o in obs.values() for v in o.data.vertices)
        Q=Matrix.Translation((0.,-.008,-lo))@rotation
        for o in obs.values():o.matrix_world=Q @ o.matrix_world
        bpy.context.view_layer.update()
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.43
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.233,.212,.197,1.)
    bg.inputs["Strength"].default_value=.175
    tall=view=="fitted"
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.104,-.122,.187);o.data.energy=11.;o.data.size=.128;o.data.size_y=.065
        elif o.location.y>0:
            o.location=(.106,.083,.131);o.data.energy=7.1;o.data.size=.116;o.data.size_y=.031
        else:
            o.location=(.095,-.100,.083);o.data.energy=1.8;o.data.size=.105;o.data.size_y=.058
        orient(o,(0.,0.,.065 if tall else .021))
    opts={
      "hero":((.083,-.103,.089),(.0,.002,.025),.096),
      "vent":((.068,.097,.066),(.0,.005,.029),.094),
      "fitted":((.102,-.170,.157),(.001,.009,.084),.213),
    }
    pos,goal,scale=opts[view];cam.location=pos;orient(cam,goal)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.87)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","vent","fitted"),default="hero")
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
