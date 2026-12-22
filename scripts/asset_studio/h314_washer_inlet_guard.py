"""H314 washer-only dual inlet shutoff and wired floor leak probe, scene asset.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view ports
-- render r01 --project <project> --format glb --view installed

Model only. No live water, sensing, shutoff, electrical, safety, compliance,
load rating, or device interoperability claim. Wall and demo hoses render-only.
"""
import argparse
import json
from math import cos,pi,sin,sqrt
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

ID="H314"
LANES=(-.0435,.0435)
PZ=.147
ENDY=-.030
ARC=.029
REAR=.059
DOWN=.054
BORE=.0083
CASE_Y=-.007
CASE_Z=.205
SENSOR_X=.112
SENSOR_Y=-.132
M={}

def rrect(a,b,r):
    v=[]
    for i,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(14):
            t=(i+j/13)*pi/2;v.append((x+r*cos(t),y+r*sin(t)))
    return v

def skins(rings,closed=False):
    n=len(rings[0]);v=sum(rings,[]);f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not closed:
        f.extend((tuple(reversed(range(n))),tuple((len(rings)-1)*n+j for j in range(n))))
    return v,f

def box_z(x,y,z,a,b,h,r):
    k=min(.24*h,.33*r)
    return skins([[(x+X,y+Y,Z) for X,Y in rrect(a/2-d,b/2-d,r-d)]
            for Z,d in ((z-h/2,k),(z-h/2+k,0.),(z+h/2-k,0.),(z+h/2,k))])

def box_y(x,y,z,a,b,h,r):
    v,f=box_z(x,z,y,a,b,h,r)
    return [(x,z,y) for x,y,z in v],f

def turn_section(sections,dir,x,c,n=84,hx=0.):
    def k(a,b,r,t):
        radius=r+hx*cos(6*t)
        if dir=="z":
            return x+radius*cos(t),c+radius*sin(t),a
        return x+radius*cos(t),a,c+radius*sin(t)
    return skins([[k(a,i,r,t) for j in range(n) for t in (j*2*pi/n,)]
                    for i,(a,r) in enumerate(sections)],True)

def centerline(x):
    rows=[(x,REAR,PZ,0.),(x,REAR-.0012,PZ,0.),(x,.026,PZ,0.),(x,-.001,PZ,0.)]
    for a in np.linspace(0.,pi/2,61)[1:]:
        rows.append((x,-.001-ARC*sin(a),PZ-ARC*(1.-cos(a)),a))
    rows.extend(((x,ENDY,.108,pi/2),(x,ENDY,.067,pi/2),
                 (x,ENDY,DOWN+.0012,pi/2),(x,ENDY,DOWN,pi/2)))
    return rows

def gallery(x):
    path=centerline(x);n=96;rings=[]
    for i,(X,Y,Z,a) in enumerate(path+list(reversed(path))):
        local=i if i<len(path) else 2*len(path)-i-1
        r=BORE if i>=len(path) else (.0108 if local in (0,len(path)-1) else .0123)
        rings.append([(X+r*cos(t),Y-r*sin(a)*sin(t),Z+r*cos(a)*sin(t))
                      for j in range(n) for t in (2*pi*j/n,)])
    return skins(rings,True)

def helix_z(x,y,z0,z1,r,pitch):
    n=1+round((z1-z0)/pitch*52);t=np.linspace(0.,(z1-z0)/pitch*2*pi,n)
    return pipe([(x+r*cos(a),y+r*sin(a),z0+(z1-z0)*i/(n-1)) for i,a in enumerate(t)],.00062,16,ref=(0.,0.,1.))

def helix_y(x,z,y0,y1,r,pitch):
    n=1+round((y1-y0)/pitch*52);t=np.linspace(0.,(y1-y0)/pitch*2*pi,n)
    return pipe([(x+r*cos(a),y0+(y1-y0)*i/(n-1),z+r*sin(a)) for i,a in enumerate(t)],.00062,16,ref=(0.,1.,0.))

