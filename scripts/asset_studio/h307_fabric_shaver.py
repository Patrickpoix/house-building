"""H307 warm-oat garment depiller, not an adhesive lint roller.

Local asset only: -- build r01 --project <root>
QA cameras: -- render r01 --project <root> --view hero|foil|service
Add --format glb to show the actual portable asset. Model is not a fabrication
drawing, product safety test, cutting tolerance specification or moving appliance.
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
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H307"
YH=.015
N=144
RADIUS=.0276
M={}

def pbr(key,label,rgb,rough,metal=0.,tr=0.):
    m=bpy.data.materials.new(label);m.diffuse_color=(*rgb,1.)
    m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=m.diffuse_color
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Metallic"].default_value=metal
    bs.inputs["Transmission Weight"].default_value=tr
    bs.inputs["IOR"].default_value=1.46 if tr else 1.49
    M[key]=m
    return bs

def mats(out):
    pbr("body","H307 oat matte molded housing",(.456,.381,.291),.56)
    pbr("sage","H307 fog-sage control silicone",(.196,.265,.214),.60)
    pbr("dark","H307 charcoal carrier and feet",(.045,.043,.036),.66)
    pbr("trim","H307 pale champagne anodized rim",(.47,.353,.234),.34,.79)
    pbr("edge","H307 satin rotor inserts",(.43,.444,.410),.40,.81)
    pbr("smoke","H307 translucent bronze lint cup",(.573,.42,.271),.38,0.,.69)
    pbr("pict","H307 butter-white palm legend",(.76,.687,.514),.71)
    bs=pbr("foil","H307 matte brushed perforated steel",(.49,.515,.484),.40,.78)
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:]
    v=np.linspace(0,1,2048,dtype=np.float32)[:,None]
    grain=(.021*np.sin(2*pi*(427*u+.22*np.sin(11*v)))+
           .008*np.sin(2*pi*(777*u+.073*np.cos(47*v)))+.018*np.cos(2*pi*(2*v+3*u)))
    t=out/"textures";t.mkdir()
    im=image_from_values("H307 foil brushed roughness",.401+grain,t/"H307_foil_roughness.png","Non-Color")
    node=M["foil"].node_tree.nodes.new("ShaderNodeTexImage");node.image=im
    M["foil"].node_tree.links.new(node.outputs["Color"],bs.inputs["Roughness"])

def mesh(name,v,f,mat,smooth=True):
    xyz=np.array(v)
    ii=np.array([(p[0],a,b) for p in f for a,b in zip(p[1:-1],p[2:])])
    a,b,c=np.swapaxes(xyz[ii],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:
        f=[tuple(reversed(p)) for p in f]
    me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    me.materials.append(M[mat])
    uv=me.uv_layers.new(name="Housing & brush plane UV")
    for p in me.polygons:
        p.use_smooth=smooth and len(p.vertices)==4
        for k in p.loop_indices:
            x,y,z=me.vertices[me.loops[k].vertex_index].co
            if abs(p.normal.z)>.5:
                q=(.5+x/.082,.55+y/.123)
            else:
                q=(.5+np.arctan2(y-YH,x)/(2*pi), .23+z/.085)
            uv.data[k].uv=q
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o)
    return o

def loft(name,layers,mat,caps=False,smooth=True):
    n=len(layers[0])
    v=sum(layers,[])
    f=[(i*n+j,i*n+(j+1)%n,((i+1)%len(layers))*n+(j+1)%n,((i+1)%len(layers))*n+j)
       for i in range(len(layers)-(1 if caps else 0)) for j in range(n)]
    if caps:
        # Fan avoids collinear n-gons for low aspect rectangular details.
        k=len(v);v.append(tuple(np.mean(layers[0],axis=0)))
        m=len(v);v.append(tuple(np.mean(layers[-1],axis=0)))
        f.extend((k,(j+1)%n,j) for j in range(n))
        f.extend((m,(len(layers)-1)*n+j,(len(layers)-1)*n+(j+1)%n) for j in range(n))
    return mesh(name,v,f,mat,smooth)

def ell(a,b,cy,z,n=N):
    return [(a*cos(t),cy+b*sin(t),z) for t in np.arange(n)*2*pi/n]

def circle(r,z,cx=0.,cy=YH,n=N):
    return [(cx+r*cos(t),cy+r*sin(t),z) for t in np.arange(n)*2*pi/n]

def ellipse_cast(a,b,c,z):
    # Seam-aligned outer body path: all rings use the same head-origin angles.
    v=[]
    for t in np.arange(N)*2*pi/N:
        x,y=cos(t),sin(t)
        aa=x*x/a**2+y*y/b**2;bb=2*y*(YH-c)/b**2;cc=((YH-c)/b)**2-1
        r=(-bb+sqrt(bb*bb-4*aa*cc))/(2*aa)
        v.append((r*x,YH+r*y,z))
    return v

def housing():
    # Oriented with working face up and a low closed back on its soft pads.
    # Lower ABS shell skeletal head side; separate transparent container at
    # the rear grip. Upper shell is a true ring with an empty foil opening.
    loft("Main oat cap with recessed dial seat",[
        ellipse_cast(.031,.047,-.005,.033),ellipse_cast(.034,.050,-.005,.034),
        ellipse_cast(.035,.052,-.005,.036),ellipse_cast(.0347,.0515,-.005,.039),
        ellipse_cast(.034,.050,-.005,.042),ellipse_cast(.032,.0479,-.0045,.0444),
        circle(.0299,.0475),circle(.0291,.047),circle(.0288,.0459),
        circle(.02885,.0435),circle(.0292,.0422),circle(.0296,.0397),
        circle(.0296,.0348)
    ],"body")
    loft("Lower rounded motor housing",[
        ell(.011,.013,.010,.004),ell(.023,.028,.009,.004),ell(.027,.032,.009,.005),
        ell(.030,.035,.009,.007),ell(.032,.036,.009,.011),
        ell(.033,.036,.009,.018),ell(.033,.036,.009,.027),ell(.031,.035,.009,.032),
        ell(.030,.034,.009,.033),ell(.027,.030,.009,.033),
        ell(.025,.028,.010,.030),ell(.023,.025,.011,.024),
        ell(.020,.024,.013,.020),ell(.011,.013,.013,.020)
    ],"body",True)
    loft("Dark pressed carrier nest",[
        circle(.023,.031),circle(.0288,.031),circle(.030,.033),circle(.0301,.038),
        circle(.0298,.0395),circle(.0276,.040),circle(.0268,.038),circle(.0258,.035)
    ],"dark")
    loft("FOIL champagne floating guard rim",[
        circle(.0261,.0462),circle(.0279,.0462),circle(.0296,.0468),circle(.0304,.0475),
        circle(.0309,.0487),circle(.0308,.050),circle(.0301,.05115),
        circle(.029,.0517),circle(.0283,.0518),circle(.0276,.05115),
        circle(.02735,.0509),circle(.0269,.0497)
    ],"trim")
    loft("Palm oval fog-sage control",[
        ell(.010,.006,-.035,0.04380,80),ell(.0122,.0076,-.035,0.04455,80),
        ell(.0125,.008,-.035,0.04565,80),ell(.0122,.0077,-.035,0.04725,80),
        ell(.0109,.0065,-.035,0.04835,80),ell(.008,.0048,-.035,0.04905,80)
    ],"sage",True)
    # Low elastomer feet hold the contoured back off a work surface.
    for y in (.027,-.007):
        loft(f"Dark soft back rest {y:g}",[
            ell(.010,.006,y,0.,64),ell(.013,.0075,y,.0011,64),
            ell(.0132,.0076,y,.0032,64),ell(.012,.0071,y,.0042,64)
        ],"dark",True)

def lint_cup():
    loft("CUP translucent open lint chamber",[
        ell(.007,.006,-.039,.006),ell(.017,.012,-.038,.0062),
        ell(.020,.014,-.038,.0074),ell(.022,.016,-.037,.0102),
        ell(.024,.017,-.037,.014),ell(.026,.0185,-.037,.021),
        ell(.027,.019,-.037,.028),ell(.0273,.0192,-.037,.0318),
        ell(.0269,.0187,-.037,.0332),ell(.0257,.0178,-.037,.0338),
        ell(.0245,.0165,-.037,.0336),ell(.0238,.0161,-.037,.0325),
        ell(.0233,.0157,-.037,.0280),ell(.0226,.0152,-.037,.021),
        ell(.020,.0139,-.037,.015),ell(.017,.0115,-.038,.0116),
        ell(.012,.009,-.039,.0104),ell(.007,.006,-.039,.0101)
    ],"smoke",True)
    # Sculptural soft delineation where two fingers detach the container.
    loft("CUP lower rear finger pad",[
        ell(.010,.0038,-.051,.0102,80),ell(.012,.0044,-.051,.0128,80),
        ell(.0129,.0047,-.051,.0171,80),ell(.0127,.0044,-.051,.0199,80),
        ell(.010,.0037,-.051,.0213,80)
    ],"sage",True)

def height(x,y):
    return .05225-.00156*(x*x+(y-YH)**2)/(RADIUS**2)

BANDS=np.array([.0017,.0052,.0088,.0124,.0160,.0196,.0230,.0261,.0276])
SECTORS=36
EDGE_STEPS=3

def hole_radius(i,j):
    if i<=0 or i>=len(BANDS)-2:return 0.
    if i==1 and j%2!=0:return 0.
    pattern=(j+2*i)%3
    return (.00037,.00056,.00078)[min(pattern,1) if i==1 else pattern]

def foil_data():
    # Circumferential strips with actual round ports. Common edges are
    # welded, but inner hole walls remain independent and fully connected.
    v=[];f=[];lut={};holes=[]
    def vertex(x,y,z):
        key=round(x,10),round(y,10),round(z,10)
        if key not in lut:lut[key]=len(v);v.append((x,y,z))
        return lut[key]
    def layers(p):
        top=[];bot=[]
        for x,y in p:
            z=height(x,y)
            top.append(vertex(x,y,z));bot.append(vertex(x,y,z-.00044))
        return top,bot
    def quad(a,b):
        for j in range(len(a)):
            k=(j+1)%len(a)
            f.append((a[j],a[k],b[k],b[j]))
    edges=np.linspace(0,2*pi,SECTORS+1)
    for i,(r0,r1) in enumerate(zip(BANDS,BANDS[1:])):
        for j,(a0,a1) in enumerate(zip(edges,edges[1:])):
            p=[(r0,a0),(r1,a0),(r1,a1),(r0,a1)]
            lo=[]
            for (ra,aa),(rb,ab) in zip(p,p[1:]+p[:1]):
                for us in range(EDGE_STEPS):
                    u=us/EDGE_STEPS;R=ra+(rb-ra)*u;t=aa+(ab-aa)*u
                    lo.append((R*cos(t),YH+R*sin(t)))
            a,b=layers(lo)
            r=hole_radius(i,j)
            ca=.5*(a0+a1);cr=.5*(r0+r1);x0=cr*cos(ca);y0=YH+cr*sin(ca)
            if r:
                holes.append((x0,y0,r))
                inner=[]
                for x,y in lo:
                    angle=atan2(y-y0,x-x0)
                    inner.append((x0+r*cos(angle),y0+r*sin(angle)))
                c,d=layers(inner)
                quad(a,c);quad(d,b);quad(c,d)
            else:
                # Actual face triangles, no annular crack on the hole-free
                # metal skirts and spokes between the open areas.
                t,bt=layers([(x0,y0)])
                for j2 in range(len(a)):
                    j3=(j2+1)%len(a)
                    f += [(t[0],a[j2],a[j3]),(bt[0],b[j3],b[j2])]
    # Weld the inner flat center disk (all boundary vertices already present).
    a=np.arange(SECTORS*EDGE_STEPS)*2*pi/(SECTORS*EDGE_STEPS)
    z0,z1=layers([(0.,YH)])
    rin,rbin=layers([(BANDS[0]*cos(t),YH+BANDS[0]*sin(t)) for t in a])
    for j in range(len(a)):
        k=(j+1)%len(a)
        f.extend(((z0[0],rin[j],rin[k]),(z1[0],rbin[k],rbin[j])))
    # Outer solid edge, no graphics or alpha designation for permeability.
    aa,bb=layers([(BANDS[-1]*cos(t),YH+BANDS[-1]*sin(t)) for t in a])
    quad(bb,aa)
    return v,f,holes

def rotor():
    loft("Dark closed rotor backplate",[
        circle(.006,.034),circle(.024,.034),circle(.0254,.035),circle(.0253,.0376),
        circle(.024,.040),circle(.007,.043)
    ],"dark",True)
    loft("Satin captive rotor hub",[
        circle(.004,.0407),circle(.0074,.0415),circle(.0079,.043),circle(.0078,.0480),
        circle(.0064,.0489),circle(.0042,.0492)
    ],"edge",True)
    for j in range(3):
        a=j*2*pi/3+.14
        v=[];f=[]
        for row,z0 in enumerate((.0403,.0483)):
            for r,theta in [(.007,.012),(.011,-.018),(.016,-.15),(.021,-.275),
                            (.024,-.25),(.024,-.08),(.021,-.018),(.017,.047),(.012,.12),(.0079,.128)]:
                z=z0-(.00095 if row else .0026)*(r-.007)/.017
                v.append((r*cos(a+theta),YH+r*sin(a+theta),z))
        n=len(v)//2
        f.extend((tuple(range(n-1,-1,-1)),tuple(range(n,2*n))))
        for k in range(n):
            l=(k+1)%n;f.append((k,l,l+n,k+n))
        mesh(f"Enclosed rotor rib {j+1}",v,f,"edge",False)

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    mats(out);housing();lint_cup();rotor()
    v,f,hs=foil_data();o=mesh("FOIL continuous perforated shaving guard",v,f,"foil")
    o["references"]="Philips GC026 mesh family and detached lint cup; Steamery Pilo 2 palm scale and soft finish. No reproduction of either product."
    o["scope"]="Geometric model only. True guard ports, enclosed rotor and removable-looking collection cup; no cutting, motor or field safety performance claim."
    (out/"guard-probes.json").write_text(json.dumps(hs)+"\n",encoding="ascii")
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active=o
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print("H307 "+fmt+" "+json.dumps(d),flush=True)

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
    sc,obs=load(out,fmt)
    bpy.context.view_layer.update()
    lookup={o.name:o for o in obs}
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1e-14 for f in bm.faces) or bm.calc_volume(signed=True)<=0.:
            raise ValueError(f"invalid {o.name}")
        bm.free()
    guard=lookup["FOIL continuous perforated shaving guard"];G=bvh(guard)
    lip=lookup["FOIL champagne floating guard rim"];L=bvh(lip)
    cup=lookup["CUP translucent open lint chamber"];C=bvh(cup)
    hs=json.loads((out/"guard-probes.json").read_text(encoding="ascii"))
    for x,y,r in hs:
        for dx,dy in ((0.,0.),(.38*r,0.),(0.,.38*r)):
            if G.ray_cast((x+dx,y+dy,.060),(0,0,-1))[0] is not None:
                raise ValueError("blocked perforation")
    face=G.ray_cast((0,YH,.060),(0,0,-1))[0]
    hollow=C.ray_cast((0.,-.039,.049),(0,0,-1))[0]
    floor=C.ray_cast((0.,-.039,-.003),(0,0,1))[0]
    if face is None or hollow is None or floor is None or not .0025<hollow.z-floor.z<.006:
        raise ValueError("guard center or lint cup hollow not as designed")
    ribs=[bvh(o) for o in obs if o.name.startswith("Enclosed rotor rib")]
    gaps=[]
    for part in ribs:
        for i in range(360):
            a=i*pi/180
            for r in (.009,.014,.020,.023):
                x,y=r*cos(a),YH+r*sin(a)
                h=part.ray_cast((x,y,.06),(0,0,-1))[0]
                if h is not None:
                    gaps.append(height(x,y)-.00044-h.z)
    if len(gaps)<90 or min(gaps)<.001 or max(gaps)>.011:
        raise ValueError("closed assembly rotor-to-guard gap failed")
    bear=[]
    for a in np.arange(24)*2*pi/24:
        # Rim has a sealed lap with the solid foil skirt; prove proximity.
        x,y=.02742*cos(a),YH+.02742*sin(a)
        f=G.ray_cast((x,y,.058),(0,0,-1))[0]
        f2=L.ray_cast((x,y,.058),(0,0,-1))[0]
        if f is None or f2 is None or abs(f.z-f2.z)>.001:
            raise ValueError("foil skirt not seated")
        bear.append(abs(f.z-f2.z))
    pts=np.array([tuple(o.matrix_world@p.co) for o in obs for p in o.data.vertices])
    lo,hi=pts.min(0),pts.max(0)
    if abs(lo[2])>2e-5 or not 64<(hi[0]-lo[0])*1000<74 or not 91<(hi[1]-lo[1])*1000<108:
        raise ValueError("form scale or resting plane drift")
    if fmt=="glb":
        path=out/(ID+".glb")
        with path.open("rb") as fp:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or total!=path.stat().st_size:raise ValueError("invalid GLB")
            d=json.loads(fp.read(n))
        m={x["name"]:x for x in d["materials"]}
        if m["H307 translucent bronze lint cup"]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]<.65:
            raise ValueError("lint cup transmission lost")
        if "metallicRoughnessTexture" not in m["H307 matte brushed perforated steel"]["pbrMetallicRoughness"]:
            raise ValueError("steel roughness texture lost")
    return dict(format=fmt,meshes=len(obs),dimensions_mm=((hi-lo)*1000).round(3).tolist(),
                port_count=len(hs),port_diameter_mm=sorted({round(r*2000,3) for x,y,r in hs}),
                through_port_rays=3*len(hs),rotor_clearance_samples=len(gaps),
                minimum_shield_clearance_mm=round(min(gaps)*1000,3),
                maximum_guard_seat_step_mm=round(max(bear)*1000,3),
                lint_floor_mm=round((hollow.z-floor.z)*1000,3))

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    if view=="service":
        pivot=Vector((0,YH,.049))
        tr=Matrix.Translation((.082,.018,.031))@Matrix.Rotation(88*pi/180,4,"X")@Matrix.Translation(-pivot)
        for o in obs:
            if o.name.startswith("FOIL "): o.matrix_world=tr@o.matrix_world
            elif o.name.startswith("CUP "):o.location+=Vector((-.055,-.020,-.006))
    cam=studio(sc)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None"
    sc.view_settings.exposure=-1.55
    w=sc.world.node_tree.nodes["Background"]
    w.inputs["Color"].default_value=(.258,.232,.190,1.)
    w.inputs["Strength"].default_value=.20
    for o in list(sc.objects):
        if o.type=="LIGHT":
            if o.location.x<0:
                o.location=Vector((-.104,-.076,.139));o.data.energy=3.45;o.data.size=.075;o.data.size_y=.041
            elif o.location.y>0:
                o.location=Vector((.094,.102,.085));o.data.energy=2.40;o.data.size=.055;o.data.size_y=.018
            else:
                o.location=Vector((.036,-.111,.126));o.data.energy=.64;o.data.size=.083;o.data.size_y=.081
            orient(o,(0.,0.,.031))
        elif o.type=="MESH" and o not in obs:
            m=o.data.materials[0]
            m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.12,.096,.075,1.)
    cameras=dict(hero=((.151,-.166,.148),(0,-.006,.026),.133),
                 foil=((.063,-.042,.169),(0,.013,.048),.074),
                 service=((.114,-.172,.173),(.014,-.007,.027),.228))
    loc,focus,scale=cameras[view]
    cam.location=loc;orient(cam,focus);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=5
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","foil","service"),default="hero")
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
