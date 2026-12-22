"""H332 oval shampoo massager with zoned blunt tapered teeth and a real removable head.
Visual references: Tangle Teezer Scalp Exfoliator and Massager (distinct zones)
and Lee Stafford Shampoo Massage Brush (grip and blunt silicone teeth).
Fully original geometry, materials and label-free styling. Nonclinical scene asset.
"""
from math import cos,pi,sin,sqrt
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

ID="H332"
M={}
NX,NY=7,7
IX={0:(2,4),1:(1,3,5),2:(0,2,4,6),3:(1,3,5),4:(0,2,4,6),5:(1,3,5),6:(2,4)}
BX,BY=.0391,.0322

def loom():
    return [],[]

def add(g,h):
    a,b=g;v,f=h;k=len(a);a.extend(v);b.extend(tuple(k+i for i in q) for q in f)
    return g

def join(rings,closed=False):
    q=len(rings[0]);n=len(rings);v=[tuple(p) for a in rings for p in a]
    f=[(i*q+j,i*q+(j+1)%q,((i+1)%n)*q+(j+1)%q,((i+1)%n)*q+j)
       for i in range(n if closed else n-1) for j in range(q)]
    if not closed:f.extend((tuple(reversed(range(q))),tuple(range((n-1)*q,n*q))))
    return v,f

def softcorners(P,q=.18,n=7):
    out=[]
    for j,b in enumerate(P):
        a,c=P[j-1],P[(j+1)%len(P)]
        out.extend(tuple(b[k]+q*((1.-t)**2*(a[k]-b[k])+t*t*(c[k]-b[k]))
                   for k in range(len(b))) for t in np.linspace(0.,1.,n))
    return out

def xy(u,v,a,b):
    x=a*(u*(.58+.42*sqrt(max(.11,1.-.93*v*v)))+.053*sin(pi*v)*(.6+.4*(1-u*u)))
    y=b*(v+.083*v**7*(1.-u*u)+.021*sin(pi*u)*(1.-v*v))
    return x,y

def under(x,y):
    return .02172+.00131*(x/.043)**2+.00151*(y/.035)**2+.00027*sin(92*x+73*y)

def edge(n=4):
    T=[(-1+2*j/(NX*n),-1.) for j in range(NX*n)]
    T.extend((1.,-1+2*j/(NY*n)) for j in range(NY*n))
    T.extend((1-2*j/(NX*n),1.) for j in range(NX*n))
    T.extend((-1.,1-2*j/(NY*n)) for j in range(NY*n))
    return T

def teeth():
    for j in range(NY):
        for i in IX[j]:
            u=-1+2*(i+.5)/NX;v=-1+2*(j+.5)/NY
            x,y=xy(u,v,BX,BY)
            core=0. if (i in (0,6) or j in (0,6)) else (1. if (i in (2,3,4) and j in (1,2,3,4,5)) else 0.)
            L=(.01945+.00048*sin(.82*i+.42*j)) if core else (.0129+.0008*cos(.77*i+.81*j))
            r=(.00387 if core else .00326)+.00013*cos(.58*i-.83*j)
            dx,dy=(.0008+x*.015,.0009+y*.014) if core else (x*.034,y*.033)
            yield i,j,x,y,r,L,dx,dy,bool(core)