def pipe(path,r,n=30,ref=(1.,0.,0.)):
    pts=[np.asarray(p) for p in path];out=[]
    for i,p in enumerate(pts):
        t=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
        t/=np.linalg.norm(t);a=np.asarray(ref)-np.dot(ref,t)*t
        if np.linalg.norm(a)<1.e-5:
            ref1=(0.,1.,0.);a=np.asarray(ref1)-np.dot(ref1,t)*t
        a/=np.linalg.norm(a);b=np.cross(t,a)
        out.append([tuple(p+r*(a*cos(2*pi*j/n)+b*sin(2*pi*j/n))) for j in range(n)])
    return skins(out)

def smooth(points):
    p=np.asarray(points,dtype=float);ctrl=np.concatenate((p[:1],p,p[-1:]),axis=0)
    out=[]
    for a,b,c,d in zip(ctrl,ctrl[1:],ctrl[2:],ctrl[3:]):
        for u in np.linspace(0.,1.,24,endpoint=False):
            out.append(tuple(.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)))
    out.append(tuple(p[-1]));return out

def mount(x):
    def ring(a,b,y,r):
        return [(x+X,y,.251+Z) for X,Z in rrect(a,b,r)]
    def cut(r,y):
        n=56;return [(x+r*cos(t),y,.255+r*sin(t)) for j in range(n) for t in (2*pi*j/n,)]
    return skins([ring(.010,.014,.036,.0055),ring(.011,.0148,.038,.006),
                  ring(.011,.0148,.051,.006),ring(.010,.014,.053,.0055),
                  cut(.0037,.053),cut(.0032,.0515),cut(.0032,.0375),cut(.0037,.036)],True)

def sensor_rim():
    section=((.0275,.0205,.0022,.008),(.029,.0215,.0036,.009),
             (.029,.0215,.0080,.009),(.027,.0195,.0104,.008),
             (.022,.0156,.0104,.007),(.0210,.0145,.0080,.0068),
             (.0210,.0145,.0033,.0068),(.0230,.0165,.0022,.0073))
    return skins([[(SENSOR_X+X,SENSOR_Y+Y,z) for X,Y in rrect(a,b,r)] for a,b,z,r in section],True)

def cable():
    return smooth([(.073,-.004,.162),(.073,-.003,.142),(.081,-.001,.108),
        (.114,-.013,.068),(.155,-.036,.035),(.158,-.063,.012),
        (.144,-.086,.008),(.126,-.098,.0099),(SENSOR_X,-.103,.0102),(SENSOR_X,-.112,.0102)])

def mark(x,z,kind):
    if kind=="split":
        return [box_y(x-.0030,-.0344,z,.00175,.0050,.0008,.00055),
                box_y(x+.0030,-.0344,z,.00175,.0050,.0008,.00055)]
    p=([(x-.0027,-.0345,z-.0028),(x,-.0345,z+.0032),(x+.0027,-.0345,z-.0028),
        (x+.0017,-.0345,z-.0035),(x,-.0345,z-.004),(x-.0017,-.0345,z-.0035),
        (x-.0027,-.0345,z-.0028)] if kind=="drop" else
       [(x-.0033,-.0345,z),(x-.0010,-.0345,z-.0024),(x+.0035,-.0345,z+.0028)])
    if kind=="drop":
        p=p[:-1]+[(x-.00193,-.0345,z-.00290)]
    return [pipe(smooth(p),.00048,14,ref=(0.,1.,0.))]

