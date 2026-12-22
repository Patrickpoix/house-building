"""H321 refillable dental-floss box with hinged cover and metal catcher.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view cutter
-- render r01 --project <project> --format glb --view refill

Static bathroom scene asset. No dental, cutting, cleaning or product claims.
The refill view is an illustrative arrangement, not use instructions.
"""
import argparse
import json
from math import cos,pi,sin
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

ID="H321"
YH=.01465
ZH=.0476
GX=.0066
GY=-.0007
SC=.0228
WIND_TURNS=62
POSE=83.
M={}

def rr(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
            ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
            for j in range(28) for t in ((i+j/27)*pi/2,)]

def loft(rings,loop=False):
    v=sum(rings,[]);n=len(rings[0]);f=[]
    for i in range(len(rings) if loop else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not loop:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def shell():
    sections=[
      (.0223,.0118,.0075,.000),(.0244,.0135,.0084,.0013),
      (.0256,.0142,.0090,.0041),(.0260,.0144,.0092,.009),
      (.0262,.01435,.0091,.022),(.0261,.01415,.0089,.034),
      (.0251,.0137,.0085,.042),(.0248,.01335,.0083,.0455),
      (.0233,.0118,.0079,.0455),(.02305,.0117,.0078,.041),
      (.02425,.0124,.0081,.034),(.02430,.01255,.00845,.022),
      (.0240,.0125,.0085,.009),(.02265,.0114,.00775,.0042)
    ]
    return loft([[(u,v,z) for u,v in rr(a,b,r)] for a,b,r,z in sections])

def cap():
    secs=[(.0222,.0109,.0076,.0574),(.0240,.01215,.0082,.0569),
          (.0250,.0127,.0087,.0556),(.02555,.01325,.0089,.0538),
          (.0251,.0133,.0086,.0508),(.0243,.01295,.0084,.0477),
          (.0227,.01155,.0079,.0477),(.0229,.01145,.0080,.0498),
          (.02325,.01145,.0081,.0535),(.02265,.0109,.0078,.0549)]
    return loft([[(u,v-.0004,z) for u,v in rr(a,b,r)] for a,b,r,z in secs])

def deck():
    def outer(a,b,r,z):return [(x,y,z) for x,y in rr(a,b,r)]
    def hole(r,z):
        return [(GX+r*cos(a),GY+r*sin(a),z) for j in range(112) for a in (2*pi*j/112,)]
    return loft([outer(.0223,.01125,.0081,.0430),outer(.0236,.0122,.0083,.0438),
                 outer(.0243,.01285,.00845,.0450),outer(.0242,.0129,.00845,.0473),
                 outer(.02365,.01245,.00815,.04875),hole(.0011,.04875),
                 hole(.00086,.04828),hole(.00084,.04355),hole(.00112,.0430)],True)

def circ(section,axis,p0,p1,closed=False,n=96):
    def point(v,r,t):
        u=r*cos(t);w=r*sin(t)
        if axis=="x":return v,p0+u,p1+w
        if axis=="y":return p0+u,v,p1+w
        return p0+u,p1+w,v
    return loft([[point(v,r,2*pi*j/n) for j in range(n)] for v,r in section],closed)

def puck(x,y,z,a,b,h,r):
    cut=min(.24*h,.36*r)
    return loft([[(x+u,y+v,Z) for u,v in rr(a/2-s,b/2-s,r-s)]
                 for Z,s in ((z-h/2,cut),(z-h/2+cut,0.),(z+h/2-cut,0.),(z+h/2,cut))])

def wheel_core():
    sec=(
        (-.0085,.00455),(-.0085,.01645),(-.00827,.0171),(-.00783,.0175),
        (-.00726,.0172),(-.0071,.0062),(.0071,.0062),(.00729,.01695),
        (.00770,.0173),(.00824,.01717),(.00849,.01645),(.00849,.00455),
        (.00802,.00422),(-.0081,.00422))
    return circ(sec,"y",0.,SC,True)

def spool_mass():
    p=((-0.00708,.00604),(-.00707,.0143),(-.00670,.01600),(-.0058,.01622),
       (.0058,.01622),(.0067,.0160),(.00705,.0143),(.00708,.00604))
    return circ(p,"y",0.,SC,True,n=120)

def path_skin(pts,r,n=10,ref=(1.,0.,0.)):
    P=[np.asarray(p,dtype=float) for p in pts];rings=[]
    for i,p in enumerate(P):
        T=P[min(i+1,len(P)-1)]-P[max(i-1,0)];T/=np.linalg.norm(T)
        j=np.asarray(ref)-np.dot(T,ref)*T
        if np.linalg.norm(j)<1.e-5:
            v=(0.,1.,0.);j=np.asarray(v)-T*np.dot(v,T)
        j/=np.linalg.norm(j);k=np.cross(T,j)
        rings.append([tuple(p+r*(j*cos(2*pi*u/n)+k*sin(2*pi*u/n))) for u in range(n)])
    return loft(rings)

def winding():
    P=[]
    for f in np.linspace(0.,1.,WIND_TURNS*80+1):
        # Continuous groove crossing rather than stacked overlay toruses.
        a=(2*pi*WIND_TURNS)*f+pi/2
        y=-.0062+.01277*f+.000024*sin(5*a)
        rr=.01620+.00023*sin(pi*f)+.000045*sin(a*3.0+15*f)
        P.append((rr*cos(a),y,SC+rr*sin(a)))
    return P

def smooth(P):
    p=np.asarray(P,dtype=float);p=np.concatenate((p[:1],p,p[-1:]),axis=0)
    out=[]
    for a,b,c,d in zip(p,p[1:],p[2:],p[3:]):
        for u in np.linspace(0,1,25,endpoint=False):
            out.append(tuple(.5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u**2+(-a+3*b-3*c+d)*u**3)))
    out.append(tuple(p[-1]));return out

