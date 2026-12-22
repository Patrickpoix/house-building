"""H355 direct-ceramic adult riser with independently modeled side clamps.

Etac My-Loo/Hi-Loo and Drive Secure Lock product photographs are typology
references only. Original layered raised adult aperture, twin manual thumb
wheels and padded side jaws. One exact A115 dry digital fixture is verified;
no clinical benefit, retention, capacity, transfer instruction, installation,
medical safety, universal compatibility or user depiction.
"""
from pathlib import Path
from functools import lru_cache
from math import sin,cos,pi,sqrt
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H355"
Y0=-.104
Z0=.4183
CY=-.0139
CZ=-.0138
OLD="坐便器_连体陶瓷壳与盆腔"
OLD_SEAT="坐便器_独立座圈"
PAD_POS=((- .152,-.061),( .152,-.061),(-.159,.084),(.159,.084))
M={}
N=232

def E(t):
    u=max(0.,min(1.,float(t)));return u*u*(3.-2.*u)

def cyc(n,q=True):
    return [(i,(i+1)%n) for i in range(n if q else n-1)]

def rx(a,w,h0,h1,p=2.0):
    q=sin(a);l=h0 if q<0 else h1
    return (abs(cos(a)/w)**p+abs(q/l)**p)**(-1/p)

def outer(a):
    return rx(a,.2046,.2255,.2137,2.22)

def inner(a):
    return rx(a,.1297,.1597,.1815,2.05)

def grip(x,y):
    return .00230*(1.-abs(y/.228))+.00082*cos(6.1*x)*cos(5.2*y)

def union_rings(P,fn,n=N,solid=False,uv_mode=False):
    v=[];f=[];u=[]
    for z,r in P:
        v.extend(tuple(fn(z,r,t*2*pi/n)) for t in range(n))
    J=len(P)
    for i,j in cyc(J,not solid):
        for k,l in cyc(n):
            f.append((i*n+k,i*n+l,j*n+l,j*n+k))
            if uv_mode:u.append(tuple((.5+v[a][0]/.441,.5+v[a][1]/.512) for a in f[-1]))
            else:u.append(((i/J,k/n),(i/J,(k+1)/n),((i+1)/J,(k+1)/n),((i+1)/J,k/n)))
    if solid:
        for j in (0,J-1):
            c=len(v);v.append(tuple(np.asarray(v[j*n:(j+1)*n]).mean(0)))
            for i,k in cyc(n):
                f.append((j*n+i,j*n+k,c))
                u.append(((.5+.47*cos(2*pi*i/n),.5+.47*sin(2*pi*i/n)),(.5+.47*cos(2*pi*k/n),.5+.47*sin(2*pi*k/n)),(.5,.5)))
    return v,f,u,[0]*len(f)

def body():
    P=((.00370,.558),(.00370,.765),(.00464,.829),(.00715,.897),(.0121,.937),
       (.0182,.961),(.025,.978),(.0393,.997),(.0580,1.),(.0776,.988),(.0899,.955),
       (.0952,.905),(.09826,.830),(.09836,.700),(.09683,.558),(.09517,.413),(.0939,.286),
       (.0918,.175),(.0884,.099),(.0848,.048),(.07993,.020),(.07326,.013),(.06710,.009),
       (.06001,.012),(.04224,.026),(.02644,.057),(.01303,.086),(.00629,.131),
       (.00408,.225),(.00370,.370))
    def fn(z,t,a):
        x=inner(a)+(.008+.002*sin(a))*E((.090-z)/.082)
        y=outer(a);r=x+(y-x)*t
        xx=r*cos(a);yy=r*sin(a)
        return xx,yy,z+grip(xx,yy)*E((z-.035)/.053)
    return union_rings(P,fn)

def band():
    P=((.01012,.931),(.01036,.960),(.01245,.976),(.01627,.981),(.0198,.981),
       (.02221,.972),(.02319,.958),(.02354,.930),(.02178,.916),(.01721,.916),(.01365,.920))
    def fn(z,t,a):
        x=inner(a)+.008*E((.090-z)/.082);r=x+(outer(a)-x)*t
        return r*cos(a),r*sin(a),z
    return union_rings(P,fn)

def support(x,y):
    P=((.00111,.22),(.00094,.54),(.00094,.81),(.0013,.923),(.00223,.96),(.00399,.983),
       (.00533,1.),(.00672,.98),(.00738,.924),(.00801,.819),(.00804,.36))
    def d(z,r,a):return (x+.0129*r*cos(a),y+.01655*r*sin(a),z)
    return union_rings(P,d,n=112,solid=True)

