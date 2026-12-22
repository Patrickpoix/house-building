"""H312 dedicated non-operational silicone iron parking cradle.

-- build r01 --project <local project>
-- render r01 --project <local project> --view hero|rail|park [--format glb]
The actual existing A196 iron is imported only for fit auditing and the
temporary parked view. It is never written, copied into the finished H312
asset or sent elsewhere. Geometry only, not a claim of real heat safety.
"""
import argparse
import json
from math import sqrt
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H312"
BASE=.00615
RAIL=.01155
YMIN=-.151
YMAX=.132
PROFILE=np.array([
    [-.151,.0090],[-.145,.0185],[-.132,.0260],[-.111,.0370],[-.070,.0508],
    [-.034,.0620],[.012,.071],[.057,.0786],[.088,.0807],[.105,.0802],
    [.117,.0778],[.126,.0716],[.132,.0624]
],dtype=float)
ROWS=[(-.114,.000,.004),(-.092,.009,.005),(-.066,.014,.008),(-.041,.020,.010),
      (-.014,.024,.013),(.013,.030,.015),(.041,.035,.017),(.068,.039,.018),(.091,.043,.016)]
RAILS=[(neg*x,float(y),span) for y,x,span in ROWS for neg in ([-1,1] if x else [0])]

def sat(x):
    t=max(0.,min(1.,float(x)))
    return t*t*(3-2*t)

def width(y):
    return float(np.interp(y,PROFILE[:,0],PROFILE[:,1]))

def rail_dist(x,y,cx,cy,span):
    # Staggered crossflow fins with broad level crowns, not threaded lines.
    sign=1 if cx>=0 else -1
    dx=x-cx;dy=y-cy
    a=.990; b=-.141*sign
    t=max(-span,min(span,a*dx+b*dy))
    return sqrt((dx-a*t)**2+(dy-b*t)**2)

def tops(x,y):
    h=BASE
    for cx,cy,span in RAILS:
        k=rail_dist(x,y,cx,cy,span)
        if k<.0042:
            h=max(h,BASE+(RAIL-BASE)*(1.-sat((k-.00127)/.00293)))
    d=width(y)-abs(x)
    # Continuous lateral stops, rounded to a welcoming touch; low heel
    # openings remain for sideways air access and no material is sealed in.
    side=sat((.009-d)/.003)*sat(d/.003)*sat((y+.133)/.021)*sat((.122-y)/.021)
    nose=sat((-.137-y)/.007)*sat((y-YMIN)/.004)*sat(d/.004)
    heel=sat((y-.120)/.005)*sat((YMAX-y)/.004)*sat(d/.004)*(1.-.63*sat((.022-abs(x))/.017))
    h=max(h,BASE+.0080*side,BASE+.0065*nose,BASE+.0075*heel)
    return h

def underside(x,y):
    # Two flat molded sole rails under the stand. Inspection geometry
    # separates their support from the top's discontinuous rib contacts.
    recess=1.
    for rx in (-.031,.031):
        if -.065<y<.086:
            t=sat((abs(x-rx)-.0034)/.0048)
            e=max(sat((-.054-y)/.011),sat((y-.075)/.011))
            recess=min(recess,max(t,e))
    return recess*.00138

def geometry():
    ys=np.unique(np.r_[np.linspace(YMIN,YMAX,156),PROFILE[:,0],
                        np.array([v[1] for v in RAILS])])
    ux=np.linspace(-1,1,111)
    coords=[(width(float(y))*u,float(y)) for y in ys for u in ux]
    v=[(x,y,tops(x,y)) for x,y in coords]+[(x,y,underside(x,y)) for x,y in coords]
    n=len(ux);rows=len(ys);n0=len(coords);f=[];bound={}
    for i in range(rows-1):
        for j in range(n-1):
            a=i*n+j
            q=(a,a+1,a+n+1,a+n)
            f.append(q);f.append(tuple(p+n0 for p in q[::-1]))
            for h,k in zip(q,q[1:]+q[:1]):
                key=tuple(sorted((h,k)))
                if key in bound:del bound[key]
                else:bound[key]=(h,k)
    prev={b:a for a,b in bound.values()};nxt={a:b for a,b in bound.values()};rows={}
    for k in nxt:
        x,y,z=v[k]; x2,y2,zb=v[k+n0]
        ax,ay=coords[prev[k]];bx,by=coords[nxt[k]]
        l=sqrt((x-ax)**2+(y-ay)**2);r=sqrt((bx-x)**2+(by-y)**2)
        ux,uy=-(y-ay)/l,(x-ax)/l;vx,vy=-(by-y)/r,(bx-x)/r
        scale=max(.73,1.+ux*vx+uy*vy)
        dx=(ux+vx)/scale;dy=(uy+vy)/scale
        d=.0017
        v[k]=(x+d*dx,y+d*dy,z)
        v[k+n0]=(x+d*dx,y+d*dy,zb)
        a=len(v)
        v += [(x+.3*d*dx,y+.3*d*dy,z-.00034),(x,y,z-.00116),
              (x,y,zb+.0011),(x+.3*d*dx,y+.3*d*dy,zb+.00033)]
        rows[k]=[k,a,a+1,a+2,a+3,k+n0]
    for a,b in bound.values():
        A,B=rows[a],rows[b]
        f.extend((B[j],A[j],A[j+1],B[j+1]) for j in range(len(A)-1))
    return v,f

