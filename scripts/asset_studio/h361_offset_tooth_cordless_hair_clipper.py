"""H361 original cordless-form haircut clipper with alternate visible comb teeth.

Official Wahl cordless home clipper and Panasonic dual stationary/moving
blade photos establish the function. Warm juniper housing, cinnamon tactile
parts, satin nickel structural throat, independent wide fixed and narrower
reciprocating tooth plates, and a removable shallow sandstone comb. This is
a disabled digital prop; no battery, circuitry, motor sizing, cut length,
vibration, mechanical reliability or safety rating is asserted.
"""
from pathlib import Path
from math import sin,cos,pi,copysign
import argparse,json,re,struct,sys
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H361"
BODY="juniper contoured main shell"
COLLAR="dark champagne throat reveal"
FIX="stationary 29 tooth satin comb"
SLIDE="reciprocating 25 tooth ceramic look plate"
GUIDE="optional 15 tooth sandstone guide"
FL="left protective guide side runner"
FR="right protective guide side runner"
PL="left fixed fastening screw"
PR="right fixed fastening screw"
PARK=(.071,.002,-.0018)
TRAVEL=.00104
M={}
STATIONS=((- .0828,.0157,.0091,-.0005),(-.077,.0191,.0119,-.0001),(-.063,.0207,.0149,.0006),
          (-.046,.0208,.0156,.0010),(-.026,.0190,.0144,.0011),(-.007,.0187,.0137,.0008),
          (.012,.0204,.0146,.0003),(.029,.0231,.0152,.0000),(.043,.0244,.0147,-.0003),
          (.054,.0255,.0139,-.0006),(.061,.0249,.0126,-.0003),(.067,.0235,.0103,.0005),
          (.070,.0226,.0096,.0007))

def ss(t):
    q=max(0.,min(1.,t));return q*q*(3.-2.*q)

def dims(y):
    for a,b in zip(STATIONS,STATIONS[1:]):
        if y<=b[0]:
            t=ss((y-a[0])/(b[0]-a[0]))
            return tuple(p*(1.-t)+q*t for p,q in zip(a[1:],b[1:]))
    return STATIONS[-1][1:]

def ex(y):
    return 2.42+.385*ss((y+.065)/.115)

def surf(y,x):
    w,h,z=dims(y);n=ex(y)
    u=max(0.,1.-min(1.,abs(x/w))**n)
    return z+h*u**(1./n)

def orb(y,r,a):
    w,h,z=dims(y);n=2./ex(y)
    return (r*w*copysign(abs(cos(a))**n,cos(a)),y,z+r*h*copysign(abs(sin(a))**n,sin(a)))

