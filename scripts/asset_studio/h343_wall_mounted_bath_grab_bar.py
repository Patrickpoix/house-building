"""H343 dual-flange wall-mounted bath grab bar, original visualization asset.

Official product-type photos: KOHLER Belay 18-inch K-33457-2MB (returns and
escutcheons); Moen R8948P (localized non-glossy grip treatment). No copied
parts, model files, screw pattern or logo. Digital geometry and depiction
only; not a fastener specification, load, mounting-height or safety claim.
"""
from pathlib import Path
from math import cos,sin,pi,atan2,exp,hypot
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H343"
N=128
NF=192
XC=.223
ZC=0.
S0=.047
YJ=-.034
Y0=YJ-S0
WALL=0.
G=.00026
M={}
F=(32,96,160)
R=(.01804,.01950,.02175,.02382,.02590,.02798,.03005,.03225,.03445,.03525)
RECESSES=(3.49,3.79,4.09,4.39,4.69)

def around(n,join=True):
    return [(q,(q+1)%n) for q in range(n if join else n-1)]

def axis(x0,r,a,y):
    return (x0+r*cos(a),y,ZC+r*sin(a))

def path():
    arc=[];counter=0.
    q=(0.,0.)
    def a(x,y,dx,dy,g=0.):
        nonlocal q,counter
        if arc:counter+=hypot(q[0]-x,q[1]-y)
        arc.append((float(x),float(y),float(dx),float(dy),counter,float(g)));q=(x,y)
    for y in (-.00212,-.00285,-.00442,-.0102,-.0152,-.0205,-.026,-.031,-.034):
        a(-XC,y,0.,-1.)
    for u in np.linspace(pi,1.5*pi,31)[1:]:
        a(-XC+S0+S0*cos(u),YJ+S0*sin(u),-sin(u),cos(u))
    for x in np.linspace(-XC+S0,XC-S0,137)[1:]:
        m=max(0.,min(1.,(.143-abs(x))/.020))
        a(x,Y0,1.,0.,m*m*(3.-2.*m))
    for u in np.linspace(-pi/2,0.,31)[1:]:
        a(XC-S0+S0*cos(u),YJ+S0*sin(u),-sin(u),cos(u))
    for y in (-.031,-.026,-.0205,-.0152,-.0102,-.00442,-.00285,-.00212):
        a(XC,y,0.,1.)
    return arc

def tube():
    seq=path();n=len(seq);v=[];f=[];uv=[];mi=[]
    for shell in (0,1):
        for i,(x,y,tx,ty,l,g) in enumerate(seq):
            for j in range(N):
                a=2*pi*j/N
                d=min(abs(a-b) for b in RECESSES)
                roundlip=.00042 if i in (0,n-1) else .00012 if i in (1,n-2) else 0.
                r=.01498+g*(.00058*cos(2*a)-.00108*exp(-(d/.073)**2))-roundlip if shell==0 else .01235+roundlip*.6
                v.append((x-ty*r*cos(a),y+tx*r*cos(a),ZC+r*sin(a)))
    def face(idx,lp,s,t,j,k):
        f.append(tuple(idx));uv.append(((s,j),(s,k),(t,k),(t,j)));mi.append(lp)
    total=seq[-1][4]
    for i in range(n-1):
        s,t=seq[i][4]/total,seq[i+1][4]/total
        for j,k in around(N):
            u=(j+.5)*2*pi/N
            d=min(abs(u-a) for a in RECESSES)
            mat=1 if (seq[i][5]+seq[i+1][5])*.5>.20 and d<.070 else 0
            a,b,c,d=i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j
            face((a,b,c,d),mat,s,t,j/N,(j+1)/N)
            face((n*N+a,n*N+b,n*N+c,n*N+d),0,s,t,j/N,(j+1)/N)
    for i in (0,n-1):
        for j,k in around(N):
            a,b=i*N+j,i*N+k
            face((a,b,n*N+b,n*N+a),0,.965,.993,j/N,(j+1)/N)
    return v,f,uv,mi

def ring(x0,profile,n=128):
    v=[axis(x0,r,2*pi*j/n,y) for r,y in profile for j in range(n)]
    f=[(a*n+j,a*n+k,b*n+k,b*n+j) for a,b in around(len(profile)) for j,k in around(n)]
    uv=[((a/len(profile),j/n),(a/len(profile),(j+1)/n),((a+1)/len(profile),(j+1)/n),
             ((a+1)/len(profile),j/n)) for a,b in around(len(profile)) for j in range(n)]
    return v,f,uv,[0]*len(f)