def parts():
    g=[
      ("H314 terraced rear mounting chassis",box_y(0,.029,.202,.176,.088,.035,.016),"shadow"),
      ("H314 glazed bone sculpted supply enclosure",box_y(0,.006,.204,.177,.094,.057,.019),"shell"),
      ("H314 warm olive stateline insert",box_y(0,-.024,.202,.136,.047,.020,.014),"green"),
      ("H314 front lower wiring tail strain relief",box_z(.073,-.004,.163,.012,.013,.009,.003),"shadow"),
      ("H314 flush amber test dummy cap",box_y(.046,-.034,.201,.014,.012,.0026,.0031),"ivory"),
      ("H314 circumferential wall tab L",mount(-.069),"shadow"),
      ("H314 circumferential wall tab R",mount(.069),"shadow"),
      ("H314 floor probe closed top overmold",box_z(SENSOR_X,SENSOR_Y,.0122,.056,.042,.011,.012),"green"),
      ("H314 floor probe undercut skirt",sensor_rim(),"shadow"),
      ("H314 sensor molded push-wire boot",box_y(SENSOR_X,-.110,.0102,.013,.012,.013,.0032),"shadow"),
      ("H314 connected low-profile probe wire",pipe(cable(),.00165,32,ref=(1.,0.,0.)),"wire"),
    ]
    for lane,(sign,x) in enumerate(zip((-1,1),LANES)):
        side=("cold","warm")[lane]
        g.append((f"H314 {side} independent open angle gallery",gallery(x),"brass"))
        g.append((f"H314 {side} textured lateral inlet grip",turn_section(
             ((.031,.0106),(.031,.0160),(.0325,.0176),(.048,.0176),(.050,.0154),(.050,.0106)),
             "y",x,PZ,72,.0009),"brass"))
        g.append((f"H314 {side} outlet union hex",turn_section(
            ((.071,.0105),(.071,.0158),(.075,.018),(.091,.018),(.097,.015),
             (.097,.0105)),"z",x,ENDY,72,.00155),"brass"))
        g.append((f"H314 {side} outlet external helix",helix_z(x,ENDY,.0555,.0710,.01163,.00235),"thread"))
        g.append((f"H314 {side} inlet external helix",helix_y(x,PZ,.0478,.0572,.01165,.0023),"thread"))
        g.append((f"H314 {side} restrained channel identity band",turn_section(
            ((.095,.0101),(.095,.0119),(.097,.0138),(.103,.0138),(.105,.012),(.105,.0101)),
             "z",x,ENDY,72),"cold" if lane==0 else "warm"))
        g.append((f"H314 {side} decorative actuator receiver",box_y(x,-.003,.179,.035,.040,.026,.008),"shadow"))
        g.append((f"H314 underside probe electrode {side}",box_z(SENSOR_X+sign*.009,SENSOR_Y,
                      .0030,.008,.017,.0044,.0018),"thread"))
        for sy in (-1,1):
            g.append((f"H314 stable probe foot {side} {sy:+d}",box_z(SENSOR_X+sign*.020,
                    SENSOR_Y+sy*.013,.00115,.009,.0068,.0023,.002),"wire"))
    for i,(x,pov) in enumerate(((-.044,"split"),(-.019,"check"),(.006,"drop"))):
        g.append((f"H314 {pov} nonluminous glass optic",box_y(x,-.0345,.209,.0046,.0046,.0027,.0018),
                  ("cold","green","warm")[i]))
        for j,part in enumerate(mark(x,.197,pov)):
            g.append((f"H314 {pov} front icon segment {j+1}",part,"ivory"))
    return g