def rings(P,fn,n=176,wrap=False):
    v=[fn(y,r,2*pi*k/n) for y,r in P for k in range(n)]
    f=[];u=[];J=len(P);K=[]
    for i in range(J if wrap else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n;f.append((i*n+a,i*n+b,j*n+b,j*n+a))
            u.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
            K.append(0)
    if not wrap:
        for j in (0,J-1):
            k=len(v);v.append(tuple(np.mean(v[j*n:(j+1)*n],axis=0)))
            for a in range(n):
                b=(a+1)%n;f.append((j*n+a,j*n+b,k))
                u.append(tuple((.5+.451*cos(2*pi*p/n),.5+.451*sin(2*pi*p/n)) for p in (a,b))+((.5,.5),))
                K.append(0)
    return v,f,u,K

def shell():
    # Blind rear connector recess plus an actual open neck / fixed mount seat.
    P=[(-.0807,.11),(-.0807,.214),(-.0810,.269),(-.0816,.296),(-.0822,.301),
       (-.0830,.321),(-.0835,.355),(-.0837,.406),(-.0837,.651),(-.0830,.784),
       (-.0817,.888),(-.0798,.946),(-.0776,.978),(-.0759,.995)]
    P.extend((y,1.) for y in np.linspace(-.074,.0612,92))
    P.extend(((.0636,.999),(.0647,.997),(.06633,.991),(.06724,.981),
              (.06776,.963),(.06801,.940),(.06806,.897),(.06792,.874),
              (.06762,.852),(.0668,.836),(.0642,.827),(.0620,.818),(.0584,.799),
              (.0556,.780),(.0543,.752),(.0534,.683),(.0533,.429),(.0533,.191)))
    v,f,u,K=rings(P,orb,n=208)
    for j,k in enumerate(f):
        z=sum(v[i][2] for i in k)/len(k);y=sum(v[i][1] for i in k)/len(k)
        if (z<.0024+.0018*sin(21*y) and y<.0608) or j>=len(f)-208:K[j]=1
    return v,f,u,K

def collar():
    P=((.05657,.951),(.05657,.988),(.05691,1.007),(.05836,1.013),(.06166,1.010),
       (.0640,1.011),(.06579,1.009),(.06702,.995),(.06788,.972),(.06836,.942),
       (.06831,.913),(.06803,.896),(.06772,.903),(.06632,.924),(.06439,.938),
       (.06193,.949),(.05956,.949),(.0570,.949))
    return rings(P,orb,n=200,wrap=True)

def throat():
    P=((.0568,.600),(.05713,.705),(.05844,.822),(.0600,.840),(.06298,.844),
       (.0666,.854),(.06755,.880),(.0689,.938),(.0700,.942),(.07157,.906),
       (.07275,.840),(.07315,.778),(.07322,.514),(.07322,.218))
    def fun(y,r,a):
        x,z,c=dims(y)
        p=2./2.57
        return (1.035*x*r*copysign(abs(cos(a))**p,cos(a)),y,.0017+1.005*z*r*copysign(abs(sin(a))**p,sin(a)))
    return rings(P,fun,n=184)

def button(which=0):
    if which==0:
        Y=-.0072;L=.0108;W=.0069
    elif which==1:
        Y=-.0072;L=.00892;W=.00528
    else:
        Y=.0174;L=.00112;W=.00265
    p=((-.00019,.22),(-.00022,.75),(-.00022,.927),(-.00016,.981),(-.00004,1.),
       (.00012,1.),(.00021,.985),(.00034,.953),(.00041,.914),(.00040,.843),(.00039,.46),(.00038,.18))
    if which==1:
        p=((.00019,.20),(.00017,.89),(.00020,.959),(.000297,.982),(.000425,1.),
           (.000566,1.),(.000712,.980),(.000852,.941),(.000932,.856),(.000958,.710),
           (.000912,.50),(.000861,.18))
    def pos(z,r,a):
        s=.758;yy=Y+L*r*copysign(abs(cos(a))**s,cos(a));x=W*r*copysign(abs(sin(a))**s,sin(a))
        return x,yy,surf(yy,x)+z
    return rings(p,pos,n=160 if which!=2 else 96)

def saddle():
    p= ((-.00034,.055),(-.000331,.74),(-.000286,.917),(-.000229,.966),(-.000114,.989),
        (.000032,1.),(.000201,1.),(.000288,.988),(.000319,.973),(.000368,.94),
        (.000383,.887),(.000394,.830),(.000400,.779),(.000415,.72),(.000423,.65),
        (.000432,.592),(.000443,.526),(.000450,.46),(.000455,.395),(.000459,.33),
        (.000462,.265),(.000465,.201),(.000466,.137),(.000461,.075),(.00046,.04))
    rest=p[10:];dense=np.linspace(rest[0][1],rest[-1][1],82)
    height=np.interp(dense,[q[1] for q in rest][::-1],[q[0] for q in rest][::-1])
    p=p[:10]+tuple(zip(height,dense))
    def fun(z,r,a):
        yy=-.0465+.0224*r*copysign(abs(cos(a))**.721,cos(a))
        x=.01357*r*copysign(abs(sin(a))**.732,sin(a))
        w=z-.00016*(.5+.5*cos(2*pi*(yy+.39*x)/.00243))**5*ss(z/.00036)*ss((1.-r)/.22)
        return x,yy,surf(yy,x)+w
    return rings(p,fun,n=284)

def port():
    p=((-.08558,.00112),(-.08536,.00104),(-.08470,.00104),(-.08385,.00105),
       (-.08324,.00112),(-.08282,.00136),(-.08262,.00165),(-.08262,.00265),
       (-.08292,.00291),(-.08323,.00314),(-.08372,.00323),(-.08467,.00320),
       (-.08529,.00314),(-.08573,.00302),(-.08593,.00273),
       (-.08604,.00249),(-.08604,.00154),(-.08590,.00124))
    def f(y,r,a):
        return .00138+1.55*r*copysign(abs(cos(a))**.76,cos(a)),y,-.0005+.665*r*copysign(abs(sin(a))**.76,sin(a))
    return rings(p,f,n=144,wrap=True)

def port_blank():
    p=((- .08214,.00061),(-.08210,.00142),(-.08201,.00175),(-.0818,.00192),
       (-.08104,.00189),(-.08071,.00174),(-.08064,.00065))
    return rings(p,lambda y,r,a:(.00138+1.45*r*cos(a),y,-.0005+.60*r*sin(a)),n=96)

def front(spec):
    if spec=="fixed":return (.02306,29,.06535,.07918,.08911)
    if spec=="moving":return (.02020,25,.07285,.07913,.08719)
    return (.02465,15,.07095,.07740,.09845)

def crown_y(x,sp):
    w,n,a,b,c=front(sp)
    t=(x/w*.5+.5)*n
    q=abs(t-(int(t)+.5))*2
    q=min(1.,q)
    # Continuous structural silhouette with a narrow root, rounded shoulders
    # and socket gaps, not loose tooth proxies arranged on a painted strip.
    if sp=="guide":f=1.-ss((q-.442)/.375)
    elif sp=="fixed":f=1.-ss((q-.438)/.435)
    else:f=1.-ss((q-.421)/.454)
    z=(x/w)**2
    return b+f*((c-b)-.00072*z)-(.00019*z**2)

def interface(y):
    return .01092-.202*max(0.,y-.0728)-.033*max(0.,y-.0821)

def blade_z(y,r,sp):
    if sp=="fixed":return interface(y)-(.00173-.00125*ss((y-.078)/.0116))*(1.-r)
    if sp=="moving":return interface(y)+.000144+(.00126-.00081*ss((y-.077)/.011))*r
    return .00795-1.02*(.0048*ss((y-.073)/.018))-(.00215-.00084*ss((y-.084)/.011))*(1.-r)

def wrap_shift(g,m):
    v,f,u,k=g
    return [tuple(a+b for a,b in zip(p,m)) for p in v],f,u,k

def comb(sp):
    w,N,y0,y1,y2=front(sp);nx=N*18+1
    X=np.linspace(-w,w,nx);J=(0.,.09,.23,.38,.55,.69,.78,.87,.924,.967,.988,1.0)
    k0=(.00016 if sp=="fixed" else (.00012 if sp=="moving" else .00023))
    V=[];F=[];U=[];K=[];H=len(J);T=nx*H
    for r in (0.,1.):
        for ix,x in enumerate(X):
            yf=crown_y(x,sp)
            for k,o in enumerate(J):
                zY=y0+(yf-y0)*o
                if r==1.:zY-=k0*ss((o-.924)/.076)
                elif sp!="moving":zY-=.00006*ss((o-.967)/.033)
                zz=blade_z(zY,r,sp)
                # Soft bevel in XY; the z separation and distinct edges are real.
                zz+=(-1. if r else 1.)*.000075*(ss((o-.965)/.035)+ss((abs(x)/w-.994)/.006))
                V.append((float(x),float(zY),float(zz)))
    def put(p,c=0):
        F.append(p);K.append(c)
        v0=[]
        for j in p:v0.append((.5+V[j][0]/.058,(V[j][1]-.062)/.045))
        if max(q[1] for q in v0)-min(q[1] for q in v0)<1.e-8:
            v0=[(.013,.013),(.022,.013),(.022,.022),(.013,.022)]
        U.append(tuple(v0))
    for r in (0,1):
        o=r*T
        for i in range(nx-1):
            for j in range(H-1):
                p=o+i*H+j
                put((p,p+1,p+1+H,p+H),int(j>=H-3 and sp!="guide"))
    for i in range(nx-1):
        for j in (0,H-1):
            p=i*H+j
            put((p,p+H,p+H+T,p+T),1 if sp!="guide" and j==H-1 else 0)
    for i in (0,nx-1):
        for j in range(H-1):
            p=i*H+j;put((p,p+1,p+1+T,p+T),0)
    return V,F,U,K

def fastener(s):
    p=((.00990,.00059),(.01004,.00106),(.01014,.00134),(.01029,.00151),
       (.01069,.00157),(.01098,.00154),(.01123,.00146),(.011399,.00131),
       (.01143,.001104),(.01142,.00058))
    def fn(z,r,a):
        # Real recessed centered drive rather than a texture silhouette.
        g=.00024*ss((z-.01111)/.00032)*(1.-ss(r/.0015))
        n=abs(sin(a))+.18*abs(cos(a))
        return s*.01465+r*cos(a),.07062+r*sin(a),z-g*n
    return rings(p,fn,n=136)

def shoe(s,kind):
    # Tapered independent folded side steel / removable accessory mounting runner.
    if kind=="rail":
        p=((.0669,.43),(.06708,.61),(.06765,.832),(.0682,.945),(.0691,.999),
           (.0713,1.),(.0754,.995),(.0786,.963),(.0811,.848),(.08242,.67),(.0826,.47))
        xin=.02286;z0=.0090
        def fun(y,r,a):
            q=2./3.2
            return s*(xin+.00158*r*copysign(abs(cos(a))**q,cos(a))),y,z0+.00170*r*copysign(abs(sin(a))**q,sin(a))
    else:
        p=((.06555,.45),(.06575,.634),(.0662,.832),(.06742,.945),(.0699,.986),
           (.07411,1.),(.0785,.983),(.0824,.924),(.08463,.74),(.0849,.52))
        xin=.02490;z0=.00834
        def fun(y,r,a):
            q=2./3.1;w=1.-.12*ss((y-.077)/.009)
            return s*(xin+.00145*r*copysign(abs(cos(a))**q,cos(a))),y,z0+w*.00363*r*copysign(abs(sin(a))**q,sin(a))
    return rings(p,fun,n=128)

def guard_block(s):
    p=((.06730,.37),(.06767,.63),(.06849,.90),(.06924,.99),(.07022,1.0),(.07153,1.),
       (.07202,.992),(.07263,.890),(.07303,.706),(.07314,.586))
    def m(y,r,a):
        t=2./2.45
        return s*(.02320+.00227*r*copysign(abs(cos(a))**t,cos(a))),y,.00540+.00232*r*copysign(abs(sin(a))**t,sin(a))
    return rings(p,m,n=128)

def parts():
    B=[(BODY,shell(),("moss","dark"),2),(COLLAR,collar(),("bronze",),0),
       ("neck mounting shoulder",throat(),("dark","bronze"),2),(FIX,comb("fixed"),("steel","lapped"),2),
       (SLIDE,comb("moving"),("onyx","onyx edge"),2),(PL,fastener(-1.),("steel",),2),(PR,fastener(1.),("steel",),2),
       ("left fixed wear rail",shoe(-1.,"rail"),("steel",),2),("right fixed wear rail",shoe(1.,"rail"),("steel",),2),
       ("cinnamon switch surround",button(0),("clay",),2),("dark outlined switch shuttle",button(1),("dark",),2),
       ("covered small unlit indicator",button(2),("honey",),2),("rubber belly glove saddle",saddle(),("dark",),2),
       ("encased shallow charge slot",port(),("bronze",),0),("blind matte connector backing",port_blank(),("dark",),2),
       (GUIDE,wrap_shift(comb("guide"),PARK),("sand","sand"),2),
       (FL,wrap_shift(shoe(-1.,"guide"),PARK),("sand",),2),(FR,wrap_shift(shoe(1.,"guide"),PARK),("sand",),2),
       ("left accessory spring catch",wrap_shift(guard_block(-1.),PARK),("clay",),2),
       ("right accessory spring catch",wrap_shift(guard_block(1.),PARK),("clay",),2)]
    return [("H361 "+n,g,m,k) for n,g,m,k in B]

def materials(out):
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1600,dtype=np.float32)[None,:];v=np.linspace(0.,1.,448,dtype=np.float32)[:,None]
    g=.572+.034*np.cos(2*pi*(161*u-74*v))+.046*np.sin(2*pi*(332*u+219*v))+.012*np.cos(2*pi*(275*u-219*v))
    b=.422+.05*np.cos(2*pi*(4.7*u+339*v))+.033*np.sin(2*pi*(132*u-98*v))
    r=.684+.057*np.sin(2*pi*(244*u+82*v))+.022*np.cos(2*pi*(115*u-94*v))
    g=image_from_values(ID+" matte dry case paint",g,T/"case-matte-rough.png","Non-Color")
    b=image_from_values(ID+" machined draw grain",b,T/"machined-bright-rough.png","Non-Color")
    r=image_from_values(ID+" pad microvoids",r,T/"molded-grip-rough.png","Non-Color")
    for k,n,c,ro,me,im in (("moss","soft gunmetal juniper case",(.130,.204,.156),.58,.054,g),
         ("dark","smoked espresso silicone",(.066,.061,.047),.71,.026,r),
         ("bronze","warm desaturated neck trim",(.350,.251,.163),.43,.74,b),
         ("clay","toasted cinnamon detail",(.276,.120,.066),.602,.048,g),
         ("steel","satin roasted silver fixed blade",(.457,.402,.341),.40,.914,b),
         ("lapped","finely polished working teeth",(.556,.511,.421),.412,.89,b),
         ("onyx","smoked ochre moving tooth plate",(.220,.153,.100),.511,.39,g),
         ("onyx edge","muted bronze upper travel lip",(.328,.235,.145),.471,.42,g),
         ("honey","unlit amber charge witness",(.295,.172,.061),.361,.028,None),
         ("sand","warm sandstone guide",(.406,.276,.166),.621,.039,g)):
        m=bpy.data.materials.new(ID+" "+n);m.use_nodes=True;m.diffuse_color=(*c,1.)
        f=m.node_tree;p=f.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
        p.inputs["Roughness"].default_value=ro;p.inputs["Metallic"].default_value=me;p.inputs["Specular IOR Level"].default_value=.26
        if im:
            u0=f.nodes.new("ShaderNodeTexImage");u0.image=im;f.links.new(u0.outputs["Color"],p.inputs["Roughness"])
        M[k]=m

