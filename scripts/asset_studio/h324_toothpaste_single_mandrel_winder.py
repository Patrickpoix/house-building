"""H324 one-mandrel toothpaste tube winder with a true tail slot.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view slot
-- render r01 --project <project> --format glb --view fitted

The existing A213 toothpaste is used read-only and in memory for geometric
fit only. No load, torque, squeezing, compatibility or waste-saving claim.
"""
import argparse
import json
from math import acos,cos,pi,sin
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

ID="H324"
AX=.0305
SLOT=.00259
TUBE_LANDING=.0335
BEARING=.00482
N=96
M={}

def rr(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
        ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
        for j in range(24) for t in ((i+j/23)*pi/2,)]

def loft(rings,closed=False):
    v=sum(rings,[]);count=len(rings[0]);f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a=i*count;b=((i+1)%len(rings))*count
        for j in range(count):
            k=(j+1)%count;f.append((a+j,a+k,b+k,b+j))
    if not closed:f.extend((tuple(reversed(range(count))),tuple(len(v)-count+j for j in range(count))))
    return v,f

def box(x,y,z,a,b,h,r):
    k=min(.2*h,.37*r)
    return loft([[(x+u,y+v,Z) for u,v in rr(a/2-d,b/2-d,r-d)]
          for Z,d in ((z-h/2,k),(z-h/2+k,0.),(z+h/2-k,0.),(z+h/2,k))])

def base():
    p=((.0345,.0206,.0081,.0022),(.0365,.0225,.0094,.0035),
       (.0377,.0235,.0102,.0060),(.0376,.0234,.0102,.0092),
       (.0368,.0226,.0098,.0115),(.0348,.0205,.0092,.0123),
       (.0319,.0180,.0086,.0105),(.0275,.0154,.0078,.0089),
       (.0207,.0110,.0069,.0080))
    return loft([[(x,y,z) for x,y in rr(a,b,r)] for a,b,r,z in p])

def cheek(side):
    cx=.0296*side
    def r(x,a,b,fil,z):
        return [(x,c,z+u) for c,u in rr(a,b,fil)]
    def q(x,rad):
        return [(x,rad*cos(t),AX+rad*sin(t)) for j in range(N) for t in (2*pi*j/N,)]
    return loft([r(cx-.00425,.0103,.017,.0064,.026),r(cx-.0034,.012,.0183,.0073,.026),
                 r(cx+.0034,.012,.0183,.0073,.026),r(cx+.00425,.0106,.017,.0064,.0262),
                 q(cx+.00425,.00544),q(cx+.0032,BEARING),
                 q(cx-.0032,BEARING),q(cx-.00425,.00544)],True)

def rotary(section,closed=False,n=N,flute=0.,scallop=0.):
    def coord(x,r,t):
        r+=flute*(.5+.5*cos(16*t))**2+scallop*cos(3*t-.22)
        return x,r*cos(t),AX+r*sin(t)
    return loft([[coord(x,r,2*pi*j/n) for j in range(n)] for x,r in section],closed)

def long_lobe(side):
    rings=[]
    for x,r in ((-.0248,.00725),(-.0241,.00837),(-.0229,.00866),
                (.0229,.00866),(.0241,.00837),(.0248,.00725)):
        ang=acos(SLOT/r)
        p=[(x,side*r*cos(t),AX+r*sin(t)) for t in np.linspace(-ang,ang,57)]
        # The return chord is a flat physical wall, with no collinear
        # end-cap vertices and therefore no degenerate glTF cap triangles.
        rings.append(p)
    return loft(rings)

