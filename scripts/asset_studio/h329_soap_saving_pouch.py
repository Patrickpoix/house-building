"""H329 original warm cotton drawcord soap-lather pouch. Blender script; dots only.
Official visual references: Marley's Monsters Organic Cotton Soap Saver Bag and
ECOBAGS Cotton Soap Saver Bag (perforated textiles and a true drawcord opening).
No manufacturer artwork/model. Original A157 soap is external and render/audit only.
"""
from math import cos, pi, sin
from pathlib import Path
import argparse, json, struct, sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient, studio

ID="H329"
NW,NF=72,29
Z0,Z1=.008,.0945
OPEN=.026
CZ=.100
M={}
ACTUAL_A157="A157/A157.glb"
ROWS=np.linspace(Z0,Z1,NF)
ANGLES=np.linspace(0.,2*pi,2049)
def sp(x,p):
    return np.sign(x)*abs(x)**p
E0=np.column_stack((.045*sp(np.cos(ANGLES),.52),.018*sp(np.sin(ANGLES),.62)))
ARC=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(E0,axis=0),axis=1))]
ARC/=ARC[-1]

def base(u):
    t=np.interp(u%1.,ARC,ANGLES)
    return np.array([sp(cos(t),.52),sp(sin(t),.62)])

def init():
    return [],[]

def add(g,h):
    v,f=g;w,q=h;k=len(v);v.extend(w);f.extend(tuple(k+i for i in b) for b in q)
    return g

def loft(rings,closed=False,caps=True):
    v=[tuple(p) for r in rings for p in r];n=len(rings[0]);k=len(rings)
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%k)*n+(j+1)%n,((i+1)%k)*n+j)
       for i in range(k if closed else k-1) for j in range(n)]
    if not closed and caps:f.extend([tuple(reversed(range(n))),tuple(range((k-1)*n,k*n))])
    return v,f

def unit(v):
    return v/np.linalg.norm(v)

def frames(points,closed=False,ribbon=True):
    p=np.asarray(points);e=p[1]-p[0];h=p[-1]-p[-2]
    t=np.concatenate(([e],p[2:]-p[:-2],[h]),axis=0) if not closed else np.roll(p,-1,axis=0)-np.roll(p,1,axis=0)
    t/=np.linalg.norm(t,axis=1)[:,None]
    if ribbon:
        outward=np.array([p[:,0]*.40,p[:,1]*2,np.zeros(len(p))]).T
        a=np.cross(t,outward)
        bad=np.linalg.norm(a,axis=1)<1e-8
        fallback=np.cross(t[bad],np.array((0.,1.,0.)))
        a[bad]=fallback
        bad=np.linalg.norm(a,axis=1)<1e-8
        a[bad]=np.cross(t[bad],np.array((0.,0.,1.)))
    else:
        a=np.cross(t,np.array((0.,1.,0.)))
        bad=np.linalg.norm(a,axis=1)<1e-8
        a[bad]=np.cross(t[bad],np.array((1.,0.,0.)))
    a/=np.linalg.norm(a,axis=1)[:,None]
    return p,a,np.cross(t,a)

def tube(p,r,closed=False,n=7,ribbon=True):
    p,a,b=frames(p,closed,ribbon)
    r=np.broadcast_to(r,(len(p),))[:,None]
    return loft([list(row) for row in np.stack([p+r*(a*cos(t)+b*sin(t))
                for j in range(n) for t in (2*pi*j/n,)],axis=1)],closed)

def cloth(u,z,d=0.):
    x,y=base(u)
    w=np.interp(z,(.0,.008,.015,.026,.042,.073,.089,.104),
        (.034,.036,.041,.0452,.047,.0475,.0452,.0458))
    h=np.interp(z,(.0,.008,.015,.026,.042,.073,.089,.104),
        (.002,.0028,.007,.0160,.0182,.0180,.01885,.0198))
    ds=.00036*sin(6*pi*u+49*z)+.00035*cos(12*pi*u-33*z)
    s=2*pi*u
    return np.array((w*x+.00048*sin(62*z+.12)+(ds+d)*cos(s),
                     h*y+(ds+d)*sin(s),z+.00040*sin(8*pi*u+22*z)))