def bushing(s):
    P=((.21291,.00649),(.23670,.00648),(.23730,.00709),(.23830,.00802),
       (.23878,.01002),(.23718,.01178),(.23038,.0121),(.21980,.01217),
       (.21722,.0121),(.21442,.01079),(.213,.00891))
    def d(x,r,a):
        sw=.00057*max(0.,cos(9*a))**3*E((r-.008)/.004)
        return s*x,CY+(r+sw)*cos(a),CZ+(r+sw)*sin(a)
    return union_rings(P,d,n=114)

def bridge(s):
    # Molded outer diagonal buttress stays outboard of the A115 enamel rim.
    P=((-.01335,.0072,.00844,.2122),(-.0083,.01067,.01121,.2112),
       (-.00213,.01092,.01195,.2096),(.0088,.01186,.01330,.2062),
       (.01899,.01127,.01415,.20231),(.02744,.01047,.01544,.199),
       (.0374,.01077,.01632,.1956),(.0437,.00994,.01602,.1948),(.04561,.00778,.01477,.1943))
    A=[]
    for z,r,w,x in P:
        A.append([(s*(x+r*cos(a)),CY+w*sin(a),z) for a in np.linspace(0,2*pi,112,endpoint=False)])
    V=[q for t in A for q in t];F=[];u=[];n=112
    for i,j in cyc(len(A),False):
        for k,l in cyc(n):
            F.append((i*n+k,i*n+l,j*n+l,j*n+k))
            u.append(((k/n,i/len(A)),((k+1)/n,i/len(A)),((k+1)/n,j/len(A)),(k/n,j/len(A))))
    for i in (0,len(A)-1):
        k=len(V);V.append((P[i][3]*s,CY,P[i][0]))
        for a,b in cyc(n):
            F.append((i*n+a,i*n+b,k))
            u.append(((.5+.49*cos(a*2*pi/n),.5+.49*sin(a*2*pi/n)),(.5+.49*cos(b*2*pi/n),.5+.49*sin(b*2*pi/n)),(.5,.5)))
    return V,F,u,[0]*len(F)

def spindle(s):
    P=((.19420,.0029),(.19439,.00467),(.19541,.00534),(.19707,.00538),(.19962,.0051),
       (.2031,.00463),(.22622,.00463),(.23440,.00475),(.24010,.00482),(.24187,.00518),
       (.2441,.00528),(.24737,.0050),(.24794,.00387))
    return union_rings(P,lambda x,r,a:(s*x,CY+r*cos(a),CZ+r*sin(a)),n=118,solid=True)

def thread(s):
    v=[];f=[];U=[];q=216;n=24
    for i,t in enumerate(np.linspace(0.,1.,q)):
        x=.2036+.03495*t;phi=t*2*pi*8.35
        s0=np.array((0.,cos(phi),sin(phi)))
        a=np.array((.03495,-.00492*sin(phi)*8.35*2*pi,.00492*cos(phi)*8.35*2*pi));a/=np.linalg.norm(a)
        b=np.cross(a,s0)
        cen=np.array((x,CY+.00492*cos(phi),CZ+.00492*sin(phi)))
        for a in np.linspace(0,2*pi,n,endpoint=False):
            r=.00051+.000035*cos(phi*.96)
            m=cen+r*(s0*cos(a)+b*sin(a))
            v.append((s*m[0],m[1],m[2]))
    for i,j in cyc(q,False):
        for a,b in cyc(n):
            f.append((i*n+a,i*n+b,j*n+b,j*n+a));U.append(((a/n,i/q),((a+1)/n,i/q),((a+1)/n,j/q),(a/n,j/q)))
    for i in (0,q-1):
        z=len(v);v.append(tuple(np.mean(v[i*n:i*n+n],axis=0)))
        for a,b in cyc(n):
            f.append((i*n+a,i*n+b,z));U.append(((.5+.46*cos(a*2*pi/n),.5+.46*sin(a*2*pi/n)),(.5+.46*cos(b*2*pi/n),.5+.46*sin(b*2*pi/n)),(.5,.5)))
    return v,f,U,[0]*len(f)

