"""H336 original asymmetric full-size freestanding architectural soaking tub.
Primary visual references: LUSSO Picasso Clay and Kallista Classic freestanding
baths (matte solid-surface product language, rim, plinth, overflow concept).
Actual hollow basin, fixed open waste, pierced overflow liner backed by a cavity,
and freestanding pedestal. No stopper, hair filter, overflow cover, water proof,
installation safety, loads, volume estimates, or drainage guarantee.
"""
from math import cos,pi,sin
from pathlib import Path
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H336"
N=192
DX,DY=.0132,-.250
LIPCOL=37
NCELL=6
M={}
WATER=.422
# width, length, centroid, foot datum, headrest crest
BOWL=((.240,.531,-.024,.1595,.0075),(.249,.554,-.021,.1695,.0085),
    (.263,.577,-.011,.190,.0100),(.278,.605,.002,.225,.0120),
    (.293,.632,.018,.270,.0150),(.309,.658,.023,.322,.0180),
    (.323,.681,.027,.377,.0220),(.338,.708,.030,.433,.0240),
    (.352,.730,.033,.475,.0270),(.358,.742,.032,.491,.0300),
    (.361,.746,.032,.501,.0310),(.364,.750,.032,.514,.0330),
    (.369,.759,.028,.531,.0410),(.375,.768,.024,.549,.0630),
    (.381,.782,.018,.568,.0870),(.386,.793,.014,.585,.1040))
RIM=((.391,.799,.014,.594,.106),(.400,.809,.014,.598,.106),
     (.410,.822,.014,.598,.106),(.415,.830,.014,.594,.106),
     (.416,.833,.014,.587,.106),(.415,.832,.014,.579,.106),
     (.414,.831,.014,.5669,.106),(.409,.824,.014,.5669,.106),
     (.402,.814,.014,.568,.105))

def pwr(x,n):
    return np.sign(x)*abs(x)**n

def section(t,w,a,c,z,h):
    head=((1.+cos(t))/2.)**3.36
    x=w*pwr(sin(t),.83)*(1.+.052*cos(t)-.022*cos(2*t))
    y=c+a*pwr(cos(t),.72)+.0027*cos(2*t)*sin(t)**2
    return x,y,z+h*head+.0021*sin(t)**2*(.67+.33*cos(2*t))

def profiles(spec):
    return [section(t,*spec) for j in range(N) for t in (2*pi*j/N,)]

def circle(r,z):
    return [(DX+r*cos(t),DY+r*sin(t),z) for j in range(N) for t in (pi/2-2*pi*j/N,)]

def ring(R,closed=False):
    d=len(R[0]);k=len(R);v=[tuple(p) for r in R for p in r]
    f=[(i*d+j,i*d+(j+1)%d,((i+1)%k)*d+(j+1)%d,((i+1)%k)*d+j)
           for i in range(k if closed else k-1) for j in range(d)]
    if not closed:f.extend((tuple(reversed(range(d))),tuple(range((k-1)*d,k*d))))
    return v,f

def floor_profiles():
    I=[circle(.0268,.1298),circle(.0301,.13311),circle(.0352,.13545),
       circle(.0426,.13691)]
    A=np.array(I[-1]);B=np.array(profiles(BOWL[0]))
    for u in (.10,.23,.38,.52,.68,.84,.935):
        X=A*(1.-u)+B*u
        X[:,2]=A[:,2]*(1.-u**1.22)+B[:,2]*u**1.22
        I.append([tuple(q) for q in X])
    return I

def liner_grid():
    F=floor_profiles()
    I=F+[profiles(s) for s in BOWL]
    # Cabinet-facing, continuous exterior of liner hides behind the separate skirt.
    E=[]
    for i,R in enumerate(F):
        u=max(0,(i-3)/(len(F)-4))
        E.append([(DX+(x-DX)*(1.0+.043*u),DY+(y-DY)*(1.+.031*u),
                   z-.0249-.0052*u) for x,y,z in R])
    for i,(w,a,d,z,h) in enumerate(BOWL):
        r=.0109+.0044*i/(len(BOWL)-1)
        h0=h-.0007
        down=.0210 if i<8 else .0048
        E.append(profiles((w+r,a+r*.85,d,z-down,h0)))
    A=I+[profiles(s) for s in RIM]+E[::-1]
    idx=len(F)+10
    reserved={(i,j) for i in (idx,) for j in range(LIPCOL,LIPCOL+NCELL)}
    return A,idx,reserved

