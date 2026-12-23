"""H371 'Bramble', a lidded stoneware shaving-lather working bowl.

Original interior raised crescent courses molded into the bowl; a real
open side grip, recessed closure pilot, pale ash cap, and replaceable
looking flat foot. Not a duplicate generic serving bowl or grinding
mortar. Only dry digital geometry; no lather, skin, sealing, holding
load or manufacturing claims. Optional dry scene swatch is never exported.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H371"
BODY="continuous ribbed stoneware working bowl"
EAR="open leaf-return side thumb grip"
FOOT="grounded recessed dark quiet foot ring"
CAP="lift-off ash lid with interior counterflush face"
PULL="low flattened ash lid pull"
PILOT="recessed true circular underlid guide"
GASKET="matte dark lid landing ring"
LIP=.04068
RC=(.00810,.01465,.02110,.02760,.03410,.04055)
O={}
REFS="https://dovo.com/products/shave-ritual ; https://plisson1808.com/en/products/porcelain-shaving-bowl-with-soap-and-white-beechwood-lid ; https://www.captainschoicestore.com/all/copper/lather-bowl/standard"

def loops(P,fn,n=192,close=True):
    V=[fn(z,r,2*pi*a/n) for z,r in P for a in range(n)];F=[];U=[]
    J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            c=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for j in range(n):
                k=(j+1)%n;F.append((i*n+j,i*n+k,c))
                U.append(tuple((.5+.453*cos(2*pi*t/n),.5+.453*sin(2*pi*t/n)) for t in (j,k))+((.5,.5),))
    return V,F,U

def ang(a):return (a+pi)%(2*pi)-pi

def p0(x):
    u=max(0.,min(1.,float(x)));return u*u*(3.-2.*u)

def z_floor(r):
    return .00986+.00322*(r/.0449)**2+.00102*(r/.0449)**6

def ridger(i,a):
    b=RC[i]+.00067*sin(a+.19*i)+.00056*cos(2*a-.18*i)
    gap=ang(a-.10-(i%3-1)*.245)
    f=p0((abs(gap)-.132)/.261)
    h=(.00153+.000045*i)*f*(.948+.052*cos(2*a+i*.38))
    return b,h

def z_inner(r,a):
    return z_floor(r)+sum(h*exp(-((r-b)/.00088)**2.4) if r>=b else h*exp(-((b-r)/.00088)**2.4)
         for i in range(6) for b,h in [ridger(i,a)])

def bowl():
    A=((.00260,.0052),(.00266,.0154),(.00276,.02415),(.00301,.02973),
       (.00355,.0337),(.00461,.03698),(.00631,.03983),(.00885,.04292),(.01165,.04535),
       (.01415,.04718),(.01757,.04935),(.02168,.05127),(.02587,.05300),(.02994,.05429),
       (.03374,.05538),(.03710,.05601),(.03879,.05600),(.03983,.05564),(.04045,.05493),
       (.04065,.05409),(.04068,.05286),(.04066,.05163),(.04040,.05074),(.03993,.05014),
       (.03928,.04976),(.03761,.04934),(.03525,.04894),(.03235,.04855),(.02918,.04808),
       (.02614,.04762),(.02300,.04712),(.01991,.04670),(.01715,.04611),(.01550,.04559))
    R0=tuple(float(x) for x in np.linspace(.04490,.00190,142))
    P=A+tuple((-.009,r) for r in R0)
    def f(z,r,a):
        if z<0.:z=z_inner(r,a)
        dr=.000147*(r/.057)**2*(sin(3*a+.19)+.36*cos(7*a-.3))
        dz=.000089*sin(3*a+.32)*max(0.,(r-.0465)/.0105)
        if r<.0454:dr=0.
        return((r+dr)*cos(a),(r+dr)*sin(a),z+dz)
    V,F,U=loops(P,f,256,False)
    tags=[int(i>=20*256 and i<(len(P)-1)*256) or i>=(len(P)-1)*256+256 for i in range(len(F))]
    return V,F,U,tags

def foot():
    P=((0.,.0254),(0.,.0284),(.00013,.03003),(.00052,.03106),(.00112,.03172),
       (.00201,.03178),(.00274,.03159),(.00333,.03094),(.00385,.02916),
       (.00402,.02715),(.00381,.02493),(.00317,.02397),(.00227,.02402),(.00111,.02435))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),224)

def ear():
    P=((- .00694,(.01225,.00891)),(-.00635,(.01100,.00817)),(-.00548,(.0108,.0080)),
       (-.00387,(.01061,.00782)),(.00387,(.01060,.00783)),(.00562,(.01082,.0080)),
       (.00655,(.01112,.00822)),(.00727,(.01248,.00919)),(.00764,(.01444,.01091)),
       (.00755,(.01654,.01280)),(.00701,(.01838,.01412)),(.00601,(.01962,.01531)),
       (.00419,(.02038,.01574)),(.00219,(.02064,.01591)),(-.00211,(.02061,.01592)),
       (-.00432,(.02026,.01569)),(-.00608,(.01964,.01510)),(-.00710,(.01847,.01383)),
       (-.00768,(.01674,.01251)),(-.00777,(.01447,.01073)))
    def q(y,r,a):
        ax,bz=r;k=1.-p0((ax-.0106)/.0085);ax+=.00077*k;bz+=.00062*k;c=cos(a);d=sin(a)
        return(.06620+ax*c-.0027*d*d*(.6+.4*c),y*(.92+.12*d*d),.0235+bz*d+.0020*c)
    return loops(P,q,228)

def lid():
    P=((.04108,.0030),(.04108,.0109),(.04109,.0249),(.0411,.0375),(.04112,.04653),
       (.04114,.05186),(.04123,.05393),(.04159,.05555),(.04231,.05664),
       (.04348,.05721),(.04485,.0571),(.04638,.05656),(.04801,.05531),(.04883,.05376),
       (.04953,.05122),(.04989,.04761),(.05019,.0429),(.05034,.03683),(.05052,.02733),
       (.05067,.01885),(.050773,.01119),(.05077,.00380))
    V,F,U=loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),272,False)
    return V,F,[tuple(((V[i][0]+.058)/.116,(V[i][1]+.058)/.116) for i in f) for f in F]

def pull():
    P=((.04885,.0028),(.04885,.0060),(.04915,.00813),(.04959,.00908),
       (.05016,.00986),(.05115,.01044),(.05239,.01043),(.05361,.01025),
       (.05468,.00987),(.05571,.00932),(.05640,.00844),(.05682,.00703),
       (.05698,.00483),(.05699,.0019))
    def f(z,r,a):
        return(1.21*r*cos(a),-.00095+.72*r*sin(a),z)
    V,F,U=loops(P,f,136,False)
    return V,F,[tuple(((V[i][0]+.058)/.116,(V[i][1]+.058)/.116) for i in f) for f in F]

def pilot():
    P=((.03461,.04498),(.03547,.04440),(.03950,.04435),(.04158,.04464),
       (.04216,.0452),(.04220,.04614),(.04179,.04691),(.04098,.04722),
       (.03861,.04738),(.03606,.04710),(.03510,.04657),(.03464,.04593))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),232)

def seal():
    P=((.04037,.05178),(.04061,.05152),(.04091,.05144),(.04133,.05155),
       (.04159,.05199),(.04155,.05281),(.04138,.05314),(.04110,.05333),
       (.04080,.05330),(.04048,.05310),(.04034,.05274),(.04032,.05233))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),212)

def spec():
    return {ID+" "+n:c for n,k,c in (
        (BODY,"body",2),(EAR,"body",0),(FOOT,"foot",0),(CAP,"ash",2),(PULL,"ash",2),(PILOT,"pilot",0),(GASKET,"foot",0))}

def parts():
    for (n,g,k,c) in (
        (BODY,bowl,"body",2),(EAR,ear,"body",0),(FOOT,foot,"foot",0),(CAP,lid,"ash",2),
        (PULL,pull,"ash",2),(PILOT,pilot,"pilot",0),(GASKET,seal,"foot",0)):
        yield ID+" "+n,g(),k,c

def swatch():
    P=((.0,.005),(.0001,.0126),(.0002,.01617),(.00055,.01827),(.00118,.01938),
       (.00188,.01971),(.00344,.01978),(.00557,.01927),(.00604,.01840),
       (.00631,.01615),(.00638,.01216),(.00640,.00648))
    return loops(P,lambda z,r,a:(r*cos(a),r*sin(a),z),138,False)

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1568,dtype=np.float32)[None,:];v=np.linspace(0.,1.,722,dtype=np.float32)[:,None]
    a=.570+.025*np.sin(2*pi*(119*u+176*v))+.032*np.sin(2*pi*(242*u-166*v))+.021*np.cos(2*pi*(291*u+227*v))
    t=12.6*v+.254*np.sin(2*pi*(.275*u+.01))+.165*np.sin(2*pi*(1.41*u+.13))
    w=.36+.18*np.sin(2*pi*t)+.121*np.cos(2*pi*(2.047*t+.11))+.081*np.sin(2*pi*(47*v+.21*np.sin(2*pi*1.8*u)))+.041*np.cos(2*pi*(221*v-2.3*u))
    ash=np.stack((.491+.135*w,.331+.136*w,.180+.127*w),axis=-1)
    R=image_from_values(ID+" satin clean fired glaze",a,T/"smoke-glaze-rough.png","Non-Color")
    A=image_from_values(ID+" pale ash contrasted long grain",ash,T/"ash-lid-color.png","sRGB")
    B=image_from_values(ID+" ash pores soft oiled rough",.536-.10*w,T/"ash-lid-rough.png","Non-Color")
    for k,n,c,r,T0,col in (
        ("body","smoky eucalyptus matte exterior stoneware",(.121,.215,.176),.56,R,None),
        ("well","honey oat cream satin working glaze",(.393,.282,.175),.54,R,None),
        ("ash","close hand-finished ash lid and pull",(.542,.381,.245),.49,B,A),
        ("pilot","matte sand oxide guide underlid",(.236,.170,.115),.637,None,None),
        ("foot","deep dry dark taupe landing rings",(.075,.055,.046),.72,None,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=.245
        for im,i in ((T0,"Roughness"),(col,"Base Color")):
            if im:
                q=w.nodes.new("ShaderNodeTexImage");q.image=im;w.links.new(q.outputs["Color"],p.inputs[i])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g[:3];d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H371 continuous glaze and ash-grain UV")
    d.materials.append(O[m])
    if len(g)==4:d.materials.append(O["well"])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        if len(g)==4:p.material_index=int(g[3][j])
        for a,uv in zip(p.loop_indices,U[j]):L.data[a].uv=uv
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    f=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def get(O,k):
    p=[o for n,o in O.items() if k in n]
    if len(p)!=1:raise ValueError(f"missing or duplicate {k}")
    return p[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def pose_tree(o,dx=0.,dy=0.,dz=0.):
    d=Vector((dx,dy,dz))
    return BVHTree.FromPolygons([o.matrix_world@v.co+d for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def work_tree(z,x=0.,y=0.):
    V,F,_=swatch()
    return BVHTree.FromPolygons([(a+x,b+y,c+z) for a,b,c in V],F)

def assess(M,cap_at,pilot_at,pull_at,work_at):
    B=get(M,BODY);E=get(M,EAR);F=get(M,FOOT)
    C=get(M,CAP);G=get(M,GASKET);K=get(M,PILOT);L=get(M,PULL)
    for a,b,k in ((B,F,"foot contact"),(B,E,"true hollow ear attachment"),(G,B,"soft rim seating"),
                  (C,G,"landing seated under cap"),(C,K,"pilot cap seat"),(C,L,"lift grip")):
        if not a.overlap(b):raise ValueError(k)
    if C.overlap(B) or K.overlap(B) or L.overlap(B):raise ValueError("dry cap or guide embedded inside hard bowl")
    guide=[]
    for z in np.linspace(.0358,.0389,8):
        for a in np.linspace(0.,2*pi,40,endpoint=False):
            v=np.asarray([cos(a),sin(a),0.])
            p=B.ray_cast((0.,0.,z),v,.068)[0]
            q=K.ray_cast((.060*v[0],.060*v[1],z),-v,.025)[0]
            if p is None or q is None:raise ValueError("actual lid guide/bowl mouth witness absent")
            d=(np.linalg.norm(p[:2])-np.linalg.norm(q[:2]))*1e3
            if not .94<d<2.95:raise ValueError(f"guide clearance not modeled {a,z,d}")
            guide.append(float(d))
    place=0
    for z in (0.,.0008,.002,.004,.006,.009,.014,.023,.037):
        for x,y in ((0.,0.),) if z<.023 else ((0.,0.),(-.009,.013),(-.029,.028),(-.053,.041)):
            if any(B.overlap(g(x,y,z)) or E.overlap(g(x,y,z)) for g in (cap_at,pilot_at,pull_at)):
                raise ValueError(f"bowl obstructs real lid departure {x,y,z}")
            place+=1
    H=[];D=[];gap=[];solid=0
    for i in range(6):
        hh=[];dg=[]
        for a in np.linspace(0.,2*pi,54,endpoint=False):
            rr,h=ridger(i,a);c=cos(a);s=sin(a)
            vs=[]
            for r in (rr-.00248,rr,rr+.00247):
                p=B.ray_cast((r*c,r*s,.034),(0.,0.,-1.),.032)[0]
                if p is None or not .0090<p[2]<.0186:raise ValueError("soap-working surface missing or false high course")
                vs.append(p[2])
            d=(vs[1]-.5*(vs[0]+vs[2]))*1e3
            if h>.0012:
                if not .97<d<1.91:raise ValueError(f"painted or flattened working rib {i,a,d,h}")
                hh.append(float(d))
            elif h<.00014:
                if abs(d)>.35:raise ValueError(f"rib doesn't taper through design pause {i,a,d}")
                dg.append(float(d))
            solid+=3
        if len(hh)<39 or len(dg)<2:raise ValueError(f"not enough actual graduated crest/low-transition measurements: {i}")
        H.append(float(min(hh)));D.append(float(max(hh)));gap.extend(dg)
    g0=0
    for x in np.linspace(.0601,.0735,12):
        for z in np.linspace(.0194,.0276,9):
            if any(t.ray_cast((x,-.014,z),(0.,1.,0.),.028)[0] is not None for t in (E,B)):
                raise ValueError(f"false open hand grip {x,z}")
            g0+=1
    w=0
    for z,x,y in ((.0155,0.,0.),(.018,.006,0.),(.019,-.009,.003),(.020,.0,.014),
                  (.021,-.0025,-.014),(.023,.019,.0),(.024,-.018,.003),(.027,.0,.021),(.031,.0,-.022),(.043,.0,.0)):
        if B.overlap(work_at(z,x,y)):raise ValueError(f"rigid soap/brush-size gauge can't span the working bowl {z,x,y}")
        w+=1
    return {"working_interior_solid_rays":solid,"continuous_crescent_courses":6,"rib_height_by_course_min_mm":H,
            "rib_height_by_course_max_mm":D,"known_unraised_rib_pause_samples":len(gap),
            "inward_lid_pilot_clearance_samples":len(guide),"lid_pilot_guide_gap_mm":[min(guide),max(guide)],
            "open_lid_clearance_path_positions":place,"actual_open_ear_aperture_rays":g0,"dry_nominal_working_gauge_positions":w}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid closed working vessel or lid component {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)))
    dm=np.ptp(A,axis=0)*1e3
    if not (142.<dm[0]<147.7 and 112.5<dm[1]<115.8 and 55.8<dm[2]<58.3):
        raise ValueError(f"unexpected lidded working bowl bounds {dm}")
    q=assess({n:tree(o) for n,o in OB.items()},
             lambda x,y,z:pose_tree(get(OB,CAP),x,y,z),
             lambda x,y,z:pose_tree(get(OB,PILOT),x,y,z),
             lambda x,y,z:pose_tree(get(OB,PULL),x,y,z),work_tree)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent vessel parts or portable finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"closed_lidded_bowl_bounds_mm":np.round(dm,6).tolist(),
            **q,"scope":"dry digital geometry only; no real shaving, warm-water system, lather performance, skin, load or sealing testing"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Independent lidded stoneware shaving-lather bowl with physical raised crescent courses, real palm/thumb aperture and dry lid pilot. No lather/safety claim."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def stage(OB,view):
    if view in ("ribs","open"):
        for n in (CAP,PULL,PILOT,GASKET):
            o=get(OB,n)
            o.location.x=-.235 if view=="ribs" else -.132
            o.location.y=.058 if view=="ribs" else .035
            o.location.z=-.03455
    if view=="open":
        k=bpy.data.materials.new("H371 temporary cream-toned dry witness swatch");k.use_nodes=True
        k.diffuse_color=(.510,.371,.244,1.)
        w=k.node_tree.nodes["Principled BSDF"];w.inputs["Base Color"].default_value=k.diffuse_color
        w.inputs["Roughness"].default_value=.817;w.inputs["Specular IOR Level"].default_value=.177
        O["dry"]=k
        a=model("H371 studio only round dry swatch",swatch(),"dry",2);a.location.x=-.073;a.location.y=-.063

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    stage(OB,view)
    floor.location.z=-.00018
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.082,.057,.042,1.);p.inputs["Roughness"].default_value=.905
    p.inputs["Specular IOR Level"].default_value=.164
    V={"hero":((.127,-.163,.146),(.013,-.001,.028),.195,.79,-1.71,.115),
       "ribs":((.028,-.061,.239),(.001,-.002,.021),.132,.87,-1.59,.076),
       "open":((.114,-.231,.205),(-.057,.012,.022),.306,.76,-1.66,.128),
       "grip":((.111,-.118,.059),(.060,.000,.022),.080,.86,-1.52,.067)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.168;k.inputs["Color"].default_value=(.259,.218,.172,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.08,-.62,.90) if view!="ribs" else (-1.08,-.57,.43)
            l.data.energy=1280*side;l.data.size=.91*s0;l.data.size_y=.41*s0;l.data.color=(1.,.891,.799)
        elif l.location.y>0:
            o=(.72,.88,.92);l.data.energy=910*side;l.data.size=.83*s0;l.data.size_y=.42*s0;l.data.color=(.870,.936,1.)
        else:
            o=(1.19,-.93,.43);l.data.energy=406*side;l.data.size=.96*s0;l.data.size_y=.37*s0;l.data.color=(1.,.937,.861)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","ribs","open","grip"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    q=a.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