def mats(out):
    for key,name,c,rough,metal in (
      ("shadow","H314 umber-gray internal trim",(.154,.135,.112),.51,.10),
      ("shell","H314 warm bone powdered enclosure",(.638,.563,.465),.48,.06),
      ("green","H314 matte olive interface and floor probe",(.177,.224,.173),.55,.04),
      ("ivory","H314 muted ivory button and symbols",(.690,.553,.354),.59,.06),
      ("wire","H314 quiet dark graphite wiring",(.056,.060,.051),.64,0.),
      ("brass","H314 pale satin brass fittings",(.451,.321,.158),.40,.72),
      ("thread","H314 warm polished machined accents",(.431,.337,.218),.32,.78),
      ("cold","H314 fog teal identifying rings",(.122,.262,.254),.54,.08),
      ("warm","H314 muted clay identifying rings",(.366,.156,.112),.55,.07)):
        m=bpy.data.materials.new(name);m.diffuse_color=(*c,1.);m.use_nodes=True
        p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
        p.inputs["Specular IOR Level"].default_value=.32;M[key]=m
    d=out/"textures";d.mkdir()
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:];v=u.T
    powder=.49+.027*np.sin(2*pi*(398*u+127*v))*np.sin(2*pi*(311*u-372*v))+.015*np.sin(2*pi*(617*u+512*v))
    brushed=.39+.046*np.sin(2*pi*(633*u+.11*np.sin(18*v)))+.022*np.sin(2*pi*(945*u+8*v))
    for key,title,arr in (("shell","H314 baked cast powder grain",powder),("brass","H314 brushed contact roughness",brushed)):
        im=image_from_values(title,arr,d/(key+"_rough.png"),"Non-Color")
        nt=M[key].node_tree;nod=nt.nodes.new("ShaderNodeTexImage");nod.image=im
        nt.links.new(nod.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,key):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free();d.update()
    d.materials.append(M[key]);uv=d.uv_layers.new(name="Oriented PBR")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4 and ("front icon" not in name)
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.36+.48*y*p.normal.x,.19+z/.36+.3*y*p.normal.z)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    mats(out);objs=[mesh(*g) for g in parts()]
    objs[0]["reference"]="Original sculpted wash-supply guard, with paired inlet connectors / paired outlets and separate wired floor probe informed by official Watts A2C-SC and FloodStop line drawings."
    objs[0]["scope"]="Static mesh only. No automatic shutoff, plumbing electrical operation, safety, IP rating, force or water control performance is represented."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        data=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(data,indent=2)+"\n",encoding="utf8")
        print("H314 "+fmt+" "+json.dumps(data),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=38:raise ValueError(f"unexpected individual assembly count {len(obs)}")
    return sc,obs

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt)
    find=lambda name:next(o for k,o in obs.items() if name in k)
    n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        v=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or v<=0. or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1.e-14 for p in bm.faces):
            raise ValueError(f"invalid watertight part {name}, signed volume {v}")
        n+=len(bm.verts);bm.free()
    assembled=np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(assembled,axis=0)*1e3
    if not (244.<dim[0]<255. and 210.<dim[1]<215. and 265.<dim[2]<268.):
        raise ValueError(f"unexpected layout/dimensions {dim}")
    bores=[]
    separations=[]
    for lab,x in zip(("cold","warm"),LANES):
        oo=find(lab+" independent open angle gallery")
        sign=-1 if x<0 else 1
        verts=np.array([tuple(oo.matrix_world @ v.co) for v in oo.data.vertices])
        separations.append(min(sign*verts[:,0]))
        G=bvh(oo)
        fittings=[bvh(oo),bvh(find(lab+" textured lateral inlet grip")),bvh(find(lab+" outlet union hex")),
                  bvh(find(lab+" outlet external helix")),bvh(find(lab+" inlet external helix"))]
        for dx,dq in ((0.,0.),(.006,0.),(-.006,0.),(0.,.006),(0.,-.006)):
            for shape in fittings:
                if shape.ray_cast((x+dx,REAR+.005,PZ+dq),(0.,-1.,0.),.033)[0] is not None:
                    raise ValueError(f"blocked inlet {lab}")
                if shape.ray_cast((x+dx,ENDY+dq,DOWN-.006),(0.,0.,1.),.041)[0] is not None:
                    raise ValueError(f"blocked outlet {lab}")
        for X,Y,Z,a in centerline(x)[3:64:5]:
            for phi in (0.,pi/2,pi,3*pi/2):
                d=(cos(phi),-sin(a)*sin(phi),cos(a)*sin(phi))
                p,_,_,r=G.ray_cast((X,Y,Z),d,.018)
                if p is None or not .00818<r<.00836:
                    raise ValueError(f"gallery inner surface at {lab} {Y,Z,a,phi} gives {r}")
                bores.append(r)
    if min(separations)<.030:raise ValueError("two distinct flow bodies must not overlap")
    fasteners=0
    for x,side in ((-.069," L"),(.069," R")):
        A=bvh(find("circumferential wall tab"+side))
        for dx,dz in ((0.,0.),(.0018,0.),(-.0018,0.),(0.,.0018),(0.,-.0018)):
            if A.ray_cast((x+dx,.019,.255+dz),(0.,1.,0.),.067)[0] is not None:
                raise ValueError("blocked mount fastener path")
            fasteners+=1
        if A.ray_cast((x+.006,.022,.255),(0.,1.,0.),.067)[0] is None:
            raise ValueError("mount shoulder absent")
    R=bvh(find("floor probe undercut skirt"));foot_count=0;electrodes=[]
    for s,lab in ((-1,"cold"),(1,"warm")):
        E=bvh(find("underside probe electrode "+lab))
        for dy in (-.005,0.,.005):
            q=(SENSOR_X+s*.009,SENSOR_Y+dy,-.009)
            e=E.ray_cast(q,(0.,0.,1.),.023)[0]
            if e is None or not .00075<e.z<.00085 or R.ray_cast(q,(0.,0.,1.),.013)[0] is not None:
                raise ValueError("sensor pads not in vulnerable-floor-facing pocket")
            electrodes.append(e.z)
        for sy in (-1,1):
            F=bvh(find(f"stable probe foot {lab} {sy:+d}"))
            f=F.ray_cast((SENSOR_X+s*.020,SENSOR_Y+sy*.013,-.008),(0.,0.,1.),.013)[0]
            if f is None or abs(f.z)>1.e-5:raise ValueError("sensor does not rest on support plane")
            foot_count+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            gltf=json.loads(f.read(n0))
        if len(gltf.get("images",[]))!=2 or any("bufferView" not in k for k in gltf["images"]) or not any(
           "metallicRoughnessTexture" in m.get("pbrMetallicRoughness",{}) for m in gltf.get("materials",[])):
            raise ValueError("enclosure and satin-metal finish not embedded")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=n,
                open_port_positions=4,axial_clearance_sites=20,true_bent_bore_wall_probes=len(bores),
                minimum_bent_bore_radius_mm=round(min(bores)*1e3,4),
                minimum_gap_between_gallery_envelopes_mm=round(sum(separations)*1e3,4),
                mount_bore_clear_rays=fasteners,floor_seat_probes=foot_count,
                clear_floor_facing_contact_probes=len(electrodes),
                nominal_contact_offset_from_floor_mm=round(float(np.mean(electrodes))*1e3,4),
                note="No operational, safety, electrical, installability or fluid-pressure claim.")

