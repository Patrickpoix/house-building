"""H308 hand-held vertical garment steamer, nonoperational scene asset.

Build: -- build r01 --project <actual project root>.
Render: -- render r01 --project <root> --view hero|head|tank [--format glb].
This model only depicts the visible domestic object. It is not a device for
fabrication or a steam, heat, electrical, flow, or fabric performance test.
"""
import argparse
import json
from math import atan2, cos, pi, sin, sqrt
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

ID="H308"
M={}
CZ=.269
N=144

def mat(key,name,rgb,rough,metal=0.0,tr=0.0):
    m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1.)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
    p.inputs["Transmission Weight"].default_value=tr
    p.inputs["IOR"].default_value=1.46 if tr else 1.48
    M[key]=m
    return p

def mats(out):
    for args in [
        ("oat","Warm sandstone dry silicone ABS",(.55,.457,.345),.56),
        ("sage","Muted thyme soft-touch rim",(.241,.328,.254),.56),
        ("dark","Graphite heat-isolation trim",(.073,.069,.058),.58),
        ("gold","Muted brushed bronze control",(.47,.338,.211),.42,.64),
        ("amber","Pale tea removable water window",(.57,.451,.304),.28,0.,.74),
        ("ink","Cream fill mark",(.77,.688,.556),.56),
        ("metal","Brushed upright steam plate",(.46,.486,.469),.39,.78),
    ]:mat(*args)
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    v=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    rough=.40+.038*np.sin(2*pi*(469*u+.067*np.sin(7*v)))+.012*np.sin(2*pi*(880*u+v))
    t=out/"textures";t.mkdir()
    im=image_from_values("H308 vertical plate roughness",rough,t/"H308_plate_roughness.png","Non-Color")
    nt=M["metal"].node_tree;node=nt.nodes.new("ShaderNodeTexImage");node.image=im
    nt.links.new(node.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,v,f,mat,smooth=True):
    vv=np.asarray(v)
    a,b,c=np.swapaxes(vv[np.array([(q[0],i,j) for q in f for i,j in zip(q[1:-1],q[2:])])],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:f=[tuple(reversed(q)) for q in f]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    me.materials.append(M[mat]);uv=me.uv_layers.new(name="Steamer hard-surface UV")
    for p in me.polygons:
        p.use_smooth=smooth and len(p.vertices)==4
        for i in p.loop_indices:
            x,y,z=me.vertices[me.loops[i].vertex_index].co
            uv.data[i].uv=(.5+x/.154,.5+(z-CZ)/.166) if abs(p.normal.y)>.55 else (.5+atan2(y,x)/(2*pi),.15+z/.4)
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob)
    return ob

def loft(name,layers,mat,caps=False,smooth=True):
    n=len(layers[0]);v=sum(layers,[])
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%len(layers))*n+(j+1)%n,((i+1)%len(layers))*n+j)
       for i in range(len(layers)-(1 if caps else 0)) for j in range(n)]
    if caps:
        i=len(v);v.extend(tuple(np.mean(layer,axis=0)) for layer in (layers[0],layers[-1]))
        f.extend((i,(j+1)%n,j) for j in range(n))
        f.extend((i+1,(len(layers)-1)*n+j,(len(layers)-1)*n+(j+1)%n) for j in range(n))
    return mesh(name,v,f,mat,smooth)

def oval(a,b,cy,z,n=N,cx=0.):
    return [(cx+a*cos(t),cy+b*sin(t),z) for t in np.arange(n)*2*pi/n]

def head_r(t, a=.055,b=.055):
    co,si=cos(t),sin(t)
    # Superellipse with modest shoulders. Wider below the crest, not a
    # Japanese press iron shield or a traced commercial head.
    a*=1.-.106*si
    return (abs(co/a)**3.6 + abs(si/b)**3.6)**(-1/3.6)

def plate_depth(x,z):
    return -.0833+.0011*(x/.055)**2+.00055*((z-CZ)/.055)**2

