"""H320 molded washing machine drain hose U-form, scene asset only.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view detail
-- render r01 --project <project> --format glb --view fitted

The corrugated sample hose and standpipe are not included in the asset. This
is geometry evidence only, not drain installation, load, kinking, water
safety, siphon prevention, performance, or real hose compatibility advice.
"""
import argparse
import json
from math import cos,exp,pi,sin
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

ID="H320"
R=.0515
CZ=.069
START=.022
RI=.01405
ENDLEN=CZ-START
LENGTH=2*ENDLEN+R*pi
M={}

def unit(a):
    return np.array((cos(a),0.,sin(a)))

def track(s):
    if s<=ENDLEN:return (R,0.,START+s),0.
    if s>=ENDLEN+R*pi:return (-R,0.,CZ-(s-ENDLEN-R*pi)),pi
    a=(s-ENDLEN)/R
    return (R*cos(a),0.,CZ+R*sin(a)),a

def skin(v,n,wrap=False):
    f=[];m=len(v)//n
    for i in range(m if wrap else m-1):
        a=i*n;b=((i+1)%m)*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not wrap:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def gap(s):
    pinch=exp(-((s-.023)/.0083)**4)+exp(-((s-(LENGTH-.023))/.0083)**4)
    return 77.-30.*pinch

def form():
    # Vary the groove at the two grip collars, keeping a direct
    # side-entry path along the middle. The inner and outer surfaces
    # are continuous with a real return face and solid ends.
    S=[0.,.0016,.0032]
    S.extend(np.linspace(.0048,LENGTH-.0048,222))
    S.extend((LENGTH-.0032,LENGTH-.0016,LENGTH))
    n=82;v=[]
    for s in S:
        c,a=track(s);n0=unit(a)
        g=gap(s)*pi/180;g0=pi/2+g;g1=pi/2+2*pi-g
        short=min(1.,min(s,LENGTH-s)/.0032)
        pinch=(77.-gap(s))/30.
        B=RI+.00020*(1.-short)
        theta=np.linspace(g0,g1,41)
        for outside in (True,False):
            for t in (theta if outside else theta[::-1]):
                # Continuous molded reinforcement grows out of the negative-Y
                # spine, plus a modest crown haunch (not overlay rib decals).
                spine=.0023*(.5-.5*sin(t))**18
                shoulder=.0017*pinch*(.35+.65*sin(t)**4)
                crown=.0006*exp(-((s-LENGTH/2)/.027)**2)
                lip=.0026-(1.-short)*.00059
                r=B+(lip+spine+shoulder+crown if outside else 0.)
                v.append(tuple(np.array(c)+r*cos(t)*n0+np.array((0.,r*sin(t),0.))))
    return skin(v,n)

def rounded(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
        ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
        for j in range(16) for t in ((i+j/15)*pi/2,)]

def eye():
    z0=.115
    p=((.0128,.0101,.0,.0034,-.0252),(.0149,.0111,.0013,.0041,-.025),
       (.0149,.0111,.0061,.0041,-.025),(.0137,.0101,.0075,.0037,-.025),
       (.0082,.0047,.0075,.0022,-.0267),(.0079,.0044,.0062,.0021,-.0267),
       (.0079,.0044,.0013,.0021,-.0267),(.0082,.0047,.0000,.0022,-.0267))
    return skin([(x,y+y0,z0+z) for a,b,z,r,y0 in p for x,y in rounded(a,b,r)],64,True)

def demo_hose():
    n=72;v=[];rows=np.linspace(-.098,LENGTH+.086,650)
    for outside in (True,False):
        for s in (rows if outside else rows[::-1]):
            c,a=track(float(s));rad=unit(a)
            r=.01165+.00163*(.5+.5*cos(2*pi*s/.0038))**1.65 if outside else .00915
            # De-emphasize corrugation at the open tip without pretending it is capped.
            if outside and s<-.088:r=.0122+.0004*min(1.,((s+.098)/.010)**2)
            v.extend(tuple(np.array(c)+r*cos(t)*rad+np.array((0.,r*sin(t),0.)))
                     for j in range(n) for t in (2*pi*j/n,))
    return skin(v,n,True)