def bore_centers(x0):
    return [axis(x0,.0259,2*pi*j/NF,-.004) for j in F]

def flange(x0):
    ns=len(R);rv=[];fv=[]
    for side in (0,1):
        for i,r in enumerate(R):
            for j in range(NF):
                a=2*pi*j/NF
                p=next((q for q in F if abs(j-q)<=6),None)
                clip=(p is not None and 2<=i<=6)
                if clip and 2<i<6 and abs(j-p)<6:  # absent cells have no orphan points
                    rv.append(None);continue
                real_r=r
                if i>=7:real_r+=.00066*(i-6)/3.*cos(3*a)
                x,y,z=axis(x0,real_r,a,0.)
                if clip:
                    ac=2*pi*p/NF
                    d=atan2((j-p)/6.,(i-4)/2.)
                    radial,sideways=.00310*cos(d),.00310*sin(d)
                    c=axis(x0,.02590,ac,0.)
                    x=c[0]+radial*cos(ac)-sideways*sin(ac);z=c[2]+radial*sin(ac)+sideways*cos(ac)
                y=(-.00118 if i not in (0,ns-1) else -.00167) if not side else (-.00722 if i not in (0,ns-1) else -.00664)
                rv.append((x,y,z))
    B=ns*NF
    for t in (0,B):
        for i in range(ns-1):
            for j,k in around(NF):
                if 2<=i<6 and any(q-6<=j<q+6 for q in F):continue
                fv.append((t+i*NF+j,t+i*NF+k,t+(i+1)*NF+k,t+(i+1)*NF+j))
    for j,k in around(NF):
        for i in (0,ns-1):
            a,b=i*NF+j,i*NF+k;fv.append((a,b,b+B,a+B))
    for t in F:
        Q=[i*NF+t-6 for i in range(2,6)]
        Q += [6*NF+j for j in range(t-6,t+6)]
        Q += [i*NF+t+6 for i in range(6,2,-1)]
        Q += [2*NF+j for j in range(t+6,t-6,-1)]
        for i,j in around(len(Q)):
            a,b=Q[i],Q[j];fv.append((a,b,b+B,a+B))
    remap={i:j for j,i in enumerate(k for k,x in enumerate(rv) if x is not None)}
    v=[q for q in rv if q is not None];f=[tuple(remap[i] for i in p) for p in fv]
    uv=[tuple(((v[j][0]-x0)/.085+.5,v[j][2]/.085+.5) for j in p) for p in f]
    return v,f,uv,[0]*len(f)

def fastener(x,_y,z):
    n=64
    pf=((.00154,-.00201,0),(.00210,-.00228,0),(.00222,-.0026,0),(.00222,-.00635,0),
        (.00336,-.00652,0),(.00374,-.00732,0),(.00362,-.00817,0),(.00324,-.00883,0),
        (.00168,-.00884,1),(.00157,-.00804,1),(.00130,-.00773,1))
    v=[];f=[];uv=[]
    for r,y,slots in pf:
        for j in range(n):
            a=2*pi*j/n
            k=r*(1.+slots*.161*cos(6*a))
            v.append((x+k*cos(a),y,z+k*sin(a)))
    bot=len(v);v.append((x,pf[0][1],z));top=len(v);v.append((x,pf[-1][1],z))
    for j,k in around(n):
        f.extend([(bot,k,j),(top,(len(pf)-1)*n+j,(len(pf)-1)*n+k)])
    for i in range(len(pf)-1):
        for j,k in around(n):f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    uv=[tuple(((v[j][0]-x)/.009+.5,(v[j][2]-z)/.009+.5) for j in p) for p in f]
    return v,f,uv,[0]*len(f)

