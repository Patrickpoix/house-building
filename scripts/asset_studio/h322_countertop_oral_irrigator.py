"""H322 countertop oral irrigator with lift-off reservoir and replaceable tips.

-- build r01 --project <actual local project>
-- render r01 --project <project> --format blend --view hero
-- render r01 --project <project> --format blend --view tip
-- render r01 --project <project> --format glb --view refill

A display model only. No claimed pressure, water delivery, mode operation,
electrical, hygienic, safety, dental or compatibility performance.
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

ID="H322"
TX,TY=-.029,.009
HX,HY=.063,.001
SX,SY=.063,.039
NP=112
M={}

def rr(a,b,r):
    return [(x+r*cos(t),y+r*sin(t)) for i,(x,y) in enumerate(
             ((a-r,b-r),(-a+r,b-r),(-a+r,-b+r),(a-r,-b+r)))
             for j in range(28) for t in ((i+j/27)*pi/2,)]

def loft(rings,closed=False):
    n=len(rings[0]);v=sum(rings,[]);f=[]
    for i in range(len(rings) if closed else len(rings)-1):
        a=i*n;b=((i+1)%len(rings))*n
        for j in range(n):
            k=(j+1)%n;f.append((a+j,a+k,b+k,b+j))
    if not closed:
        f.extend((tuple(reversed(range(n))),tuple(len(v)-n+j for j in range(n))))
    return v,f

def mold(sec,x=0.,y=0.,closed=False):
    return loft([[(x+u,y+v,Z) for u,v in rr(a,b,r)] for a,b,r,Z in sec],closed)

def circ(sec,x,y,cap=False,n=NP,wave=0.,axis="z"):
    def p(a,r,q):
        r+=wave*(.5+.5*cos(24*q))**2
        if axis=="z":return x+r*cos(q),y+r*sin(q),a
        return x+r*cos(q),a,y+r*sin(q)
    return loft([[p(a,r,2*pi*j/n) for j in range(n)] for a,r in sec],not cap)

def box(x,y,z,a,b,h,r,axis="z"):
    k=min(.19*h,.37*r)
    sec=((a/2-k,b/2-k,r-k,z-h/2),(a/2,b/2,r,z-h/2+k),
         (a/2,b/2,r,z+h/2-k),(a/2-k,b/2-k,r-k,z+h/2))
    if axis=="z":return mold(sec,x,y)
    g,f=mold(((A,B,R,h0-z+y) for A,B,R,h0 in sec),x,z)
    return [(X,Z,Y) for X,Y,Z in g],f

def cast_base():
    sec=[(.081,.053,.021,.009),(.088,.060,.026,.0108),
       (.091,.062,.028,.016),(.092,.063,.029,.023),(.0915,.0625,.028,.034),
       (.090,.061,.027,.044),(.085,.057,.026,.050),
       (.081,.054,.024,.0502),(.081,.052,.024,.046),(.085,.056,.025,.038),
       (.085,.057,.026,.022),(.083,.055,.024,.014)]
    return mold(sec,closed=True)

def deck():
    sec=[(.084,.055,.023,.0451),(.086,.058,.025,.0472),
         (.0855,.058,.024,.0500),(.083,.056,.024,.052),
         (.0806,.0535,.024,.05235)]
    R=[[(u,v,z) for u,v in rr(a,b,r)] for a,b,r,z in sec]
    for radius,z in ((.0118,.05235),(.0106,.0511),(.0103,.046),(.0113,.0451)):
        R.append([(TX+radius*cos(a),TY+radius*sin(a),z) for j in range(NP) for a in (2*pi*j/NP,)])
    return loft(R,True)

def tank():
    rings=[]
    def ring(a,b,r,z):
        return [(TX+u,TY+v,z) for u,v in rr(a,b,r)]
    def center(r,z):
        return [(TX+r*cos(a),TY+r*sin(a),z) for j in range(NP) for a in (2*pi*j/NP,)]
    rings.extend(center(r,z) for r,z in ((.0091,.0504),(.0103,.0519),(.0107,.0552)))
    rings.extend(ring(a,b,r,z) for a,b,r,z in (
        (.032,.027,.010,.0553),(.041,.034,.014,.0581),(.047,.038,.015,.0635),
        (.051,.041,.017,.070),(.0524,.0421,.017,.082),(.0527,.0432,.017,.113),
        (.052,.0426,.017,.145),(.0517,.0419,.0165,.1594),(.0523,.0425,.0165,.1632),
        (.0518,.0417,.0163,.1654),(.0494,.0392,.0154,.1654),(.0488,.0395,.0153,.1621),
        (.0489,.0391,.0152,.156),(.0492,.0402,.015,.143),(.0493,.0404,.0151,.114),
        (.0490,.0394,.015,.083),(.0478,.0383,.015,.076),(.0448,.0355,.014,.071),
        (.038,.031,.013,.0644),(.027,.023,.010,.0608)))
    rings.extend(center(r,z) for r,z in ((.0098,.0603),(.0064,.0593),(.0057,.052),(.0063,.0504)))
    return loft(rings,True)

def lid():
    return mold(((.041,.031,.014,.172),(.0484,.0379,.015,.1717),
      (.0524,.0422,.0164,.1701),(.0532,.0431,.0172,.1677),(.0528,.0425,.0168,.1653),
      (.0503,.0401,.0152,.1653),(.0500,.0398,.0152,.1664),(.0430,.0325,.014,.1682)),TX,TY)

def grip():
    return circ(((.0520,.0079),(.0535,.0100),(.0615,.0111),(.070,.0133),
       (.086,.0142),(.112,.0140),(.129,.01295),(.142,.0106),(.153,.0093),
       (.157,.0085),(.157,.00442),(.146,.00442),(.135,.00452),
       (.090,.0046),(.063,.0043),(.0520,.00375)),HX,HY)

def nozzle_axis(spare=False):
    X,Y,z=(SX,SY,.052) if spare else (HX,HY,.147)
    rr=.0154 if spare else .0244
    u=.0164 if spare else .025
    ah=(.72 if spare else 1.13)
    seq=[(X,Y,z,0.,.00380,.00125),(X,Y,z+.0023,0.,.00382,.00125),
         (X,Y,z+.0076,0.,.00382,.00116),(X,Y,z+.011,0.,.0046,.00109),
         (X,Y,z+.0136,0.,.00395,.00107),(X,Y,z+u,0.,.0029,.00103)]
    for a in np.linspace(0.,ah,51)[1:]:
        f=a/ah
        seq.append((X,Y-rr*(1-cos(a)),z+u+rr*sin(a),a,.0029-.00134*f,.00103-.00039*f))
    for off in (.00075,.0016):
        X,Y,Z,a,A,B=seq[-1]
        seq.append((X,Y-off*sin(a),Z+off*cos(a),a,.00153,.00064))
    return seq

def nozzle(spare=False):
    seq=nozzle_axis(spare);P=[]
    for inner in (False,True):
        for x,y,z,a,A,B in (list(reversed(seq)) if inner else seq):
            r=B if inner else A
            P.append([(x+r*cos(t),y+r*cos(a)*sin(t),z+r*sin(a)*sin(t))
                      for j in range(80) for t in (j*2*pi/80,)])
    return loft(P,True)

def smooth(P,sub=20):
    k=np.asarray(P,dtype=float);k=np.concatenate((k[:1],k,k[-1:]),axis=0)
    out=[]
    for a,b,c,d in zip(k,k[1:],k[2:],k[3:]):
        for t in np.linspace(0.,1.,sub,endpoint=False):
            out.append(tuple(.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)))
    out.append(tuple(k[-1]));return out

def hose_path():
    coil=[]
    for t in np.linspace(0.,1.,297):
        a=pi+2*pi*3.5*t
        coil.append((.094+.030*t,-.043+.015*cos(a),.028+.013*sin(a)))
    # Exact cubic tangent match at the start of the helix; an ordinary
    # fit splined here would point up into the first descending turn.
    a,b,c,d=(np.array(q) for q in ((.087,-.043,.037),(.0886,-.0495,.037),
             (.09342,-.058,.03355),coil[0]))
    A=[tuple((1-u)**3*a+3*(1-u)**2*u*b+3*(1-u)*u*u*c+u**3*d)
       for u in np.linspace(0.,1.,61)]
    B=smooth((coil[-1],(.127,-.025,.032),(.127,-.012,.043),(.116,-.002,.048),
            (.100,.000,.048),(.085,.000,.049),(.073,.001,.051),(HX,HY,.052)))
    return A[:-1]+coil+B[1:]

def hose():
    P=np.array(hose_path());n=28;outer=[];inner=[]
    for i,p in enumerate(P):
        d=P[min(i+1,len(P)-1)]-P[max(i-1,0)];d/=np.linalg.norm(d)
        e=np.array((0.,0.,1.))-d*d[2]
        if np.linalg.norm(e)<.04:e=np.array((1.,0.,0.))-d*d[0]
        e/=np.linalg.norm(e);f=np.cross(d,e)
        T=[e*cos(a)+f*sin(a) for j in range(n) for a in (2*pi*j/n,)]
        outer.append([tuple(p+.00234*u) for u in T]);inner.append([tuple(p+.00113*u) for u in T])
    return loft(outer+inner[::-1],True)

def parts():
    o=[
      ("H322 warm biscuit soft-corner base shell",cast_base(),"body"),
      ("H322 lower grounding shell",mold(((.080,.052,.023,.0038),
                  (.085,.058,.025,.0053),(.086,.058,.025,.009),(.083,.056,.025,.012))),"dark"),
      ("H322 true central reservoir receiving deck",deck(),"body"),
      ("H322 tea frost removable reservoir chamber",tank(),"glass"),
      ("H322 sage cap for lift-off reservoir",lid(),"sage"),
      ("H322 molded lid finger lift",box(TX,-.009,.17245,.028,.012,.0027,.0043),"sage"),
      ("H322 low-profile tank seat gasket",circ(((.0508,.01005),(.0508,.013),
                (.0525,.0135),(.0545,.0130),(.0545,.01018)),TX,TY),"dark"),
      ("H322 shallow control inlay",box(.031,-.056,.032,.067,.022,.009,.007,"y"),"sage"),
      ("H322 etched warm alloy dial bezel",circ(((-.059,.0124),(-.059,.018),
                (-.062,.0188),(-.064,.0173),(-.064,.0127)),.022,.030,axis="y"),"metal"),
      ("H322 ribbed oval pressure dimple dial",circ(((-.0695,.013),(-.0675,.015),
                 (-.063,.0154),(-.060,.0148)),.022,.030,cap=True,wave=.00037,axis="y"),"sage"),
      ("H322 pointer trace relief",box(.021,-.069,.037,.0017,.010,.0018,.00048,"y"),"deck"),
      ("H322 low-profile mode switch",box(.055,-.0605,.032,.015,.0095,.004,.004,"y"),"dark"),
      ("H322 unlit pearl status inset",circ(((-.0591,.0021),(-.061,.0029),(-.0622,.0021)),
                 .064,.034,cap=True,axis="y",n=48),"deck"),
      ("H322 handle cradle open halo",circ(((.051,.0100),(.051,.0198),(.055,.0203),
                (.059,.0193),(.060,.0162),(.059,.0106)),HX,HY),"metal"),
      ("H322 spare tip dock pass-through",circ(((.051,.0044),(.051,.0128),(.055,.0129),
                (.058,.0121),(.062,.0102),(.062,.0044)),SX,SY),"sage"),
      ("H322 detachable ergonomic nozzle grip",grip(),"sage"),
      ("H322 separate tactile grip thumb slider",box(.062,-.013,.104,.0116,.030,.0046,.0032,"y"),"dark"),
      ("H322 grip top nozzle collet",circ(((.153,.00446),(.153,.0090),(.155,.00966),
                 (.1572,.00950),(.1582,.0087),(.1582,.00446)),HX,HY),"metal"),
      ("H322 mounted true-bore curved nozzle",nozzle(False),"tip"),
      ("H322 spare true-bore short nozzle",nozzle(True),"tip"),
      ("H322 warm sage ID collar on mounted tip",circ(((.158,.00382),(.158,.0056),(.160,.0058),
                 (.162,.0051),(.162,.00383)),HX,HY),"dark"),
      ("H322 spare apricot ID collar",circ(((.061,.00382),(.061,.0055),(.063,.0057),
                 (.0655,.0048),(.0655,.00382)),SX,SY),"clay"),
      ("H322 exposed coiled saline-neutral hose",hose(),"wire"),
      ("H322 rounded terminal port shell",box(.084,-.043,.029,.012,.017,.019,.005),"sage"),
      ("H322 handle lower molded swivel ferrule",circ(((.0507,.00234),(.0507,.0071),
                    (.053,.0080),(.055,.0070),(.055,.00234)),HX,HY),"metal"),
    ]
    for ix in (-1,1):
        for iy in (-1,1):
            o.append((f"H322 quiet grip foot {ix:+d} {iy:+d}",box(.068*ix,.041*iy,.0023,.026,.021,.0046,.006),"dark"))
    for j in range(9):
        t=(.20+j*.191)*pi;X=.022+.0230*cos(t);Z=.030+.0230*sin(t)
        if Z<.043:
            o.append((f"H322 dial approach microindex {j+1:02}",box(X,-.061,Z,.00115,.0020,.0009,.00042,"y"),"deck"))
    for j,(z,b) in enumerate(((.088,.04231),(.106,.04295),(.124,.04299),(.142,.04266),(.154,.04217))):
        o.append((f"H322 raised unnumbered reservoir witness {j+1:02}",box(-.046,TY-b-.00013,z,
                   .012 if j in (0,4) else .0075,.0011,.00094,.00033,"y"),"deck"))
    return o

def materials(out):
    for k,name,col,r,m in (
        ("body","H322 biscuit prep molded body",(.582,.491,.390),.49,.06),
        ("deck","H322 pale ash graphics",(.728,.629,.477),.55,.03),
        ("sage","H322 eucalyptus soft-touch elements",(.164,.237,.194),.50,.08),
        ("dark","H322 smoked fern elastomer",(.084,.109,.081),.66,.06),
        ("glass","H322 tea frost optical water reservoir",(.710,.577,.395),.132,0.),
        ("tip","H322 pale translucent nozzle polymer",(.674,.675,.524),.33,0.),
        ("metal","H322 satin champagne trim",(.404,.320,.211),.39,.67),
        ("wire","H322 marble sage flexible coil",(.305,.359,.261),.58,0.),
        ("clay","H322 muted russet identity band",(.470,.239,.155),.59,.02)):
        mat=bpy.data.materials.new(name);mat.diffuse_color=(*col,1.);mat.use_nodes=True
        BS=mat.node_tree.nodes["Principled BSDF"]
        BS.inputs["Base Color"].default_value=mat.diffuse_color
        BS.inputs["Roughness"].default_value=r;BS.inputs["Metallic"].default_value=m
        BS.inputs["Specular IOR Level"].default_value=.34
        if k=="glass":
            BS.inputs["IOR"].default_value=1.45;BS.inputs["Transmission Weight"].default_value=.88
        elif k=="tip":
            BS.inputs["IOR"].default_value=1.44;BS.inputs["Transmission Weight"].default_value=.32
        M[k]=mat
    tex=out/"textures";tex.mkdir()
    U=np.linspace(0.,1.,2048,dtype=np.float32)[None,:];V=U.T
    shell=.490+.024*np.sin(2*pi*(313*U+441*V))*np.sin(2*pi*(351*U-109*V))+.017*np.sin(2*pi*(599*U+190*V))
    grip=.50+.036*np.cos(2*pi*(421*U+120*V))*np.sin(2*pi*(219*U-482*V))
    for k,n,field in (("body","H322 flour mold roughness",shell),("sage","H322 handle overmold roughness",grip)):
        im=image_from_values(n,field,tex/(k+".png"),"Non-Color")
        nt=M[k].node_tree;t=nt.nodes.new("ShaderNodeTexImage");t.image=im
        nt.links.new(t.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,k):
    v,f=g;me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(me);bm.free();me.update();me.materials.append(M[k])
    uv=me.uv_layers.new(name="Stable product UV")
    for p in me.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=me.vertices[me.loops[j].vertex_index].co
            uv.data[j].uv=(.5+x/.27+.38*y*p.normal.x,.15+z/.24+.53*y*p.normal.z)
    o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1.
    materials(out);o=[mesh(*g) for g in parts()]
    o[0]["reference"]="Waterpik Ultra Plus and Panasonic EW1613 official product and component layout: countertop reservoir, handle, coiled hose and swap tips. Original warm tea-frost squat base and offset halo dock."
    o[0]["scope"]="Display only; no medical, pressure, fluid, safety, compatibility or real electrical functions."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=o[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        a=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(a,indent=2)+"\n",encoding="utf8")
        print("H322 "+fmt+" "+json.dumps(a),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    d={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(d)!=39:raise ValueError(f"unexpected component count {len(d)}")
    return sc,d

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in o.data.vertices],
                               [tuple(p.vertices) for p in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);npv=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
        v=bm.calc_volume(signed=True)
        if not o.data.uv_layers.active or v<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError(f"unacceptable physical part {n}, volume {v}")
        npv+=len(bm.verts);bm.free()
    allv=np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices])
    dim=np.ptp(allv,axis=0)*1e3
    if not (218<dim[0]<227 and 127<dim[1]<135 and 194<dim[2]<199):
        raise ValueError(f"assembled dimensions {dim}")
    find=lambda s:next(o for k,o in obs.items() if s in k)
    C=tree(find("reservoir chamber"));D=tree(find("receiving deck"));L=tree(find("cap for lift"))
    zs=np.linspace(.073,.160,25);area=[];wat=[]
    for z in zs:
        d=[]
        for a in np.linspace(0.,2*pi,80,endpoint=False):
            p,_,_,r=C.ray_cast((TX,TY,float(z)),(cos(a),sin(a),0.),.100)
            if p is None or not .035<r<.064:raise ValueError(f"invalid hollow walls {z,a,r}")
            d.append(r)
        area.append(.5*sin(2*pi/len(d))*sum(a*b for a,b in zip(d,d[1:]+d[:1])))
    ml=float(np.sum(np.diff(zs)*(np.array(area[:-1])+area[1:])*.5)*1e6)
    if not 600<ml<690:raise ValueError(f"wrong modeled internal shelf section {ml}")
    for dx,dy in ((0.,0.),(.004,0.),(-.004,0.),(0.,.004),(0.,-.004)):
        origin=(TX+dx,TY+dy,.043)
        for a in (C,D):
            if a.ray_cast(origin,(0,0,1),.024)[0] is not None:raise ValueError("visible bottom tank or deck choke")
        wat.append(origin)
    for dx,dy in ((0.,0.),(.025,0.),(-.025,0.),(0.,.023),(0.,-.023)):
        if C.ray_cast((TX+dx,TY+dy,.170),(0.,0.,-1.),.022)[0] is not None:
            raise ValueError("top cavity appears closed without separate lid")
        if L.ray_cast((TX+dx,TY+dy,.173),(0.,0.,-1.),.023)[0] is None:
            raise ValueError("actual detachable lid incomplete")
    tip_count=0;tips_seat=[];tip_gap=[]
    for is_spare,name,seat in ((False,"current","top nozzle collet"),(True,"spare","spare tip dock")):
        thing=find(("mounted" if not is_spare else "spare")+" true-bore");E=tree(thing);K=tree(find(seat))
        for x,y,z,a,A,B in nozzle_axis(is_spare)[7:-2:7]:
            for ph in (0.,pi/2,pi,3*pi/2):
                d=(cos(ph),cos(a)*sin(ph),sin(a)*sin(ph))
                p,_,_,r=E.ray_cast((x,y,z),d,.007)
                if p is None or abs(r-B)>9.e-5:raise ValueError(f"true tiny bore invalid {name,z,a,r}")
                tip_count+=1
        x,y,z,a,A,B=nozzle_axis(is_spare)[-1]
        inward=(0.,sin(a),-cos(a))
        for dx in (-.00035,0.,.00035):
            origin=(x+dx,y-inward[1]*.002,z-inward[2]*.002)
            if E.ray_cast(origin,inward,.0034)[0] is not None:raise ValueError("tip mouth covered")
        X,Y,Z,*_=nozzle_axis(is_spare)[0]
        z0=Z+(.0028 if is_spare else .0072)
        for dx,dy in ((0.,0.),(.0031,0.),(-.0031,0.),(0.,.0031),(0.,-.0031)):
            p=(X+dx,Y+dy,z0)
            if K.ray_cast(p,(0.,0.,1.),.008)[0] is not None:raise ValueError("interchangeable shank seat blocked")
            tips_seat.append(p)
        for d in ((1.,0.,0.),(0.,1.,0.),(-1.,0.,0.),(0.,-1.,0.)):
            p,_,_,r=K.ray_cast((X,Y,z0),d,.013)
            if p is None or not .00040<r-.00382<.00080:raise ValueError("incorrect radial shank seat clearance")
            tip_gap.append(r-.00382)
    R=tree(find("coiled saline"))
    coil_probes=0
    pts=np.array(hose_path())
    for i in (28,63,101,122,149,182,214,256,277,318):
        d=pts[i+1]-pts[i-1];d/=np.linalg.norm(d)
        u=np.cross(d,(0.,0.,1.));u/=np.linalg.norm(u)
        for s in (-1,1):
            p,_,_,r=R.ray_cast(pts[i],tuple(u*s),.0045)
            if p is None or not .00106<r<.00119:raise ValueError(f"hose geometry missing its internal void {i,r}")
            coil_probes+=1
    feet=0
    for ix in (-1,1):
        for iy in (-1,1):
            O=tree(find(f"grip foot {ix:+d} {iy:+d}"))
            p=O.ray_cast((.068*ix,.041*iy,-.005),(0.,0.,1.),.010)[0]
            if p is None or abs(p.z)>2.e-5:raise ValueError("base foot fails contact")
            feet+=1
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            magic,ver,len0,n,kind=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or len0!=p.stat().st_size:raise ValueError("bad GLB")
            g=json.loads(f.read(n))
        t=next(m for m in g["materials"] if "tea frost" in m["name"])
        if t.get("extensions",{}).get("KHR_materials_transmission",{}).get("transmissionFactor",0)<.85 or len(g.get("images",[]))!=2 or any("bufferView" not in i for i in g["images"]):
            raise ValueError("portable tank optical material or maps absent")
    return dict(format=fmt,dimensions_mm=dim.round(3).tolist(),closed_parts=len(obs),welded_vertices=npv,
                modeled_reservoir_section_ml=round(ml,3),tank_inner_wall_rays=len(zs)*80,
                reservoir_and_deck_inlet_rays=len(wat)*2,removable_lid_comparison_rays=10,
                two_interchangeable_nozzle_inner_bore_probes=tip_count,two_shank_seat_probes=len(tips_seat),
                measured_shank_radial_clearance_mm=round(min(tip_gap)*1e3,4),
                hose_inner_surface_probes=coil_probes,physical_floor_feet=feet,
                no_flow_care_electrical_safety_claim=True)

def stage_object(o,Q):o.matrix_world=Q @ o.matrix_world

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    stage.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.132,.101,.073,1.)
    if view=="refill":
        A=Matrix.Translation((-.113,-.002,-.0504))
        B=Matrix.Translation((-.101,.093,-.1653))@Matrix.Rotation(-.09,4,"Z")
        for n,o in obs.items():
            if any(k in n for k in ("reservoir chamber","reservoir witness")):stage_object(o,A)
            elif any(k in n for k in ("cap for lift","lid finger lift")):stage_object(o,B)
        # The hero handle stays seated. Only the short spare is lifted and
        # displayed clear of its socket; no running appliance is depicted.
        moved=[o for n,o in obs.items() if "spare true-bore" in n or "spare apricot" in n]
        p=Matrix.Translation((SX,SY,.054))
        Q=Matrix.Translation((.127,-.019,0.))@p@Matrix.Rotation(pi/2.28,4,"X")@p.inverted()
        bottom=min((Q @ o.matrix_world @ v.co).z for o in moved for v in o.data.vertices)
        for o in moved:stage_object(o,Matrix.Translation((0.,0.,-bottom))@Q)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.28
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.236,.216,.197,1.)
    bg.inputs["Strength"].default_value=.18
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.225,-.196,.306);o.data.energy=22.5;o.data.size=.219;o.data.size_y=.103
        elif o.location.y>0:
            o.location=(.231,.168,.255);o.data.energy=16.0;o.data.size=.246;o.data.size_y=.067
        else:
            o.location=(.209,-.188,.153);o.data.energy=3.8;o.data.size=.165;o.data.size_y=.133
        orient(o,(.004,-.010,.100))
    shots={
      "hero":((.253,-.387,.294),(.014,-.007,.106),.314),
      "tip":((.194,-.208,.235),(.049,.009,.140),.184),
      "refill":((.201,-.358,.264),(-.018,.011,.103),.413),
    }
    loc,goal,scale=shots[view];cam.location=loc;orient(cam,goal)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=int(px*.85)
    sc.cycles.samples=spp;sc.cycles.max_bounces=10;sc.cycles.transmission_bounces=6
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","tip","refill"),default="hero")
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