def path_z(u,z,d=0):
    return cloth(u,z,d)

def meshes():
    warp=init();weft_main=init();weft_ochre=init();weft_apricot=init()
    for i in range(NW):
        tt=np.linspace(0,NF-1,(NF-1)*4+1)
        p=[path_z((i+.043*sin(t*.72+i*.59))/NW,Z0+(Z1-Z0)*t/(NF-1),
             .00024*cos(pi*(i+t))) for t in tt]
        r=.000292*(1.+.098*np.sin(1.70*tt+i*.68)+.047*np.cos(.43*tt+i*.25))
        add(warp,tube(p,r,n=7))
    tt=np.arange(NW*4)/4
    for j,z in enumerate(ROWS):
        p=[path_z(t/NW,z+.00013*sin(.82*t+j),-.00024*cos(pi*(t+j))) for t in tt]
        r=.000279*(1.+.087*np.sin(2*pi*15*tt/NW+.92*j)+.06*np.cos(2*pi*9*tt/NW+j))
        target=weft_ochre if j in (5,9) else (weft_apricot if j in (6,7,8) else weft_main)
        add(target,tube(p,r,True,n=7))
    return warp,weft_main,weft_ochre,weft_apricot

def center(u):
    p=cloth(u,CZ);p[2]=CZ+.00084*sin(6*pi*u+.3)
    return p

def lateral(u):
    a=center(u+1e-4)-center(u-1e-4)
    return unit(np.array((a[1],-a[0],0.)))

def oval_band(profile):
    return loft([[center(u)+lateral(u)*q+(0.,0.,z) for u in np.arange(NW*3)/(NW*3)]
                for q,z in profile],True)

def channel():
    # Sewn eyelet edge of a cylindrical textile tunnel; only the front interruption is open.
    U=np.linspace(.75+OPEN,1.75-OPEN,209)
    rings=[];n=14
    for u in U:
        c=center(u);d=lateral(u)
        rings.append([c+(cos(t)*d+np.array((0.,0.,sin(t))))*(r+.000035*sin(30*pi*u+3*t))
                      for r in (.00228,.00144) for j in range(n) for t in (2*pi*j/n,)])
    v=[tuple(p) for r in rings for p in r]
    f=[];w=n*2
    for k in range(len(rings)-1):
        for s in (0,n):
            for j in range(n):
                a,b=k*w+s+j,k*w+s+(j+1)%n
                f.append((a,b,b+w,a+w) if not s else (b,a,a+w,b+w))
    for k in (0,len(rings)-1):
        for j in range(n):
            a,b=k*w+j,k*w+(j+1)%n
            f.append((a,a+n,b+n,b) if k==0 else (b,b+n,a+n,a))
    return v,f

def curved(knots,count=7):
    P=np.asarray(knots);X=np.vstack((2*P[0]-P[1],P,2*P[-1]-P[-2]));out=[]
    for i in range(len(P)-1):
        a,b,c,d=X[i:i+4]
        out.extend((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)/2
                   for t in np.arange(count)/count)
    return np.vstack((out,P[-1]))

def cords():
    a,b=.75+OPEN,1.75-OPEN
    core=np.array([center(u) for u in np.linspace(a,b,463)])
    # Continue the two free strands along the tunnel tangents before turning upwards:
    # loose loop and visible gathered tie are outside, not inside the pouch.
    L=core[-1];R=core[0]
    dl=unit(L-core[-3]);dr=unit(R-core[2])
    path=np.vstack((core,curved([L,L+.00125*dl,L+.00305*dl+np.array((0.,-.001,.0013)),
        (-.0031,-.024,.1075),(-.0042,-.026,.114),(-.0163,-.025,.140),
        (-.0075,-.024,.158),(.0034,-.022,.163),(.0144,-.021,.158),
        (.018,-.023,.143),(.0091,-.026,.118),(.0016,-.025,.110),
        R+.0025*dr+np.array((0.,-.0007,.0017)),R+.00125*dr,R],10)[1:-1]))
    p,a0,b0=frames(path,True,False)
    dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    perimeter=dist[-1]+np.linalg.norm(p[-1]-p[0]);phase=2*pi*int(perimeter/.0075)*dist/perimeter
    g=init()
    for j in range(3):
        ang=phase+j*2*pi/3
        p2=p+.000489*(np.cos(ang)[:,None]*a0+np.sin(ang)[:,None]*b0)
        add(g,tube(p2,.000435,True,8,False))
    tie=[]
    for i in range(165):
        t=i/164
        angle=11*pi*t
        tie.append((-.001+.00405*cos(angle),-.0255+.00164*sin(angle),
                     .1106+.0054*t+.00055*cos(angle)))
    return g,tube(tie,.00054,False,8,False)