def liner():
    R,K,I=liner_grid();T=len(R)
    V=[tuple(p) for row in R for p in row]
    F=[];E=lambda i:T-1-i
    cut=I|{(E(i+1),j) for i,j in I}
    for i in range(T):
        k=(i+1)%T
        for j in range(N):
            if (i,j) in cut:continue
            l=(j+1)%N
            F.append((i*N+j,i*N+l,k*N+l,k*N+j))
    for i,j in I:
        k=(j+1)%N
        q=((i,j),(i,k),(i+1,k),(i+1,j))
        for P,A,B in zip(((i-1,j),(i,k),(i+1,j),(i,(j-1)%N)),q,q[1:]+q[:1]):
            if P in I:continue
            a,b=A[0]*N+A[1],B[0]*N+B[1]
            c,d=E(B[0])*N+B[1],E(A[0])*N+A[1]
            F.append((a,b,c,d))
    return V,F

def skirt():
    P=[(.298,.662,.007,.0882,.0),(.308,.684,.007,.0989,.0),
       (.320,.702,.007,.1295,.0000),(.340,.726,.008,.198,.0020),
       (.358,.754,.009,.293,.0091),(.379,.789,.009,.413,.0160),
       (.394,.810,.010,.509,.0400),(.404,.823,.013,.551,.0870),
       (.409,.829,.014,.5642,.1055),(.406,.828,.014,.5652,.1055),
       (.402,.823,.014,.5652,.1055),(.400,.819,.013,.557,.0950),
       (.397,.814,.013,.547,.0860),(.387,.801,.010,.507,.0398),
       (.372,.782,.009,.409,.0159),(.350,.748,.009,.289,.0089),
       (.331,.720,.008,.194,.0018),(.309,.697,.007,.127,0.0),
       (.298,.677,.007,.099,0.0),(.294,.665,.007,.0900,0.0)]
    return ring([profiles(q) for q in P],True)

def pedestal():
    P=[(.269,.619,.006,.00240,0.),(.282,.638,.006,.00240,0.),
       (.292,.650,.006,.00475,0.),(.297,.658,.006,.0098,0.),
       (.298,.658,.006,.01626,0.),(.292,.654,.006,.02653,0.),
       (.284,.648,.006,.05330,0.),(.284,.648,.006,.07386,0.),
       (.292,.657,.006,.08553,0.),(.299,.666,.006,.09002,0.),
       (.302,.675,.006,.09426,0.),(.298,.670,.006,.09691,0.),
       (.284,.654,.006,.09732,0.),(.275,.646,.006,.09205,0.),
       (.267,.636,.006,.08062,0.),(.266,.632,.006,.05401,0.),
       (.268,.633,.006,.02784,0.),(.266,.624,.006,.01129,0.)]
    return ring([profiles(q) for q in P],True)

def joint():
    return ring([profiles(q) for q in (
         (.274,.630,.006,.01949,0.),(.285,.646,.006,.01604,0.),
         (.295,.655,.006,.01696,0.),(.296,.656,.006,.01884,0.),
         (.294,.653,.006,.02133,0.),(.284,.646,.006,.02235,0.))],True)

def flange():
    return ring([circle(r,z) for r,z in ((.0254,.1246),(.0281,.1247),(.0327,.1293),
          (.0377,.13369),(.0415,.13654),(.04108,.13807),(.03835,.13856),
          (.0359,.13830),(.0314,.13745),(.0276,.13558),(.0250,.13395))],True)

def tail():
    return ring([circle(r,z) for r,z in ((.0245,.062),(.0278,.0619),(.0308,.0652),(.0309,.0767),
          (.0299,.0824),(.0308,.0922),(.0326,.1047),(.0329,.1122),(.0307,.1188),
          (.0286,.12235),(.0248,.12235),(.0245,.1138),(.0241,.0708))],True)

def drain_gasket():
    return ring([circle(r,z) for r,z in ((.02714,.1176),(.02975,.1161),(.03256,.1168),
      (.03322,.1219),(.03285,.1255),(.0293,.1257),(.0271,.1241))],True)