def insert():
    V=[];F=[];ix={}
    def point(x,y,z):
        k=tuple(round(c,11) for c in (x,y,z))
        if k not in ix:ix[k]=len(V);V.append((x,y,z))
        return ix[k]
    def bases(u,v):
        x,y=xy(u,v,BX,BY);return point(x,y,under(x,y))
    Q={(i,j):(x,y,r,L,dx,dy,g) for i,j,x,y,r,L,dx,dy,g in teeth()}
    for j in range(NY):
        v0=-1+2*j/NY;v1=-1+2*(j+1)/NY
        for i in range(NX):
            u0=-1+2*i/NX;u1=-1+2*(i+1)/NX
            P=((u0,v0),(u1,v0),(u1,v1),(u0,v1))
            B=[(a[0]+(b[0]-a[0])*k/4,a[1]+(b[1]-a[1])*k/4)
                for a,b in zip(P,P[1:]+P[:1]) for k in range(4)]
            L0=[bases(u,v) for u,v in B]
            if (i,j) not in Q:
                c=bases((u0+u1)/2,(v0+v1)/2)
                for k in range(len(B)):F.append((L0[k],L0[(k+1)%len(B)],c))
                continue
            x,y,r,L,dx,dy,g=Q[i,j];z=under(x,y)
            # A wide concave fillet and an elliptical, rounded blunt distal cap.
            C=[]
            for s,t in ((0.,1.05),(.033,.89),(.077,.79),(.155,.74),(.264,.675),
                (.397,.577),(.542,.468),(.683,.354),(.809,.279),(.906,.243),
                (.960,.207),(.991,.147),(.999,.070)):
                l=[]
                for u,v in B:
                    X,Y=xy(u,v,BX,BY);a=X-x;b=Y-y;d=sqrt(a*a+b*b)
                    X=x+t*r*a/d+s**1.61*dx;Y=y+t*r*b/d+s**1.61*dy
                    l.append(point(X,Y,under(X-s**1.61*dx,Y-s**1.61*dy)-L*s))
                C.append(l)
            c=point(x+dx,y+dy,z-L)
            for k in range(len(B)):
                l=(k+1)%len(B)
                F.append((L0[k],L0[l],C[0][l],C[0][k]))
                for A,B1 in zip(C,C[1:]):F.append((A[k],A[l],B1[l],B1[k]))
                F.append((C[-1][k],C[-1][l],c))
    perimeter=edge()
    R=[[bases(u,v) for u,v in perimeter]]
    for a,b,z in ((.0401,.0330,.02385),(.04025,.0332,.02490),(.03982,.03292,.02580),
          (.03906,.03221,.02662),(.03902,.03220,.02735),(.03962,.03280,.02805),
          (.03954,.03277,.02914),(.03878,.03218,.03014),(.03838,.03193,.03195),
          (.03600,.0302,.03228),(.0290,.0241,.03252),(.0177,.0145,.03272),(.006,.005,.03290)):
        R.append([point(*xy(u,v,a,b),z+.00021*sin(3*u+2*v)*(1.-.25*abs(u))) for u,v in perimeter])
    c=point(0.,0.,.0330)
    for k in range(len(perimeter)):
        l=(k+1)%len(perimeter)
        for A,B in zip(R,R[1:]):F.append((A[l],A[k],B[k],B[l]))
        F.append((R[-1][l],R[-1][k],c))
    return V,F

def housing():
    P=[(.007,.0056,.0392,.00013),(.0187,.0162,.0391,.00030),
       (.02912,.0242,.03901,.00038),(.03516,.0288,.03868,.00035),
       (.0393,.0330,.03804,.00025),(.0399,.03346,.0367,.00014),
       (.04005,.03382,.0341,.00010),(.04012,.03392,.0313,.00009),
       (.04021,.03402,.0282,.00009),(.04059,.03428,.0253,.00007),
       (.04082,.03452,.02455,.00005),(.04160,.03512,.02453,.00005),
       (.04287,.0365,.02470,.00008),(.04453,.03781,.02546,.00010),
       (.04577,.03886,.02705,.00017),(.04637,.03922,.02924,.00020),
       (.04643,.03926,.03199,.00029),(.04608,.03899,.0351,.00045),
       (.04481,.03791,.03858,.00081),(.04228,.03566,.04252,.00105),
       (.03865,.03286,.04478,.00130),(.03319,.0286,.04662,.00127),
       (.02742,.0242,.04756,.00100),(.01962,.0176,.04852,.00060),
       (.00950,.0083,.04915,.00030),(.00332,.003,.04935,.00015)]
    R=edge(5)
    return join([[(x,y,z+.00045*sin(2*u+v)+rim*(1.-.52*u*u-.32*v*v)+.00018*cos(3*u-5*v))
                 for u,v in R for x,y in (xy(u,v,a,b),)] for a,b,z,rim in P])

def accent_ring():
    return join([[(x,y,z+.00043*sin(2*u+v)+.00016*cos(3*u-5*v))
                 for u,v in edge(5) for x,y in (xy(u,v,a,b),)]
                for a,b,z in ((.04330,.03691,.0262),(.04430,.03777,.02566),(.04489,.03823,.02585),
                             (.04508,.03844,.02641),(.04482,.03813,.02676),(.04401,.03741,.02653))],True)