def parts():
    p=[(ID+" continuous hollow brass return and recessed grip",tube(),("champagne","grip"))]
    for side,x in (("left",-XC),("right",XC)):
        pre=ID+" "+side+" "
        p.extend([
            (pre+"three bore hidden flange",flange(x),("bronze",)),
            (pre+"floating spun escutcheon",ring(x,((.0188,-.01018),(.01885,-.01189),(.02055,-.01357),
                (.0230,-.0141),(.03355,-.01368),(.0369,-.0128),(.03855,-.00955),
                (.03925,-.0052),(.03892,-.0023),(.0383,-.00183),(.03717,-.00210),
                (.03680,-.00425),(.03647,-.00918),(.03355,-.01054))),("champagne",)),
            (pre+"return sleeve warm shadow reveal",ring(x,((.01449,-.00342),(.01449,-.0156),(.01468,-.01742),
                (.01524,-.01795),(.01647,-.01795),(.01778,-.01685),(.01808,-.01415),
                (.01782,-.00967),(.01794,-.00778),(.01929,-.00628),(.01918,-.00361))),("copper",)),
            (pre+"recessed gasket against wall",ring(x,((.0194,-G),(.01952,-.00117),(.02025,-.00175),
                (.0349,-.00176),(.03765,-.00133),(.03816,-.00068),(.03769,-G))),("gasket",)),
        ])
        for i,q in enumerate(bore_centers(x)):
            p.append((pre+f"concealed fastener {i+1}",fastener(*q),("bronze",)))
    return p

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.35
    M[k]=t;return t