def parts():
    return [(ID+" deep curved inner stone liner with pierced overflow and waste through bore",liner(),"basin"),
        (ID+" continuous sand matte outer freestanding stone apron",skirt(),"exterior"),
        (ID+" shadow tapered warm clay plinth",pedestal(),"plinth"),
        (ID+" thin dark recessed foot reveal",joint(),"shadow"),
        (ID+" fixed warm bronze open waste flange",flange(),"metal"),
        (ID+" open tubular connected waste tail",tail(),"metal"),
        (ID+" muted flat annular lower waste gasket",drain_gasket(),"shadow")]

def materials(out):
    for k,n,c,r,m in (
      ("basin","buttermilk ivory composite",(.66,.537,.402),.47,.009),
      ("exterior","warm dune nonwhite composite",(.561,.442,.319),.55,.012),
      ("plinth","coffee clay shadow plinth",(.272,.166,.107),.62,.01),
      ("shadow","smoked dark clay hardware",(.114,.077,.058),.64,.08),
      ("metal","muted brushed champagne bronze",(.428,.293,.160),.42,.72)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
        p.inputs["Specular IOR Level"].default_value=.34
        M[k]=q
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,2048,dtype=np.float32)[None,:];V=U.T
    fade=.013*np.sin(2*pi*(15.3*U+20.7*V))+.015*np.sin(2*pi*(40.7*V-34.4*U))
    dust=np.sin(2*pi*(713*U+421*V))*np.cos(2*pi*(469*U-789*V))
    hard=np.sin(2*pi*(419*U+381*V))*np.sin(2*pi*(493*U-493*V))
    tone=1.+fade-.054*np.maximum(0.,dust)**7+.032*hard
    alab=np.stack((.782*tone,.716*tone,.627*tone),-1)
    sand=np.stack((.722*tone,.649*tone,.555*tone),-1)
    pa=image_from_values(ID+" alabaster cream frosted mineral color",alab,T/"interior-mineral-color.png","sRGB")
    pb=image_from_values(ID+" warm dune composite color",sand,T/"shell-warm-mineral-color.png","sRGB")
    pr=image_from_values(ID+" sealed mineral stone grain",.50+.052*dust+.037*hard,T/"both-mineral-rough.png","Non-Color")
    pm=image_from_values(ID+" fine satin champagne brushed finish",.415+.028*np.sin(2*pi*(1092*U+.57*V))+
                           .027*np.cos(2*pi*(734*U+3.1*V)),T/"warm-bronze-rough.png","Non-Color")
    for k,f,s in (("basin",pa,"Base Color"),("exterior",pb,"Base Color"),("basin",pr,"Roughness"),
                   ("exterior",pr,"Roughness"),("metal",pm,"Roughness")):
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=f
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs[s])