def strap():
    # Closed arch with two captured molded feet, soft radii and real shallow grip grooves.
    R=[]
    for x in np.linspace(-.0358,.0358,137):
        u=x/.0358; y=.0008+.0020*sin(pi*u)+.00045*u
        q=.0430+.0263*(1.-abs(u)**2.87)
        w=.0091+.00275*(1.-u*u)+.00082*cos(pi*u)
        arch=.00345+.00123*u*u
        groove=.00032*(.5+.5*cos(2*pi*x/.0038))**8*(1.-abs(u)**6)
        rim=softcorners(((y-w,q-arch*.30),(y-w*.89,q-arch*.77),(y-w*.62,q-arch),
                 (y+w*.63,q-arch),(y+w*.91,q-arch*.62),(y+w,q-arch*.02),
                 (y+w*.81,q+arch*.78),(y+w*.58,q+arch-groove),
                 (y-w*.57,q+arch-groove),(y-w*.85,q+arch*.79)),.28,5)
        R.append([(x,float(Y),float(z+groove*max(0.,(abs(Y-y)/w)-.55)*.20)) for Y,z in rim])
    return join(R)

def grip_boot(sign):
    # Rounded olive overmold foot reveals the different material, with no extra hardware.
    P=softcorners(((-.0068,-.0103),(.0070,-.0103),(.0081,-.0079),
          (.0079,.0082),(.0058,.0102),(-.0058,.0102),(-.0080,.0079),(-.0080,-.0082)),.28,8)
    x=.0316*sign;y=.0018*sign
    return join([[(x+a*s,y+b*s,z-.124*sign*a) for a,b in P]
          for z,s in ((.04304,.79),(.04344,.92),(.0442,1.),(.04668,.98),(.04813,.81),(.04876,.70))])

def tab():
    # External press-shaped textured thumb shelf below the shell line; flush base inside soft plate.
    P=softcorners(((-.0080,-.0350),(.0067,-.0350),(.0088,-.0364),(.0090,-.0407),
                  (.0065,-.0421),(-.0059,-.04236),(-.0087,-.0400)),.26,8)
    return join([[(x*s,(y+.038)*s-.038,z+.00031*cos(390*x)-.00023*sin(91*y))
                 for x,y in P] for z,s in ((.02135,.93),(.02212,.99),(.02300,1.),(.02390,.88),(.02410,.69))])

def parts():
    return [(ID+" oatmeal molded upper housing hollow underside",housing(),"body"),
       (ID+" dark moss housing lower separating reveal",accent_ring(),"dark"),
       (ID+" muted paprika integrated zoned silicone brush cassette",insert(),"soft"),
       (ID+" true release pull tab silicone",tab(),"soft"),
       (ID+" dark olive rounded open finger bridge",strap(),"olive"),
       (ID+" left captured grip foot",grip_boot(-1),"olive"),
       (ID+" right captured grip foot",grip_boot(1),"olive")]