def dial(s):
    P=((.2410,.00334),(.2412,.00771),(.2420,.01147),(.2441,.01413),(.2479,.01612),
       (.25141,.01658),(.2547,.01635),(.25782,.01573),(.25954,.01367),(.26007,.00998),
       (.26024,.0062),(.26028,.00284))
    def q(x,r,a):
        v=.00155*max(0.,cos(9*a+.36))**2*E((x-.243)/.004)*E((.259-x)/.004)*E((r-.013)/.0039)
        return s*x,CY+(r+v)*cos(a),CZ+(r+v)*sin(a)
    return union_rings(P,q,n=126,solid=True)

def jaw(s,soft=False):
    p=((.18788,.19),(.18766,.62),(.18747,.88),(.18862,.990),(.19039,1.),
       (.19243,.986),(.19437,.93),(.19538,.778),(.19567,.485),(.19587,.22)) if soft else (
       (.19219,.243),(.19227,.641),(.19288,.896),(.19366,1.),
       (.19632,1.032),(.19826,1.004),(.1998,.906),(.20077,.704),(.20186,.527),(.20341,.383),(.20414,.243))
    def fn(x,r,a):
        y=CY+.01562*r*cos(a);z=CZ+.00934*r*sin(a)
        y0=y-CY;z0=z-CZ
        return s*(x+.191*y0-.208*z0+.00055*(y0/.01562)**2),y,z
    return union_rings(p,fn,n=112,solid=True)

def parts():
    P=[(ID+" elevated continuous adult volume",body(),("cream",)),
       (ID+" molded smoked lower shadow trim",band(),("moss",))]
    for i,(x,y) in enumerate(PAD_POS):
        P.append((ID+f" ceramic rim seat receiver {i+1:02d}",support(x,y),("rubber",)))
    for side,s in (("left",-1.),("right",1.)):
        o=ID+" "+side
        P.extend(((o+" open radial guide housing",bushing(s),("bronze",)),
                  (o+" visible clamp mount buttress",bridge(s),("cream",)),
                  (o+" moving clamp spindle",spindle(s),("bronze",)),
                  (o+" real helical spindle crest",thread(s),("bronze",)),
                  (o+" manual ochre dial",dial(s),("clay",)),
                  (o+" jaw carrier swivel pad",jaw(s),("moss",)),
                  (o+" olive jaw contact pad",jaw(s,True),("rubber",))))
    return P

def path115(out):
    return out.parents[2]/"A115"/"A115.glb"

@lru_cache(maxsize=4)
def old_fixture(p):
    with p.open("rb") as f:
        a,b,n,z,k=struct.unpack("<4sIIII",f.read(20))
        if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("could not read actual A115 format")
        d=json.loads(f.read(z));z,k=struct.unpack("<II",f.read(8));B=f.read(z)
        if k!=0x004e4942:raise ValueError("actual A115 geometry buffer absent")
    N0=d["nodes"];parents={j:i for i,n in enumerate(N0) for j in n.get("children",[])}
    def a(i):
        n=d["accessors"][i];p=d["bufferViews"][n["bufferView"]]
        dt={5126:"<f4",5125:"<u4",5123:"<u2",5121:"<u1"}[n["componentType"]];k={"VEC3":3,"SCALAR":1}[n["type"]]
        if p.get("byteStride",k*np.dtype(dt).itemsize)!=k*np.dtype(dt).itemsize:
            raise ValueError("actual local A115 source layout unexpectedly changed")
        return np.frombuffer(B,dtype=dt,count=n["count"]*k,offset=n.get("byteOffset",0)+p.get("byteOffset",0)).reshape(-1,k)
    r=[]
    for key in (OLD,OLD_SEAT):
        i=next(j for j,k in enumerate(N0) if k.get("name")==key);n=N0[i];q=i;t=np.zeros(3)
        while q is not None:
            k=N0[q]
            if any(g in k for g in ("scale","rotation","matrix")):raise ValueError("actual old ceramic/seat basis differed")
            t+=k.get("translation",(0.,0.,0.));q=parents.get(q)
        V=[];F=[]
        for q in d["meshes"][n["mesh"]]["primitives"]:
            P=(a(q["attributes"]["POSITION"]).astype("f8")+t)[:,[0,2,1]].copy();P[:,1]*=-1
            o=len(V);V.extend(tuple(v) for v in P)
            F.extend(tuple(o+int(x) for x in f) for f in a(q["indices"]).reshape(-1,3))
        r.append((V,F))
    return r

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.315
    M[k]=t;return t