def feed():
    return smooth([winding()[-1],(.0015,.00655,.0397),(.0036,.0042,.0409),
        (GX,GY,.0427),(GX,GY,.0460),(GX,GY,.0493),(GX,GY,.0516),
        (.0084,-.003,.0524),(.0106,-.006,.05185),(.0116,-.00955,.05049),
        (.0143,-.00977,.05034),(.0181,-.00987,.05020),(.0229,-.01125,.05008),
        (.028,-.0157,.0474),(.036,-.0215,.0391),(.044,-.0255,.0225),
        (.049,-.0219,.0118),(.051,-.0167,.0081),(.053,-.0121,.0067)])

def panel_steel():
    # Tiny recessed retainer with a lifted V lip over the tray. The metered
    # gap only serves the scene; it is not a blade design or sharpness claim.
    p=[(.0004,.0490),(-.0038,.0490),(-.0048,.0495),(-.0057,.0500),
       (-.0065,.05072),(-.0080,.05105),(-.0104,.05103),(-.01175,.05096),
       (-.01183,.05142),(-.0105,.05165),(-.00780,.05165),(-.0062,.05135),
       (-.0051,.05087),(-.004,.0502),(-.0032,.04970),(.0005,.04958)]
    q=[]
    for j,b in enumerate(p):
        a,c=p[j-1],p[(j+1)%len(p)]
        q.extend(tuple(b[i]+.17*((1-t)**2*(a[i]-b[i])+t*t*(c[i]-b[i]))
                     for i in range(2)) for t in np.linspace(0,1,5))
    return loft([[(.0177+u*(.00448-.00125*min(1,max(0,(-y-.005)/.007))),
                y+.00062*u*u,z-.00012*u*u) for y,z in q]
                 for u in np.linspace(-1,1,25)])

def parts():
    def barrel(xa,xb):
        return circ(((xa,.00162),(xa,.0024),(xa+.00035,.00305),(xb-.00035,.00305),
                     (xb,.0024),(xb,.00162)),"x",YH,ZH,True,n=72)
    return [
      ("H321 tea frost continuous hollow case",shell(),"glass"),
      ("H321 sage closed-geometry hinged shell",cap(),"sage"),
      ("H321 neutral feed deck genuine grommet opening",deck(),"deck"),
      ("H321 small folded floss catcher",panel_steel(),"metal"),
      ("H321 rear captive hinge body sleeve left",barrel(-.0208,-.0092),"deck"),
      ("H321 rear captive hinge body sleeve right",barrel(.0092,.0208),"deck"),
      ("H321 rear rotating hinge lid sleeve",barrel(-.0085,.0085),"sage"),
      ("H321 warm stainless through hinge pin",circ(((-.0217,.00119),(-.0215,.00143),
                  (.0215,.00143),(.0217,.00122)),"x",YH,ZH,n=64),"metal"),
      ("H321 gray through spool arbor",circ(((-.0128,.00195),(-.0125,.00303),(-.0105,.00393),
                   (.0105,.00393),(.0125,.00303),(.0128,.00195)),"y",0.,SC,n=96),"deck"),
      ("H321 refill spool symmetric flanged cartridge",wheel_core(),"sage"),
      ("H321 refill spool body of prewound floss",spool_mass(),"floss"),
      ("H321 refill spool visible continuous winding",path_skin(winding(),.000101,9),"floss"),
      ("H321 visibly threading feed and cutter lead",path_skin(feed(),.000148,12),"floss"),
      ("H321 small front latch catch bead",puck(0,-.0130,.04601,.010,.0043,.00120,.0016),"deck"),
      ("H321 recessed cutter matte saddle",puck(.0174,-.004,.0490,.0122,.0112,.0009,.0030),"deck"),
    ]