def demo():
    for key,c in (("tile",(.368,.317,.258)),("hose",(.112,.108,.090)),
                  ("edge",(.241,.216,.180)),("mortar",(.144,.117,.092))):
        m=bpy.data.materials.new("Demo "+key);m.diffuse_color=(*c,1.);m.use_nodes=True
        p=m.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Roughness"].default_value=.67
        M[key]=m
    mesh("Demo incoming supply wall",box_y(0,.084,.156,.485,.344,.035,.016),"mortar")
    for z in (.057,.171,.285):
        for x in (-.147,-.049,.049,.147):
            mesh("Demo warm clay wet wall lining",box_y(x,.067,z,.097,.113,.006,.003),"tile")
    for lane,x in enumerate(LANES):
        s=(-1,1)[lane]
        route=smooth([(x,ENDY,DOWN-.007),(x,ENDY,.037),(x+s*.013,ENDY+.004,.018),
                     (x+s*.045,-.004,.012),(x+s*.075,.012,.012),
                     (x+s*.102,.006,.012),(x+s*.143,-.020,.012)])
        mesh(f"Demo fabric-jacketed appliance supply hose {lane}",pipe(route,.0051,30,ref=(0.,1.,0.)),"hose")
        mesh(f"Demo hose collar {lane}",box_z(x,ENDY,DOWN-.003,.024,.024,.011,.0036),"edge")

def render(out,fmt,view,pixels,spp):
    dest=out/f"{fmt}-{view}-{pixels}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    p=stage.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.143,.110,.082,1.)
    if view=="installed":demo()
    elif view=="ports":stage.location.z=-.018
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.30
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.237,.211,.188,1.)
    bg.inputs["Strength"].default_value=.16
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.246,-.260,.371);o.data.energy=23.;o.data.size=.263;o.data.size_y=.123
        elif o.location.y>0:
            o.location=(.310,.230,.290);o.data.energy=13.;o.data.size=.262;o.data.size_y=.078
        else:
            o.location=(.226,-.260,.154);o.data.energy=3.7;o.data.size=.194;o.data.size_y=.121
        orient(o,(.02,-.018,.143))
    views={
      "hero":((.342,-.506,.349),(.038,-.036,.117),.374),
      "ports":((.203,-.286,.034),(.000,-.002,.111),.245),
      "installed":((.310,-.505,.281),(.019,-.049,.125),.395)
    }
    loc,focus,scale=views[view];cam.location=loc;orient(cam,focus)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=pixels;sc.render.resolution_y=int(pixels*.84)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","ports","installed"),default="hero")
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
