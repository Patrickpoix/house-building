"""H316 modern hand-crank two-roll laundry wringer.

-- build r01 --project <actual local root>
-- render r01 --project <root> --format blend --view hero
-- render r01 --project <root> --format blend --view nip
-- render r01 --project <root> --format glb --view use

The demo cloth and laundry table exist only in a render scene. Measurements
describe the geometry of that scene asset, not safety or rated performance.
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

ID="H316"
R=.024
LOW=.161
HIGH=.2108
NIP=(HIGH+LOW)/2
END=.151
CLAMP_X=.143
CLAMP_Y=.071
PAD_LO=.057
PAD_HI=.087
M={}

def oval(a,b,r):
    pts=[]
    for c,(x,y) in enumerate(((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r))):
        for j in range(12):
            t=(c+j/11.)*pi/2
            pts.append((x+r*cos(t),y+r*sin(t)))
    return pts

def round_profile(p,r=.12,steps=7):
    out=[]
    for i,b in enumerate(p):
        a,c=p[i-1],p[(i+1)%len(p)]
        for j in range(steps):
            t=j/(steps-1)
            out.append(tuple(b[k]+r*((1-t)**2*(a[k]-b[k])+t*t*(c[k]-b[k]))
                             for k in range(len(b))))
    return out

def skin(rings,close=False):
    v=sum(rings,[]);n=len(rings[0]);f=[]
    for i in range(len(rings) if close else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not close:
        f.extend((tuple(reversed(range(n))),tuple((len(rings)-1)*n+j for j in range(n))))
    return v,f

def tube_x(section,y,z,n=96,closed=False):
    return skin([[(x,y+r*cos(2*pi*j/n),z+r*sin(2*pi*j/n))
                  for j in range(n)] for x,r in section],closed)

def tube_z(section,x,y,n=64,closed=False,wave=0.):
    return skin([[(x+(r+wave*cos(12*(t:=2*pi*j/n)))*cos(t),
                   y+(r+wave*cos(12*t))*sin(t),z) for j in range(n)] for z,r in section],closed)

def boxgeo(x,y,z,wx,wy,h,r):
    hs=min(r*.41,h*.2)
    return skin([[(x+u,y+v,Z) for u,v in oval(wx/2-cut,wy/2-cut,r-cut)]
                 for Z,cut in ((z-h/2,hs),(z-h/2+hs,0.),(z+h/2-hs,0.),(z+h/2,hs))])

def xprism(x,depth,yz,edge):
    p=round_profile(yz,edge,8)
    # The profiles are notched functional closures, not cut-and-combined boxes.
    return skin([[(x+u,y,z) for y,z in p] for u in (-depth/2,depth/2)])

def roller(z):
    sec=[(-END,.0195),(-.1505,.0214),(-.1495,.0228),(-.148,.0237),
         (-.145,.024),(.145,.024),(.148,.0237),(.1495,.0228),(.1505,.0214),(END,.0195),
         (END,.00775),(-END,.00775)]
    return tube_x(sec,0.,z,128,True)

def cheek(x):
    cy,cz=.002,.190
    def r(x,h,z):
        return [(x,cy+y,cz+q) for y,q in oval(h,z,min(h,z)*.87)]
    rings=[r(x-.011,.029,.078),r(x-.008,.033,.081),r(x+.008,.033,.081),
           r(x+.011,.030,.078),r(x+.011,.022,.059),r(x+.008,.021,.057),
           r(x-.008,.021,.057),r(x-.011,.022,.059)]
    return skin(rings,True)

def bracket(x):
    return xprism(x,.028,[(.018,.126),(.044,.128),(.053,.118),(.053,.099),
            (.096,.098),(.099,PAD_HI),(.050,PAD_HI),(.042,.077),(.042,.038),
            (.055,.027),(.089,.027),(.098,.022),(.098,.010),
            (.054,.010),(.038,.015),(.020,.031)],.15)

def tray():
    # Drain slopes 9 mm down across the whole panel. Ends remain open;
    # tall folded anti-spill rails are extensions of the actual tray mesh.
    pc=[(-.149,.013),(-.151,.006),(-.150,.001),(-.146,0.),(.146,0.),
        (.150,.001),(.151,.006),(.149,.013),(.146,.0126),(.145,.0052),
        (.142,.0024),(-.142,.0024),(-.145,.0052),(-.146,.0126)]
    p=round_profile(pc,.20,6)
    release=(-.100,-.097,-.089,-.067,-.04,-.013,.013,.043,.063,.069,.071)
    return skin([[(x*(.956+.044*sin(pi*(y+.100)/.171)),y,
                   .113+(y+.100)*.05263+z-.0013*max(0.,(-y-.088)/.012)**2)
                  for x,z in p] for y in release])

def pipe(path,r,radial=24,pref=(1.,0.,0.)):
    pts=[np.array(p,dtype=float) for p in path];rings=[]
    for i,p in enumerate(pts):
        v=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]
        v/=np.linalg.norm(v)
        j=np.asarray(pref)-np.dot(pref,v)*v
        if np.linalg.norm(j)<1.e-5:
            pr=(0.,0.,1.);j=np.asarray(pr)-np.dot(pr,v)*v
        j/=np.linalg.norm(j);k=np.cross(v,j)
        rings.append([tuple(p+r*(cos(2*pi*t/radial)*j+sin(2*pi*t/radial)*k)) for t in range(radial)])
    return skin(rings)

def spring(x):
    c=0.;pts=[]
    for t in np.linspace(0,1,233):
        a=t*2*pi*5.25
        pts.append((x+.0087*cos(a),c+.0087*sin(a),.239+.031*t))
    return pipe(pts,.00112,18,(0.,0.,1.))

def thread(x,y,z0,z1,r,pitch):
    count=int(round((z1-z0)/pitch))*21
    pts=[(x+r*cos(2*pi*(z-z0)/pitch),y+r*sin(2*pi*(z-z0)/pitch),z)
         for z in np.linspace(z0,z1,count+1)]
    return pipe(pts,.00052,12,(0.,0.,1.))

def crank():
    path=((.216,0.,LOW),(.226,0.,LOW),(.232,-.004,LOW+.005),
          (.233,-.009,LOW+.012),(.234,-.017,LOW+.025),(.236,-.031,LOW+.044),
          (.239,-.055,LOW+.074),(.239,-.062,LOW+.081),(.239,-.070,LOW+.086))
    return pipe(path,.0074,32)

def recipes():
    out=[
      ("H316 upper biscuit rubber roll",roller(HIGH),"roll"),
      ("H316 lower biscuit rubber roll",roller(LOW),"roll"),
      ("H316 upper through shaft",tube_x(((-.196,.0075),(.198,.0075)),0.,HIGH,56),"steel"),
      ("H316 lower extended drive shaft",tube_x(((-.196,.00745),(.223,.00745)),0.,LOW,56),"steel"),
      ("H316 tension crossbeam",boxgeo(0,0,.276,.363,.068,.015,.015),"frame"),
      ("H316 rounded pressure dial",tube_z(((.289,.013),(.292,.020),(.307,.0215),(.312,.020),
                                           (.315,.015)),0.,0.,96,wave=.00110),"wood"),
      ("H316 central pressure adjuster",tube_z(((.262,.0056),(.293,.0056)),0.,0.,48),"steel"),
      ("H316 internal load equalizer bridge",boxgeo(0.,0.,.265,.353,.020,.009,.008),"bronze"),
      ("H316 visible pressure screw thread",thread(0.,0.,.286,.292,.0056,.0015),"steel"),
      ("H316 graduated pressure dial collar",tube_z(((.284,.0145),(.284,.019),(.290,.019),
                  (.290,.0145)),0.,0.,72,True),"bronze"),
      ("H316 dipped stainless return drip chute",tray(),"steel"),
      ("H316 cradle cross-tie left",boxgeo(-.110,0.,.109,.042,.073,.010,.010),"frame"),
      ("H316 cradle cross-tie right",boxgeo(.110,0.,.109,.042,.073,.010,.010),"frame"),
      ("H316 crank spindle collar",tube_x(((.198,.012),(.201,.015),(.218,.015),
              (.223,.011),(.222,.0072),(.198,.0072)),0.,LOW,72,True),"bronze"),
      ("H316 swept steel crank arm",crank(),"frame"),
      ("H316 crank handle axle",tube_x(((.235,.005),(.317,.005)), -.070,LOW+.086,48),"steel"),
      ("H316 turned walnut crank grip",tube_x(((.245,.011),(.247,.014),(.254,.0153),
          (.270,.0167),(.287,.0165),(.302,.0153),(.310,.0142),(.313,.011),
          (.314,.006),(.245,.006)),-.070,LOW+.086,88,True),"wood"),
      ("H316 right crank grip end washer",tube_x(((.313,.005),(.313,.0094),(.3165,.0094),
              (.317,.005)), -.070,LOW+.086,56,True),"bronze"),
    ]
    for s,side in ((-1,"left"),(1,"right")):
        label=lambda name:f"H316 {side} {name}"
        x=s*.169
        out.append((label("open bearing tower"),cheek(x),"frame"))
        out.append((label("under-edge mounting clamp"),bracket(s*CLAMP_X),"frame"))
        for z,label_z in ((LOW,"drive"),(HIGH,"follower")):
            out.append((label(label_z+" soft bronze bearing"),tube_x(
                       ((x-.013,.0077),(x-.013,.013),(x-.011,.015),(x+.011,.015),
                        (x+.013,.013),(x+.013,.0077)),0.,z,64,True),"bronze"))
            dx=sorted((x-s*.010,x-s*.015))
            out.append((label(label_z+" bearing web"),boxgeo(sum(dx)/2,.016,z,.012,.021,.012,.005),"frame"))
        out.append((label("tension spring"),spring(x),"steel"))
        out.append((label("floating follower shaft guide"),tube_z(((.223,.0048),(.239,.0048)),
                                                                    x,0.,56),"steel"))
        out.append((label("spring follower cap"),tube_z(((.236,.008),(.237,.012),(.241,.012),
                                                        (.242,.009)),x,0.,56),"bronze"))
        out.append((label("upper spring seat"),tube_z(((.269,.009),(.270,.011),(.274,.011),
                                                       (.275,.008)),x,0.,56),"bronze"))
        x=s*CLAMP_X
        out.append((label("vertical threaded clamp core"),tube_z(((.004,.0048),(.056,.0048)),x,CLAMP_Y,56),"steel"))
        out.append((label("clamp thread turns"),thread(x,CLAMP_Y,.016,.052,.0048,.0021),"steel"))
        out.append((label("soft lower clamp pad"),tube_z(((.048,.006),(.051,.0108),(.055,.012),
                                                         (PAD_LO,.0105)),x,CLAMP_Y,64),"black"))
        out.append((label("soft upper clamp pad"),boxgeo(x,CLAMP_Y,PAD_HI+.0014,.023,.031,
                                                         .0028,.004),"black"))
        out.append((label("thumb barrel"),tube_z(((0.,.010),(.002,.014),(.010,.014),
                (.012,.010)),x,CLAMP_Y,72,wave=.0008),"wood"))
        for j in range(13):
            X=x+(j-6)*.00165
            out.append((label(f"guide comb flute {j+1:02}"),boxgeo(X,-.009,.293,
                        .00065,.005 if j%3 else .008,.0006,.00021),"bronze"))
    return out

def mats(out):
    for key,name,col,rough,metal in (
      ("frame","H316 meadow sage powder coated cast frame",(.150,.209,.168),.52,.15),
      ("roll","H316 warm biscuit elastomer roller",(.592,.470,.335),.58,0.),
      ("steel","H316 warm brushed stainless and springs",(.457,.449,.428),.34,.76),
      ("bronze","H316 satin muted champagne bushings",(.383,.293,.179),.42,.64),
      ("wood","H316 turned walnut touches",(.318,.154,.078),.46,0.),
      ("black","H316 graphite pads",(.084,.091,.076),.68,0.)):
        m=bpy.data.materials.new(name);m.diffuse_color=(*col,1.);m.use_nodes=True
        n=m.node_tree.nodes["Principled BSDF"];n.inputs["Base Color"].default_value=m.diffuse_color
        n.inputs["Roughness"].default_value=rough;n.inputs["Metallic"].default_value=metal
        n.inputs["Specular IOR Level"].default_value=.34;M[key]=m
    tex=out/"textures";tex.mkdir()
    x=np.linspace(0,1,2048,dtype=np.float32)[None,:];y=x.T
    grit=.56+.031*np.sin(2*pi*(481*x+298*y))*np.sin(2*pi*(378*x-318*y))+.018*np.sin(2*pi*(59*x+703*y))
    ny=2*pi*(52*y+1.5*np.sin(7*x)+.18*np.sin(37*x+13*y))
    v=.48+.20*np.sin(ny)+.075*np.sin(2.73*ny+1.4*np.sin(18*x))
    wood=np.stack((.202+.201*v,.082+.123*v,.030+.060*v),axis=-1)
    for kind,nm,data,colour,node in [
      ("roll","H316 actual rubber roughness",grit,"Non-Color","Roughness"),
      ("wood","H316 walnut end and spindle colour",wood,"sRGB","Base Color")]:
        im=image_from_values(nm,data,tex/(kind+".png"),colour)
        nt=M[kind].node_tree;m=nt.nodes.new("ShaderNodeTexImage");m.image=im
        nt.links.new(m.outputs["Color"],nt.nodes["Principled BSDF"].inputs[node])

def mesh(name,g,key):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
    d.update();d.materials.append(M[key])
    uv=d.uv_layers.new(name="Oriented surface UV")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4 and ("beam" not in name)
        for i in p.loop_indices:
            x,y,z=d.vertices[d.loops[i].vertex_index].co
            if key=="wood" and "crank grip" in name:
                u,w=(x-.244)/.073,.5+.29*(y+.070)/.017+.20*(z-LOW-.086)/.017
            elif key=="wood":
                u,w=.5+x/.071,.5+y/.071+.7*z
            else:
                u,w=.5+x/.64,.55+y/.36+.22*z*p.normal.y
            uv.data[i].uv=(u,w)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o)
    return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    mats(out);o=[mesh(*g) for g in recipes()]
    o[0]["reference"]="Lehman's hand wringer and Calliger 360: two rubber-covered shafts, external crank, spring pressure, return water ramp and table clamps. Original frame, bearings, mechanics presentation and finish."
    o[0]["scope"]="Work position with 1.8 mm modeled roller clearance to admit a drape; not an operational or safety representation."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print("H316 "+fmt+" "+json.dumps(report),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=74:raise ValueError(f"expected 74 solo mesh components; read {len(obs)}")
    return sc,obs

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt)
    find=lambda s:next(o for name,o in obs.items() if s in name)
    all_n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        vol=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or vol<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"invalid closed mesh: {name}: {vol}")
        all_n+=len(bm.verts);bm.free()
    v=np.array([tuple(o.matrix_world@p.co) for o in obs.values() for p in o.data.vertices])
    dim=np.ptp(v,axis=0)*1e3
    if not (509.<dim[0]<523. and 195.<dim[1]<204. and 314.<dim[2]<316.):
        raise ValueError(f"part bounds {dim}")
    L=tree(find("lower biscuit"));H=tree(find("upper biscuit"));W=tree(find("return drip"))
    gap=[]
    for x in np.linspace(-.140,.140,29):
        a=L.ray_cast((x,0.,NIP),(0,0,-1),.02)[0];b=H.ray_cast((x,0.,NIP),(0,0,1),.02)[0]
        q1=L.ray_cast((x,-.034,LOW),(0,1,0),.023)[0];q2=H.ray_cast((x,-.034,HIGH),(0,1,0),.023)[0]
        if any(q is None for q in (a,b,q1,q2)) or not .00175<b.z-a.z<.00187 or not all(abs(q.y+R)<.00004 for q in (q1,q2)):
            raise ValueError(f"incoherent dual nip or roll radius {x}")
        gap.append(b.z-a.z)
    axle_pass=0
    for roll,z in ((L,LOW),(H,HIGH)):
        for y,zz in ((0.,z),(.005,z),(0.,z+.005),(-.005,z),(0.,z-.005)):
            if roll.ray_cast((-.170,y,zz),(1,0,0),.34)[0] is not None:
                raise ValueError("rubber sleeve bore not continuous")
            axle_pass+=1
    ramp=[]
    for x in np.linspace(-.115,.115,13):
        zs=[]
        for y in (-.080,-.048,-.016,.016,.049):
            q=W.ray_cast((x,y,.143),(0,0,-1),.041)[0]
            if q is None:raise ValueError(f"catch ramp discontinuity {x,y}")
            zs.append(q.z)
        if min(np.diff(zs))<.0015:raise ValueError(f"ramp falls in wrong direction: {zs}")
        ramp.append(zs[-1]-zs[0])
    pad_gaps=[]
    for side,sgn in (("left",-1),("right",1)):
        A=tree(find(side+" soft lower"));B=tree(find(side+" soft upper"))
        for dx,dy in ((0.,0.),(-.006,0.),(.006,0.),(0.,-.006),(0.,.006)):
            pt=(sgn*CLAMP_X+dx,CLAMP_Y+dy,.070)
            a=A.ray_cast(pt,(0,0,-1),.03)[0];b=B.ray_cast(pt,(0,0,1),.03)[0]
            if any(q is None for q in (a,b)) or not .0299<b.z-a.z<.0302:
                raise ValueError(f"reference panel does not seat in clamp {side} {dx,dy}")
            pad_gaps.append(b.z-a.z)
    runout=[]
    working=[find("swept steel crank"),find("turned walnut crank grip"),find("handle axle")]
    exclude=(*working,find("extended drive shaft"),find("spindle collar"),find("grip end washer"))
    max_static=max((o.matrix_world @ p.co).x for o in obs.values() if o not in exclude for p in o.data.vertices)
    # Crank rotation is ABOUT X, so the separation plane stays rigid through
    # every turnaround. Measure rather than guessing from the design constants.
    for o in working:
        clearance=min((o.matrix_world @ p.co).x for p in o.data.vertices)-max_static
        if clearance<.014:raise ValueError(f"crank working space {o.name}: {clearance}")
        runout.append(clearance)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(n0))
        if len(d.get("images",[]))<2 or any("bufferView" not in k for k in d["images"]) or not any(
              "metallicRoughnessTexture" in m.get("pbrMetallicRoughness",{}) for m in d.get("materials",[])):
            raise ValueError("portable walnut/rubber surfaces missing")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),
                welded_mesh_vertices=all_n,bore_passage_rays=axle_pass,
                measured_nip_samples=len(gap),min_work_position_gap_mm=round(min(gap)*1000,4),
                ramp_probe_count=len(ramp)*5,min_rear_to_front_slope_drop_mm=round(min(ramp)*1000,3),
                usable_clamp_jaw_samples=len(pad_gaps),mean_jaw_gap_mm=round(float(np.mean(pad_gaps))*1000,3),
                min_360deg_crank_separation_plane_mm=round(min(runout)*1000,3),
                no_force_load_or_watering_claim=True)

def demo_cloth():
    # True volume textile swatch threaded through the free nip; the full
    # asset remains unmodified. Amplitude grows only outside roll proximity.
    rows=np.unique(np.r_[np.linspace(-.210,.137,98),-R,0.,R])
    v=[]
    for y in rows:
        d=min(1.,abs(y)/.13)
        cy=NIP-.089*max(0.,(-y-.022)/.188)**1.41-.039*max(0.,(y-.024)/.113)**1.53
        for u in np.linspace(-1,1,65):
            x=.100*u+.009*(y/.21)
            rip=d**2*(.0040*sin(14*u+23*y)+.0030*sin(26*u-9*y))
            edge=.006*d*abs(u)**6*sin(27*y)
            v.append((x,y,cy+rip+edge))
    n=65;v+= [(x,y,z-.00078) for x,y,z in v]
    f=[];m=len(rows)*n
    for i in range(len(rows)-1):
        for j in range(n-1):
            k=i*n+j;d=(k,k+1,k+n+1,k+n);f.extend((d,tuple(m+t for t in reversed(d))))
    border=list(range(n))+[i*n+n-1 for i in range(1,len(rows))]+list(range(m-2,m-n-1,-1))+[i*n for i in range(len(rows)-2,0,-1)]
    for a,b in zip(border,border[1:]+border[:1]):f.append((b,a,a+m,b+m))
    return v,f

def props():
    for tag,c,r in (("laundry terrace",(.269,.187,.131),.6),("pressed damp linen",(.111,.242,.196),.74)):
        m=bpy.data.materials.new("demo only "+tag);m.diffuse_color=(*c,1.);m.use_nodes=True
        nt=m.node_tree;n=nt.nodes["Principled BSDF"];n.inputs["Base Color"].default_value=(*c,1.)
        n.inputs["Roughness"].default_value=r
        if "linen" in tag:
            n.inputs["Sheen Weight"].default_value=.28
            tex=nt.nodes.new("ShaderNodeTexNoise");tex.inputs["Scale"].default_value=260.
            tex.inputs["Detail"].default_value=2.
            bump=nt.nodes.new("ShaderNodeBump");bump.inputs["Distance"].default_value=.00027
            bump.inputs["Strength"].default_value=.26
            nt.links.new(tex.outputs["Fac"],bump.inputs["Height"]);nt.links.new(bump.outputs["Normal"],n.inputs["Normal"])
        M[tag]=m
    mesh("Demo laundry edge with 30mm wood board",boxgeo(0,.220,.072,.545,.349,.030,.014),"laundry terrace")
    for x in (-.205,.205):
        mesh("Demo inset bench leg",boxgeo(x,.166,.029,.043,.048,.060,.005),"laundry terrace")
    mesh("Demo swatch threaded through the nip",demo_cloth(),"pressed damp linen")

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,ob=load(out,fmt)
    cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in ob.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.136,.110,.087,1.)
    if view=="use":props()
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.28
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.228,.214,.198,1.)
    bg.inputs["Strength"].default_value=.17
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.415,-.360,.580);o.data.energy=42.;o.data.size=.460;o.data.size_y=.280
        elif o.location.y>0:
            o.location=(.315,.245,.415);o.data.energy=26.;o.data.size=.410;o.data.size_y=.107
        else:
            o.location=(.333,-.364,.290);o.data.energy=6.;o.data.size=.320;o.data.size_y=.235
        orient(o,(0,0.,.166))
    angles={
      "hero":((.460,-.637,.476),(.048,-.004,.147),.650),
      "nip":((.314,-.503,.341),(.084,-.010,.195),.423),
      "use":((.521,-.603,.504),(.029,.054,.141),.729),
    }
    loc,goal,scale=angles[view];cam.location=loc;orient(cam,goal)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.80)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","nip","use"),default="hero")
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
