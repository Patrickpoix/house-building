"""H302 | low, broad hand-soak basin with side grips and continuous bearing foot.

Usage, on the local project: build r01 --project <root>;
render r01 --project <root> --view hero|grip|base [--format blend|glb].
The three views show the working cavity, the recessed bilateral grip and
the molded underside; only the empty basin is exported.
"""
import argparse
import json
from math import cos, sin, pi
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
from lookdev import orient,studio

ID="H302"
# half-width, half-depth, plan corner radius, Z, extra width at the two hand grips.
# Start at recessed underside, run outward across the bearing foot, fold over
# the smooth rim, finish at the wetted floor. The front rim stays uninterrupted.
SECTION=np.array([
    (.027,.022,.011,.004,0),
    (.115,.083,.026,.004,0),
    (.150,.111,.033,.004,0),
    (.158,.116,.035,.0035,0),
    (.162,.120,.036,.001,0),
    (.164,.122,.036,.000,0),
    (.169,.127,.037,.000,0),
    (.172,.130,.038,.0012,0),
    (.174,.132,.039,.003,0),
    (.175,.133,.040,.005,0),
    (.176,.135,.041,.009,0),
    (.178,.137,.042,.022,0),
    (.184,.143,.045,.055,0),
    (.191,.150,.049,.089,0),
    (.193,.152,.050,.098,.0005),
    (.196,.155,.052,.102,.006),
    (.201,.160,.055,.1035,.013),
    (.204,.163,.056,.104,.016),
    (.2065,.1655,.058,.106,.018),
    (.207,.166,.059,.109,.018),
    (.206,.165,.059,.112,.017),
    (.203,.162,.057,.114,.016),
    (.197,.156,.053,.114,.013),
    (.193,.152,.050,.1135,.010),
    (.190,.149,.048,.112,.005),
    (.188,.147,.047,.109,.001),
    (.188,.147,.047,.105,0),
    (.186,.145,.046,.090,0),
    (.179,.138,.043,.055,0),
    (.172,.131,.040,.027,0),
    (.170,.129,.039,.021,0),
    (.167,.126,.038,.016,0),
    (.163,.122,.037,.013,0),
    (.157,.116,.036,.0115,0),
    (.150,.109,.033,.011,0),
    (.117,.084,.026,.011,0),
    (.027,.022,.011,.011,0),
],dtype=float)

def path_rows():
    # Interpolate using clamped component-wise monotone tangents in physical
    # arc length. This preserves planar support and cannot overshoot local design.
    nodes=SECTION
    dt=np.linalg.norm(np.diff(nodes,axis=0),axis=1)
    delta=np.diff(nodes,axis=0)/dt[:,None]
    slopes=np.zeros_like(nodes)
    for i in range(1,len(nodes)-1):
        a,b=delta[i-1],delta[i]
        same=(a*b)>0
        h0,h1=2*dt[i]+dt[i-1],dt[i]+2*dt[i-1]
        slopes[i,same]=(h0+h1)/(h0/a[same]+h1/b[same])
    out=[]
    for i, span in enumerate(dt):
        n=max(2,int(np.ceil(span/.003)))
        for t in np.arange(n)/n:
            p=((2*t**3-3*t*t+1)*nodes[i]+(t**3-2*t*t+t)*span*slopes[i]
                +(-2*t**3+3*t*t)*nodes[i+1]+(t**3-t*t)*span*slopes[i+1])
            out.append(p)
    return np.array(out+[nodes[-1]])

def plan(a,b,r,extra):
    out=[]
    centers=((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))
    for k,(cx,cy) in enumerate(centers):
        start=k*pi/2
        for m in range(20):
            t=start+(pi/2)*(m/19)
            out.append((cx+r*cos(t),cy+r*sin(t)))
        end=np.array(out[-1]); nx,ny=centers[(k+1)%4]
        q=(k+1)*pi/2
        dest=np.array((nx+r*cos(q),ny+r*sin(q)))
        out.extend(map(tuple,(end+v*(dest-end) for v in np.arange(1,31)/31)))
    # Widen the folded rim locally under the fingers without widening the actual
    # wetted section. C4 continuity bounds the fade into the corner.
    expanded=[(x+np.sign(x)*extra*max(0,1-(y/.056)**2)**4,y) for x,y in out]
    return expanded