def materials(out):
    for k,n,c,r in (
       ("body","oat sand warm satin molded shell",(.409,.324,.232),.52),
       ("dark","dark moss step reveal",(.099,.126,.084),.68),
       ("soft","dusty fired paprika rubber",(.405,.162,.111),.66),
       ("olive","deep shaded thyme soft grip",(.148,.210,.128),.72)):
        q=bpy.data.materials.new(ID+" "+n);q.diffuse_color=(*c,1.);q.use_nodes=True
        p=q.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=q.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Specular IOR Level"].default_value=.30
        M[k]=q
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,1024,dtype=np.float32)[None,:];V=U.T
    S=np.sin(2*pi*(193*U+183*V))*np.sin(2*pi*(167*U-278*V))
    G=np.sin(2*pi*(321*U+437*V))*np.cos(2*pi*(411*U-213*V))
    for k,a in (("body",.53+.038*S+.017*G),("soft",.66+.035*S+.038*G),("olive",.73+.026*S+.037*G)):
        im=image_from_values(ID+" "+k+" molded portable microtexture",a,T/(k+"-rough.png"),"Non-Color")
        nt=M[k].node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=im
        nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,k):
    v,f=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(d);bm.free()
    d.update();d.materials.append(M[k]);UV=d.uv_layers.new(name="Water accessory rounded projector")
    for p in d.polygons:
        p.use_smooth=len(p.vertices)==4
        for j in p.loop_indices:
            x,y,z=d.vertices[d.loops[j].vertex_index].co
            UV.data[j].uv=(.5+x/.104+.91*z*p.normal.x,.5+y/.097+.87*z*p.normal.y)
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*a) for a in parts()]
    O[0]["scope"]="Original handheld shampoo massager scene asset; body, unvented hollow housing, removable molded teeth plate and open grip. No ergonomic, actual material hardness, biocompatible, clinical, cleaning or waterproof claims."
    O[0]["reference"]="Official Tangle Teezer Scalp Exfoliator and Massager for distinct tooth zones; Lee Stafford Shampoo Massage Brush for the palm format. No geometry, logos or commercial artwork copied."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        v=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(v,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(v),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update();obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=7:raise ValueError(f"unexpected number of brush components {len(obs)}")
    return sc,obs

def tree(o,m=None):
    if m is None:m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.0e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<1.e-14 for f in bm.faces):
            raise ValueError("actual component loses manifold or material UV "+n)
        nv+=len(bm.verts);bm.free()
    dims=np.ptp(np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    if not (91.<dims[0]<96. and 82.<dims[1]<89. and 67.<dims[2]<75.):
        raise ValueError(f"unexpected brush footprint {dims}")
    get=lambda s:next(o for n,o in obs.items() if s in n)
    body=get("upper housing");inner=tree(body)
    cassette=get("integrated zoned");pad=tree(cassette)
    pull=get("pull tab")
    if not pad.overlap(tree(pull)):
        raise ValueError("modeled release tab is not captured by the brush cassette")
    ring=tree(get("separating reveal"))
    strap=tree(get("finger bridge"))
    groups={True:[],False:[]};blunts=0
    for i,j,x,y,r,L,dx,dy,g in teeth():
        tip=pad.ray_cast((x+dx,y+dy,-.006),(0.,0.,1.),.034)[0]
        ref=under(x,y)
        if tip is None or abs(tip.z-(ref-L))>.00036:
            raise ValueError(f"one-piece tooth tip not reconstructed {i,j,tip}")
        shoulder=pad.ray_cast((x+dx+.00052,y+dy,-.004),(0.,0.,1.),.027)[0]
        if shoulder is None or not .00005<shoulder.z-tip.z<.00212:
            raise ValueError(f"actual blunt profile not realized {i,j,shoulder}")
        blunts+=1
        groups[g].append((ref-tip.z)*1e3)
    if min(groups[True])-max(groups[False])<4.5:
        raise ValueError("brush zones do not differ by designed physical length")
    alleys=[]
    for i,j in ((1,0),(3,0),(5,0),(0,1),(2,1),(4,1),(6,1),(1,2),(3,2),(5,2),(2,3),(4,3),(1,4),(3,4),(5,4)):
        x,y=xy(-1+2*(i+.5)/NX,-1+2*(j+.5)/NY,BX,BY)
        q=pad.ray_cast((x,y,-.004),(0.,0.,1.),.034)[0]
        if q is None or not .0212<q.z<.0256:raise ValueError("an actual spacing lane has been filled")
        alleys.append(q.z)
    clear=[]
    for t in np.arange(12)*2*pi/12:
        D=(cos(t),sin(t),0.);x,y=D[:2];z=.02857
        s=inner.ray_cast((0.,0.,z),D,.068)[0]
        p=pad.ray_cast((.039*x,.039*y,z),(-x,-y,0.),.040)[0] if abs(y)>.8 else None
        if p is None:
            p=pad.ray_cast((.062*x,.062*y,z),(-x,-y,0.),.052)[0]
        if s is None or p is None:raise ValueError("actual detachable margin not measured")
        h=(s.x-p.x)*x+(s.y-p.y)*y
        if not .00027<h<.0028:raise ValueError(f"actual fit clearance mismatch {h} {t}")
        clear.append(h)
    removal=0
    for dz in (0.,-.003,-.006,-.010,-.015,-.020):
        W=Matrix.Translation((0.,0.,dz))
        if any(tree(o,W@o.matrix_world).overlap(k) for o in (cassette,pull) for k in (inner,ring)):
            raise ValueError(f"actual dismantling path collides in a rigid display pose {dz}")
        removal+=1
    finger=[]
    for x in (-.017,-.011,-.005,0.,.005,.011,.017):
        p=strap.ray_cast((x,0.,.0515),(0.,0.,1.),.026)[0]
        h=inner.ray_cast((x,0.,.062),(0.,0.,-1.),.024)[0]
        if p is None or h is None or p.z-h.z<.012:
            raise ValueError(f"finger bridge no longer has an actual free opening at {x}")
        finger.append((p.z-h.z)*1e3)
    grip=0
    for x in (-.010,0.,.010):
        if strap.ray_cast((x,-.026,.055),(0.,1.,0.),.052)[0] is not None:
            raise ValueError("bridge has no real finger pass-through from front to rear")
        grip+=1
    if fmt=="glb":
        path=out/(ID+".glb")
        with path.open("rb") as f:
            magic,v,n,L,k=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or v!=2 or n!=path.stat().st_size:raise ValueError("bad GLB")
            D=json.loads(f.read(L))
        if len(D.get("images",[]))!=3 or any("bufferView" not in i for i in D["images"]):
            raise ValueError("three matte polymer textures must travel in GLB")
    return dict(format=fmt,world_dimensions_mm=dims.round(4).tolist(),editable_meshes=len(obs),
        welded_vertices=nv,actual_blunt_tooth_profiles=blunts,
        short_count=len(groups[False]),long_count=len(groups[True]),
        actual_short_minmax_mm=[round(min(groups[False]),3),round(max(groups[False]),3)],
        actual_long_minmax_mm=[round(min(groups[True]),3),round(max(groups[True]),3)],
        actual_open_intertooth_lanes=len(alleys),actual_housing_min_cassette_gap_mm=round(min(clear)*1e3,4),
        sampled_translation_without_interference=removal,actual_release_tab_attached=True,
        actual_finger_bridge_min_gap_mm=round(min(finger),3),clear_front_rear_grip_rays=grip)

def cassette(n):
    return "brush cassette" in n or "pull tab" in n

def place(obs,R,x,y,z):
    bottom=min((R @ o.matrix_world @ v.co).z for o in obs for v in o.data.vertices)
    T=Matrix.Translation((x,y,z-bottom))@R
    for o in obs:o.matrix_world=T@o.matrix_world

def render(out,fmt,view,px,spp):
    dst=out/f"{fmt}-{view}-{px}.png"
    if dst.exists():raise FileExistsError(dst)
    sc,obs=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    P=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    P.inputs["Base Color"].default_value=(.066,.052,.046,1.)
    P.inputs["Roughness"].default_value=.92;P.inputs["Specular IOR Level"].default_value=.22
    if view=="hero":
        place(list(obs.values()),Matrix.Rotation(.10,4,"X")@Matrix.Rotation(-.13,4,"Z"),0.,0.,.0013)
    elif view=="zones":
        place(list(obs.values()),Matrix.Rotation(pi,4,"Y")@Matrix.Rotation(-.22,4,"Z"),0.,0.,.0004)
    else:
        place([o for n,o in obs.items() if not cassette(n)],Matrix.Rotation(-2.12,4,"X"),-.052,.014,.0003)
        place([o for n,o in obs.items() if cassette(n)],Matrix.Rotation(.15,4,"Z"),.051,-.018,.0004)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.76 if view!="zones" else -1.59
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.12
    w.inputs["Color"].default_value=(.210,.192,.180,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.157,-.151,.218);o.data.energy=11.4
            o.data.size=.145;o.data.size_y=.055;o.data.color=(1.,.940,.878)
        elif o.location.y>0:
            o.location=(.125,.171,.169);o.data.energy=7.5
            o.data.size=.147;o.data.size_y=.053;o.data.color=(.873,.936,1.)
        else:
            o.location=(.175,-.153,.102);o.data.energy=2.9
            o.data.size=.135;o.data.size_y=.082
        orient(o,(0.,0.,.029))
    C={"hero":((.157,-.204,.143),(0.,-.002,.035),.127,.88),
       "zones":((.159,-.152,.245),(0.,0.,.042),.119,.91),
       "opened":((.107,-.255,.196),(0.,-.002,.041),.240,.76)}
    pos,aim,size,aspect=C[view]
    cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=size
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*aspect);sc.cycles.samples=spp
    sc.render.filepath=str(dst);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","zones","opened"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("pass the actual local project root")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