def standpipe():
    p=((.0199,-.103),(.0220,-.103),(.0234,-.101),(.0234,.0075),
       (.0239,.011),(.0239,.015),(.0228,.017),(.0196,.017),(.0187,.0158),
       (.0185,.0127),(.0185,-.102),(.0199,-.103))
    n=112
    return skin([(R+r*cos(t),r*sin(t),z) for r,z in p[:-1] for j in range(n) for t in (2*pi*j/n,)],n,True)

def parts():
    return [
        ("H320 pale fern continuous U drain form",form(),"main"),
        ("H320 deep moss through tie eye",eye(),"eye"),
    ]

def materials(out):
    for k,n,c,r in (
        ("main","H320 pearled warm gray-fern nylon",(.341,.388,.317),.50),
        ("eye","H320 low-contrast deep moss clasp",(.145,.194,.154),.61),
        ("demo","Demo dark corrugated water tube",(.103,.100,.082),.57),
        ("host","Demo matte warm putty standpipe",(.467,.388,.310),.53)):
        m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
        p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["IOR"].default_value=1.45
        p.inputs["Specular IOR Level"].default_value=.35;M[k]=m
    tex=out/"textures";tex.mkdir()
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:];v=u.T
    rough=.501+.031*np.sin(2*pi*(252*u+177*v))*np.sin(2*pi*(333*u-271*v))+.018*np.sin(2*pi*(692*u+487*v))
    im=image_from_values("H320 molded warm-sage nylon roughness",rough,tex/"H320_nylon_rough.png","Non-Color")
    nt=M["main"].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
    nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,key):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[key])
    uv=d.uv_layers.new(name="Meter-scale material projection")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.154+1.66*y*p.normal.x,.07+z/.165+1.12*y*p.normal.z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);objs=[mesh(*g) for g in parts()]
    objs[0]["reference"]="Whirlpool drain hose form and LG clip into elbow bracket; original variable access channel, molded backbone and separate through-tie eye."
    objs[0]["scope"]="Visual geometry only. Not an installation accessory, hose or standpipe; no hydraulic, support, real appliance or material performance claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        m=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(m,indent=2)+"\n",encoding="utf8")
        print("H320 "+fmt+" "+json.dumps(m),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=2:raise ValueError(f"unexpected component count {len(obs)}")
    return sc,obs

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"invalid closed solid {name}")
        n+=len(bm.verts);bm.free()
    V=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(V,axis=0)*1e3
    if not (134.<dim[0]<142. and 46.<dim[1]<54. and 114.<dim[2]<120.):
        raise ValueError(f"overall dimension {dim}")
    D=bvh(next(o for k,o in obs.items() if "continuous U" in k))
    E=bvh(next(o for k,o in obs.items() if "tie eye" in k))
    dv,df=demo_hose();test=BVHTree.FromPolygons(dv,df)
    pp,pf=standpipe();wall=BVHTree.FromPolygons(pp,pf)
    through=0;seat=[]
    for s in np.linspace(.005,LENGTH-.005,47):
        p,a=track(float(s));u=unit(a)
        if D.ray_cast(p,(0.,1.,0.),.030)[0] is not None:raise ValueError(f"blocked true access slot at {s}")
        through+=1
        for b in (0.,pi,3*pi/2):
            d=tuple(cos(b)*u+np.array((0.,sin(b),0.)))
            hit,_,_,r=D.ray_cast(p,d,.028)
            if hit is None or not .01388<r<.0144:
                raise ValueError(f"incorrect centerline groove radius {s,b,r}")
            # Start past the display hose and cast back to its actual outer
            # ridge. This compares the two authored meshes, not just radii.
            origin=tuple(np.asarray(p)+.025*np.asarray(d))
            h,_,_,dist=test.ray_cast(origin,tuple(-q for q in d),.025)
            if h is None or not .00030<r-(.025-dist)<.0030:
                raise ValueError(f"demo corrugation does not stay inside groove envelope {s,b,r,dist}")
            seat.append(r-(.025-dist))
    snap=0;wide=0
    for s,expect in ((.023,True),(LENGTH-.023,True),(.047,False),(LENGTH*.50,False),(LENGTH-.048,False)):
        p,a=track(s);u=unit(a)
        for angle in (37.,143.):
            t=angle*pi/180.;d=tuple(cos(t)*u+np.array((0.,sin(t),0.)))
            q=D.ray_cast(p,d,.030)[0]
            if (q is not None)!=expect:raise ValueError(f"physical cuff shape wrong {s,angle}")
            snap+=int(expect);wide+=int(not expect)
    tie=0
    for x,y in ((0.,0.),(.005,0.),(-.005,0.),(0.,.0024),(0.,-.0024)):
        v=(x,-.0267+y,.106)
        if E.ray_cast(v,(0.,0.,1.),.024)[0] is not None:
            raise ValueError("tie slot is occluded")
        tie+=1
    for x in (-.0105,.0105):
        if E.ray_cast((x,-.0267,.106),(0.,0.,1.),.024)[0] is None:
            raise ValueError("tie slot shoulder missing")
    stand=[]
    for z in (-.038,-.019,-.004,.009):
        for j in range(4):
            t=j*pi/2;d=(cos(t),sin(t),0.);p=(R,0.,z)
            _,_,_,r=wall.ray_cast(p,d,.037)
            start=tuple(np.asarray(p)+.024*np.asarray(d))
            q,_,_,dr=test.ray_cast(start,tuple(-q for q in d),.024)
            if q is None or not .0045<r-(.024-dr)<.0085:
                raise ValueError("prop hose and standpipe geometry overlap")
            stand.append(r-(.024-dr))
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            g=json.loads(f.read(n0))
        if len(g.get("images",[]))!=1 or any("bufferView" not in im for im in g["images"]) or not any(
             "metallicRoughnessTexture" in m.get("pbrMetallicRoughness",{}) for m in g["materials"]):
            raise ValueError("portable nylon finish absent")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),solid_parts=len(obs),welded_vertices=n,
                open_side_access_sites=through,inner_groove_real_hose_radial_probes=len(seat),
                smallest_demo_hose_gap_mm=round(min(seat)*1000,4),
                high_cuff_ray_hits=snap,cleared_non_cuff_ray_probes=wide,tie_eye_open_rays=tie,
                temporary_standpipe_radial_probes=len(stand),
                smallest_demo_standpipe_gap_mm=round(min(stand)*1e3,4),
                notes="No operational, installability, material, strength or real device compatibility claim.")