def sewn():
    hem=loft([[(x,ry*cos(t),.0055+rz*sin(t)+.00055*(x/.038)**2)
                for j in range(52) for t in (2*pi*j/52,)]
                for x,ry,rz in ((-.039,.0007,.00062),(-.038,.00167,.00147),(-.0365,.00248,.00255),
                                (-.035,.00293,.00308),(-.020,.0033,.00357),(0,.00356,.00388),
                                (.020,.0033,.00357),(.0365,.00255,.00261),(.039,.0008,.00080))])
    stitch=init()
    for sign in (-1,1):
        for x in np.linspace(-.032,.032,23):
            p=curved([(x-.0011,sign*.00242,.00605),(x-.00065,sign*.00350,.00662),
                     (x+.00065,sign*.00362,.00648),(x+.0011,sign*.00252,.00592)],4)
            add(stitch,tube(p,.00026,False,7,False))
        for z in np.arange(.013,.092,.00348):
            u=0 if sign==1 else .50
            p=[cloth(u+(i-4)/2100,z+.00122*sin((i-4)*pi/16),.00033+.00049*sin(pi*i/8)) for i in range(9)]
            add(stitch,tube(p,.000222,False,7))
    return hem,stitch

def parts():
    a,b,c,d=meshes();g,t=cords();h,s=sewn()
    band=oval_band(((-.00085,-.00636),(-.00066,-.00690),(.00043,-.00690),
          (.00088,-.00634),(.00091,-.00211),(.00043,-.00187),(-.0007,-.00210)))
    return [(ID+" structural flax warp over and under",a,"warp"),
       (ID+" cotton woven crosswise yarn",b,"weft"),(ID+" smoked clay stripe borders",c,"clay"),
       (ID+" faded terracotta stripe center",d,"rose"),(ID+" warm folded and sewn base",h,"tape"),
       (ID+" overcast perimeter seam stitching",s,"stitch"),
       (ID+" open circumferential drawcord channel",channel(),"green"),
       (ID+" stitched lower channel facing",band,"green"),(ID+" hanging loop three cotton plies",g,"cord"),
       (ID+" whipped drawcord join",t,"clay")]