def materials(out):
    shade("champagne","soft smoked champagne satin",(.388,.224,.118),.405,.73)
    shade("grip","deep cashew oxide in five machined channels",(.136,.061,.027),.59,.29)
    shade("bronze","dark oxide under escutcheon",(.175,.104,.062),.53,.69)
    shade("copper","old cinnamon warm junction",(.239,.105,.044),.416,.71)
    shade("gasket","coffee silicone visual isolation edge",(.081,.057,.042),.696,.0)
    T=out/"textures";T.mkdir()
    u=np.linspace(0,1,1536,dtype=np.float32)[None,:];v=u.T;tw=2*pi
    satin=.40+.035*np.sin(tw*(4.1*u+361*v))+.027*np.sin(tw*(1.35*u+613*v))+.019*np.cos(tw*(12*u+101*v))
    dark=.593+.060*np.cos(tw*(7.2*u+344*v))+.038*np.sin(tw*(66*u+105*v))*np.sin(tw*(115*u+167*v))
    pa=image_from_values(ID+" fine longitudinal directional brushing",satin,T/"warm-metal-roughness.png","Non-Color")
    pb=image_from_values(ID+" dry oxide channel and backer texture",dark,T/"dark-insets-roughness.png","Non-Color")
    for k in M:
        nt=M[k].node_tree;im=nt.nodes.new("ShaderNodeTexImage");im.image=pb if k in ("grip","gasket","bronze") else pa
        nt.links.new(im.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(name,g,keys):
    v,f,uv,slots=g;d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Partwise axial and disk brush grain")
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.material_index=slots[j];p.use_smooth=len(p.vertices)==4
        for i,u in zip(p.loop_indices,uv[j]):L.data[i].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene
    return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,obs=load(out,fmt)
    if len(obs)!=15:raise ValueError("missing separate wall mounting parts")
    nv=0;grain=0
    for n,o in obs.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(p.calc_area()<1.e-13 for p in b.faces):
            raise ValueError("closed compatible component lost: "+n)
        e=len(b.verts)-len(b.edges)+len(b.faces)
        goal=-6 if "hidden flange" in n else 2 if "fastener" in n else 0
        if e!=goal or not o.data.uv_layers.active:raise ValueError("needed UV/screw holes or hollow geometry lost: "+n+str(e))
        if "continuous" in n:
            grain=sum(1 for p in o.data.polygons if "cashew" in o.data.materials[p.material_index].name)
        nv+=len(b.verts);b.free()
    xyz=np.array([tuple(o.matrix_world@v.co) for o in obs.values() for v in o.data.vertices])
    dm=np.ptp(xyz,axis=0)*1e3
    if not (522.<dm[0]<526. and 95.<dm[1]<99. and 77.<dm[2]<80. and -.00028<xyz[:,1].max()<-.00024):
        raise ValueError(f"unexpected fixture dimensions or back plane {dm}")
    T=tree(next(o for n,o in obs.items() if "continuous" in n))
    Q=lambda s:next(o for n,o in obs.items() if s in n)
    near=[];ports=0;slots=0;mount=0;sweep=0;profile=[]
    if grain<850:raise ValueError("long shallow darkened recesses not carried")
    for side,x in (("left",-XC),("right",XC)):
        C=tree(Q(side+" floating"));F0=tree(Q(side+" three"));S=tree(Q(side+" return sleeve"));K=tree(Q(side+" recessed"))
        if C.overlap(F0) or C.overlap(T) or C.overlap(S) or C.overlap(K):
            raise ValueError(f"shroud should clear actual rear structure {(bool(C.overlap(F0)),bool(C.overlap(T)),bool(C.overlap(S)),bool(C.overlap(K)))}")
        if not (T.overlap(S) and F0.overlap(S) and F0.overlap(K)):
            raise ValueError("hidden copper tube seating or backing gasket is separated from mount")
        for pull in (.0,.002,.004,.006,.008,.010):
            o=Q(side+" floating")
            B=tree(o,Matrix.Translation((0.,-pull,0.))@o.matrix_world)
            if any(B.overlap(A) for A in (T,F0,S,K)):raise ValueError("digital cover clearance along the straight return lost")
            sweep+=1
        for rad in (.020,.024,.028,.033,.0365):
            for a in np.linspace(0,2*pi,12,endpoint=False):
                point=axis(x,rad,a,.0006)
                r=K.ray_cast(point,(0,-1,0),.003)[0]
                if r is None or not -.00029<r[1]<-.00024:raise ValueError("coplanar gasket wall seat missing")
                mount+=1
        for j,q in enumerate(bore_centers(x)):
            f=tree(Q(side+f" concealed fastener {j+1}"));xc,_,zc=q
            if not F0.overlap(f) or C.overlap(f) or K.overlap(f):
                raise ValueError(f"digital screw head, plate seat and cover contacts {(bool(F0.overlap(f)),bool(C.overlap(f)),bool(K.overlap(f)))}")
            for a in np.linspace(0,2*pi,8,endpoint=False):
                for r in (.0009,.0018,.00265):
                    o=(xc+r*cos(a),-.0105,zc+r*sin(a))
                    if F0.ray_cast(o,(0,1,0),.011)[0] is not None:raise ValueError("a clearance bore is blocked by a solid plate")
                    ports+=1
                o=(xc+.0042*cos(a),-.0105,zc+.0042*sin(a))
                if F0.ray_cast(o,(0,1,0),.011)[0] is None:raise ValueError("screw hole missing plate rim")
            a=f.ray_cast((xc,-.016,zc),(0,1,0),.013)[0]
            d=f.ray_cast((xc+.00266,-.016,zc),(0,1,0),.013)[0]
            if a is None or d is None or a[1]-d[1]<.0010:raise ValueError("fastener needs a genuine recessed drive")
            slots+=1
        for a in np.linspace(0,2*pi,23,endpoint=False):
            ox,oy,oz=axis(x,.009,a,.0001)
            if T.ray_cast((ox,oy,oz),(0.,-1.,0.),.0244)[0] is not None:
                raise ValueError("short straight portion of return must have open tube lumen at back")
            if T.ray_cast(axis(x,.01355,a,.0001),(0,-1,0),.009)[0] is None:
                raise ValueError("metal return wall is missing")
    for x in np.linspace(-.105,.105,15):
        g=T.ray_cast((float(x),.00043,ZC),(0.,-1.,0.),.096)[0]
        if g is None or not .063<abs(g[1])<.069:raise ValueError("bath wall stand-off behind central grip lost")
        near.append(-g[1]*1e3)
    for x in (-.097,0.,.097):
        for a in RECESSES:
            vals=[]
            for l in (-.145,0.,.145):
                u=a+l;d=(0.,cos(u),sin(u))
                o=(x,Y0+.032*d[1],ZC+.032*d[2])
                h=T.ray_cast(o,(0.,-d[1],-d[2]),.024)[0]
                if h is None:raise ValueError("localized grip geometry is missing")
                vals.append(hypot(h[1]-Y0,h[2]-ZC))
            q=(sum(vals[::2])*.5-vals[1])*1e3
            if not .72<q<1.23:raise ValueError(f"shaft flutes became smooth or too deep {q}")
            profile.append(round(q,4))
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            m,v,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if m!=b"glTF" or v!=2 or n!=p.stat().st_size:raise ValueError("GLB binary payload corrupt")
            d=json.loads(f.read(l))
        ims=d.get("images",[])
        if len(ims)!=2 or any("bufferView" not in a for a in ims):raise ValueError("packed staged two metal profiles lost")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),welded_vertices=nv,actual_closed_parts=len(obs),
        open_bore_path_rays=ports,short_hollow_lumen_witnesses=46,blind_driver_recesses=slots,
        nearly_coplanar_wall_witnesses=mount,clear_shroud_translation_checks=sweep,central_grip_gap_mm=[round(min(near),3),round(max(near),3)],
        flute_recess_depth_range_mm=[min(profile),max(profile)],dark_flute_faces_or_triangles=grain,
        wall_support_or_real_load_not_tested=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original independent wall bath rail digital prop. No actual installation, fitting, load, compliance or slip test; walls, exploded layout and tiles appear only in renders."
    O[0]["references"]="KOHLER K-33457 and Moen R8948P product-type references, original model and finish."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def backdrop_box(name,loc,dim,mat,bevel):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=loc);o=bpy.context.object;o.name="Backdrop only "+name;o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);o.hide_select=True
    if bevel:
        b=o.modifiers.new("Quiet tile edge","BEVEL");b.width=bevel;b.segments=3
        w=o.modifiers.new("Round light","WEIGHTED_NORMAL");w.keep_sharp=True
    return o