def headcontour(y,scale=1.,fit_depth=False):
    pts=[]
    for a in np.arange(N)*2*pi/N:
        r=head_r(a)*scale;x=r*cos(a);z=CZ+r*sin(a)
        yy=plate_depth(x,z)+y if fit_depth else y
        pts.append((x,yy,z))
    return pts

def surround():
    # Soft rounded stacked shell with an actual vertical forward aperture.
    loft("Forward sculpted vertical steam head body",[
        headcontour(.036,.44),headcontour(.037,.56),headcontour(.033,.71),
        headcontour(.024,.88),headcontour(.010,.97),headcontour(-.010,1.01),
        headcontour(-.040,1.045),headcontour(-.065,1.038),
        headcontour(-.072,1.012),headcontour(-.073,.96),
        headcontour(-.068,.916),headcontour(-.037,.875),headcontour(-.006,.75),
        headcontour(.010,.48)
    ],"sage",True)
    loft("Heat guard rolled charcoal nose surround",[
        headcontour(-.0747,1.009),headcontour(-.071,1.018),headcontour(-.064,1.026),
        headcontour(-.060,1.010),headcontour(-.060,.935),headcontour(-.072,.95),
        headcontour(.004,.955,True),headcontour(.002,1.001,True)
    ],"dark")
    loft("Seating line bronze trim",[
        headcontour(-.0686,1.045),headcontour(-.067,1.048),
        headcontour(-.0652,1.046),headcontour(-.0641,1.039),
        headcontour(-.0662,1.035)
    ],"gold")

def faceplate():
    X=np.array([-.029,-.0097,.0097,.029])
    Z=np.array([.239,.251,.263,.275,.287,.299])
    v=[];ff=[];lut={};holes=[];edge={}
    def vx(x,y,z):
        k=round(x,10),round(y,10),round(z,10)
        if k not in lut:lut[k]=len(v);v.append((x,y,z))
        return lut[k]
    def rface(seq):
        a=[];b=[]
        for x,z in seq:
            y=plate_depth(x,z)
            a.append(vx(x,y,z));b.append(vx(x,y+.0018,z))
        return a,b
    def band(A,B):
        for j in range(len(A)):
            k=(j+1)%len(A);ff.append((A[j],A[k],B[k],B[j]))
    for i,(xa,xb) in enumerate(zip(X,X[1:])):
        for j,(za,zb) in enumerate(zip(Z,Z[1:])):
            R=[(xa,za),(xb,za),(xb,zb),(xa,zb)]
            seq=[]
            for (x,z),(xx,zz) in zip(R,R[1:]+R[:1]):
                seq.extend((x+(xx-x)*t/4,z+(zz-z)*t/4) for t in range(4))
            A,B=rface(seq)
            x0=.5*(xa+xb)+(.0008 if j%2 else -.0008)
            z0=.5*(za+zb)
            r=(.00138,.00156,.00148)[(i+j)%3]
            holes.append((x0,z0,r))
            inside=[]
            for x,z in seq:
                angle=atan2(z-z0,x-x0)
                inside.append((x0+r*cos(angle),z0+r*sin(angle)))
            C,D=rface(inside)
            band(A,C);band(D,B);band(C,D)
            for k in range(len(A)):
                l=(k+1)%len(A);key=tuple(sorted((A[k],A[l])))
                if key in edge:del edge[key]
                else:edge[key]=(A[k],A[l],B[k],B[l])
    # Fan the rectangular working area out into an organic face stamped from
    # one thin sheet. This leaves all 15 punched holes genuinely open.
    for a,b,c,d in edge.values():
        def rim(k):
            x,_,z=v[k]
            ang=atan2(z-CZ,x)
            rr=head_r(ang)
            return rr*cos(ang),CZ+rr*sin(ang)
        e,g=rface([rim(a),rim(b)])
        ff.extend(((e[0],e[1],b,a),(c,d,g[1],g[0]),(e[1],e[0],g[0],g[1])))
    return v,ff,holes