def materials(out):
    for k,n,c,r in (
      ("warp","warm oat flax unbleached",(.443,.319,.211),.83),
      ("weft","paler oat cotton cross yarn",(.553,.387,.252),.80),
      ("clay","deep smoked clay woven line",(.307,.122,.084),.82),
      ("rose","quiet terracotta woven field",(.430,.189,.137),.82),
      ("tape","toasted edge ribbon",(.389,.280,.179),.80),
      ("stitch","warm tan two edge stitch rows",(.577,.419,.266),.86),
      ("green","muted thyme woven cord sleeve",(.194,.257,.176),.79),
      ("cord","heathered olive wax free cotton",(.320,.361,.251),.81)):
        m=bpy.data.materials.new(ID+" "+n);m.use_nodes=True;m.diffuse_color=(*c,1.)
        q=m.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=m.diffuse_color
        q.inputs["Roughness"].default_value=r;q.inputs["Specular IOR Level"].default_value=.26
        M[k]=m
    t=out/"textures";t.mkdir()
    u=np.linspace(0,1,1024,dtype=np.float32)[None,:];v=u.T
    rough=.79+.064*np.sin(2*pi*(118*u+38*v))*np.sin(2*pi*(46*u-177*v))+.043*np.sin(2*pi*(211*u-357*v))
    im=image_from_values(ID+" portable thread crosshatch roughness",rough,t/"natural-thread-micro-rough.png","Non-Color")
    for k in ("warp","weft","green","tape","cord"):
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=im
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
    d.update();d.materials.append(M[k]);uv=d.uv_layers.new(name="H329 cloth samples")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.101+.95*y*p.normal.x,.04+z/.176+.67*y*p.normal.z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def setup(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);obs=[mesh(*p) for p in parts()]
    obs[0]["scope"]="Original modeled hollow textile pouch. Separate overlapping physical yarns, stitched lower hem, open textile cord tunnel and three-ply twisted drawcord. No soap, bathroom fittings, or vendor artwork saved."
    obs[0]["reference"]="Official Marley's Monsters Organic Cotton Soap Saver Bag and ECOBAGS Cotton Soap Saver Bag product images are visual/function references. A157 geometry used read-only for independent fit audit and loaded view."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    d={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(d)!=10:raise ValueError(f"unexpected product component count {len(d)}")
    return sc,d

def tree(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def ref(out,sc):
    p=out.parents[2]/ACTUAL_A157
    if not p.is_file():raise FileNotFoundError("independent existing A157 soap geometry is required: "+str(p))
    old=set(sc.objects)
    bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    new=[o for o in sc.objects if o not in old];part=[]
    for o in new:
        if o.type=="MESH":
            a=np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
            d=np.ptp(a,axis=0)*1e3
            if np.max(np.abs(d-(65.,45.,25.68)))<.10:part.append((o,a))
    if len(part)!=1:raise ValueError("cannot find distinct A157 bar; original changed")
    item,verts=part[0]
    for o in new:
        if o!=item:bpy.data.objects.remove(o,do_unlink=True)
    return item,(verts.max(0)+verts.min(0))*.5,np.ptp(verts,axis=0)*1e3

def soap_matrix(o,c,z):
    return Matrix.Translation((0.,0.,z)) @ Matrix.Rotation(pi/2,4,"X") @ Matrix.Translation(tuple(-c)) @ o.matrix_world

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"invalid reopen component {name}")
        nv+=len(bm.verts);bm.free()
    xyz=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(xyz,axis=0)*1e3
    if not (91.<dim[0]<101. and 43.<dim[1]<51. and 157.<dim[2]<167.):
        raise ValueError(f"unexpected pouch bounds {dim}")
    get=lambda s:next(o for k,o in obs.items() if s in k)
    trees={s:tree(o) for s,o in obs.items()}
    g=lambda s:trees[get(s).name]
    mesh_front=[g(s) for s in ("flax warp","crosswise","stripe borders","stripe center")]
    opens=0
    for i in (15,17,19,21,51,53,55,57):
        for j in (3,6,10,14,18,23):
            x,y,z=cloth((i+.5)/NW,(ROWS[j]+ROWS[j+1])*.5)
            sg=1. if y>0 else -1.
            if any(T.ray_cast((x,.036*sg,z),(0.,-sg,0.),.037)[0] is not None for T in mesh_front):
                raise ValueError(f"modeled cloth aperture blocked {i,j}")
            opens+=1
    hem=0
    for x in np.linspace(-.032,.032,9):
        if g("sewn base").ray_cast((x,0.,.031),(0.,0.,-1.),.036)[0] is None:
            raise ValueError("modeled lower tape does not close bottom")
        hem+=1
    loop=0
    for x,z in ((-.005,.139),(0.,.135),(.003,.149),(.005,.143)):
        if any(g(s).ray_cast((x,-.045,z),(0.,1.,0.),.056)[0] is not None for s in ("three cotton plies","whipped drawcord")):
            raise ValueError("actual hanging loop eye blocked")
        loop+=1
    gaps=[]
    for u in (.03,.14,.19,.25,.31,.41,.49,.56,.62,.66,.83,.89,.96):
        x,y,z=center(u)
        sleeve=g("drawcord channel")
        f=sleeve.ray_cast((x,y,z),(0.,0.,1.),.004)[0]
        if f is None or not .00129<f.z-z<.00159:
            raise ValueError(f"open cord tunnel not modeled {u,f}")
        gaps.append((f.z-z)*1e3)
    if g("drawcord channel").overlap(g("three cotton")):
        raise ValueError("true cord intersects the modeled sleeve wall")
    ext,c,bd=ref(out,sc);sample=0
    for z in (.056,.064,.074,.085,.098,.112,.129):
        ref_bvh=tree(ext,soap_matrix(ext,c,z))
        for n,T in trees.items():
            if bool(ref_bvh.overlap(T)):
                raise ValueError(f"actual A157 cannot pass original H329 open mouth at {z} {n}")
        sample+=1
    bpy.data.objects.remove(ext,do_unlink=True)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,l,typ=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(l))
        if len(d.get("images",[]))<1 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("cloth microtexture not embedded")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),editable_meshes=len(obs),welded_vertices=nv,
       physically_clear_mesh_holes=opens,actual_lower_hem_hits=hem,actual_open_hanging_loop_eye_rays=loop,
       minimum_tunnel_inner_radial_sample_mm=round(min(gaps),3),actual_tunnel_radial_profile_samples=len(gaps),
       actual_cord_sleeve_surface_crossings=0,actual_A157_bar_dimensions_mm=bd.round(4).tolist(),
       A157_external_bar_tested_open_loading_positions=sample,soap_not_delivered_in_H329=True)