def material(out):
    m=bpy.data.materials.new("H312 matte thyme molded silicone")
    m.diffuse_color=(.274,.365,.274,1)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=.68
    p.inputs["IOR"].default_value=1.43
    p.inputs["Specular IOR Level"].default_value=.30
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    y=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    a=2*np.pi*(x*321.5+y*371.1+.19*np.sin(17*x))
    b=2*np.pi*(x*271.2-y*219.4+.15*np.sin(20*y))
    rough=.66+.024*np.sin(a)*np.sin(b)+.012*np.cos(a*.27+b*.79)
    tex=out/"textures";tex.mkdir()
    im=image_from_values("H312 satin silicone micro-roughness",rough,
                         tex/"H312_mold_roughness.png","Non-Color")
    nt=m.node_tree
    node=nt.nodes.new("ShaderNodeTexImage");node.image=im
    nt.links.new(node.outputs["Color"],p.inputs["Roughness"])
    return m

def make(out):
    v,f=geometry()
    me=bpy.data.meshes.new("Real cradle floor, flow ribs and heel locating lips")
    me.from_pydata(v,[],f);me.update()
    me.materials.append(material(out));uv=me.uv_layers.new(name="Silicone mold UV")
    for p in me.polygons:
        p.use_smooth=abs(p.normal.z)<.997
        for i in p.loop_indices:
            x,y,z=me.vertices[me.loops[i].vertex_index].co
            u,w=.5+x/.173,(y-YMIN)/(.291)
            if abs(p.normal.z)<.25:
                if abs(p.normal.x)>abs(p.normal.y):u+=p.normal.x*z*.64
                else:w+=p.normal.y*z*.37
            uv.data[i].uv=(u,w)
    o=bpy.data.objects.new("H312 soft silicone iron cradle",me)
    sc=bpy.context.scene;sc.collection.objects.link(o)
    o["references"]="Prym 14 × 25 cm silicone shaped rest, Brabantia calm green raised groove ironing pad; original split rib channels and locating side/heel in this project."
    o["scope"]="Dedicated geometric sole-parking accessory for the existing A196 iron, not A263 cooking trivet; no thermal, material safety or device rating claim."
    return o

def build(out,project):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    o=make(out)
    o.select_set(True);bpy.context.view_layer.objects.active=o
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,project,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print("H312 "+fmt+" "+json.dumps(report),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.type=="MESH"]
    if len(obs)!=1:raise ValueError("expected one-piece nested iron rest")
    return sc,obs[0]

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def import_iron(project):
    before=set(bpy.context.scene.objects)
    path=project/"assets"/"A196"/"A196.glb"
    if not path.is_file():raise ValueError("need local original A196 GLB for real fit, not a placeholder")
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    obs=[o for o in bpy.context.scene.objects if o not in before]
    sole=next((o for o in obs if o.type=="MESH" and "独立压合底板" in o.name),None)
    if sole is None:raise ValueError("existing A196 original sole not found")
    bpy.context.view_layer.update()
    return obs,sole