def mesh(n,g,ks,e):
    V,F,U,K=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    uv=d.uv_layers.new(name="H361 shade and cutting face UV")
    for k in ks:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,q in zip(p.loop_indices,U[j]):uv.data[i].uv=q
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),use_scripts=False,load_ui=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update();s=bpy.context.scene
    return s,{o.name:o for o in s.objects if o.type=="MESH"}

def get(O,k):
    q=[o for n,o in O.items() if k in n]
    if len(q)!=1:raise ValueError(f"missing or duplicate part {k}")
    return q[0]

def tree(o,m=(0.,0.,0.)):
    W=Matrix.Translation(m)@o.matrix_world
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def accessory(n):
    return any(k in n for k in (GUIDE,FL,FR,"accessory spring catch"))

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=20:raise ValueError("detached dark housing and guide morphology lost")
    nv=0;V=[]
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        goal=0 if any(k in n for k in (COLLAR,"encased shallow charge slot")) else 2
        if chi!=goal or any(not e.is_manifold for e in b.edges) or b.calc_volume(signed=True)<=0 or any(p.calc_area()<1.e-16 for p in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"closed case or teeth mesh invalid {n,chi,goal}")
        nv+=len(b.verts)
        if not accessory(n):V.extend(tuple(o.matrix_world@p.co) for p in o.data.vertices)
        b.free()
    X=np.ptp(V,axis=0)*1e3
    if not (50.<X[0]<53. and 173.<X[1]<178. and 30.<X[2]<33.):
        raise ValueError(f"wrong full scale outer body {X}")
    B=tree(get(O,BODY));N=tree(get(O,"neck mounting shoulder"));C=tree(get(O,COLLAR));F=tree(get(O,FIX));S=get(O,SLIDE)
    if not B.overlap(N) or not C.overlap(B) or not N.overlap(F):raise ValueError("fixed visible body seams and front shoulder not physically seated")
    r0=tree(get(O,"left fixed wear rail"));r1=tree(get(O,"right fixed wear rail"))
    if not r0.overlap(F) or not r1.overlap(F):raise ValueError("edge guide disconnected")
    p0=tree(get(O,PL));p1=tree(get(O,PR))
    if not p0.overlap(F) or not p1.overlap(F):raise ValueError("fixed blade screws are floating")
    slot=tree(get(O,"encased shallow charge slot"));col=tree(get(O,"blind matte connector backing"))
    if not B.overlap(slot) or not B.overlap(col):raise ValueError("charge opening or internal recess backing floats")
    pw=[]
    for x in (-.00078,-.00046,0.,.00043,.00079):
        for z in (-.00037,0.,.00035):
            raw=(.00138+x,-.090,-.00050+z)
            p=slot.ray_cast(raw,(0.,1.,0.),.011)[0]
            a=col.ray_cast(raw,(0.,1.,0.),.011)[0]
            if p is not None or a is None or not -.083<a[1]<-.0814:
                raise ValueError("decorative charge slot missing real blind recess")
            pw.append((a[1]+.08604)*1e3)
    teeth={};war=[]
    for typ in ("fixed","moving","guide"):
        obj=get(O,{"fixed":FIX,"moving":SLIDE,"guide":GUIDE}[typ])
        e=tuple(-q for q in PARK) if typ=="guide" else (0.,0.,0.)
        T=tree(obj,e);w,n,a,b,c=front(typ);ny=b+.61*(c-b)
        hit=0;gap=0
        for i in range(n):
            x=-w+(i+.5)*(2*w/n)
            for j in (-.14,0.,.14):
                p=T.ray_cast((x+j*(2*w/n),ny,.021),(0.,0.,-1.),.027)[0]
                if p is None:raise ValueError(f"nonexistent actual convex tooth {typ,i,j}")
                hit+=1
            if i:
                x=-w+i*(2*w/n)
                for j in (-.075,0.,.075):
                    p=T.ray_cast((x+j*(2*w/n),ny,.021),(0.,0.,-1.),.027)[0]
                    if p is not None:raise ValueError(f"fake valley, no true opening between teeth {typ,i,j}")
                    gap+=1
        teeth[typ]=[n,hit,gap]
    for x in np.linspace(-TRAVEL,TRAVEL,11):
        T=tree(S,(x,0.,0.))
        if any(T.overlap(b) for b in (F,r0,r1,p0,p1,N)):
            raise ValueError(f"lateral cut plate motion binding to fixed plate or guide {x}")
        probes=[]
        for i in range(1,24):
            u=-.0202+(i+.5)*(.0404/25)
            for y in (.0743,.0762,.0789,.0812,.0823):
                a=F.ray_cast((u+x,y,.017),(0.,0.,-1.),.015)[0]
                b=T.ray_cast((u+x,y,.003),(0.,0.,1.),.018)[0]
                if a is None or b is None:continue
                c=(b[2]-a[2])*1e3
                if not .073<c<.282:raise ValueError(f"actual slider working face gap outside proof {u,x,y,c}")
                probes.append(c)
        if len(probes)<69:raise ValueError("missing broad blade overlap across backing; teeth deliberately leave additional gaps")
        war.append([x*1e3,len(probes),min(probes),max(probes)])
    Q=tuple(-x for x in PARK)
    G=tree(get(O,GUIDE),Q);A0=tree(get(O,FL),Q);A1=tree(get(O,FR),Q)
    M0=tree(get(O,"left accessory spring catch"),Q);M1=tree(get(O,"right accessory spring catch"),Q)
    if any(G.overlap(q) for q in (F,tree(S))) or not G.overlap(A0) or not G.overlap(A1) or not M0.overlap(A0) or not M1.overlap(A1):
        raise ValueError("matched accessory carrier may not touch the two blade meshes or disconnected guide anatomy")
    if not M0.overlap(N) or not M1.overlap(N):
        raise ValueError("support spring tabs do not actually reach the mounting shoulder")
    lead=[]
    for k in range(1,14):
        x=(2.*(k+.5)/15-1.)*.02465
        def front_at_z(T,start,lo,hi):
            hits=[T.ray_cast((x,start,z),(0.,-1.,0.),.047)[0] for z in np.linspace(lo,hi,26)]
            return max((q[1] for q in hits if q is not None),default=-1.)
        u=front_at_z(F,.103,.0065,.0110)
        g=front_at_z(G,.110,.0019,.0073)
        if min(u,g)>.0:lead.append((g-u)*1e3)
    if len(lead)!=13 or min(lead)<7.3:raise ValueError(f"removable guard does not project ahead of the cut teeth {lead}")
    phases=[]
    for x in (-TRAVEL,0.,TRAVEL):
        T=tree(S,(x,0.,0.));touch=0;tests=0
        for i in range(5,25):
            u=(2.*i/29-1.)*.02306
            p=F.ray_cast((u,.0853,.017),(0.,0.,-1.),.016)[0]
            if p is not None:raise ValueError("true fixed gullet is not open")
            t=T.ray_cast((u,.0853,.017),(0.,0.,-1.),.016)[0]
            touch+=int(t is not None);tests+=1
        phases.append([x*1e3,touch,tests])
    if min(phases[0][1],phases[2][1])-phases[1][1]<5:
        raise ValueError(f"real alternate engagement not visible across combs {phases}")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,j,k=struct.unpack("<4sIIII",f.read(20));J=json.loads(f.read(j))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(J.get("meshes",[]))!=20 or len(J.get("images",[]))<3 or any("bufferView" not in t for t in J["images"]):
            raise ValueError("active local forms or embedded PBR maps lost")
    return {"format":fmt,"closed_objects":len(O),"welded_vertices":nv,"bare_size_mm":np.round(X,6).tolist(),
            "actual_tooth_counts_tip_gullet_rays":teeth,"blade_lateral_poses_gap_mm":war,
            "socket_depth_mm":[min(pw),max(pw)],"stationary_gullet_exposure_with_moving_teeth":phases,"ahead_of_blade_nose_mm":[min(lead),max(lead)],
            "scope":"disabled digital geometry only, no actual blade alignment or user safety claim"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1.
    materials(out);q=[mesh(*p) for p in parts()]
    q[0]["scope"]="Original disabled grooming prop. Two comb teeth arrays and one optional single-guide accessory. No real cutting, battery, force, motor or electric operation."
    q[0]["references"]="https://eu.wahl.com/shop/color-pro-cordless-09649-016 ; https://shop.panasonic.com/products/er-gp80-professional-hair-clipper"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=q[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(A),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    f=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    f.inputs["Base Color"].default_value=(.093,.067,.049,1.)
    f.inputs["Specular IOR Level"].default_value=.173;f.inputs["Roughness"].default_value=.89
    for n,o in O.items():
        if accessory(n):
            if view=="guard":
                o.location+=Vector(tuple(-v for v in PARK))
            else:o.hide_render=True
        elif SLIDE in n and view=="blades":o.location.x+=TRAVEL*.83
    bpy.context.view_layer.update()
    floor.location.z=min((o.matrix_world@p.co)[2] for o in O.values() if not o.hide_render for p in o.data.vertices)-.00033
    V={"hero":((.148,.107,.170),(0.,.000,.003),.210,.82,-1.59),
       "blades":((.047,.121,.068),(.0007,.0785,.0108),.077,.74,-1.54),
       "guard":((.048,.161,.069),(.000,.0788,.0070),.089,.75,-1.62)}
    P,A,S,R,E=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.175
    w.inputs["Color"].default_value=(.246,.210,.169,1.)
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            off=(-.166,.145,.133) if view=="hero" else (-.037,.062,.047)
            l.data.energy=23.5 if view=="hero" else 5.8
            l.data.size=.118 if view=="hero" else .041;l.data.size_y=.052 if view=="hero" else .018
            l.data.color=(1.,.895,.809)
        elif l.location.y>0:
            off=(.153,-.106,.115) if view=="hero" else (.046,-.033,.044)
            l.data.energy=17.1 if view=="hero" else 3.1
            l.data.size=.088 if view=="hero" else .034;l.data.size_y=.033 if view=="hero" else .014
            l.data.color=(.879,.945,1.)
        else:
            off=(.107,.111,.045) if view=="hero" else (.039,.043,.021)
            l.data.energy=7.6 if view=="hero" else 1.6
            l.data.size=.109 if view=="hero" else .040;l.data.size_y=.038 if view=="hero" else .018
        l.location=tuple(v+w for v,w in zip(A,off));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","blades","guard"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    t=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",t.revision) or not 400<=t.size<=4096 or not 1<=t.samples<=256:
        p.error("invalid revision or render quality")
    q=t.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/t.revision
    if t.operation=="build":build(out)
    elif t.operation=="audit":print(ID+" "+json.dumps(audit(out,t.format),indent=2))
    else:render(out,t.format,t.view,t.size,t.samples)

if __name__=="__main__":main()