def handle():
    loft("Tapered insulated vertical hand grip",[
        oval(.010,.010,-.029,.087),oval(.016,.014,-.026,.090),
        oval(.020,.016,-.021,.099),oval(.021,.017,-.016,.119),
        oval(.022,.018,-.014,.151),oval(.022,.018,-.012,.178),
        oval(.024,.021,-.009,.197),oval(.027,.026,-.004,.216),
        oval(.029,.028,.000,.232),oval(.028,.026,.002,.245),
        oval(.024,.022,.002,.250),oval(.012,.011,.003,.253)
    ],"oat",True)
    loft("Forward thumb trigger",[
        oval(.008,.003,-.026,.166),oval(.010,.0044,-.028,.169),
        oval(.011,.0052,-.030,.172),oval(.011,.0056,-.032,.177),
        oval(.009,.0047,-.032,.184),oval(.007,.0028,-.031,.188)
    ],"gold",True)
    loft("Fixed standing heel grip spine",[
        oval(.016,.013,-.030,.010),oval(.020,.015,-.032,.015),
        oval(.021,.014,-.032,.039),oval(.019,.012,-.031,.064),
        oval(.018,.013,-.030,.088),oval(.0165,.012,-.027,.102),
        oval(.013,.009,-.024,.111)
    ],"oat",True)
    loft("True floor base warm matte outsole",[
        oval(.026,.033,.003,0.),oval(.036,.042,.003,.0005),
        oval(.038,.044,.003,.002),oval(.039,.043,.003,.004),
        oval(.038,.042,.003,.008),oval(.035,.038,.003,.011),oval(.026,.026,.002,.012)
    ],"dark",True)
    loft("Water connection saddle",[
        oval(.015,.010,.003,.096),oval(.020,.015,.004,.099),
        oval(.022,.019,.003,.105),oval(.023,.020,.001,.110),
        oval(.022,.018,-.004,.113),oval(.020,.017,-.008,.114)
    ],"sage",True)

def tank():
    loft("TANK hollow sandstone water reservoir",[
        oval(.010,.010,.019,.010),oval(.023,.020,.018,.010),
        oval(.027,.025,.017,.0115),oval(.029,.027,.017,.015),
        oval(.031,.027,.016,.024),oval(.032,.028,.016,.038),
        oval(.031,.027,.017,.059),oval(.030,.026,.017,.077),
        oval(.027,.024,.017,.089),oval(.024,.022,.016,.096),
        oval(.020,.019,.016,.100),oval(.017,.015,.015,.103),
        oval(.016,.014,.015,.103),oval(.015,.013,.015,.101),
        oval(.0153,.0135,.015,.098),oval(.019,.016,.015,.095),
        oval(.022,.018,.016,.090),oval(.025,.020,.016,.079),
        oval(.027,.023,.017,.061),oval(.028,.024,.017,.040),
        oval(.027,.023,.017,.025),oval(.026,.022,.017,.020),
        oval(.024,.020,.017,.016),oval(.020,.017,.019,.014),
        oval(.010,.010,.019,.013)
    ],"amber",True)
    loft("TANK removable seal plug",[
        oval(.007,.006,.015,.098),oval(.012,.011,.015,.098),
        oval(.0138,.0126,.015,.099),oval(.0145,.0130,.015,.101),
        oval(.0174,.0152,.015,.104),oval(.0171,.0150,.015,.106),
        oval(.0145,.0127,.015,.107),oval(.009,.008,.015,.107)
    ],"sage",True)
    # Ink band bonded to the rear view of the transparent tank.
    rr=[]
    for z,depth in [(.075,.001),(.077,.001),(.077,0),(.075,0)]:
        rr.append([(.0277*sin(t),.0165+(.0264+depth)*cos(t),z)
                   for t in np.linspace(-.35,.35,32)])
    v=sum(rr,[]);n=32
    f=[(i*n+j,i*n+j+1,((i+1)%4)*n+j+1,((i+1)%4)*n+j) for i in range(4) for j in range(n-1)]
    f.extend([(0,n,2*n,3*n),(n-1,4*n-1,3*n-1,2*n-1)])
    mesh("TANK visible muted nominal fill arc",v,f,"ink")