def mesh(n,g,k):
    v,f=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();d.materials.append(M[k]);UV=d.uv_layers.new(name="Scaled continuous mineral texture projector")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            UV.data[j].uv=(.494+x/.850+.107*z+.36*z*p.normal.x,.512+y/1.861+.18*z*p.normal.y)
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);o=[mesh(*q) for q in parts()]
    o[0]["scope"]="Original independently standing full-size bathtub. True hollow basin, actual overflow pocket through the inner liner, fixed open waste and sculpted asymmetrical rest. No genuine piping attachment, pressure, holding capacity or load assertions. No stopper/strainer/independent overflow cover modeled."
    o[0]["reference"]="LUSSO contemporary matte composite and Kallista Classic Freestanding Bathtub product images document vessel form, low plinth and integral overflow concept. Original asymmetrical geometry and mineral texture."
    bpy.context.view_layer.objects.active=o[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf-8")
        print(ID+" "+fmt+" "+json.dumps(A),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=7:raise ValueError(f"unexpected main bath component count {len(obs)}")
    return sc,obs

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data)
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if not o.data.uv_layers.active or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-12 for f in b.faces):
            raise ValueError("lost closed tub screen geometry "+n)
        if "inner stone liner" in n and len(b.verts)-len(b.edges)+len(b.faces)!=-2:
            raise ValueError("drain and overflow must both be topological passages")
        nv+=len(b.verts);b.free()
    dim=np.ptp(np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (.82e3<dim[0]<.88e3 and 1.62e3<dim[1]<1.70e3 and .685e3<dim[2]<.718e3):
        raise ValueError(f"unexpected open soaking tub dimensions {dim}")
    get=lambda s:tree(next(o for n,o in obs.items() if s in n))
    liner0=get("inner stone liner");outer=get("stone apron");support=get("clay plinth")
    waste=get("open waste flange");pipe=get("waste tail");rubber=get("waste gasket")
    drains=0
    for x in (-.016,-.008,0.,.008,.016):
        for y in (-.016,-.008,0.,.008,.016):
            if any(B.ray_cast((DX+x,DY+y,.24),(0.,0.,-1.),.235)[0] is not None
                   for B in (liner0,waste,pipe,rubber,support)):
                raise ValueError("unobstructed fixed round waste bore blocked")
            drains+=1
    if not waste.overlap(liner0) or not pipe.overlap(rubber) or not rubber.overlap(waste):
        raise ValueError("waste rings are not continuously seated")
    if not support.overlap(outer):
        raise ValueError("apron no longer seats on the plinth")
    R,K,cut=liner_grid()
    if liner0.overlap(outer):raise ValueError("liner intersects the external apron instead of leaving a cavity")
    ov=[];guards=0;actual_void=[];thicknesses=[]
    for j in range(LIPCOL,LIPCOL+NCELL):
        k=j+1
        p=(np.array(R[K][j])+R[K][k]+R[K+1][j]+R[K+1][k])*.25
        # Open straight through the inner wall into the separate, still backed outer cavity.
        z=float(p[2]-.0026);o=(float(p[0]-.026),float(p[1]),z);D=(1.,0.,0.)
        if liner0.ray_cast(o,D,.055)[0] is not None:
            raise ValueError(f"integrated overflow liner bore blocked at slot {j}")
        q=outer.ray_cast(o,D,.17)[0]
        if q is None or not .021<q.x-p[0]<.098:
            raise ValueError(f"concealed overflow has no exterior skirt behind it {j,q}")
        ov.append((q.x-p[0])*1e3)
        q=liner0.ray_cast((o[0],o[1],z+.0182),D,.078)[0]
        if q is None:raise ValueError("no adjacent structural material above integrated slot")
        back=liner0.ray_cast((q.x+.00007,q.y,q.z),D,.047)[0]
        skirt_hit=outer.ray_cast((o[0],o[1],z+.0182),D,.170)[0]
        if back is None or skirt_hit is None or not .006<back.x-q.x<.031 or not .004<skirt_hit.x-back.x<.050:
            raise ValueError(f"surrounding cavity perimeter thickness or real enclosed void lost {j,q,back,skirt_hit}")
        actual_void.append((skirt_hit.x-back.x)*1e3);thicknesses.append((back.x-q.x)*1e3)
        guards+=1
    depth=[];slope=[]
    for x,y in ((0.,0.),(-.120,0.),(.120,0.),(-.143,-.307),(.143,-.307),(-.101,.314),(.104,.314)):
        P=liner0.ray_cast((x,y,.993),(0.,0.,-1.),1.086)[0]
        if P is None or not .143<P.z<.215:
            raise ValueError("uninterrupted open basin floor geometry missing")
        depth.append(.589-P.z)
    for sx,sy in ((.062,0.),(-.062,0.),(0.,.078),(0.,-.078),(.105,.064),(-.105,.064)):
        q=liner0.ray_cast((DX+sx,DY+sy,.248),(0.,0.,-1.),.19)[0]
        if q is None or q.z<.134:raise ValueError("real floor lacks low central waste build-up")
        slope.append(q.z-.1298)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,h,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("bad GLB")
            d=json.loads(f.read(h))
        if len(d.get("images",[]))!=4 or any("bufferView" not in i for i in d["images"]):
            raise ValueError("2K mineral and bronze finishes not embedded")
    return dict(format=fmt,world_dimensions_mm=dim.round(3).tolist(),actual_editable_meshes=len(obs),
             welded_vertices=nv,unobstructed_drain_rays=drains,actual_overflow_rays_through_inner_basin=len(ov),
             overflow_inner_surface_to_backing_minmax_mm=[round(min(ov),3),round(max(ov),3)],
             actual_void_behind_liner_minmax_mm=[round(min(actual_void),3),round(max(actual_void),3)],
             measured_adjacent_liner_skin_minmax_mm=[round(min(thicknesses),3),round(max(thicknesses),3)],
             actual_adjacent_rim_guard_rays=guards,open_basin_continuous_floor_probes=len(depth),
             modeled_floor_below_visual_foot_rim_minmax_mm=[round(min(depth)*1e3,3),round(max(depth)*1e3,3)],
             actual_local_fall_to_low_drain_probes=len(slope),
             static_geometry_no_fluid_or_load_assertion=True)

def water():
    # Render-only restrained reflective fill, derived from the inner sections.
    Nrad=68;boundary=[]
    for j in range(N):
        t=2*pi*j/N;D=np.array([section(t,*s) for s in BOWL])
        x=np.interp(WATER,D[:,2],D[:,0])*.995;y=np.interp(WATER,D[:,2],D[:,1])*.996
        boundary.append((x,y))
    v=[];f=[]
    for i in range(1,Nrad+1):
        s=i/Nrad
        for j,(x,y) in enumerate(boundary):
            Y=y*s;X=x*s
            z=WATER+(1.-s*s)**.53*(.00073*sin(21*X+42*Y)+.00028*sin(167*X-61*Y))
            v.append((X,Y,z))
    v.append((0.,0.,WATER))
    for i in range(Nrad-1):
        for j in range(N):
            k=(j+1)%N;f.append((i*N+j,(i+1)*N+j,(i+1)*N+k,i*N+k))
    for j in range(N):f.append((len(v)-1,j,(j+1)%N))
    f=[tuple(reversed(q)) for q in f]
    d=bpy.data.meshes.new("Temporary filled-water showcase surface");d.from_pydata(v,[],f);d.update()
    b=bmesh.new();b.from_mesh(d)
    if sum(q.normal.z for q in b.faces)<0:bmesh.ops.reverse_faces(b,faces=list(b.faces))
    b.to_mesh(d);b.free()
    for p in d.polygons:p.use_smooth=True
    q=bpy.data.materials.new("Temporary shallow bath water");q.use_nodes=True
    p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=(.811,.903,.838,1.)
    p.inputs["Roughness"].default_value=.083;p.inputs["IOR"].default_value=1.333
    p.inputs["Transmission Weight"].default_value=.99
    d.materials.append(q);o=bpy.data.objects.new("Temporary showcase water only",d)
    bpy.context.scene.collection.objects.link(o)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,obs=load(out,fmt);cam=studio(sc)
    fl=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    q=fl.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.142,.111,.091,1.)
    q.inputs["Roughness"].default_value=.91;q.inputs["Specular IOR Level"].default_value=.22
    fl.location.z=.00208
    if view=="soak":
        water()
        q.inputs["Base Color"].default_value=(.144,.142,.122,1.)
        q.inputs["Roughness"].default_value=.73
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.46 if view=="hero" else -1.68
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.22
    w.inputs["Color"].default_value=(.236,.207,.183,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-2.35,-1.63,2.58) if view!="drain" else (-1.43,-.80,1.81)
            o.data.energy=335 if view!="drain" else 155
            o.data.size=2.28;o.data.size_y=1.00;o.data.color=(1.,.938,.866)
        elif o.location.y>0:
            o.location=(1.88,1.69,1.83)
            o.data.energy=214 if view!="soak" else 290
            o.data.size=2.17;o.data.size_y=.67;o.data.color=(.858,.927,1.)
        else:
            o.location=(1.60,-2.18,1.00);o.data.energy=74
            o.data.size=1.89;o.data.size_y=1.01
        orient(o,(0.,-.025,.288))
    V={"hero":((2.47,-2.44,1.89),(0.,.013,.326),2.04,.78),
       "drain":((-1.36,-.862,1.86),(.039,-.055,.376),1.25,.89),
       "soak":((-2.10,2.72,2.17),(0.,.017,.367),2.02,.85)}
    pos,aim,s,R=V[view]
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=s
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    if view=="soak":
        sc.cycles.max_bounces=12;sc.cycles.transmission_bounces=8
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","drain","soak"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("bad revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("use actual local project root")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