def materials(out):
    shade("cream","warm ivory softly cast polymer",(.437,.331,.229),.561,.026)
    shade("moss","dried juniper trim channel",(.147,.201,.142),.672,.025)
    shade("rubber","deep smoked thyme pad backing",(.074,.107,.078),.762,.01)
    shade("bronze","stovetop dark satin bronze",(.303,.204,.129),.469,.68)
    shade("clay","burnt ochre drum knobs",(.371,.157,.087),.622,.022)
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];v=u.T;tw=2*pi
    g=.595+.045*np.sin(tw*(365*u+141*v))*np.cos(tw*(269*u+272*v))+.019*np.sin(tw*(411*u-337*v))
    h=.465+.055*np.cos(tw*(2.9*u+321*v))+.032*np.sin(tw*(123*u-271*v))*np.cos(tw*(109*u+187*v))
    A=image_from_values(ID+" dry contact and ceramic shell finish",g,T/"dry-limestone-molded-rough.png","Non-Color")
    B=image_from_values(ID+" tight satin spindle roughness",h,T/"burnt-metal-roughness.png","Non-Color")
    for k in M:
        f=M[k].node_tree;q=f.nodes.new("ShaderNodeTexImage");q.image=B if k=="bronze" else A
        f.links.new(q.outputs["Color"],f.nodes["Principled BSDF"].inputs["Roughness"])

