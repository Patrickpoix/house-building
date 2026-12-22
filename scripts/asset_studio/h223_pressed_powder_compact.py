"""H223 Alma, warm stone pressed powder compact. Open hinged pose.
Official layout references (no copied marks, assets or cosmetics):
https://www.westman-atelier.com/en-cn/products/vital-pressed-skincare-powder-creme
https://www.hcpackaging.com/product/everluxe-refill-pressed-powder-compact/
The disk, pan, front clutch pads, metal pin, return hinge and mirror are distinct meshes.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np
ASSET="H223";STEM="h223-alma-pressed-powder-compact";M=.001
A=40.55;B=37.20;PY=37.55;PZ=12.16;ANGLE=math.radians(106.)

def vol(v,f):
    r=0.
    for n in sorted(set(map(len,f))):
        T=np.array([p for p in f if len(p)==n])
        for k in range(1,n-1):r+=np.einsum("ij,ij->",v[T[:,0]],np.cross(v[T[:,k]],v[T[:,k+1]]))
    return float(r/6.)

def geo(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    if vol(v,f)<0:f=[a[::-1] for a in f]
    return v,f

def stack(*p):return np.stack(np.broadcast_arrays(*p),axis=-1)

def loft(q,loop=False):
    n=len(q[0]);v=np.concatenate(q);f=[]
    for i in range(len(q) if loop else len(q)-1):
        k=(i+1)%len(q)
        for j in range(n):
            a=(j+1)%n;f.append((i*n+j,i*n+a,k*n+a,k*n+j))
    if not loop:f.extend((tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))))
    return geo(v,f)

def ellipse(prof,ring=False,dip=0.,n=144):
    q=np.arange(n)*math.tau/n;x=np.cos(q);y=np.sin(q)
    notch=np.exp(-(((q-1.5*math.pi+math.pi)%math.tau-math.pi)/.20)**8)
    return loft([stack(A*r*x,B*r*y,z+const*dip*notch) for r,z,const in prof],ring)

def E(a):return tuple((r,z,0.) for r,z in a)

def bowl():
    return ellipse(((.02,.30,0),(.911,.30,0),(.960,.51,0),(.982,.95,0),
                    (.996,1.63,0),(1.,2.55,0),(1.,7.67,0),(.993,9.75,.06),
                    (.980,11.06,.62),(.965,11.75,1.),(.938,11.82,1.),
                    (.788,11.82,.33),(.766,11.71,.19),(.752,11.15,0),
                    (.749,10.36,0),(.749,4.62,0),(.734,4.11,0),(.712,3.89,0),(.016,3.89,0)),
                    dip=-.83)

def bottom_trim():
    return ellipse(E(((.984,1.05),(.996,1.21),(1.001,1.35),(1.001,1.74),
                      (.998,1.89),(.988,1.96),(.984,1.88))),True)

def pan():
    return ellipse(E(((.014,3.98),(.676,3.98),(.705,4.03),(.727,4.24),(.736,4.57),
                      (.739,5.12),(.739,8.56),(.738,8.82),(.729,8.96),(.712,8.97),
                      (.703,8.78),(.703,4.90),(.686,4.67),(.016,4.67))))

def powder():
    p=[(.013,4.64),(.678,4.64),(.691,4.70),(.709,4.93),(.709,7.82),(.703,8.17)]
    for r in np.linspace(.696,.012,70):
        z=8.55+.38*(1.-(r/.71)**1.8)
        z-=.114*math.exp(-((r-.596)/.014)**2)+.107*math.exp(-((r-.518)/.012)**2)
        p.append((r,z))
    return ellipse(E(p),n=144)

def lid():
    return ellipse(E(((.014,19.47),(.635,19.47),(.831,19.40),(.939,19.19),
                      (.967,18.87),(.990,18.31),(.997,17.49),(.998,15.22),
                      (.995,13.83),(.985,12.89),(.964,12.39),(.940,12.28),
                      (.848,12.28),(.829,12.42),(.805,13.11),(.797,14.11),
                      (.779,14.22),(.020,14.22))))

def bezel():
    return ellipse(E(((.804,13.58),(.819,13.25),(.835,12.80),(.838,12.55),
                      (.828,12.43),(.797,12.43),(.780,12.57),(.773,12.80),
                      (.780,13.55),(.790,13.69))),True)

def mirror():
    return ellipse(E(((.014,12.91),(.714,12.91),(.764,12.91),(.776,12.97),
                      (.782,13.22),(.779,13.38),(.763,13.46),(.015,13.46))))

def xlathe(p,ring=True):
    a=np.arange(96)*math.tau/96
    return loft([stack(np.full(len(a),x),PY+r*np.cos(a),PZ+r*np.sin(a)) for x,r in p],ring)

def bushing(c):
    return xlathe(tuple((c+s,r) for s,r in ((-4.1,1.20),(-3.97,1.05),(-3.73,1.00),
                  (3.74,1.00),(3.97,1.05),(4.10,1.20),(4.10,2.15),(3.91,2.47),
                  (3.52,2.61),(-3.53,2.61),(-3.91,2.46),(-4.10,2.15))))

def tongue():
    return xlathe(((-5.86,2.17),(-5.65,2.50),(-5.19,2.59),(5.19,2.59),(5.64,2.50),
                    (5.86,2.17),(5.86,1.20),(5.68,1.08),(5.40,1.017),(-5.41,1.017),(-5.68,1.08),(-5.86,1.20)))

def pin():
    return xlathe(((-15.08,.63),(-15.00,1.16),(-14.87,1.40),(-14.72,1.42),(-14.55,1.26),
                   (-14.49,.87),(-14.30,.84),(14.30,.84),(14.49,.87),(14.55,1.26),
                   (14.72,1.42),(14.87,1.40),(15.00,1.16),(15.08,.63)),False)

def rrect(cx,cy,x,y,r,z,n=48):
    p=[]
    for a,b,st in ((x-r,y-r,0.),(-x+r,y-r,90.),(-x+r,-y+r,180.),(x-r,-y+r,270.)):
        for q in np.linspace(st,st+90.,n//4)*math.pi/180.:
            p.append((cx+a+r*math.cos(q),cy+b+r*math.sin(q),z))
    return np.array(p)

def blocks(C,P):
    return loft([rrect(C[0],C[1],*p) for p in P])

def rotate(v,a):
    w=v.copy();y=v[:,1]-PY;z=v[:,2]-PZ
    w[:,1]=PY+y*math.cos(a)+z*math.sin(a)
    w[:,2]=PZ-y*math.sin(a)+z*math.cos(a)
    return w

def set_pose(data,moving):
    v,f=data
    return (rotate(v,ANGLE),f) if moving else (v,f)

def design():
    root=((3.91,2.21,1.37,9.15),(4.19,2.62,1.68,9.47),(4.17,2.61,1.67,11.53),
          (3.71,2.08,1.49,11.72))
    tab=((4.69,2.12,1.30,13.33),(5.02,2.35,1.48,13.46),(5.01,2.41,1.52,15.65),(4.65,2.12,1.31,15.93))
    lower=((5.10,.94,.62,11.21),(5.54,1.19,.71,11.32),(5.53,1.18,.70,11.84),(5.30,1.04,.67,11.94))
    upper=((5.13,.88,.56,12.29),(5.40,1.13,.65,12.34),(5.45,1.14,.66,12.61),(5.02,.97,.56,12.87))
    q=[("01 / Warm stone recessed compact base","clay",bowl(),False),
       ("02 / Copper heel reveal","copper",bottom_trim(),False),
       ("03 / Separate pressed-powder pan with turned rim","pan",pan(),False),
       ("04 / Oat pressed pigment with concentric imprint","powder",powder(),False),
       ("05 / Soft-dome clay lid, interior mirror recess","clay",lid(),True),
       ("06 / Champagne structural mirror seat","copper",bezel(),True),
       ("07 / Polished elliptical inset mirror","mirror",mirror(),True),
       ("08 / Fixed bronze hinge ear L","copper",bushing(-10.27),False),
       ("08 / Fixed bronze hinge ear R","copper",bushing(+10.27),False),
       ("09 / Mirrored lid central through-journal","copper",tongue(),True),
       ("10 / Machined hinge axle","pin",pin(),False),
       ("11 / Concealed exterior hinge root L","clay",blocks((-10.34,35.55),root),False),
       ("11 / Concealed exterior hinge root R","clay",blocks((+10.34,35.55),root),False),
       ("12 / Lid journal mounting tongue","clay",blocks((0,36.0),tab),True),
       ("13 / Front closure pull pad","copper",blocks((0,-34.8),lower),False),
       ("14 / Front closure receiver","copper",blocks((0,-34.8),upper),True)]
    return [(n,k,set_pose(p,m),m) for n,k,p,m in q]

MATS={
 "clay":("01 Matte warm clay casing",(.279,.139,.101),.46,.06),
 "copper":("02 Restrained satin champagne copper",(.539,.343,.193),.31,.82),
 "pan":("03 Tin-bronze insert pan",(.428,.359,.285),.35,.78),
 "powder":("04 Tactile oat compacted powder",(.467,.288,.197),.90,.0),
 "mirror":("05 Pale silver mirror",(.71,.729,.756),.065,1.0),
 "pin":("06 Soft satin hinge steel",(.519,.492,.451),.29,.90),
}

def mat(name,c,r,m):
    a=bpy.data.materials.new(name);a.diffuse_color=(*c,1.);a.use_nodes=True
    n=a.node_tree.nodes;l=a.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.)
    p.inputs["Metallic"].default_value=m;p.inputs["Roughness"].default_value=r
    if name.startswith(("01","04")):
        coord=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
        f.inputs["Scale"].default_value=3430. if name.startswith("04") else 2580.
        f.inputs["Detail"].default_value=2.4
        b.inputs["Distance"].default_value=.000091;b.inputs["Strength"].default_value=.31 if name.startswith("04") else .12
        l.new(coord.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
        l.new(b.outputs["Normal"],p.inputs["Normal"])
    return a

def make_obj(name,p,material,moving):
    v,f=p;d=bpy.data.meshes.new(name);d.from_pydata((v*M).tolist(),[],f);d.update();d.materials.append(material)
    uv=d.uv_layers.new(name="Portable UV")
    a=rotate(v,-ANGLE) if moving else v
    for face in d.polygons:
        face.use_smooth=True
        for i in face.loop_indices:
            j=d.loops[i].vertex_index
            uv.data[i].uv=(float((a[j,0]+41.)/82.),float((a[j,1]+38.)/78.))
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o)
    if moving:o["pivot"]="X, y=37.55 mm; z=12.16 mm, opening 106 degrees"
    return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").is_file():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Lid open 106 degrees. Compact pan and mirror are separate."
    mm={k:mat(*args) for k,args in MATS.items()}
    for name,k,p,m in design():make_obj(name,p,mm[k],m)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H223 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def count_edges(v,f):
    lut={};ix=[]
    for p in v:
        key=tuple(np.round(p,4))
        if key not in lut:lut[key]=len(lut)
        ix.append(lut[key])
    e=Counter()
    for a in f:
        p=[ix[i] for i in a]
        for i,j in zip(p,p[1:]+p[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(n!=2 for n in e.values())

def hinge_section(v,f,x):
    # Section the existing faces in their real shaft-orthogonal plane.
    # Inclusive segment endpoints prevent losing samples on shared mesh edges.
    q=[]
    for ids in f:
        a=v[np.asarray(ids)];b=np.roll(a,-1,axis=0)
        u=a[:,0]-x;w=b[:,0]-x
        assert not np.any(abs(u)<1.e-5),(x,u)
        use=(u<0)!=(w<0)
        if not np.any(use):continue
        p=a[use,1:]+(b[use,1:]-a[use,1:])*(u[use]/(u[use]-w[use]))[:,None]
        assert len(p)==2,(x,len(p))
        q.append(p-np.array((PY,PZ)))
    assert len(q)>=90,(x,len(q))
    return np.asarray(q)

def hinge_radius(section,t):
    p=section[:,0,:];e=section[:,1,:]-p
    d=np.array((math.cos(t),math.sin(t)))
    cross=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
    den=cross(d,e);ok=abs(den)>1.e-9
    r=cross(p[ok],e[ok])/den[ok]
    u=cross(p[ok],d)/den[ok]
    r=r[(u>=-2.e-7)&(u<=1.+2.e-7)&(r>1.e-7)]
    assert len(r),(t,section.shape)
    return float(r.min())

def audit(out,mode):
    s=load(out,mode);objs=[o for o in s.objects if o.type=="MESH"]
    assert len(objs)==len(s.objects)==16
    q={}
    motion=("05","06","07","09","12","14")
    closed={}
    hinge={}
    mid=[]
    for o in objs:
        v=np.array([tuple(o.matrix_world@x.co) for x in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.uv_layers) and len(o.data.materials)
        n=count_edges(v,f);b=vol(v,f)
        assert n==0 and b>0,(o.name,n,b)
        q[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
        k=o.name[:2]
        if k in ("08","09","10"):
            hinge[o.name]=(rotate(v,-ANGLE) if k=="09" else v,f)
        if k in motion:
            v=rotate(v,-ANGLE)
            closed[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
            if k!="09":
                # The center knuckle intentionally rides on the axle; check its
                # journal separately. Everything else must clear the lower case.
                mid.append(v)
                mid.append(np.asarray([v[np.array(a)].mean(axis=0) for a in f]))
    def get(n):
        t=[r for k,r in q.items() if k.startswith(n)]
        assert len(t)==1;return t[0]
    def ray(q,p,d):
        v,_,_,w=q[1].ray_cast(p,d,150.)
        return None if v is None else (tuple(float(x) for x in v),float(w))
    case=get("01 /");insert=get("03 /");powder=get("04 /")
    bushing_l=get("08 / Fixed bronze hinge ear L");bushing_r=get("08 / Fixed bronze hinge ear R")
    shaft_=hinge[next(n for n in hinge if n.startswith("10 /"))]
    ears=[hinge[next(n for n in hinge if n.startswith(k))] for k in
          ("08 / Fixed bronze hinge ear L","09 /","08 / Fixed bronze hinge ear R")]
    ax=[]
    for x,b in ((-13.,ears[0]),(-8.2,ears[0]),(-4.1,ears[1]),(0.,ears[1]),
                (4.1,ears[1]),(8.2,ears[2]),(13.,ears[2])):
        p=hinge_section(*shaft_,x);h=hinge_section(*b,x)
        for i in range(40):
            for phase in (0.,.371):
                t=(i+phase)*math.tau/40.
                ax.append(hinge_radius(h,t)-hinge_radius(p,t))
    assert min(ax)>.147 and max(ax)<.195,(min(ax),max(ax))
    inner_planes=[float(bushing_r[0][:,0].min()),float(-bushing_l[0][:,0].max())]
    revolve=float(np.abs(closed["09"][0][:,0]).max())
    axial=min(inner_planes)-revolve
    assert .29<axial<.34,axial
    # Conservative analytic upper envelope enclosing every stationary face
    # under the full ellipse; validated on the actual loaded vertices.
    ref=max(float(case[0][:,2].max()),float(get("13 /")[0][:,2].max()))
    assert 11.91<ref<11.97,ref
    move=np.concatenate(mid);gap=[]
    for t in np.linspace(0.,ANGLE,107):
        w=rotate(move,float(t))
        use=(w[:,0]/A)**2+(w[:,1]/B)**2<1.0002
        if use.any():gap.append(float(w[use,2].min()-ref))
    assert len(gap)>69 and min(gap)>.279,(len(gap),min(gap))
    fits=[]
    for a in np.arange(49)*math.tau/49:
        c,h=math.cos(a),math.sin(a)
        # The pan profile is elliptical; compare the first surface hit using the
        # same heading from the origin for both actual surfaces.
        heading=(A*c,B*h,0.);R=math.hypot(heading[0],heading[1])
        unit=(heading[0]/R,heading[1]/R,0.)
        inner=ray(case,(0.,0.,6.25),unit)
        outer=ray(insert,(.745*heading[0],.745*heading[1],6.25),(-unit[0],-unit[1],0.))
        assert inner and outer
        fits.append(inner[1]-math.hypot(*outer[0][:2]))
    assert .361<min(fits)<.42 and max(fits)<.429,(min(fits),max(fits))
    on_axis=(0.,0.,0.)
    floor=ray(case,(0.,0.,13.),(0,0,-1.));pad=ray(insert,(0,0,13),(0,0,-1))
    face=ray(powder,(0.,0.,13.),(0,0,-1.));mirror=ray(closed["07"],on_axis,(0,0,1))
    assert floor and face and mirror and pad
    assert 3.85<floor[0][2]<3.95 and 4.61<pad[0][2]<4.73
    assert 8.89<face[0][2]<8.96 and 12.87<mirror[0][2]<12.96
    assert mirror[0][2]-face[0][2]>3.92
    dims=np.ptp(np.concatenate([p[0] for p in q.values()]),axis=0)
    assert 81.0<dims[0]<81.3 and 100.0<dims[1]<105. and 80.8<dims[2]<84.6,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,pieces=len(objs),opened_mm=dims.tolist(),
           tested_hinge_poses=107,virtual_opening_degrees=math.degrees(ANGLE),sampled_hinge_wall_min_radius_gap_mm=min(ax),
           hinge_axial_face_gap_mm=axial,hinge_radial_section_checks=len(ax),conservative_case_sweep_clearance_mm=min(gap),
           actual_pan_side_gap_mm=[min(fits),max(fits)],closed_mirror_to_powder_mm=mirror[0][2]-face[0][2],
           note="No separately counted puff or mirror, no formula or magnetic closure claims.")
    raw=json.dumps(r,indent=2,allow_nan=False);dest=out/f"audit-{mode}.json"
    if not dest.exists():
        with dest.open("x",encoding="utf8") as f:f.write(raw+"\n")
    print("H223 AUDIT PASS",raw,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view=="closed":
        t=Vector((0,PY*M,PZ*M))
        R=Matrix.Translation(t)@Matrix.Rotation(ANGLE,4,"X")@Matrix.Translation(-t)
        parts=[o for o in s.objects if o.name[:2] in ("05","06","07","09","12","14")]
        assert len(parts)==6
        for o in parts:o.matrix_world=R@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0,0,-.00006))
    bg=mat("Studio only / cocoa grey textile",(.025,.017,.019),.91,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1840.;b.inputs["Strength"].default_value=.16
    b.inputs["Distance"].default_value=.000090
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,pos,e,a,b,c in (
        ("Warm raking dressing light",(-.156,-.104,.164),12.8,.086,.140,(1.,.920,.851)),
        ("Long far champagned rim",(.069,.161,.153),11.8,.120,.069,(1.,.886,.814)),
        ("Restrained frontal soft reflection",(.083,-.150,.089),6.3,.077,.112,(.91,.958,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0,.004,.027))
    wr=bpy.data.worlds.new("Studio only / subtle warm backdrop")
    wr.use_nodes=True;s.world=wr;b=wr.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.468,.426,.441,1);b.inputs["Strength"].default_value=.13
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.00046;d.clip_end=5
    if view=="hero":
        o.location=(.100,-.171,.151);aim(o,(0,.015,.036));d.ortho_scale=.151
    elif view=="closed":
        o.location=(.112,-.166,.151);aim(o,(0,.002,.010));d.ortho_scale=.127
    else:
        o.location=(.095,-.170,.157);aim(o,(.003,.004,.029));d.ortho_scale=.116
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.29
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H223 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?");p.add_argument("view",choices=("hero","detail","closed"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file()
    out=a.project.resolve()/"assets"/"Studio"/ASSET/a.rev
    if a.task=="build":
        assert not a.mode and not a.view;build(out)
    elif a.task=="audit":
        assert a.mode and not a.view;audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)