def audit(out,project,fmt):
    sc,o=load(out,fmt);bpy.context.view_layer.update()
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1e-14 for p in bm.faces) or bm.calc_volume(signed=True)<=0:
        raise ValueError("cradle topology invalid")
    n=len(bm.verts);bm.free()
    pts=np.array([tuple(o.matrix_world @ p.co) for p in o.data.vertices])
    dims=np.ptp(pts,axis=0)*1000
    if not (159<dims[0]<163 and 281<dims[1]<285 and 13<dims[2]<16) or abs(pts[:,2].min())>2e-5:
        raise ValueError(f"cradle size or ground support failure: {dims}")
    R=bvh(o)
    for x in (-.031,.031):
        for y in np.linspace(-.050,.072,11):
            p=R.ray_cast((x,float(y),-.01),(0,0,1))[0]
            if p is None or abs(p.z)>3e-5:raise ValueError("bottom rail not on work surface")
    for x,y,span in RAILS:
        p=R.ray_cast((x,y,.025),(0,0,-1))[0]
        if p is None or abs(p.z-RAIL)>3.5e-4:raise ValueError("a nominal sole rest rib is not raised")
    for y in (-.081,-.054,-.027,.002,.027,.055,.080):
        h=R.ray_cast((0,y,.03),(0,0,-1))[0]
        if h is None or h.z>BASE+.0003:raise ValueError("designed airflow floor corridor blocked")
    _,sole=import_iron(project);S=bvh(sole)
    raw=np.array([tuple(sole.matrix_world @ v.co) for v in sole.data.vertices])
    zmin=raw[:,2].min()
    # Actual underside probes (not the flattened abstract reference iron).
    lift=RAIL-zmin+.00006
    accepted=[]
    for x,y,span in RAILS:
        q=S.ray_cast((x,y,-.010),(0,0,1))[0]
        z=R.ray_cast((x,y,.026),(0,0,-1))[0].z
        if q is not None and -.00020<q.z+lift-z<.00040:
            accepted.append((x,y,float(q.z+lift-z)))
    if len(accepted)<14 or max(k[1] for k in accepted)-min(k[1] for k in accepted)<.177:
        raise ValueError(f"insufficient actual A196 sole contacts: {len(accepted)}")
    # Verify clearance at the actual perimeter samples. Positive result is
    # geometric, with no claim about the hot iron, steam, or real silicone.
    wall=[]
    for x,y,z in raw:
        q=R.ray_cast((x,y,.027),(0,0,-1))[0]
        if q is None:raise ValueError("A196 foot overhangs the pad")
        wall.append(z+lift-q.z)
    if min(wall)<-.00035:
        raise ValueError("A196 original sole intrudes beyond tolerance")
    if fmt=="glb":
        path=out/(ID+".glb")
        with path.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or total!=path.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(n0))
        if not d.get("images") or any("bufferView" not in im for im in d["images"]) or "metallicRoughnessTexture" not in d["materials"][0]["pbrMetallicRoughness"]:
            raise ValueError("portable silicone finish missing")
    return dict(format=fmt,dimensions_mm=dims.round(3).tolist(),vertices=n,
                bottom_rail_samples=22,bare_rest_ribs=len(RAILS),open_center_channel_probes=7,
                actual_A196_support_centres=len(accepted),
                actual_A196_clearance_span_mm=round((max(x[1] for x in accepted)-min(x[1] for x in accepted))*1000,3),
                actual_A196_outline_samples=len(wall),min_outline_gap_mm=round(min(wall)*1e3,4),
                no_thermal_claim=True)

def park(project):
    obs,sole=import_iron(project)
    zmin=min((sole.matrix_world@p.co).z for p in sole.data.vertices)
    lift=RAIL-zmin+.00006
    for o in obs:
        if o.parent not in obs:
            mat=o.matrix_world.copy();mat.translation.z+=lift;o.matrix_world=mat
    bpy.context.view_layer.update()
    for o in obs:
        # The long loose lead and unplugged plug remain resting on the table
        # in this temporary photograph, not floating at rest height.
        if o.type!="MESH":continue
        if "插头" in o.name:
            mat=o.matrix_world.copy();mat.translation.z-=lift;o.matrix_world=mat
        elif "盘绕" in o.name:
            W=o.matrix_world.copy();I=W.inverted()
            for v in o.data.vertices:
                p=W@v.co
                p.z-=lift*sat((p.y-.123)/.065)
                v.co=I@p
    return obs

def render(out,project,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,pad=load(out,fmt)
    cam=studio(sc)
    base=next(o for o in sc.objects if o.type=="MESH" and o!=pad)
    m=base.data.materials[0]
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.149,.114,.084,1.)
    if view=="park":park(project)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None"
    sc.view_settings.exposure=-1.28
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.235,.216,.194,1.)
    bg.inputs["Strength"].default_value=.20
    for o in list(sc.objects):
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.204,-.244,.294);o.data.energy=15.8;o.data.size=.208;o.data.size_y=.084
        elif o.location.y>0:
            o.location=(.180,.185,.180);o.data.energy=8.4;o.data.size=.181;o.data.size_y=.045
        else:
            o.location=(.113,-.219,.177);o.data.energy=1.6;o.data.size=.149;o.data.size_y=.120
        orient(o,(0,.003,.040 if view=="park" else .003))
    opts=dict(hero=((.278,-.328,.257),(0,-.010,.008),.327),
              rail=((.181,-.151,.075),(.019,-.021,.009),.174),
              park=((.357,-.451,.315),(.038,.021,.062),.454))
    loc,focus,scale=opts[view]
    cam.location=loc;orient(cam,focus);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.84)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=5
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","rail","park"),default="hero")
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