def materials(out):
    for k,name,c,r,m in (
      ("glass","H321 warm tea frost optical body",(.616,.483,.325),.205,0.),
      ("sage","H321 satin eucalyptus lid and hinge",(.174,.249,.199),.48,.05),
      ("deck","H321 warm bone molded feed deck",(.617,.533,.412),.49,.06),
      ("metal","H321 quiet champagne stainless",(.462,.395,.291),.35,.80),
      ("floss","H321 ivory floss strand",(.717,.619,.454),.70,.0)):
        mat=bpy.data.materials.new(name);mat.diffuse_color=(*c,1.);mat.use_nodes=True
        p=mat.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=mat.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.34
        if k=="glass":
            p.inputs["IOR"].default_value=1.44
            p.inputs["Transmission Weight"].default_value=.78
        if k=="floss":p.inputs["Sheen Weight"].default_value=.24
        M[k]=mat
    d=out/"textures";d.mkdir()
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:];v=u.T
    resin=.483+.031*np.sin(2*pi*(317*u+208*v))*np.sin(2*pi*(391*u-207*v))
    grain=.35+.044*np.sin(2*pi*(715*u+.13*np.sin(32*v)))+.019*np.sin(2*pi*(691*u+28*v))
    for k,n,g in (("sage","H321 molded lid fine grain",resin),("metal","H321 plate brushing",grain)):
        im=image_from_values(n,g,d/(k+".png"),"Non-Color")
        nt=M[k].node_tree;tex=nt.nodes.new("ShaderNodeTexImage");tex.image=im
        nt.links.new(tex.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,key):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[key])
    uv=d.uv_layers.new(name="Stable face grain UV")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.074+.34*y*p.normal.x,.22+z/.083+.63*y*p.normal.z)
    ob=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(ob);return ob

def transform(angle):
    T=Matrix.Translation((0.,YH,ZH))
    return T @ Matrix.Rotation(-angle*pi/180,4,"X") @ T.inverted()