def demo_material(name,c,r):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1.);m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=r;return m

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.132,.108,.084,1.)
    floor=min((o.matrix_world @ v.co).z for o in obs.values() for v in o.data.vertices)
    stage.location.z=floor-.00002
    if view=="fitted":
        M["demo"]=demo_material("Temporary dry graphite corrugated hose",(.127,.118,.090),.60)
        M["host"]=demo_material("Temporary shell-colored standpipe",(.441,.392,.331),.57)
        mesh("Demo only clipped black corrugated hose",demo_hose(),"demo")
        mesh("Demo only cream standpipe",standpipe(),"host")
        stage.location.z=-.104
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.39
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.232,.219,.198,1.)
    bg.inputs["Strength"].default_value=.167
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.178,.163,.262);o.data.energy=13.;o.data.size=.205;o.data.size_y=.082
        elif o.location.y>0:
            o.location=(.154,-.157,.208);o.data.energy=11.;o.data.size=.220;o.data.size_y=.054
        else:
            o.location=(.175,.156,.112);o.data.energy=3.0;o.data.size=.124;o.data.size_y=.100
        orient(o,(.002,0.,.064))
    shots={
      "hero":((.165,.250,.176),(.000,-.003,.079),.195),
      "detail":((.136,.198,.164),(.014,-.006,.104),.147),
      "fitted":((.155,.306,.166),(.008,-.002,.027),.315),
    }
    loc,find,scale=shots[view];cam.location=loc;orient(cam,find)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.84)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","detail","fitted"),default="hero")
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