def context_wall():
    grout=shade("scene grout","render-only almond grout",(.157,.126,.097),.92,.0)
    backdrop_box("clay wall with grout", (0.,.017,-.041),(1.8,.034,1.22),grout,0.)
    tones=((.30,.219,.157),(.296,.210,.145),(.284,.210,.159),(.242,.223,.161),(.288,.203,.151))
    t=[shade("temp tone "+str(i),"render-only limestone tile "+str(i),c,.60+.016*i,.0)
           for i,c in enumerate(tones)]
    for i in range(-2,3):
        for j in range(-4,5):
            x=j*.208+.093*(i%2)+.012
            z=i*.142-.044
            backdrop_box("handglaze field", (x,.009,z),(.206,.018,.140),t[(3*j+4*i+(j*i)%3)%len(t)],.00118)
    soft=shade("stone ledge","render-only aged oat stone",(.253,.209,.157),.82,.0)
    backdrop_box("tile nib visible below reference prop",(0.,-.049,-.275),(1.48,.147,.044),soft,.005)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,obs=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    m=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.088,.064,.050,1.);m.inputs["Roughness"].default_value=.935
    m.inputs["Specular IOR Level"].default_value=.21
    f.location.z=-.438
    aim=(0.,-.055,.004);X=0.
    if view in ("hero","installed"):
        if view=="installed":context_wall()
        else:
            q=shade("terracotta plane","render-only smoked clay backing",(.104,.076,.066),.90,.0)
            backdrop_box("portrait backing", (0.,.016,0.),(1.6,.032,1.26),q,0.)
    else:
        # Separated as an exploded-view inset, not an installation step.
        cap=next(o for n,o in obs.items() if "right floating" in n);cap.location+=Vector((.042,-.028,.073))
        X=.213;aim=(X,-.047,.019)
        q=shade("studio plate surround","render-only greige graphite backdrop",(.068,.064,.060),.92,.0)
        backdrop_box("exploded plate surround", (0.,.017,0.),(1.6,.034,1.1),q,0.)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.58,"flange":-1.82,"installed":-1.67}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.17
    w.inputs["Color"].default_value=(.25,.219,.186,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(X-.285,-.430,.282);o.data.energy=59. if view!="flange" else 36.3
            o.data.size=.505;o.data.size_y=.098;o.data.color=(1.,.909,.787)
        elif o.location.y>0:
            o.location=(X+.301,-.240,-.144);o.data.energy=15.4
            o.data.size=.309;o.data.size_y=.085;o.data.color=(.867,.930,1.)
        else:
            o.location=(X+.260,-.390,.245);o.data.energy=18.3;o.data.size=.247;o.data.size_y=.132
            o.data.color=(1.,.963,.899)
        orient(o,aim)
    views={"hero":((.274,-.648,.179),aim,.624,.61),
           "flange":((X+.124,-.267,.106),aim,.268,.78),
           "installed":((.382,-.991,.232),(0.,-.056,-.053),.810,.73)}
    pos,point,scale,r=views[view];cam.location=pos;orient(cam,point);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*r);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","flange","installed"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