def mesh(n,g,ks):
    v,f,u,K=g;d=bpy.data.meshes.new(n);d.from_pydata(v,[],f);d.update()
    L=d.uv_layers.new(name="Riser and adjustment contour UV")
    for k in ks:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,q in zip(p.loop_indices,u[j]):L.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    W=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def raw(v):
    V,F=v;return BVHTree.FromPolygons(V,F,all_triangles=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene;return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=20:raise ValueError(f"only original editable ring and clamp components may be exported {len(O)}")
    welded=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("invalid closed independent riser surface "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        flag=0 if any(k in n for k in ("adult volume","shadow trim","guide housing")) else 2
        if chi!=flag or not o.data.uv_layers.active:raise ValueError(f"seal, opening or texture topology lost {n,chi,flag}")
        welded+=len(b.verts);b.free()
    V=np.asarray([tuple(o.matrix_world@v.co) for o in O.values() for v in o.data.vertices])
    dm=np.ptp(V,axis=0)*1e3
    if not (518.<dm[0]<528. and 427.<dm[1]<446. and 126.<dm[2]<141.):
        raise ValueError(f"unexpected independent raised ring bounds {dm}")
    G=lambda s:next(o for n,o in O.items() if s in n)
    O0={n:tree(o) for n,o in O.items()};g=lambda s:O0[G(s).name]
    C=g("adult volume");T=g("shadow trim")
    if not C.overlap(T):raise ValueError("secondary shadow apron no longer seats")
    probes=[];gap=[]
    Z,AS=old_fixture(path115(out));A=raw(Z);B=raw(AS)
    W=Matrix.Translation((0.,Y0,Z0))
    for n,o in O.items():
        if tree(o,W@o.matrix_world).overlap(A):raise ValueError(f"actual ceramic rim penetrated in displayed supporting state {n}")
    for i,(x,y) in enumerate(PAD_POS):
        b=g(f"seat receiver {i+1:02d}")
        if not b.overlap(C):raise ValueError(f"separate ceramic landing part no longer touches raised ring {i}")
        for dx in (-.0078,0.,.0078):
            for dy in (-.0096,0.,.0096):
                q=A.ray_cast((x+dx,y+dy+Y0,.459),(0.,0.,-1.),.078)[0]
                p=b.ray_cast((x+dx,y+dy,-.007),(0.,0.,1.),.014)[0]
                if q is None or p is None or not .00143<p[2]+Z0-q[2]<.00325:
                    raise ValueError(f"actual dedicated ceramic rim pad display datum missing {x,y,dx,dy,p,q}")
                probes.append((p[2]+Z0-q[2])*1e3)
    helix=[]
    open_guides=0
    for s,k in ((-1.,"left"),(1.,"right")):
        H=g(k+" open radial");K=g(k+" visible clamp");S=g(k+" moving clamp")
        F=g(k+" real helical");N=g(k+" manual");l=g(k+" jaw carrier");b=g(k+" olive jaw")
        joins=(C.overlap(K),K.overlap(H),S.overlap(F),S.overlap(N),S.overlap(l),l.overlap(b))
        if not all(joins):raise ValueError(f"separate hardware joint open where unnecessary {k,joins}")
        if H.overlap(S) or H.overlap(F) or H.overlap(N):raise ValueError("free threaded core cannot intersect bore")
        for a in np.linspace(0.,2*pi,16,endpoint=False):
            if H.ray_cast((s*.2103,CY+.0039*cos(a),CZ+.0039*sin(a)),(s,0.,0.),.030)[0] is not None:
                raise ValueError("coaxial moving-shaft passage is actually closed")
            open_guides+=1
        for t in np.linspace(.059,.956,29):
            x=s*(.2036+.03495*t);a=t*2*pi*8.35;c=cos(a);q=sin(a)
            w=(x,CY+.008*c,CZ+.008*q)
            p=F.ray_cast(w,(0.,-c,-q),.005)[0]
            if p is None:raise ValueError("true helical crest absent from expected editable shaft stations")
            r=(p[1]-CY)*c+(p[2]-CZ)*q
            if not .00525<r<.00553:raise ValueError("helical crest replaced or misplaced")
            helix.append(r*1e3)
        for t in (0.,.0019,.0037,.0056,.0073):
            for tag in (" moving clamp"," real helical"," manual"," jaw carrier"," olive jaw"):
                o=G(k+tag);Z0m=Matrix.Translation((s*t,0.,0.))@o.matrix_world
                Q0=tree(o,Z0m);Q1=tree(o,W@Z0m)
                if Q0.overlap(H) or Q1.overlap(A):raise ValueError(f"actual ceramic or screw guide obstructs digital clamp withdrawal {k,t,tag}")
        for dy in (-.010,-.006,-.002,.002,.006,.010):
            for z in (-.0171,-.0139,-.0107):
                p=A.ray_cast((s*.341,Y0+CY+dy,Z0+z),(-s,0,0),.30)[0]
                q=b.ray_cast((s*.175,CY+dy,z),(s,0,0),.047)[0]
                if p is None or q is None or not .00072<abs(q[0])-abs(p[0])<.015:
                    raise ValueError(f"actual bowl flank clearance not in scope of all four visible rubber pads {k,dy,z,p,q}")
                gap.append((abs(q[0])-abs(p[0]))*1000)
    for dz in (.0,.009,.024,.041,.063,.089):
        W0=Matrix.Translation((0.,Y0,Z0+dz))
        if any(tree(o,W0@o.matrix_world).overlap(A) for n,o in O.items()):
            raise ValueError(f"raised ring and old fixture interference before digital lift-away {dz}")
    R=[]
    for a in np.linspace(0,2*pi,36,endpoint=False):
        r=inner(a)-.006
        o=(r*cos(a),r*sin(a),.136)
        if C.ray_cast(o,(0.,0.,-1.),.147)[0] is not None:raise ValueError("wide adult through aperture not genuinely open")
        R.append(o)
    measures=[]
    for theta in (0.,pi/2):
        old=[];new=[]
        for a in (theta,theta+pi):
            dr=np.array((cos(a),sin(a)))
            for mode,L in ((False,old),(True,new)):
                def hit(r):
                    x,y=r*dr
                    if mode:return C.ray_cast((x,y,.126),(0,0,-1),.107)[0] is not None
                    return B.ray_cast((x,y-.098,.484),(0,0,-1),.066)[0] is not None
                lo=.062
                for hi in np.linspace(.071,.242,62):
                    if not hit(hi):lo=hi;continue
                    for j in range(14):
                        m=(hi+lo)*.5
                        if hit(m):hi=m
                        else:lo=m
                    L.append(hi)
                    break
        a,b=sum(old)*1e3,sum(new)*1e3
        if not 242.<b<368. or not .90<b/a<1.04:raise ValueError(f"adult wide aperture must not be a reduced child seat {a,b}")
        measures.append((round(a,3),round(b,3)))
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,b,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("invalid riser GLB")
            d=json.loads(f.read(l))
        if len(d.get("images",[]))!=2 or any("bufferView" not in x for x in d["images"]):raise ValueError("missing two finish images in GLB")
    return dict(format=fmt,dimensions_mm=dm.round(3).tolist(),closed_parts=len(O),welded_vertices=welded,
        actual_reference_A115_glaze_vertices=len(Z[0]),actual_reference_A115_adult_ring_vertices=len(AS[0]),
        generous_adult_aperture_witness_rays=len(R),old_A115_and_new_adult_apertures_mm=measures,
        riser_height_above_actual_bare_rim_mm=round((Z0+float(V[:,2].max())-.417)*1000,4),
        direct_ceramic_base_pad_samples=len(probes),base_pad_digital_gap_mm=[round(min(probes),3),round(max(probes),3)],
        independent_lateral_pad_wall_witnesses=len(gap),digital_ceramic_flank_clearance_mm=[round(min(gap),3),round(max(gap),3)],
        digital_clamp_withdrawal_positions=5,digital_riser_unseated_states=6,open_actuation_guide_rays=open_guides,
        actual_spindle_helix_ray_checks=len(helix),helical_crest_radius_range_mm=[round(min(helix),4),round(max(helix),4)],
        no_force_clinical_performance_or_real_fit_claims=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[mesh(*q) for q in parts()]
    P[0]["scope"]="Original independent full adult-size raised rim and two sliding clamp concept details. Not a child reducer, no force, real fit, installation or clinical benefit claim. A115 remains untouched and does not export."
    P[0]["refs"]="Etac Hi-Loo/My-Loo and Drive Secure Lock published product photos for type evidence; all local geometry, colors, and materials are original."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def fitted(out,sc,O):
    Q=set(sc.objects);bpy.ops.import_scene.gltf(filepath=str(path115(out)),merge_vertices=True)
    S=[o for o in sc.objects if o not in Q]
    lid=[o for o in S if "盖板缓降转轴" in o.name]
    arm=[o for o in S if "座圈缓降转轴" in o.name]
    if len(lid)!=1 or len(arm)!=1 or sum(OLD in o.name for o in S)!=1:
        raise ValueError("actual A115 dry staged fixture lacks original parts")
    L=lid[0];L.matrix_world=L.matrix_world@Matrix.Rotation(-95*pi/180,4,"X")
    def part_of_old_seat(o):
        while o is not None:
            if o==arm[0]:return True
            o=o.parent
        return False
    # The specimen is a bare-ceramic mounting study, not a reducer stacked
    # on the old adult ring. The old original ring subtree is omitted from
    # the temporary image without saving, even though the lid stays visible.
    pre=[o for o in S if part_of_old_seat(o) and o!=arm[0]]
    for o in pre:bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.objects.remove(arm[0],do_unlink=True)
    for o in tuple(sc.objects):
        if o in Q:continue
        if "静态清水面" in o.name:bpy.data.objects.remove(o,do_unlink=True)
        else:o.name="Temporary dry A115 "+o.name
    W=Matrix.Translation((0.,Y0,Z0))
    for o in O.values():o.matrix_world=W@o.matrix_world
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.107,.083,.065,1.)
    m.inputs["Roughness"].default_value=.914;m.inputs["Specular IOR Level"].default_value=.219
    floor.location.z=-.039
    if view=="fitted":floor.location.z=-.0001;fitted(out,sc,O)
    if view=="clamp":
        for n,o in O.items():
            if "right" not in n:continue
            if "manual ochre" in n:o.location+=Vector((.040,-.004,.013))
            if "jaw carrier" in n or "jaw contact" in n:o.location+=Vector((-.024,-.015,-.017))
    V={"hero":((.563,-.480,.481),(0.,-.005,.037),.647,.87),
       "clamp":((.432,-.348,.205),(.208,-.008,.008),.341,.77),
       "fitted":((.575,-.824,.830),(0.,-.114,.478),.804,.90)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.50,"clamp":-1.64,"fitted":-1.79}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.182
    w.inputs["Color"].default_value=(.260,.225,.191,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            off=(-.406,-.388,.477) if view!="clamp" else (-.187,-.246,.205)
            o.data.energy=99. if view!="clamp" else 30.8
            o.data.size=.467 if view!="clamp" else .229
            o.data.size_y=.173 if view!="clamp" else .096
            o.data.color=(1.,.907,.794)
        elif o.location.y>0:
            off=(.429,.222,.368) if view!="clamp" else (.194,-.023,.150)
            o.data.energy=68. if view!="clamp" else 20.1
            o.data.size=.345 if view!="clamp" else .175
            o.data.size_y=.162 if view!="clamp" else .081
            o.data.color=(.896,.953,1.)
        else:
            off=(.397,-.354,.166) if view!="clamp" else (.160,-.198,.064)
            o.data.energy=27.4 if view!="clamp" else 9.3
            o.data.size=.285;o.data.size_y=.120
        o.location=tuple(x+y for x,y in zip(A,off));orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","clamp","fitted"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