def basin_geometry():
    rows=path_rows()
    rings=[plan(a,b,r,e) for a,b,r,z,e in rows]
    n=len(rings[0])
    v=[(x,y,z) for pp,(_,_,_,z,_) in zip(rings,rows) for x,y in pp]
    v.extend([(0.0,0.0,rows[0,3]),(0.0,0.0,rows[-1,3])])
    bottom,top=len(v)-2,len(v)-1
    f=[(bottom,(j+1)%n,j) for j in range(n)]
    for row in range(len(rows)-1):
        for j in range(n):
            k=(j+1)%n
            f.append((row*n+j,row*n+k,(row+1)*n+k,(row+1)*n+j))
    off=(len(rows)-1)*n
    f.extend((top,off+j,off+(j+1)%n) for j in range(n))
    return v,f,n,len(rows)

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC"
    sc.unit_settings.scale_length=1
    v,f,n,rows=basin_geometry()
    me=bpy.data.meshes.new("Continuously folded rim and tapered PP laundry shell")
    me.from_pydata(v,[],f)
    me.update()
    ob=bpy.data.objects.new("H302 low-layer soaking basin",me)
    sc.collection.objects.link(ob)
    ob["design_reference"]=("Tontarelli Bella 10 L use dimensions and dual handholds; "
                            "IKEA PEPPRIG 10 L use photography and broad handwash footprint. "
                            "Original non-folding form with uninterrupted reinforced rim.")
    ob["design_function"]=("Two-handed low hand soak, not a tall one-handed transport bucket. "
                            "The apron folds out over two grip recesses; unperforated front lip and a broad flat working floor.")
    mat=bpy.data.materials.new("Warm fog-sage satin molded polypropylene")
    mat.diffuse_color=(.356,.417,.335,1)
    mat.use_nodes=True
    p=mat.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=mat.diffuse_color
    p.inputs["Roughness"].default_value=.365
    p.inputs["Metallic"].default_value=0.0
    p.inputs["IOR"].default_value=1.48
    me.materials.append(mat)
    uv=me.uv_layers.new(name="Shell section unwrap and inset caps")
    for poly in me.polygons:
        ids=[me.loops[k].vertex_index for k in poly.loop_indices]
        cols=[i%n for i in ids]
        stitch=0 in cols and n-1 in cols
        poly.use_smooth=len(ids)==4
        for li,i in zip(poly.loop_indices,ids):
            x,y,z=me.vertices[i].co
            if len(ids)!=4:
                value=(.5+x/.55,.935+y/.70) if poly.index<n else (.5+x/.55,.585+y/.70)
            else:
                col=i%n
                value=((col+n if col==0 and stitch else col)/n, .52*(i//n)/(rows-1))
            uv.data[li].uv=value
    bpy.context.view_layer.objects.active=ob
    ob.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")), export_format="GLB",
                              use_selection=True, export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
        print("H302 "+fmt+" "+json.dumps(report),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        with (out/(ID+".glb")).open("rb") as st:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",st.read(20))
            if (magic,ver,kind)!=(b"glTF",2,0x4E4F534A) or total!=(out/(ID+".glb")).stat().st_size:
                raise ValueError("invalid GLB binary header")
            doc=json.loads(st.read(n))
            if len(doc["materials"])!=1 or any("uri" in b for b in doc["buffers"]):
                raise ValueError("expected one portable PP material and embedded GLB buffer")
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.type=="MESH"]
    if len(obs)!=1:
        raise ValueError("one closed molded part expected")
    return sc,obs[0]

def audit(out,fmt):
    sc,ob=load(out,fmt)
    me=ob.data
    bpy.context.view_layer.update()
    mat=me.materials[0]
    p=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    color=tuple(p.inputs["Base Color"].default_value)[:3]
    if max(abs(a-b) for a,b in zip(color,(.356,.417,.335)))>.006 or abs(p.inputs["Roughness"].default_value-.365)>.006:
        raise ValueError("portable sage PP material drift")
    uv=me.uv_layers.active
    if uv is None or not all(np.isfinite(tuple(li.uv)).all() for li in uv.data):
        raise ValueError("missing/invalid UV")
    bm=bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
    if any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<=1e-13 for f in bm.faces) or bm.calc_volume(signed=True)<=0:
        raise ValueError("unclosed or degenerate mesh")
    vn,fn=len(bm.verts),len(bm.faces)
    bm.free()
    pts=[ob.matrix_world@p.co for p in me.vertices]
    lo,hi=np.min(pts,axis=0),np.max(pts,axis=0)
    if abs(lo[2])>2e-5 or not (.443 < hi[0]-lo[0] < .454 and .327 < hi[1]-lo[1] < .335 and .112 < hi[2] < .117):
        raise ValueError(f"unexpected dimensions or floor reference {lo}, {hi}")
    bv=BVHTree.FromPolygons(pts,[tuple(f.vertices) for f in me.polygons])
    def ray(p,d):
        co,n,ix,t=bv.ray_cast(p,d)
        if co is None:
            raise ValueError(f"expected geometry at {p}, {d}")
        return co,n
    for x in np.linspace(-.13,.13,11):
        for y in np.linspace(-.085,.085,9):
            hit,n=ray((float(x),float(y),.150),(0,0,-1))
            if not .0108<hit.z<.013 or n.z<.85:
                raise ValueError("shallow usable floor no longer continuous")
    ground=[]
    for x,y in [(s*.167,v) for s in [-1,1] for v in np.linspace(-.072,.072,11)]+[(v,s*.124) for s in [-1,1] for v in np.linspace(-.083,.083,11)]:
        hit,n=ray((float(x),float(y),-.02),(0,0,1))
        ground.append(hit.z)
    if max(abs(z) for z in ground)>2e-5:
        raise ValueError("foot no longer level")
    grip=[]
    for sign in (-1,1):
        for y in np.linspace(-.018,.018,7):
            hit,n=ray((sign*.215,float(y),.085),(0,0,1))
            if not .101<hit.z<.11 or n.z>-.2:
                raise ValueError("under-rim access or true finger recess absent")
            grip.append(hit.z-.085)
    thickness=[]
    for z in (.025,.048,.071,.093):
        for axis in (0,1):
            for side in (-1,1):
                d=Vector((side,0.,0.) if axis==0 else (0.,side,0.))
                hit,n=ray((0.,0.,z),d)
                shell,n=ray(hit+d*2e-6,d)
                thickness.append((shell-hit).length)
    if min(thickness)<.003 or max(thickness)>.012:
        raise ValueError(f"shell thickness out of bounds: {thickness}")
    return dict(format=fmt,verts=vn,faces=fn,dimensions_mm=((hi-lo)*1000).round(3).tolist(),
                unobstructed_floor_rays=99,ground_contact_samples=len(ground),
                minimum_grip_underclearance_mm=round(min(grip)*1e3,3),
                measured_wall_mm=[round(min(thickness)*1e3,3),round(max(thickness)*1e3,3)],
                grip_underface_rays=len(grip),material="matte warm fog sage PP; explicit uniform PBR factors")

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():
        raise FileExistsError(dest)
    sc,ob=load(out,fmt)
    if view=="base":
        ob.matrix_world=Matrix.Translation((0,0,.114))@Matrix.Rotation(pi,4,"Y")@ob.matrix_world
    cam=studio(sc)
    choices=dict(hero=((.48,-.65,.48),(0,0,.049),.563),
                 grip=((.63,-.234,.142),(.117,-.028,.08),.365),
                 base=((.49,-.55,.42),(0,0,.067),.555))
    pos,aim,scale=choices[view]
    cam.location=pos
    orient(cam,aim)
    cam.data.type="ORTHO"
    cam.data.ortho_scale=scale
    sc.render.resolution_x,sc.render.resolution_y=px,int(px*.8)
    sc.cycles.samples=spp
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"))
    ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","grip","base"),default="hero")
    ap.add_argument("--size",type=int,default=1280)
    ap.add_argument("--samples",type=int,default=52)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):
        raise ValueError("expected exclusive revision rNN")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file() or not (project/"assets"/"Studio").is_dir():
        raise ValueError("pass the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.action=="build":
        build(out)
    elif a.action=="audit":
        print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:
            raise ValueError("invalid render size or sample count")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