def parts():
    return [
       ("H324 unglazed bone weighted low tray",base(),"earth"),
       ("H324 sage through-ear left support",cheek(-1),"body"),
       ("H324 sage through-ear right support",cheek(1),"body"),
       ("H324 front upper arc slotted mandrel lobe",long_lobe(-1),"metal"),
       ("H324 back upper arc slotted mandrel lobe",long_lobe(1),"metal"),
       ("H324 coaxial left mandrel trunnion",rotary(((-.0357,.00405),(-.0352,.00446),(-.0251,.00446),
                    (-.0248,.00642),(-.0242,.00675),(-.0239,.00638))),"metal"),
       ("H324 coaxial right drive shaft",rotary(((.0239,.00638),(.0242,.00675),
                     (.0251,.00642),(.0254,.00446),(.0486,.00446),(.0491,.00410))),"metal"),
       ("H324 left low-friction inset sleeve",rotary(((-.0345,.00473),(-.0345,.00648),(-.0338,.00670),
                    (-.0328,.00670),(-.0328,.00531),(-.0288,.00531),(-.0288,.00473)),True),"dark"),
       ("H324 right low-friction inset sleeve",rotary(((.0288,.00473),(.0288,.00531),(.0328,.00531),
                     (.0328,.00670),(.0338,.00670),(.0345,.00648),(.0345,.00473)),True),"dark"),
       ("H324 right fawn indexed friction washer",rotary(((.0352,.00483),(.0352,.0106),(.0360,.0112),
                 (.0373,.0112),(.0380,.0107),(.0380,.00483)),True,flute=.00042),"metal"),
       ("H324 turned honey-oak three-lobed winding knob",rotary(((.0387,.0065),(.0402,.0101),
               (.0429,.0125),(.0471,.0153),(.0502,.0159),(.0537,.0144),(.0551,.0111),(.0558,.0080)),
               scallop=.0017),"wood"),
       ("H324 recessed thumb key end medallion",rotary(((.0556,.0061),(.0560,.0069),(.0568,.0068),(.0573,.0060)),
                n=96),"metal"),
       ("H324 paired countertop pad left",box(-.025,0.,.00145,.019,.030,.0029,.005),"dark"),
       ("H324 paired countertop pad right",box(.025,0.,.00145,.019,.030,.0029,.005),"dark"),
    ]

def materials(out):
    for k,n,c,r,m in (
      ("earth","H324 slipcast warm sand base",(.520,.436,.329),.63,.02),
      ("body","H324 lichen-sage powder coated arms",(.217,.281,.222),.48,.10),
      ("metal","H324 fine satin gold-stainless winding mechanism",(.431,.352,.220),.35,.72),
      ("wood","H324 steamed oak grip",(.397,.211,.102),.49,0.),
      ("dark","H324 charred-olive isolating bearings",(.097,.118,.089),.65,.04)):
        mat=bpy.data.materials.new(n);mat.diffuse_color=(*c,1.);mat.use_nodes=True
        p=mat.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=mat.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.31;M[k]=mat
    tex=out/"textures";tex.mkdir()
    U=np.linspace(0,1,2048,dtype=np.float32)[None,:];V=U.T
    streak=2*pi*(79*V+1.92*np.sin(11*U)+.29*np.sin(29*U+7*V))
    f=.57+.15*np.cos(streak)+.07*np.sin(2.93*streak+1.7*U)
    wood=np.stack((.250+.23*f,.107+.166*f,.041+.098*f),axis=-1)
    satin=.35+.031*np.sin(2*pi*(721*U+.16*np.sin(10*V)))+.027*np.sin(2*pi*(412*U-215*V))
    for k,n,data,color,slot in (
        ("wood","H324 longitudinal baked wood grain",wood,"sRGB","Base Color"),
        ("metal","H324 baked fine brushed finish",satin,"Non-Color","Roughness")):
        im=image_from_values(n,data,tex/(k+".png"),color)
        nt=M[k].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs[slot])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[k])
    uv=d.uv_layers.new(name="Low-grain envelope UV")
    for p in d.polygons:
        p.use_smooth=(len(p.vertices)==4 and ("mandrel lobe" not in name or abs(p.normal.y)<.999))
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            if k=="wood":q=(.15+(x-.037)/.025,.5+y/.048+(z-AX)/.085)
            else:q=(.42+x/.118+.87*y*p.normal.x,.07+z/.069+.59*y)
            uv.data[j].uv=q
    ob=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(ob);return ob