def presentation_peg():
    # Independently staged render-only hanging peg. Never exported or counted.
    m=bpy.data.materials.new("Temporary smoked brass peg");m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.268,.170,.073,1.)
    p.inputs["Metallic"].default_value=.65;p.inputs["Roughness"].default_value=.43
    for i,(y,r,l) in enumerate(((.002,.0031,.046),(-.023,.00468,.0045),(.026,.0135,.0055))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=l,
                location=(.0034,y,.1572),rotation=(pi/2,0.,0.))
        o=bpy.context.object;o.name="Temporary display peg section "+str(i);o.data.materials.append(m)
        v=o.modifiers.new("Small satin brass edge round","BEVEL");v.width=.00039;v.segments=3

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    if view=="loaded":
        soap,c,_=ref(out,sc);soap.matrix_world=soap_matrix(soap,c,.057)
        presentation_peg()
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values()
               and o.data.materials and o.data.materials[0].name.startswith("Temporary - matte gray"))
    floor.location.z=-.031
    floor.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.100,.073,.056,1.)
    s=sc.view_settings;s.view_transform="AgX";s.look="None";s.exposure=-1.33
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.234,.202,.175,1.)
    bg.inputs["Strength"].default_value=.19
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.183,-.159,.246);o.data.energy=14.0;o.data.size=.151;o.data.size_y=.057
        elif o.location.y>0:
            o.location=(.077,.019,.263);o.data.energy=8.5;o.data.size=.102;o.data.size_y=.041
        else:
            o.location=(.217,-.230,.111);o.data.energy=3.1;o.data.size=.131;o.data.size_y=.091
        orient(o,(0.,0.,.078))
    pos,aim,scale={"hero":((.157,-.435,.226),(0.,0.,.082),.195),
        "detail":((-.105,-.319,.174),(-.009,0,.052),.084),
        "loaded":((.166,-.306,.266),(0.,0.,.086),.198)}[view]
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.location=pos;orient(cam,aim)
    sc.render.resolution_x=px;sc.render.resolution_y=px;sc.cycles.samples=spp
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",required=True,type=Path);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","detail","loaded"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if len(a.revision)!=3 or not a.revision.startswith("r") or not a.revision[1:].isdecimal():
        p.error("revision must be rNN")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file() or not (root/"assets"/ACTUAL_A157).is_file():
        p.error("project must have DOT_TASK.md and existing A157 reference")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":setup(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