def hinged(ob):
    return "hinged shell" in ob.name or "rotating hinge lid" in ob.name

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);obs=[mesh(*nm) for nm in parts()]
    for o in obs:
        if hinged(o):o.matrix_world=transform(POSE)
    obs[0]["reference"]="Georganics, Dental Lace, and SOLID official refill spool, feed hole, and cutter. Original wide tea-frost form, offset winding feed, and hinged sage lid."
    obs[0]["scope"]="Static refillable floss accessory style. No dental, cutting, hygiene, operating, force or material claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        m=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(m,indent=2)+"\n",encoding="utf8")
        print("H321 "+fmt+" "+json.dumps(m),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=15:raise ValueError(f"unexpected individual mesh count {len(obs)}")
    return sc,obs

def tree(o,W=None):
    if W is None:W=o.matrix_world
    return BVHTree.FromPolygons([W @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"invalid closed solid {name}")
        n+=len(bm.verts);bm.free()
    get=lambda tag:next(o for k,o in obs.items() if tag in k)
    hull=get("continuous hollow case");H=tree(hull);de=tree(get("feed deck"))
    C=tree(get("folded floss catcher"));W=tree(get("symmetric flanged cartridge"));F=tree(get("threading feed"))
    outer=np.array([tuple(hull.matrix_world@p.co) for p in hull.data.vertices])
    dim=np.ptp(outer,axis=0)*1e3
    if not all(lo<v<hi for v,(lo,hi) in zip(dim,((52,53),(28,30),(45,46)))):
        raise ValueError(f"bad package bounds {dim}")
    rays=[]
    for j in range(17):
        a=2*pi*j/17
        x=GX+.00056*cos(a);y=GY+.00056*sin(a)
        if de.ray_cast((x,y,.041),(0.,0.,1.),.010)[0] is not None:
            raise ValueError("actual floss feed opening blocked")
        rays.append(a)
    lead=F.ray_cast((GX,GY,.0463),(1.,0.,0.),.0007)[0]
    if lead is None or (lead.x-GX)>.00045:raise ValueError("lead does not pass inside guide throat")
    cutter=[]
    for x in (.0159,.0170,.0183,.0195):
        st=de.ray_cast((x,-.00945,.056),(0.,0.,-1.),.012)[0]
        ret=C.ray_cast((x,-.00945,.04905),(0.,0.,1.),.008)[0]
        if st is None or ret is None or not .00182<ret.z-st.z<.00258:
            raise ValueError(f"real gap below catcher not apparent {x,st,ret}")
        cutter.append(ret.z-st.z)
    spool_rays=0
    for j in range(16):
        a=j*2*pi/16
        if W.ray_cast((.0037*cos(a),-.013,SC+.0037*sin(a)),(0.,1.,0.),.026)[0] is not None:
            raise ValueError("actual arbor passage obstructed")
        spool_rays+=1
    lid=get("hinged shell");land=tree(get("feed deck"))
    for angle in (37.,49.,61.,73.,83.,95.,107.):
        WMat=transform(angle)@transform(POSE).inverted()@lid.matrix_world
        lid_tree=tree(lid,WMat)
        if H.overlap(lid_tree) or land.overlap(lid_tree):
            raise ValueError(f"lid collides during display sweep at {angle}")
    pin_tests=0
    for tag,x in (("sleeve left",-.023),("sleeve right",.008),("rotating hinge lid",-.0090)):
        b=tree(get(tag))
        for zz in (-.00117,0.,.00117):
            if b.ray_cast((x,YH,ZH+zz),(1.,0.,0.),.014)[0] is not None:
                raise ValueError(f"hinge bore blocked {tag,zz}")
            pin_tests+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            gltf=json.loads(f.read(n0))
        if len(gltf.get("images",[]))!=2 or any("bufferView" not in i for i in gltf["images"]):
            raise ValueError("portable packed side finishes absent")
        t=next(m for m in gltf["materials"] if "tea frost" in m["name"])
        if t.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0)<.76:
            raise ValueError("portable view of refill spool through the case missing")
    return dict(format=fmt,case_dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=n,
                feed_eye_clear_rays=len(rays),horizontal_threading_fit=True,
                cutter_display_clearance_probes=len(cutter),minimum_cutter_display_gap_mm=round(min(cutter)*1e3,4),
                spool_through_bore_probes=spool_rays,hinge_through_axis_rays=pin_tests,
                measured_open_poses=7,visible_winding_turns=WIND_TURNS,
                geometric_only_no_medical_or_cutting_claim=True)

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.120,.090,.067,1.)
    for o in obs.values():
        if hinged(o):
            angle=57. if view=="hero" else (104. if view=="cutter" else 81.)
            o.matrix_world=transform(angle)@transform(POSE).inverted()@o.matrix_world
        if view=="refill":
            if "refill spool" in o.name:
                o.matrix_world=Matrix.Translation((.044,-.017,-.0048)) @ o.matrix_world
            elif "threading feed" in o.name:
                o.hide_render=True
            elif any(t in o.name for t in ("hinged shell","rotating hinge lid","feed deck","catcher","matte saddle")):
                o.matrix_world=Matrix.Translation((-.056,.010,-.043)) @ o.matrix_world
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.29
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.241,.216,.197,1.)
    bg.inputs["Strength"].default_value=.16
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.095,-.085,.135);o.data.energy=7.20;o.data.size=.113;o.data.size_y=.044
        elif o.location.y>0:
            o.location=(.088,.081,.114);o.data.energy=4.7;o.data.size=.096;o.data.size_y=.020
        else:
            o.location=(.091,-.091,.068);o.data.energy=1.10;o.data.size=.075;o.data.size_y=.054
        orient(o,(.006,-.005,.038))
    shots={
      "hero":((.093,-.149,.130),(.014,-.003,.045),.124),
      "cutter":((.072,-.099,.116),(.009,-.003,.050),.054),
      "refill":((.096,-.137,.119),(-.003,-.004,.032),.160),
    }
    loc,target,scale=shots[view];cam.location=loc;orient(cam,target)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=6
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","cutter","refill"),default="hero")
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
