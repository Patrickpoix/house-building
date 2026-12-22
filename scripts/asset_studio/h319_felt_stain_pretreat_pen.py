"""H319 dedicated felt-tip fabric stain pretreatment pen, a static asset.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view nib
-- render r01 --project <project> --format glb --view treat

Illustration only. No cleaner formula, stain-removal result, fabric safety,
operating/performance claim, or modeled liquid is included.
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
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H319"
Z=.0106
RND=112
TIP_Y=-.0649
TOP_BLUNT_X=.00455
TOP_BLUNT_Z=.00313
FIBERS=1800
PROFILE=[(-.039,.0079,.0069),(-.037,.00855,.00742),(-.033,.0091,.00782),
         (-.026,.0094,.0081),(-.015,.0100,.0085),(.009,.01040,.00873),
         (.037,.01030,.00855),(.054,.00960,.00815),(.060,.00895,.00760),
         (.063,.00811,.00692),(.064,.00794,.00667)]
INNER=[(.064,.00730,.00603),(.060,.00723,.00600),(.053,.00750,.00614),
       (.036,.00772,.00622),(.008,.00778,.00635),(-.012,.00762,.00621),
       (-.026,.00710,.00577),(-.035,.00669,.00554),(-.039,.00627,.00526)]
M={}

def loft(layers,close=False):
    n=len(layers[0]);v=sum(layers,[]);f=[]
    for i in range(len(layers) if close else len(layers)-1):
        a,b=i*n,((i+1)%len(layers))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not close:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def axial(section,closed=False,n=RND,ribs=0.,tip=False):
    out=[]
    for i,(y,a,b) in enumerate(section):
        ring=[]
        for j in range(n):
            t=2*pi*j/n
            dx=(a+ribs*(.5+.5*cos(16*t))**4)*cos(t)
            dz=(b+ribs*(.5+.5*cos(16*t))**4)*sin(t)
            off=.53*dz*max(0.,min(1.,(-y-.055)/.008)) if tip else 0.
            ring.append((dx,y+off,Z+dz))
        out.append(ring)
    return loft(out,closed)

def barrel():
    return axial(PROFILE+INNER,True)

def cap():
    # Outer and inner closed-end surfaces are separate; the real rim
    # joins them at the other end. Not a solid stylized cap block.
    return axial([
        (-.0777,.00715,.00625),(-.0771,.00813,.00710),(-.0754,.00916,.00778),
        (-.0728,.00973,.00828),(-.066,.01012,.00865),(-.046,.01018,.00874),
        (-.038,.01005,.00861),(-.034,.00991,.00848),(-.0332,.00970,.00837),
        (-.0330,.00932,.00802),(-.0340,.00923,.00793),(-.0383,.00927,.00799),
        (-.0410,.00944,.00804),(-.048,.00937,.00804),(-.064,.00928,.00787),
        (-.0698,.00868,.00746),(-.0739,.00795,.00680),(-.0751,.00653,.00553)
    ],ribs=.00020)

def tip():
    return axial([(-.043,.00372,.00274),(-.0487,.00383,.00282),
        (-.0514,.00399,.00299),(-.0556,.00456,.00331),(-.060,.00504,.00349),
        (-.0628,.00491,.00338),(TIP_Y,TOP_BLUNT_X,TOP_BLUNT_Z)],tip=True)

def fiber():
    # Connected-root fibers: distributed on the broad nib face with a
    # directional bias, independently triangulatable round-tapered shafts.
    rng=np.random.default_rng(86319);v=[];f=[]
    for j in range(FIBERS):
        a=2*pi*rng.random();r=.972*sqrt(rng.random())
        x=TOP_BLUNT_X*r*cos(a);z=TOP_BLUNT_Z*r*sin(a)
        p=np.array((x,TIP_Y+.53*z+.000088,Z+z))
        d=np.array((rng.normal(.19,.38),-1.0,rng.normal(.17,.27)));d/=np.linalg.norm(d)
        T=np.cross(d,(0.,0.,1.));T/=np.linalg.norm(T)
        N=np.cross(d,T);R=rng.uniform(11.e-6,22.e-6);L=rng.uniform(.000125,.000268)
        k=len(v)
        for q,s in ((0.,1.0),(.72,.71),(1.,.19)):
            for i in range(5):
                t=i*2*pi/5
                v.append(tuple(p+q*L*d+R*s*(T*cos(t)+N*sin(t))))
        f.append(tuple(k+i for i in range(4,-1,-1)))
        for layer in range(2):
            h=k+layer*5
            for i in range(5):
                n=(i+1)%5
                f.append((h+i,h+n,h+n+5,h+i+5))
        f.append(tuple(k+10+i for i in range(5)))
    return v,f

ALPHA={
    "S":["01110","10001","10000","01110","00001","10001","01110"],
    "P":["11110","10001","10001","11110","10000","10000","10000"],
    "O":["01110","10001","10001","10001","10001","10001","01110"],
    "T":["11111","00100","00100","00100","00100","00100","00100"],
}
def cell(x,y,z,a,b,h):
    v=[(x+dx,y+dy,z+dz) for dz in (-h,h) for dx,dy in
       ((-a,-b),(a,-b),(a,b),(-a,b))]
    return v,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def wordmark():
    v=[];f=[]
    for k,letter in enumerate("SPOT"):
        for j,line in enumerate(ALPHA[letter]):
            for i,b in enumerate(line):
                if b!="1":continue
                x=(3-j)*.00078
                y=-.009+(k*6+i)*.00085
                A=float(np.interp(y,[p[0] for p in PROFILE],[p[1] for p in PROFILE]))
                B=float(np.interp(y,[p[0] for p in PROFILE],[p[2] for p in PROFILE]))
                z=Z+B*sqrt(1.-(x/A)**2)+.000035
                w,q=cell(x,y,z,.000269,.000288,.000098)
                d=len(v);v+=w;f.extend(tuple(t+d for t in qq) for qq in q)
    return v,f

def parts():
    return [
        ("H319 candle bone hollow chamber barrel",barrel(),"body"),
        ("H319 snap-on sage sheath cap",cap(),"cap"),
        ("H319 scalloped tail end stopper",axial([(.059,.00695,.00585),
             (.062,.00755,.00623),(.064,.00814,.00693),(.0675,.00857,.0071),
             (.0705,.00837,.00695),(.0718,.0075,.00613),(.0725,.00627,.0051)],
             ribs=.00030),"cap"),
        ("H319 inset felt-tip leading collar",axial([(-.0477,.00557,.00433),
             (-.0461,.00683,.00563),(-.0440,.00734,.00605),(-.040,.00755,.00648),
             (-.034,.00742,.00611),(-.034,.00484,.00354),(-.039,.00449,.00347),
             (-.044,.00447,.00341),(-.0477,.00448,.0034)],True),"collar"),
        ("H319 matched elastomer throat gasket",axial([(-.0391,.00764,.00662),
             (-.0391,.00791,.00685),(-.0383,.0083,.00721),(-.0379,.00832,.00724),
             (-.0378,.00776,.00662)],True),"collar"),
        ("H319 elliptical felt press applicator",tip(),"felt"),
        ("H319 rooted nib microfibers",fiber(),"feltfiber"),
        ("H319 dot-screen raised SPOT barrel marking",wordmark(),"print"),
    ]

def maps(out):
    for key,label,c,r,m in (
        ("body","H319 mild biscuit soft-touch barrel",(.591,.516,.422),.51,.03),
        ("cap","H319 eucalyptus molded closure",(.183,.266,.215),.47,.06),
        ("collar","H319 warm taupe nozzle collar",(.280,.212,.163),.46,.19),
        ("felt","H319 oat directional matte felt core",(.590,.489,.349),.79,0.),
        ("feltfiber","H319 rooted oat felt fibers",(.666,.587,.440),.89,0.),
        ("print","H319 quiet charcoal berry typography",(.150,.121,.089),.72,0.)):
        mat=bpy.data.materials.new(label);mat.diffuse_color=(*c,1.);mat.use_nodes=True
        p=mat.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=mat.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.30
        if "felt" in key:p.inputs["Sheen Weight"].default_value=.34
        M[key]=mat
    p=out/"textures";p.mkdir()
    u=np.linspace(0,1,2048,dtype=np.float32)[None,:];v=u.T
    matte=.50+.034*np.sin(2*pi*(199*u+271*v))*np.sin(2*pi*(307*u-162*v))+.017*np.sin(2*pi*(621*u+186*v))
    glyph=2*pi*(142*u+477*v+.27*np.sin(13*u+4*v))
    f=.55+.18*np.sin(glyph)*np.sin(2*pi*(477*u-90*v))+.085*np.sin(2*pi*(377*u+100*v))
    colors=np.stack((.415+.237*f,.327+.226*f,.221+.208*f),axis=-1)
    for key,name,data,cs,plug in (
         ("body","H319 molded fine matte grain",matte,"Non-Color","Roughness"),
         ("felt","H319 meshed oat felt mottling",colors,"sRGB","Base Color")):
        im=image_from_values(name,data,p/(key+".png"),cs)
        nt=M[key].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs[plug])

def mesh(name,g,key):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(d);bm.free();d.update();d.materials.append(M[key])
    uv=d.uv_layers.new(name="Stable PBR projection")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4 and key!="print"
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            q=(.5+x/.015,.5+(z-Z)/.012) if key=="felt" else (.51+x/.024+1.26*z,.5+y/.169)
            uv.data[j].uv=q
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    maps(out);ob=[mesh(*g) for g in parts()]
    ob[0]["reference"]="Official Tide and Dr. Beckmann contact-applicator photos and operating shape; original pale body, sage caps, simplified static felt, cut chamber and graphic."
    ob[0]["scope"]="Scene-asset geometry only, without solution composition, stain removal, use directions, capacity or safety claim."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=ob[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf8")
        print("H319 "+fmt+" "+json.dumps(d),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=8:raise ValueError(f"unexpected component count {len(obs)}")
    return sc,obs

def bvh(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);n=0
    for name,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        v=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or v<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<5.e-15 for f in bm.faces):
            raise ValueError(f"invalid mesh: {name}: {v}")
        n+=len(bm.verts);bm.free()
    get=lambda s:next(o for k,o in obs.items() if s in k)
    P=get("felt press applicator");K=bvh(P);A=bvh(get("chamber barrel"));C=bvh(get("sheath cap"))
    F=get("rooted nib microfibers");Q=bvh(get("leading collar"))
    dims=np.ptp(np.array([tuple(o.matrix_world @ p.co) for o in obs.values() for p in o.data.vertices]),axis=0)*1e3
    if not (20.<dims[0]<22. and 149.<dims[1]<152. and 17.<dims[2]<18.4):
        raise ValueError(f"unexpected assembled pen dimensions {dims}")
    angles=np.linspace(0,2*pi,48,endpoint=False);ys=np.linspace(-.034,.062,25);areas=[]
    for y in ys:
        nr=[]
        for a in angles:
            p,_,_,ds=A.ray_cast((0.,float(y),Z),(cos(a),0.,sin(a)),.019)
            if p is None or not .0054<ds<.0081:raise ValueError(f"invalid reservoir radial aperture {y,a,ds}")
            nr.append(ds)
        areas.append(.5*sin(2*pi/len(angles))*sum(a*b for a,b in zip(nr,nr[1:]+nr[:1])))
    measure=float(np.sum(np.diff(ys)*(np.array(areas[:-1])+areas[1:])*.5))*1e6
    if not 12.0<measure<15.5:raise ValueError(f"invalid modeled reservoir span {measure}")
    ins=[]
    for y,O in ((-.045,A),(-.037,A),(-.0345,A),(-.036,Q),(-.046,Q),(-.052,K),(-.059,K),(-.064,K)):
        for a in np.linspace(0.,2*pi,16,endpoint=False):
            d=(cos(a),0.,sin(a))
            guard=C.ray_cast((0.,y,Z),d,.020)[0]
            # Take the last surface of the phased component along -direction.
            # At the open cap station it should have strictly positive clearance.
            back=O.ray_cast((.013*d[0],y,Z+.013*d[2]),(-d[0],0.,-d[2]),.019)[0]
            if y==-.045 and O is A:continue
            if guard is None or back is None:raise ValueError(f"missing cap/pen wall at {y,a}")
            diff=sum((guard[j]-back[j])*d[j] for j in range(3))
            if not .00012<diff<.011:raise ValueError(f"cap interferes with barrel or tip {y,a,diff}")
            ins.append(float(diff))
    for dx,dz in ((0.,0.),(.003,0.),(-.003,0.),(0.,.002),(0.,-.002)):
        if Q.ray_cast((dx,-.051,Z+dz),(0.,1.,0.),.019)[0] is not None:
            raise ValueError("through collar socket closed")
    if len(F.data.vertices)<FIBERS*15*.96:
        raise ValueError("felt surface lost structural fibers")
    # Attach ray on the face itself at 119 roots picked independently of
    # exported vertex ordering and preserving direction across GLB.
    probes=[]
    for x in np.linspace(-.00315,.00315,17):
        for z in np.linspace(-.0018,.0018,7):
            p=K.ray_cast((x,-.072,Z+z),(0.,1.,0.),.015)[0]
            if p is None or abs(p.y-(TIP_Y+.53*z))>1.7e-4:
                raise ValueError("felt face shape is not broad, cut and intentionally raked")
            probes.append((p.x,p.y,p.z))
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,total,n0,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or total!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(n0))
        if len(d.get("images",[]))!=2 or any("bufferView" not in k for k in d["images"]):
            raise ValueError("baked plastic/porous felt appearances are not portable")
    return dict(format=fmt,dimensions_mm=dims.round(3).tolist(),closed_parts=len(obs),
                welded_vertices=n,geometric_section_volume_ml=round(measure,3),
                verified_cap_clear_rays=len(ins),minimum_shell_gap_mm=round(min(ins)*1e3,4),
                modeled_fiber_count=FIBERS,raked_felt_face_probes=len(probes),
                no_chemical_or_stain_performance_claim=True)

def move(o,Q):
    o.matrix_world=Q @ o.matrix_world

def fabric(contact):
    # Separate stage swatch. A single untreated stain is shown at the
    # contact locus; there is intentionally no "before/after" claim.
    x0,y0=contact.x,contact.y
    V=[];F=[];Cs=[];nx=135;ny=131
    for j,t in enumerate(np.linspace(-1.,1.,ny)):
        for i,s in enumerate(np.linspace(-1.,1.,nx)):
            x=x0+.062*s;y=y0+.062*t
            z=.0033+.0025*(min(1.,abs(s)+abs(t))**2)*sin(5*s+9*t)
            V.append((x,y,z))
            theta=np.arctan2(t,s)
            d=sqrt((s*4.2)**2+(t*5.7)**2)
            d+=.10*sin(7*theta)+.068*sin(11*theta-1.6)+.027*sin(197*s+147*t)
            m=max(0.,min(1.,(1.05-d)/.26))
            edge=max(0.,1.-abs(d-.86)/.13)*.21
            v=.022*sin(27*s+32*t)*cos(43*s-29*t)
            Cs.append((.482-.168*m-.06*edge+v,.402-.206*m-.07*edge+v,.317-.192*m-.059*edge+v,1.))
            if i<nx-1 and j<ny-1:
                a=j*nx+i;F.append((a,a+1,a+1+nx,a+nx))
    d=bpy.data.meshes.new("Demo plain weave stained swatch");d.from_pydata(V,[],F);d.update()
    o=bpy.data.objects.new(d.name,d);bpy.context.scene.collection.objects.link(o)
    attr=d.color_attributes.new(name="washspot",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",np.array(Cs,dtype=np.float32).ravel())
    m=bpy.data.materials.new("Demo untreated worn cotton");m.use_nodes=True;t=m.node_tree
    p=t.nodes["Principled BSDF"];p.inputs["Roughness"].default_value=.76;p.inputs["Sheen Weight"].default_value=.47
    c=t.nodes.new("ShaderNodeVertexColor");c.layer_name="washspot"
    t.links.new(c.outputs["Color"],p.inputs["Base Color"])
    noise=t.nodes.new("ShaderNodeTexNoise");noise.inputs["Scale"].default_value=288.
    noise.inputs["Detail"].default_value=2.3
    b=t.nodes.new("ShaderNodeBump");b.inputs["Strength"].default_value=.29;b.inputs["Distance"].default_value=.00018
    t.links.new(noise.outputs["Fac"],b.inputs["Height"]);t.links.new(b.outputs["Normal"],p.inputs["Normal"])
    d.materials.append(m)
    for f in d.polygons:f.use_smooth=True

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.107,.078,.059,1.)
    cap=next(o for k,o in obs.items() if "sheath cap" in k)
    capmin=min((cap.matrix_world @ p.co).z for p in cap.data.vertices)
    if view in ("hero","nib"):
        ground=min((o.matrix_world @ p.co).z for o in obs.values() if o!=cap for p in o.data.vertices)
        stage.location.z=ground
        Q=(Matrix.Translation((.027,.062,ground-capmin)) if view=="hero"
           else Matrix.Translation((.100,.123,0.)))
        move(cap,Q)
    else:
        Q=Matrix.Rotation(.620,4,"X")
        nib=next(o for k,o in obs.items() if "rooted nib" in k)
        contact=min((Q @ nib.matrix_world @ p.co for p in nib.data.vertices),key=lambda p:p.z)
        T=Matrix.Translation((0.,0.,.00332-contact.z))
        for o in obs.values():
            if o!=cap:move(o,T @ Q)
        move(cap,Matrix.Translation((.041,.098,-capmin)))
        fabric(T@contact)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.67
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.239,.214,.198,1.)
    bg.inputs["Strength"].default_value=.15
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.123,-.115,.153);o.data.energy=9.0;o.data.size=.165;o.data.size_y=.045
        elif o.location.y>0:
            o.location=(.102,.137,.094);o.data.energy=6.0;o.data.size=.148;o.data.size_y=.027
        else:
            o.location=(.106,-.110,.107);o.data.energy=1.5;o.data.size=.103;o.data.size_y=.073
        orient(o,(0.,-.047 if view=="nib" else -.014,.015))
    opts={
      "hero":((.138,-.185,.163),(.013,-.001,.011),.187),
      "nib":((.060,-.104,.052),(.000,-.055,.011),.037),
      "treat":((.142,-.169,.123),(.001,-.028,.034),.194),
    }
    loc,focus,scale=opts[view];cam.location=loc;orient(cam,focus)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.83)
    sc.cycles.samples=spp;sc.cycles.max_bounces=8;sc.cycles.transmission_bounces=4
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","nib","treat"),default="hero")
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