def build(out,project):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);objs=[mesh(*s) for s in parts()]
    objs[0]["reference"]="Davids and Kikkerland manual slotted tube keys, and manufacturer's Lee Valley housed winder. Original lichen/bronze body, low tray, supported mandrel and honey oak turn knob."
    objs[0]["scope"]="Geometric packaging accessory only. No force, torque, shelf-life, waste reduction, dental, or safety claims."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,project,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H324 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=14:raise ValueError(f"unexpected component count {len(obs)}")
    return sc,obs

def tree(o,W=None):
    if W is None:W=o.matrix_world
    return BVHTree.FromPolygons([W @ v.co for v in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def original(project):
    before=set(bpy.context.scene.objects);p=project/"assets"/"A213"/"A213.glb"
    if not p.is_file():raise FileNotFoundError(p)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update()
    obs=[o for o in bpy.context.scene.objects if o not in before]
    seal=next(o for o in obs if "热压尾缝" in o.name)
    foil=next(o for o in obs if "尾缝压扁" in o.name)
    return obs,seal,foil

def fit(project,LOBS,pose=False):
    obs,seal,foil=original(project)
    R=Matrix.Rotation(pi/2,4,"X");P=np.asarray([tuple(R @ seal.matrix_world @ v.co) for v in seal.data.vertices])
    translation=(0.,-(float(P[:,1].min())+float(P[:,1].max()))*.5,TUBE_LANDING-float(P[:,2].min()))
    T=Matrix.Translation(translation)@R
    seal_box=np.asarray([tuple(T @ seal.matrix_world @ v.co) for v in seal.data.vertices])
    dimensions=np.ptp(seal_box,axis=0)*1e3
    A=tree(seal,T@seal.matrix_world);B=tree(foil,T@foil.matrix_world)
    cross=sum(len(p.overlap(q)) for p in LOBS for q in (A,B))
    if cross:
        raise ValueError(f"actual A213 tails enter solid mandrel surface ({cross} crossed triangles)")
    dif=[]
    for x in np.linspace(-.017,.017,17):
        p=A.ray_cast((float(x),-.008,TUBE_LANDING+.0021),(0.,1.,0.),.010)[0]
        q=A.ray_cast((float(x),.008,TUBE_LANDING+.0021),(0.,-1.,0.),.010)[0]
        if p is None or q is None or not .00046<SLOT-max(abs(p.y),abs(q.y))<.00120:
            raise ValueError("the actual original seal cross-section did not fit the modeled slot")
        dif.append((SLOT-max(abs(p.y),abs(q.y)))*1e3)
    if pose:
        for o in obs:
            if o.parent not in obs:o.matrix_world=T @ o.matrix_world
        bpy.context.view_layer.update()
    return dict(actual_A213_read_only=True,seal_dimensions_mm=dimensions.round(3).tolist(),
                actual_A213_fitted_section_probes=len(dif),smallest_actual_tail_radial_gap_mm=round(min(dif),4),
                actual_A213_crossings=cross)

def audit(out,project,fmt):
    sc,obs=load(out,fmt);n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"non-solid component {name}")
        n+=len(bm.verts);bm.free()
    V=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(V,axis=0)*1e3
    if not (93<dim[0]<99 and 45<dim[1]<50 and 45<dim[2]<50):
        raise ValueError(f"unexpected bounding size {dim}")
    find=lambda s:next(o for k,o in obs.items() if s in k)
    loc=(tree(find("front upper arc")),tree(find("back upper arc")))
    passn=0;true=[]
    for x in np.linspace(-.022,.022,23):
        for y in (-.0022,-.0011,0.,.0011,.0022):
            if any(b.ray_cast((float(x),y,.043),(0.,0.,-1.),.027)[0] is not None for b in loc):
                raise ValueError("tail slot is visibly blocked")
            passn+=1
        pa=loc[0].ray_cast((float(x),0.,AX),(0.,-1.,0.),.014)[0]
        pb=loc[1].ray_cast((float(x),0.,AX),(0.,1.,0.),.014)[0]
        if pa is None or pb is None or not .00514<pb.y-pa.y<.00521:
            raise ValueError("nominal slot width error")
        true.append(pb.y-pa.y)
    shaft=[]
    for sig,name in ((-1,"left"),(1,"right")):
        A=tree(find(name+" support"))
        B=tree(find("coaxial "+name))
        x=.0296*sig
        for t in np.linspace(0.,2*pi,24,endpoint=False):
            d=(0.,cos(t),sin(t))
            _,_,_,ro=A.ray_cast((x,0,AX),d,.017)
            _,_,_,ri=B.ray_cast((x,0,AX),d,.017)
            if ri is None or ro is None or not .00028<ro-ri<.00044:
                raise ValueError(f"incoherent actual mandrel journal clearance {name,t,ro,ri}")
            shaft.append(ro-ri)
    jaw=[abs((o.matrix_world@v.co).x) for name,o in obs.items() if "through-ear" in name for v in o.data.vertices]
    lobe=[abs((o.matrix_world@v.co).x) for name,o in obs.items() if "mandrel lobe" in name for v in o.data.vertices]
    sweep_gap=min(jaw)-max(lobe)
    if not .0004<sweep_gap<.0011:raise ValueError("rotating and stationary X envelopes cannot remain apart")
    tray=tree(find("weighted low tray"));space=[]
    for x in np.linspace(-.020,.020,17):
        p=tray.ray_cast((float(x),0.,AX),(0.,0.,-1.),.030)[0]
        if p is None or not .0185<AX-p.z<.023:
            raise ValueError(f"actual roll envelope hits lower tray at {x,p}")
        space.append(AX-p.z)
    f=fit(project,loc)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f0:
            magic,ver,total,n0,typ=struct.unpack("<4sIIII",f0.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            g=json.loads(f0.read(n0))
        if len(g.get("images",[]))!=2 or any("bufferView" not in i for i in g["images"]):
            raise ValueError("portable wood/metal finishes are missing")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=n,
                true_tail_slot_rays=passn,mean_open_slot_width_mm=round(float(np.mean(true))*1e3,4),
                journal_station_measurements=len(shaft),min_journal_radial_gap_mm=round(min(shaft)*1e3,4),
                rotation_invariant_X_envelope_gap_mm=round(sweep_gap*1e3,4),
                lowest_measured_empty_roll_envelope_radius_mm=round(min(space)*1e3,4),
                actual_original_tube_validation=f,only_static_geometry=True)

def render(out,project,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.131,.101,.079,1.)
    if view=="fitted":
        loc=tuple(tree(next(o for k,o in obs.items() if tag in k))
                  for tag in ("front upper arc","back upper arc"))
        fit(project,loc,True)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.35
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.232,.214,.199,1.)
    bg.inputs["Strength"].default_value=.166
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.123,-.102,.190);o.data.energy=10.8;o.data.size=.137;o.data.size_y=.055
        elif o.location.y>0:
            o.location=(.121,.099,.175);o.data.energy=8.20;o.data.size=.130;o.data.size_y=.036
        else:
            o.location=(.117,-.125,.109);o.data.energy=2.0;o.data.size=.093;o.data.size_y=.073
        orient(o,(.005,0.,.075 if view=="fitted" else .027))
    shots={
      "hero":((.106,-.142,.122),(.009,0.,.026),.135),
      "slot":((.095,-.106,.135),(.010,0.,.030),.093),
      "fitted":((.124,-.182,.155),(.009,-.005,.089),.245),
    }
    p,q,s=shots[view];cam.location=p;orient(cam,q)
    cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","slot","fitted"),default="hero")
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
