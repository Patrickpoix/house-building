"""H313 machine-foot capture tray sized to the original A116.

-- build r01 --project <actual local project>
-- render r01 --project <root> --view hero|seat|fit [--format glb]
Existing A116 may be imported into memory solely for measurements or the
fit view. It is never edited on disk or packaged with the tray. No claim
about real machine vibration isolation, loads, water tightness or plumbing.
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

ID="H313"
SEATS=((-.234,-.229),(.234,-.229),(-.234,.227),(.234,.227))
FZ=.0415
M={}

def pbr(key,name,col,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1.)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough
    p.inputs["IOR"].default_value=1.46
    p.inputs["Specular IOR Level"].default_value=.27
    M[key]=m
    return p

def mats(out):
    pbr("shell","H313 muted biscuit pan polymer",(.541,.442,.346),.51)
    pbr("stand","H313 warm stone raised plinth polymer",(.448,.369,.287),.56)
    pbr("socket","H313 charcoal-sage capture cups",(.123,.180,.153),.67)
    pbr("lip","H313 quiet bronze inner rim accent",(.289,.250,.183),.55)
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    y=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    a=2*np.pi*(x*344.+y*421.+.17*np.sin(12*x))
    b=2*np.pi*(x*182.-y*281.+.21*np.sin(17*y))
    rough=.53+.028*np.sin(a)*np.sin(b)+.014*np.sin(.37*a+.82*b)
    tex=out/"textures";tex.mkdir()
    im=image_from_values("H313 molded pan roughness",rough,tex/"H313_pan_roughness.png","Non-Color")
    nt=M["shell"].node_tree;node=nt.nodes.new("ShaderNodeTexImage");node.image=im
    nt.links.new(node.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,v,f,material):
    V=np.asarray(v)
    a,b,c=np.swapaxes(V[np.array([(q[0],i,j) for q in f for i,j in zip(q[1:-1],q[2:])])],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:f=[tuple(reversed(q)) for q in f]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    me.materials.append(M[material])
    uv=me.uv_layers.new(name="Appliance hard-surface UV")
    for p in me.polygons:
        p.use_smooth=abs(p.normal.z)<.999
        for i in p.loop_indices:
            x,y,z=me.vertices[me.loops[i].vertex_index].co
            u,w=.5+x/.75,.5+y/.8
            if abs(p.normal.z)<.66:
                if abs(p.normal.x)>abs(p.normal.y):u+=.63*z*p.normal.x
                else:w+=.63*z*p.normal.y
            uv.data[i].uv=(u,w)
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o

def loft(name,layers,material,caps=False):
    n=len(layers[0]);v=sum(layers,[])
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%len(layers))*n+(j+1)%n,((i+1)%len(layers))*n+j)
       for i in range(len(layers)-(1 if caps else 0)) for j in range(n)]
    if caps:
        i=len(v);v.extend(tuple(np.mean(vv,axis=0)) for vv in (layers[0],layers[-1]))
        f.extend((i,(j+1)%n,j) for j in range(n))
        f.extend((i+1,(len(layers)-1)*n+j,(len(layers)-1)*n+(j+1)%n) for j in range(n))
    return mesh(name,v,f,material)

def plan(a,b,r,z,dy=0,dx=0):
    out=[]
    C=((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))
    for k,(x,y) in enumerate(C):
        for j in range(16):
            t=(k+j/15)*pi/2
            out.append((x+r*cos(t)+dx,y+r*sin(t)+dy,z))
        last=out[-1]
        a1,b1=C[(k+1)%4];a1+=r*cos((k+1)*pi/2)+dx;b1+=r*sin((k+1)*pi/2)+dy
        for j in range(1,40):
            q=j/40.
            out.append((last[0]+(a1-last[0])*q,last[1]+(b1-last[1])*q,z))
    return out

def floor_z(x,y):
    # Unpierced shallow catchment with a broad lower service depression.
    # No hole or cap suggests false plumbing provision.
    return .0108+.00315*(y+.32)/.64-.0049*exp(-((x/.101)**2+((y+.271)/.053)**2))

def pan():
    layers=[
        plan(.047,.051,.020,0.),plan(.273,.304,.038,0.),
        plan(.326,.349,.039,0.),plan(.336,.359,.044,.001),
        plan(.341,.364,.047,.004),plan(.344,.367,.048,.008),
        plan(.345,.368,.049,.018),plan(.344,.367,.048,.032),
        plan(.342,.365,.047,.038),plan(.339,.362,.046,.042),
        plan(.335,.358,.044,.043),plan(.330,.353,.041,.042),
        plan(.326,.349,.039,.039),plan(.322,.345,.037,.033),
        plan(.319,.342,.034,.027),plan(.317,.340,.032,.021),
        plan(.314,.337,.030,.016),plan(.310,.333,.028,.0146),
    ]
    for s in np.r_[np.linspace(.99,.61,18),np.linspace(.59,.12,14)]:
        p=plan(.309*s,.332*s,.027*s,.013)
        layers.append([(x,y,floor_z(x,y)) for x,y,z in p])
    return loft("H313 closed molded drip catch tray",layers,"shell",True)

def circular_ring(r,z,x,y,N=96):
    return [(x+r*cos(t),y+r*sin(t),z) for t in np.arange(N)*2*pi/N]

def seat_parts():
    for i,(x,y) in enumerate(SEATS):
        # Plinth lower contour follows the local pan slope, never suspended.
        p=[[(X,Y,floor_z(X,Y)-.0007) for X,Y,z in circular_ring(r,.01,x,y)]
           for r in (.012,.043,.047)]
        p += [circular_ring(r,z,x,y) for r,z in [(.048,.017),(.0475,.021),(.0465,.026),
                                             (.044,.030),(.040,.033),(.037,.0335),(.012,.0335)]]
        loft(f"H313 reinforced locating plinth {i+1}",p,"stand",True)
        # The side wall receives a circular authentic foot and its floor
        # provides a positive continuous contact plane. Ø57 mm cylindrical
        # free envelope for the project's Ø50 mm adjustable feet.
        p=[circular_ring(r,z,x,y) for r,z in [(.010,.0335),(.037,.0335),(.043,.034),
                (.045,.036),(.045,.039),(.044,.049),(.042,.053),(.040,.055),
                (.036,.0556),(.032,.0554),(.0295,.0544),(.0285,.0518),
                (.0285,.0445),(.0277,.0424),(.0264,FZ),(.023,FZ),(.010,FZ)]]
        loft(f"H313 elastomer capture cup {i+1}",p,"socket",True)
    # Small lip rail wax strip aesthetic aid mounted outside the rim's
    # throat. No fastener drilling or technical drain connection.
    x0=-.115;x1=.115
    v=[(x,y,z) for z in (.016,.022) for y in (-.370,-.3666) for x in (x0,x1)]
    f=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)]
    mesh("H313 front seam accent",v,f,"lip")

def build(out,project):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    mats(out);o=pan();seat_parts()
    o["reference"]="GAONA GA-LF010 integrated pose of pan and four pads; Technotech D77 photos for foot-pedestal relationship. Original sealed sump shape and sockets sized to A116."
    o["scope"]="Purpose-specific appliance drip tray plus physical circular retaining cups. No leakage, anti-vibration performance, rated load, appliance compatibility beyond this virtual A116, or attachment claims."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,project,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print("H313 "+fmt+" "+json.dumps(report),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    return sc,[o for o in sc.objects if o.type=="MESH"]

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world@p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def load_washer(project):
    sc=bpy.context.scene;before=set(sc.objects)
    path=project/"assets"/"A116"/"A116.glb"
    if not path.is_file():raise ValueError("actual existing A116 source required")
    bpy.ops.import_scene.gltf(filepath=str(path),merge_vertices=True)
    obs=[o for o in sc.objects if o not in before]
    feet=[o for o in obs if "可调橡胶脚" in o.name and o.type=="MESH"]
    if len(feet)!=4:raise ValueError("expected four actual adjustable A116 feet")
    bpy.context.view_layer.update()
    return obs,feet

def audit(out,project,fmt):
    sc,obs=load(out,fmt);bpy.context.view_layer.update()
    if len(obs)!=10:raise ValueError("catch tray, four pads or four pedestals missing")
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(q.calc_area()<1e-14 for q in bm.faces) or bm.calc_volume(signed=True)<=0.:
            raise ValueError(f"invalid {o.name}")
        bm.free()
    pts=np.array([tuple(o.matrix_world@v.co) for o in obs for v in o.data.vertices])
    dim=np.ptp(pts,axis=0)*1000
    if not (686<dim[0]<695 and 733<dim[1]<742 and 53<dim[2]<57) or abs(pts[:,2].min())>2e-5:
        raise ValueError(f"base dimensions/floor {dim}")
    tray=next(o for o in obs if o.name.startswith("H313 closed"))
    T=bvh(tray)
    top=[]
    for x in np.linspace(-.273,.273,17):
        for y in np.linspace(-.291,.290,17):
            h=T.ray_cast((float(x),float(y),.070),(0,0,-1))[0]
            if h is None or h.z<=.004 or h.z>.022:raise ValueError("continuous water catch floor not found")
            top.append(h.z)
    wet=T.ray_cast((0.,-.271,.070),(0,0,-1))[0].z
    rail=T.ray_cast((0.,.271,.070),(0,0,-1))[0].z
    if rail-wet<.005:raise ValueError("access depression is not below main pan floor")
    rims=[]
    for x,y in [(x,y) for x in (-.334,.334) for y in (-.250,-.120,0,.120,.250)]+[(x,y) for x in (-.271,-.120,0,.120,.271) for y in (-.357,.357)]:
        p=T.ray_cast((x,y,.070),(0,0,-1))[0]
        if p is None or p.z<.037:raise ValueError("perimeter retention lip absent")
        rims.append(p.z)
    foot_pos=[]
    _,feet=load_washer(project)
    for i,(x,y) in enumerate(SEATS):
        foot=min(feet,key=lambda o:(o.matrix_world.translation.x-x)**2+(o.matrix_world.translation.y-y)**2)
        xy=foot.matrix_world.translation
        if max(abs(x-xy.x),abs(y-xy.y))>5e-5:raise ValueError("source foot center position changed")
        u=np.array([tuple(foot.matrix_world@v.co) for v in foot.data.vertices])
        rad=max(np.linalg.norm(u[:,:2]-[x,y],axis=1))
        G=bvh(next(o for o in obs if o.name==f"H313 elastomer capture cup {i+1}"))
        F=bvh(foot)
        zmin=min(u[:,2]); supported=[]
        for dx,dy in ((0,0),(.014,0),(-.014,0),(0,.014),(0,-.014),(.011,.011),(-.011,.011),(.011,-.011),(-.011,-.011)):
            pp=(x+dx,y+dy)
            contact=G.ray_cast((*pp,.075),(0,0,-1))[0]
            floor=F.ray_cast((*pp,-.008),(0,0,1))[0]
            if contact is None or floor is None or abs(contact.z-(floor.z-zmin+FZ))>.00018:
                raise ValueError("actual A116 foot not seated flat")
            supported.append(contact.z)
        d=[]
        for a in np.arange(16)*2*pi/16:
            h=G.ray_cast((x,y,FZ+.006),(cos(a),sin(a),0))[0]
            if h is None:raise ValueError("capture wall is open")
            d.append(((h.x-x)**2+(h.y-y)**2)**.5-rad)
        if not .0029<min(d)<=max(d)<.0041:
            raise ValueError(f"actual foot envelope too tight or otherwise incoherent: {d}")
        foot_pos.append(dict(index=i+1,foot_diameter_mm=round(rad*2000,3),floor_probes=len(supported),
                      stop_rays=len(d),minimum_radial_gap_mm=round(min(d)*1000,3)))
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as fp:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or total!=(out/(ID+".glb")).stat().st_size:raise ValueError("bad GLB")
            data=json.loads(fp.read(n))
        if not data.get("images") or any("bufferView" not in q for q in data["images"]):
            raise ValueError("molded finish texture not embedded")
    return dict(format=fmt,body_dimensions_mm=dim.round(3).tolist(),surface_support_probes=289,
                continuous_retaining_perimeter_probes=len(rims),lower_sump_geometry_mm=round((rail-wet)*1e3,3),
                actual_A116_seats=foot_pos,notes="Measured geometry only. No leak, vibration, rated load or installation claim.")

def render(out,project,fmt,view,size,spp):
    dest=out/f"{fmt}-{view}-{size}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    base=next(o for o in sc.objects if o.type=="MESH" and o not in obs)
    base.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.141,.115,.087,1.)
    if view=="fit":
        washer,feet=load_washer(project)
        zmin=min((o.matrix_world @ v.co).z for o in feet for v in o.data.vertices)
        shift=FZ-zmin
        for ob in washer:
            if ob.parent not in washer:
                mat=ob.matrix_world.copy();mat.translation.z+=shift;ob.matrix_world=mat
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None"
    sc.view_settings.exposure=-.88
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.26,.237,.206,1.)
    bg.inputs["Strength"].default_value=.26
    for ob in list(sc.objects):
        if ob.type=="LIGHT":
            if ob.location.x<0:
                ob.data.energy=66.
                ob.data.size=.79;ob.data.size_y=.51
            elif ob.location.y>0:
                ob.data.energy=37.
            else:
                ob.data.energy=10.
            orient(ob,(0,0,.28 if view=="fit" else .035))
    opts=dict(hero=((1.22,-1.36,1.04),(0,.019,.017),1.125),
              seat=((.695,-.707,.319),(.209,-.218,.039),.301),
              fit=((1.31,-1.65,1.25),(0,.008,.458),1.31))
    loc,tr,scale=opts[view]
    cam.location=loc;orient(cam,tr);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=size;sc.render.resolution_y=int(size*.87)
    sc.cycles.samples=spp;sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","seat","fit"),default="hero")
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