def cable():
    # Visible cable and stylized unplugged plug. No powered functionality.
    path=np.array([
        (0,-.035,.041),(0,-.046,.039),(0,-.063,.024),(.008,-.083,.011),
        (.023,-.103,.006),(.044,-.116,.0048),(.074,-.116,.0047),
        (.105,-.107,.0047),(.131,-.096,.0046),(.157,-.091,.0046),
        (.178,-.091,.0047),(.192,-.088,.0056),(.208,-.084,.008),
    ])
    knots=np.arange(len(path));up=np.linspace(knots[0],knots[-1],151)
    P=np.stack([np.interp(up,knots,path[:,i]) for i in range(3)],axis=1)
    for _ in range(14):
        P[1:-1]=.26*P[:-2]+.48*P[1:-1]+.26*P[2:]
    rows=[]
    for j,p in enumerate(P):
        d=P[min(j+1,len(P)-1)]-P[max(j-1,0)]
        d/=np.linalg.norm(d);u=np.cross(d,[0,0,1]);u/=np.linalg.norm(u);w=np.cross(d,u)
        r=.0031+max(0,1-j/16)*.0033
        rows.append([tuple(p+r*(u*cos(a)+w*sin(a))) for a in np.arange(16)*2*pi/16])
    loft("Flexible plugged-off cord and strain sleeve",rows,"dark",True)
    for label,yy,zz,struc in [("Stylized unplugged terminal",-.082,.012,"dark"),
                              ("Terminal pin one",-.088,.012,"metal"),
                              ("Terminal pin two",-.076,.012,"metal")]:
        x=.225 if label.startswith("Stylized") else .242
        bpy.ops.mesh.primitive_cube_add(size=1,location=(x,yy,zz))
        o=bpy.context.object;o.name=label
        o.dimensions=(.040,.031,.019) if label.startswith("Stylized") else (.017,.0032,.007)
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        o.data.materials.append(M[struc])
        b=o.modifiers.new("Molded rounded plug profile","BEVEL");b.width=.004 if label.startswith("Stylized") else .00075;b.segments=4
        bpy.ops.object.modifier_apply(modifier=b.name)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    mats(out);surround();handle();tank();cable()
    v,f,hol=faceplate();plate=mesh("Upright brushed steam dispersion face",v,f,"metal")
    plate["reference"]="Philips 7000 / 3000 official vertical head and removable reservoir lifestyle images; Steamery Cirrus Core product dimensions and visible level. Original standing geometry only."
    plate["scope"]="Vertical garment steamer scene asset, not the A196 steam press iron. No heat, electric, steam, rated tank or real-world safety performance claimed."
    (out/"port-probes.json").write_text(json.dumps(hol)+"\n",encoding="utf8")
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=plate
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print("H308 "+fmt+" "+json.dumps(d),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    return sc,[o for o in sc.objects if o.type=="MESH"]

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);bpy.context.view_layer.update()
    if len(obs)<13:raise ValueError("visible parts missing")
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if any(not e.is_manifold for e in bm.edges) or not o.data.uv_layers.active or any(p.calc_area()<1e-14 for p in bm.faces) or bm.calc_volume(signed=True)<=0.:
            raise ValueError(f"invalid {o.name}")
        bm.free()
    lookup={o.name:o for o in obs}
    P=bvh(lookup["Upright brushed steam dispersion face"])
    pts=json.loads((out/"port-probes.json").read_text(encoding="utf8"))
    for x,z,r in pts:
        for dx,dz in ((0,0),(.4*r,0),(0,-.4*r)):
            if P.ray_cast((x+dx,-.100,z+dz),(0,1,0))[0] is not None:
                raise ValueError("working head has occluded surface port")
        if P.ray_cast((x+r*1.9,-.100,z),(0,1,0))[0] is None:
            raise ValueError("missing metal bridge")
    tank=bvh(lookup["TANK hollow sandstone water reservoir"])
    core=tank.ray_cast((0,.015,.120),(0,0,-1))[0]
    ext=tank.ray_cast((0,.015,0.),(0,0,1))[0]
    if core is None or ext is None or not .0014<core.z-ext.z<.005:
        raise ValueError("reservoir aperture or floor not retained")
    def vol(zmax):
        zs=np.linspace(.0145,zmax,150)
        a=np.arange(32)*2*pi/32;areas=[]
        for z in zs:
            rr=[]
            for t in a:
                h=tank.ray_cast((0,.017,z),(cos(t),sin(t),0))[0]
                if h is None:raise ValueError("open water reservoir side")
                rr.append(h.x*h.x+(h.y-.017)**2)
            areas.append(.5*sin(2*pi/32)*sum(rr))
        return 1e6*sum((a+b)*d*.5 for a,b,d in zip(areas,areas[1:],np.diff(zs)))
    ml=vol(.077)
    if not 99.<ml<122.:
        raise ValueError(f"illustrative fill geometry drift {ml:.3f} mL")
    xyz=np.array([tuple(o.matrix_world @ q.co) for o in obs if not o.name.startswith(("Flexible","Terminal","Stylized")) for q in o.data.vertices])
    dims=(xyz.max(0)-xyz.min(0))*1000
    if abs(xyz[:,2].min())>3e-5 or min(dims[:2])<115. or not 320.<dims[2]<332.:
        raise ValueError(f"dimensions ground contract drift: {dims}")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as fp:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or total!=(out/(ID+".glb")).stat().st_size:raise ValueError("bad GLB")
            d=json.loads(fp.read(n))
        m={x["name"]:x for x in d["materials"]}
        if m["Pale tea removable water window"]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]<.70:
            raise ValueError("expected portable tank transmission")
        if "metallicRoughnessTexture" not in m["Brushed upright steam plate"]["pbrMetallicRoughness"]:
            raise ValueError("expected portable plate finish")
    return dict(format=fmt,meshes=len(obs),body_dimensions_mm=dims.round(3).tolist(),
                real_plate_ports=len(pts),port_rays=3*len(pts),bridges=len(pts),
                geometric_fill_arc_ml=round(ml,2),geometric_reservoir_floor_mm=round((core.z-ext.z)*1000,3),
                note="Geometry QA only; no steam pressure, temperature, flow, heating, leakage, appliance or garment performance claims")

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    if view=="tank":
        for ob in obs:
            if ob.name.startswith("TANK "):ob.location+=Vector((-.113,.037,-.010))
    cam=studio(sc)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.30
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.26,.231,.197,1.)
    bg.inputs["Strength"].default_value=.25
    for o in list(sc.objects):
        if o.type=="LIGHT":
            if o.location.x<0:
                o.location=(-.310,-.331,.380);o.data.energy=21.;o.data.size=.20;o.data.size_y=.122
            elif o.location.y>0:
                o.location=(.195,.311,.367);o.data.energy=18.;o.data.size=.182;o.data.size_y=.095
            else:
                o.location=(.085,-.321,.238);o.data.energy=4.;o.data.size=.181;o.data.size_y=.171
            orient(o,(0,0,.151))
        elif o.type=="MESH" and o not in obs:
            o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.144,.113,.082,1.)
    opts=dict(hero=((.48,-.56,.365),(.056,-.018,.156),.460),
              head=((.188,-.336,.320),(0,-.063,.271),.158),
              tank=((.46,-.57,.30),(-.011,-.003,.128),.443))
    loc,tr,scale=opts[view]
    cam.location=loc;orient(cam,tr);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.88)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=5
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","head","tank"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=72)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve()
    if not (p/"DOT_TASK.md").is_file() or not (p/"assets"/"Studio").is_dir():raise ValueError("pass actual project")
    out=p/"assets"/"Studio"/ID/a.revision
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
