"""H375 'Millpond': an inert refillable solid-bar soap flake dispenser.

Full solid bar silhouette with fixed refill magazine and captive dry
moving plate over a separate receiving bowl; not a pre-cut packet or
scrap press. Raised edges are deliberately blunt illustrative shapes.
No actual cutting, performance, formulation or safety design. Studio
soap and curls are illustrative witnesses and are excluded from export.
"""
from pathlib import Path
from math import sin,cos,pi,sqrt
import argparse,json,re,sys,struct
import bpy,bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient,studio
from h301_washboard import image_from_values

ID="H375"
PLINTH="oiled pale ash countertop pedestal"
TOWER="deep smoke rear pedestal cradle"
SHELL="continuous hollow bar magazine with real viewing slit"
WINDOW="warm tea curved inspection pane"
RING="fixed open blunt underside discharge surround"
PADDLE="soft terracotta front translating palm paddle"
SLIDE="open held illustrative shaving plate carrier"
PLATE="rounded illustrative perforated flake transfer plate"
LIP="passive blunt raised plate accents"
TRAY="separate low catch bowl with internal curved floor"
LID="lift-out solid-bar refill ash cap"
PILOT="dry seating guide beneath refill cap"
FOLLOW="guided dry refill follower with central lid stem"
O={}
REFS="https://www.xopi.org/ ; https://www.designacademy.nl/media/attachment/2025/1/14/2010_graduation.pdf?is_http_request=true#page=95"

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

def pol(t,A,B,n=2.96):
    return (abs(sin(t)/A)**n+abs(cos(t)/B)**n)**(-1./n)

def rzrect(x,y,P,N=204,n=2.78,close=False):
    def q(z,ab,a):
        r=pol(a,*ab,n)
        return(x+r*sin(a),y-r*cos(a),z)
    return loops(P,q,N,close=close)

def plinth():
    return rzrect(0.,-.009,((.00175,(.0303,.0342)),(.00182,(.03772,.03998)),(.00212,(.04153,.04302)),
        (.00268,(.04414,.04591)),(.00371,(.04586,.04766)),(.00558,(.04617,.04782)),
        (.00731,(.04594,.04761)),(.00871,(.04482,.04657)),(.00951,(.04264,.04495)),
        (.0100,(.03971,.04197)),(.0102,(.03542,.03697)),(.01025,(.02509,.02671)),
        (.01025,(.01543,.01637)),(.01025,(.0061,.0072))),234,2.75)

def tower():
    P=((.00875,.02053,(.02286,.0139)),(.00989,.02158,(.02619,.01661)),(.01222,.02414,(.02791,.01653)),
       (.01706,.02771,(.02783,.01269)),(.02410,.02988,(.0255,.01012)),(.03311,.03141,(.02333,.00942)),
       (.04322,.03205,(.02229,.00931)),(.05331,.03153,(.02352,.01012)),(.06124,.02904,(.02458,.01199)),
       (.06405,.03955,(.02602,.00528)),(.06623,.04024,(.02557,.00501)),(.06917,.04002,(.0253,.00493)),(.07351,.02021,(.02417,.01822)),
       (.07779,.01867,(.02221,.01952)),(.08209,.0183,(.02099,.01950)),(.08466,.01821,(.01822,.01672)))
    def b(z,q,t):
        y,w=q;r=pol(t,*w)
        return(r*sin(t),y+.012-r*cos(t),z)
    return loops([(z,(y,ab)) for z,y,ab in P],b,174,False)

Z=(.06945,.07013,.07136,.07347,.07620,.08073,.08508,.08913,.0934,.0971,.103,.109,.115,.120,.1264,
   .1314,.1361,.13958,.14348,.14614,.14764)
R0=((.0305,.02442),(.0307,.0242),(.0310,.02403),(.0310,.02395),(.0310,.02393),(.03091,.02392),
 (.03089,.02388),(.03094,.02398),(.03102,.02400),(.03105,.02401),(.03105,.02402),(.03102,.02413),
 (.03102,.02414),(.03103,.02417),(.03100,.02420),(.03112,.02426),(.03122,.02441),(.03128,.02475),
 (.03189,.02521),(.03234,.02575),(.03287,.02628))
R1=((.03455,.02751),(.03584,.02819),(.03702,.02981),(.03779,.03114),(.03816,.03156),(.03831,.03171),
 (.03842,.03187),(.03850,.03197),(.03848,.03191),(.03835,.03149),(.03823,.0310),(.03802,.03077),
 (.03789,.03080),(.03763,.03087),(.0375,.03089),(.03737,.03094),(.03740,.03096),(.03735,.03091),
 (.03684,.03068),(.03626,.03021),(.03531,.02934))
Q0=np.asarray(R0);Q1=np.asarray(R1)
def mag_point(z,t,f):
    a=(1.-f)*np.interp(z,Z,Q0[:,0])+f*np.interp(z,Z,Q1[:,0])
    b=(1.-f)*np.interp(z,Z,Q0[:,1])+f*np.interp(z,Z,Q1[:,1])
    r=pol(t,a,b,3.40)
    return(r*sin(t),-r*cos(t),z)

def magazine():
    N=216;J=len(Z);K=N*J;W=15;LL=7;HH=16
    V=[];F=[];U=[];edge={}
    def fn(i,j,s):
        a=(j%N-N/2)*2*pi/N
        e=sin(pi*min(1.,max(0.,(i-LL)/(HH-LL))))**.8
        a*=1.-.104*(1.-e)*max(0.,1.-abs(a)/.88)
        return mag_point(Z[i],a,s)
    for s in (0.,1.):
        for i in range(J):
            V.extend(fn(i,j,s) for j in range(N))
    for i in range(J-1):
        for j in range(N):
            if LL<=i<HH and N//2-W<=j<N//2+W:continue
            k=(j+1)%N;a=i*N+j;b=i*N+k;c=(i+1)*N+k;d=(i+1)*N+j
            uv=((j/N,i/J),((j+1)/N,i/J),((j+1)/N,(i+1)/J),(j/N,(i+1)/J))
            F.extend(((a,b,c,d),(d+K,c+K,b+K,a+K)));U.extend((uv,uv[::-1]))
            for x,y in ((a,b),(b,c),(c,d),(d,a)):
                r=tuple(sorted((x,y)));edge[r]=edge.get(r,0)+1
    G={}
    for a,b in [e for e,v in edge.items() if v==1]:
        for i in (a,b):
            if i in G:continue
            j,w=divmod(i,N);T=[i]
            for s in (.17,.406,.67,.854):
                T.append(len(V));V.append(fn(j,w,s))
            T.append(i+K);G[i]=T
        for i in range(5):
            F.append((G[a][i],G[b][i],G[b][i+1],G[a][i+1]));U.append(((.12,i/5),(.84,i/5),(.84,(i+1)/5),(.12,(i+1)/5)))
    Q=sorted(set(i for f in F for i in f));B={v:i for i,v in enumerate(Q)}
    return [V[i] for i in Q],[tuple(B[j] for j in f) for f in F],U

def pane():
    z0=.0883;z1=.13699;L=44;K=82
    V=[];F=[];U=[]
    for d in (.51,.90):
        for iz,z in enumerate(np.linspace(z0,z1,L)):
            t=iz/(L-1);A=.46-.055*(abs(2*t-1)**4)
            V.extend(mag_point(z,a,d) for a in np.linspace(-A,+A,K))
    M=L*K
    for i in range(L-1):
        for j in range(K-1):
            a=i*K+j;b=a+1;c=a+K+1;d=a+K
            F.extend(((a,b,c,d),(d+M,c+M,b+M,a+M)))
            uv=((j/(K-1),i/(L-1)),((j+1)/(K-1),i/(L-1)),((j+1)/(K-1),(i+1)/(L-1)),(j/(K-1),(i+1)/(L-1)))
            U.extend((uv,uv[::-1]))
    Q=list(range(K))+[i*K+K-1 for i in range(1,L)]+[(L-1)*K+x for x in range(K-2,-1,-1)]+[i*K for i in range(L-2,0,-1)]
    for i,a in enumerate(Q):
        b=Q[(i+1)%len(Q)]
        F.append((a,a+M,b+M,b));U.append(((i/len(Q),.1),(i/len(Q),.91),((i+1)/len(Q),.91),((i+1)/len(Q),.1)))
    return V,F,U

def ring():
    P=((.05229,(.0253,.0233)),(.05232,(.02633,.0243)),(.05267,(.02842,.02529)),
        (.05351,(.03071,.02629)),(.05511,(.03258,.02771)),(.05721,(.03462,.02857)),
        (.05962,(.03652,.02948)),(.06096,(.03716,.03007)),(.06135,(.03692,.03030)),
        (.06223,(.03591,.02999)),(.06274,(.0346,.02866)),(.06225,(.03266,.02729)),
        (.06125,(.03051,.02536)),(.06003,(.02863,.02327)),(.05841,(.02703,.02190)),
        (.05794,(.02567,.02140)),(.05654,(.02447,.02121)),(.05394,(.02446,.02215)))
    return rzrect(0.,-.0002,P,224,3.02,True)

def catch():
    P=((.01002,(.01495,.0129)),(.01011,(.02308,.0197)),(.01037,(.02947,.02451)),(.01088,(.03326,.02845)),
      (.01165,(.03528,.03004)),(.01278,(.03653,.03126)),(.01413,(.03694,.03169)),
      (.01583,(.03691,.03174)),(.01730,(.03651,.03138)),(.01819,(.03548,.03036)),
      (.01836,(.03431,.02917)),(.01796,(.03288,.02824)),(.01717,(.03128,.02673)),
      (.01628,(.02850,.02400)),(.01508,(.0249,.02143)),(.01436,(.01909,.01716)),
      (.01430,(.01225,.01025)),(.01429,(.00508,.00467)))
    return rzrect(0.,-.0135,P,208,2.73)

def lid():
    P=((.14806,(.00415,.0031)),(.14810,(.01573,.0109)),(.14812,(.02722,.02198)),(.14816,(.03337,.02739)),
       (.14830,(.03570,.02972)),(.14869,(.03717,.03078)),(.14943,(.03780,.03096)),
       (.15078,(.03773,.03078)),(.15197,(.03692,.03007)),(.15281,(.03548,.02883)),
       (.15332,(.03331,.02739)),(.15367,(.02952,.02449)),(.15382,(.02421,.02036)),
       (.15396,(.01749,.01484)),(.1540,(.01055,.00899)),(.154,(.00364,.00294)))
    V,F,U=rzrect(0.,0.,P,222,3.07)
    return V,F,[tuple(((V[i][0]+.047)/.094,(V[i][1]+.046)/.092) for i in f) for f in F]

def pilot():
    P=((.14226,(.0292,.02260)),(.14309,(.02965,.02301)),(.14560,(.02982,.02321)),
       (.14835,(.03033,.02372)),(.14895,(.03018,.02394)),(.14892,(.02849,.02248)),
       (.14774,(.02730,.02118)),(.14512,(.02746,.02110)),(.14294,(.02816,.02174)),(.14227,(.02884,.02208)))
    return rzrect(0.,0.,P,174,3.03,True)

def follower(z=.115):
    P=((z,(.02043,.01332)),(z+.00021,(.02443,.01818)),(z+.00098,(.02651,.02028)),
       (z+.00224,(.02672,.02032)),(z+.00348,(.02512,.01849)),(z+.00423,(.02277,.01596)),(z+.00471,(.01664,.01216)),
       (z+.00472,(.00662,.00488)),(z+.00522,(.00350,.00350)),(z+.0104,(.00331,.00331)),(z+.0266,(.00314,.00314)),(z+.0336,(.00322,.0032)),(z+.03423,(.00285,.00280)),(z+.03437,(.00152,.00151)))
    return rzrect(0.,0.,P,150,2.84)

def rail(s,upper):
    z=.07173 if upper else .06255
    x=s*.03450
    P=((z-.0016,(.00430,.02517)),(z-.00121,(.00562,.02856)),(z-.00055,(.00619,.02976)),
       (z+.00054,(.00629,.02984)),(z+.00113,(.00595,.02950)),(z+.00165,(.00533,.02864)),(z+.00168,(.00365,.02485)))
    return rzrect(x,.00085,P,132,2.61)

def slide():
    P=((.06619,(.02824,.02515)),(.06636,(.03100,.02761)),(.06684,(.03210,.02803)),
       (.06774,(.03212,.02814)),(.06837,(.03178,.02793)),(.06859,(.03063,.02701)),
       (.06860,(.02715,.02416)),(.06854,(.02421,.02141)),(.06835,(.02337,.02040)),
       (.06775,(.02287,.02003)),(.06692,(.02285,.01997)),(.06637,(.02381,.02046)))
    return rzrect(0.,-.00023,P,224,3.07,True)

def paddle():
    P=((.06428,(.00808,.01145)),(.06443,(.01583,.01376)),(.06487,(.01977,.01407)),
       (.06550,(.02137,.0141)),(.06622,(.02187,.01356)),(.06706,(.02175,.01298)),
       (.06778,(.02123,.01191)),(.06837,(.02005,.01107)),(.06873,(.01862,.00954)),(.06896,(.01412,.00825)),
       (.06903,(.00834,.00450)))
    return rzrect(0.,-.0391,P,198,2.79)

PX=(-.01739,-.00810,.00119,.010465)
PY=(-.01295,-.00020,.01286)
def grate():
    A=(-.02512,-.02120,-.01856,-.01622,-.01391,-.01158,-.00927,-.00693,-.00461,-.00228,
       .00002,.00236,.00464,.00698,.00930,.01161,.01392,.01625,.01856,.02120,.02512)
    Z=(-.02194,-.0184,-.0141,-.0118,-.0082,-.0048,-.0015,.0011,.0047,.0082,.0117,.0152,.0188,.02193)
    holes={(i,j) for i in range(2,18,4) for j in (2,6,10)}
    N=len(A);K=N*len(Z);V=[(x,y,z) for z in (.06677,.06837) for y in Z for x in A]
    F=[];U=[];edge={}
    for j in range(len(Z)-1):
        for i in range(N-1):
            if (i,j) in holes:continue
            a=j*N+i;b=a+1;c=a+N+1;d=a+N
            F.extend(((a,b,c,d),(d+K,c+K,b+K,a+K)))
            U.extend((((.1,.1),(.91,.1),(.91,.89),(.1,.89)),((.1,.1),(.91,.1),(.91,.89),(.1,.89))))
            for u,v in ((a,b),(b,c),(c,d),(d,a)):
                p=tuple(sorted((u,v)));edge[p]=edge.get(p,0)+1
    for (a,b),k in edge.items():
        if k==1:F.append((a,a+K,b+K,b));U.append(((.12,.12),(.12,.78),(.81,.78),(.81,.12)))
    return V,F,U

def blunt(i,k):
    x=PX[i];y=PY[k]+.00215
    P=((.06791,(.00135,.00032)),(.06821,(.0020,.00051)),(.06865,(.00222,.00069)),
       (.06912,(.00232,.00076)),(.06950,(.00227,.00074)),(.06972,(.0020,.00064)),(.06984,(.00145,.00045)),(.06986,(.00078,.00024)))
    return rzrect(x,y,[(z if z<=.06837 else .06837+.51*(z-.06837),ab) for z,ab in P],96,2.94)

def pad(s,y):
    return rzrect(s*.0284,y,((0.,(.00300,.00396)),(.00023,(.00482,.00592)),(.00064,(.00541,.00661)),
       (.00136,(.00563,.00681)),(.00226,(.00555,.00669)),(.00292,(.00483,.00592)),(.00325,(.00366,.00438))),112,2.57)

def soap(z=.07156,shift=0.0):
    P=((z,(.0169,.01181)),(z+.0003,(.02189,.01572)),(z+.0012,(.02521,.01860)),(z+.0043,(.02674,.01965)),
       (z+.0143,(.02702,.01978)),(z+.036,(.0270,.01974)),(z+.0388,(.02612,.01907)),
       (z+.0400,(.02455,.01728)),(z+.04096,(.0217,.01525)),(z+.04122,(.0161,.01168)),(z+.04122,(.0075,.0055)))
    return rzrect(0.,shift,P,158,3.15)

def spec():
    M=[(PLINTH,2),(TOWER,2),(SHELL,-2),(WINDOW,2),(RING,0),(PADDLE,2),(SLIDE,0),(PLATE,-22),
       (TRAY,2),(LID,2),(PILOT,0),(FOLLOW,2)]
    M.extend((f"{s} {q} dry guide",2) for s in ("left","right") for q in ("lower","upper"))
    M.extend((f"counter foot {i:02}",2) for i in range(1,5))
    M.extend((f"{LIP} {i+1:02}-{k+1:02}",2) for i in range(4) for k in range(3))
    return {ID+" "+n:d for n,d in M}
MOVE=(PADDLE,SLIDE,PLATE,LIP)
def parts():
    A=((PLINTH,plinth,"ash",2),(TOWER,tower,"foot",2),(SHELL,magazine,"sage",-2),
       (WINDOW,pane,"window",2),(RING,ring,"foot",0),(PADDLE,paddle,"clay",2),
       (SLIDE,slide,"foot",0),(PLATE,grate,"metal",-22),(TRAY,catch,"tray",2),
       (LID,lid,"ash",2),(PILOT,pilot,"clay",0),(FOLLOW,follower,"clay",2))
    for n,g,k,d in A:yield ID+" "+n,g(),k,d
    for s,k in ((-1.,"left"),(1.,"right")):
        for u,q in ((False,"lower"),(True,"upper")):
            yield ID+f" {k} {q} dry guide",rail(s,u),"foot",2
    for i,(s,y) in enumerate(((-1,-.038),(1,-.038),(-1,.024),(1,.024)),1):
        yield ID+f" counter foot {i:02}",pad(s,y),"clay",2
    for i in range(4):
        for k in range(3):
            yield ID+f" {LIP} {i+1:02}-{k+1:02}",blunt(i,k),"metal",2

def materials(out):
    O.clear();T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,1288,dtype=np.float32)[None,:];v=np.linspace(0.,1.,740,dtype=np.float32)[:,None]
    w=10.7*v+.45*np.sin(2*pi*(.33*u+.08))+.132*np.sin(2*pi*(1.3*u+.09))
    g=.44+.19*np.sin(2*pi*w)+.094*np.cos(2*pi*(2.05*w+.13))+.085*np.sin(2*pi*(83*v+.2*np.sin(2*pi*.8*u)))+.033*np.cos(2*pi*(181*v+3.1*u))
    c=np.stack((.486+.131*g,.322+.116*g,.197+.079*g),axis=-1)
    r=.577+.031*np.cos(2*pi*(98*u+171*v))+.033*np.sin(2*pi*(219*u-108*v))+.013*np.sin(2*pi*(301*u+215*v))
    W=image_from_values(ID+" oiled architectural ash grain",c,T/"ash-color.png","sRGB")
    A=image_from_values(ID+" warm green molded satin and glazed texture",r,T/"satin-warm-rough.png","Non-Color")
    B=image_from_values(ID+" fine visible ash long-grain pores",.515-.078*g,T/"ash-rough.png","Non-Color")
    for k,n,c,r,m,t,col in (
        ("ash","pale oiled ash cap and quiet background plinth",(.533,.389,.258),.49,.010,B,W),
        ("foot","deep warm charcoal steady rear support",(.075,.084,.070),.67,.020,A,None),
        ("sage","mineral moss ceramic-touch whole feed housing",(.136,.245,.199),.56,.024,A,None),
        ("window","warm smoked tea frosted inspection pane",(.472,.320,.194),.31,.019,None,None),
        ("clay","warm clay broad dry translating pad",(.372,.165,.113),.63,.014,A,None),
        ("metal","warm brushed stainless geometric plate",(.397,.260,.164),.46,.655,None,None),
        ("tray","deep smoky neutral olive catch-cup glaze",(.134,.188,.144),.57,.027,A,None)):
        f=bpy.data.materials.new(ID+" "+n);f.use_nodes=True;f.diffuse_color=(*c,1.)
        w=f.node_tree;p=w.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
        p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.238
        if k=="window":p.inputs["Transmission Weight"].default_value=.482
        for im,inp in ((t,"Roughness"),(col,"Base Color")):
            if im:
                Q=w.nodes.new("ShaderNodeTexImage");Q.image=im;w.links.new(Q.outputs["Color"],p.inputs[inp])
        O[k]=f

def model(n,g,m,s):
    V,F,U=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="H375 continuous soap dispenser surface UV")
    d.materials.append(O[m])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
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

def shift(o,x=0.,y=0.,z=0.):
    t=Vector((x,y,z))
    return BVHTree.FromPolygons([o.matrix_world@v.co+t for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def dry_soap(z):
    V,F,_=soap(z)
    return BVHTree.FromPolygons(V,F)

def assess(M,move,Bar):
    B=get(M,SHELL);P=get(M,PLINTH);T=get(M,TOWER);O0=get(M,TRAY);K=get(M,WINDOW)
    C=get(M,LID);Q=get(M,PILOT);R=get(M,RING)
    G=get(M,PLATE);F=get(M,SLIDE);A=get(M,PADDLE)
    for a,b,n in ((T,P,"station base and bent mount"),(B,T,"feed housing seat on fixed support"),
         (B,K,"physical witness pane located in real wall"),(R,T,"real discharge skirt seated below rail"),
         (C,Q,"guide attached to removable lid"),(C,get(M,FOLLOW),"real underlid guide stem"),(G,F,"captured blunt plate"),
         (F,A,"palm button captured on the moving plate carrier"),(P,O0,"catch tray sits on worktop pedestal")):
        if not a.overlap(b):raise ValueError(f"invalid independent fit: {n}")
    for s in ("left","right"):
        if not R.overlap(get(M,s+" lower dry guide")) or not B.overlap(get(M,s+" upper dry guide")):
            raise ValueError(f"guide surfaces are not fixed to appliance frame {s}")
    for i in range(1,5):
        if not get(M,f"counter foot {i:02}").overlap(P):raise ValueError(f"pedestal pad faces unmounted {i}")
    for i in range(1,5):
        for k in range(1,4):
            if not get(M,f"{LIP} {i:02}-{k:02}").overlap(G):raise ValueError("floating illustrative blunt feature")
    wall_open=0;depth=[]
    for x in np.linspace(-.009,.009,11):
        for z in np.linspace(.0942,.1292,9):
            a=(x,-.046,z)
            q=B.ray_cast(a,(0.,1.,0.),.093)[0]
            p=K.ray_cast(a,(0.,1.,0.),.033)[0]
            if q is None or p is None or not q[1]>.019 or not p[1]<-.024:
                raise ValueError(f"not an actual pane between open slot and rear magazine wall {x,z,q,p}")
            wall_open+=1
            depth.append((q[1]-p[1])*1e3)
    holes=0;receipts=[]
    for i,x in enumerate(PX):
        for j,y in enumerate(PY):
            for xx in (x-.00038,x,x+.00038):
                for yy in (y-.00038,y,y+.00038):
                    o=(xx,yy,.0718)
                    if G.ray_cast(o,(0.,0.,-1.),.020)[0] is not None:
                        raise ValueError(f"a nominal rounded plate outlet is not real open thickness {i,j,xx,yy}")
                    q=R.ray_cast(o,(0.,0.,-1.),.030)[0]
                    if q is not None:raise ValueError("closed lower chamber below the dry path")
                    q=O0.ray_cast(o,(0.,0.,-1.),.067)[0]
                    if q is None:raise ValueError("catch bowl not beneath the illustrative outlet")
                    holes+=1;receipts.append(q[2]*1e3)
    moves=[];Kfixed=[get(M,n) for n in ("left lower dry guide","left upper dry guide","right lower dry guide","right upper dry guide")]
    for h in (0.,.0013,.0027,.0043,.006,.0078,.0097,.0111,.0131,.0153,.0172):
        for n in (PADDLE,SLIDE,PLATE):
            if any(k.overlap(move(n,0.,h,0.)) for k in (B,R,T,*Kfixed)):
                raise ValueError(f"dry rigid rounded slide path blocked {n,h}")
        # The blunt embellishments on the single piece follow the same
        # transform in the photo; no interaction with soap is tested.
        moves.append(h*1e3)
    soft_clear=0
    for h in (0.,.0086,.0172):
        for i in range(1,5):
            for k in range(1,4):
                q=move(f"{LIP} {i:02}-{k:02}",0.,h,0.)
                if B.overlap(q) or R.overlap(q) or T.overlap(q):raise ValueError("soft plate accent extends outside the captured moving envelope")
                soft_clear+=1
    reload0=[]
    for z in (.07156,.075,.082,.093,.108,.124,.142,.156,.170,.184):
        b=Bar(z)
        if any(s.overlap(b) for s in (B,K,R,G)):
            raise ValueError(f"inert rectangular refill witness cannot enter the dry case {z}")
        reload0.append(z*1e3)
    for z in (0.,.0013,.0031,.005,.0077,.0116,.016,.027,.040):
        if any(B.overlap(move(n,0.,0.,z)) for n in (LID,PILOT,FOLLOW)):
            raise ValueError(f"actual rigid plug or lid release binds {z}")
    return {"true_shielded_inspection_window_rays":wall_open,"glass_to_back_of_magazine_mm":[min(depth),max(depth)],
         "open_inert_plate_and_catch_alignment_rays":holes,"real_catch_surface_over_counter_mm":[min(receipts),max(receipts)],
         "illustrative_plate_holes":len(PX)*len(PY),"dry_rounded_slide_translation_positions_mm":moves,
         "dry_blunt_motion_clearance_checks":soft_clear,"nominal_solid_refill_gauge_path_positions_mm":reload0,"actual_lid_departure_positions":9}

def audit(out,fmt):
    sc,OB=load(out,fmt);target=spec()
    if set(OB)!=set(target):raise ValueError(f"wrong independent set: lost={set(target)-set(OB)}, extra={set(OB)-set(target)}")
    A=[];N0=0
    for n,o in OB.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=target[n] or b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent geometric soap prop part {n,chi,target[n]}")
        N0+=len(b.verts);b.free()
        V=np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]);A.extend((V.min(0),V.max(0)))
    dm=np.ptp(A,axis=0)*1e3
    if not (91.1<dm[0]<93.4 and 112.5<dm[1]<116.5 and 153.1<dm[2]<155.5):
        raise ValueError(f"unexpected appliance envelope {dm}")
    result=assess({n:tree(o) for n,o in OB.items()},
                  lambda n,x,y,z:shift(get(OB,n),x,y,z),dry_soap)
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            m,v,n,s,k=struct.unpack("<4sIIII",f.read(20));d=json.loads(f.read(s))
        if m!=b"glTF" or v!=2 or k!=0x4e4f534a or len(d.get("meshes",[]))!=len(target) or len(d.get("images",[]))<3 or any("bufferView" not in j for j in d["images"]):
            raise ValueError("independent soap dispenser parts or finish textures missing")
    return {"format":fmt,"independent_mesh_groups":len(OB),"welded_vertices":N0,"dry_inert_dispenser_bounds_mm":np.round(dm,6).tolist(),
            **result,"scope":"inert geometry only; no cutting test, actual interacting soap contact, handle use force or safety design"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[model(*g) for g in parts()]
    P[0]["scope"]="Inert solid-bar soap dispenser prop; deliberately rounded plate model and dry placement witness only, without sharp fabrication or consumer safety claims. No depicted active blade."
    P[0]["refs"]=REFS
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        q=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(q,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(q),flush=True)

def curls():
    # A few cream-colored photo props already in the dish: not a test
    # output, contact simulation, edge specification or measured dose.
    for i in range(16):
        a=i*2.39996;R=.0032+.00147*(i%7);P0=np.asarray((R*cos(a),-.018+R*sin(a),.0154+.00029*(i%3)))
        V=[];F=[];U=[]
        for k,t in enumerate(np.linspace(-1.1,1.1,30)):
            r=.0024+.00018*(i%4)
            for j in range(18):
                b=j*2*pi/18
                v0=(r*sin(t)*cos(a)+.00048*cos(b)*sin(a),r*sin(t)*sin(a)-.00048*cos(b)*cos(a),
                    r*(1.-cos(t))+.000113*sin(b))
                V.append(tuple(P0+v0))
        for u in range(29):
            for j in range(18):
                k=(j+1)%18;F.append((u*18+j,u*18+k,(u+1)*18+k,(u+1)*18+j))
                U.append(((j/18,u/30),((j+1)/18,u/30),((j+1)/18,(u+1)/30),(j/18,(u+1)/30)))
        for u in (0,29):
            c=len(V);V.append(tuple(np.mean(V[u*18:(u+1)*18],axis=0)))
            for j in range(18):F.append((u*18+j,u*18+(j+1)%18,c));U.append(((j/18,.11),((j+1)/18,.71),(.5,.6)))
        yield V,F,U

def stage(OB,view):
    f=bpy.data.materials.new("H375 study witness only inert pale unspecific bar");f.use_nodes=True
    f.diffuse_color=(.588,.435,.293,1.)
    p=f.node_tree.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=f.diffuse_color
    p.inputs["Roughness"].default_value=.77;p.inputs["Specular IOR Level"].default_value=.176
    O["witness"]=f
    if view in ("hero","press","refill"):
        n=model("H375 studio only geometric bar",soap(.07156),"witness",2)
        if view=="refill":n.location.z=.050
    if view=="refill":
        for n in (LID,PILOT,FOLLOW):
            q=get(OB,n);q.location.x=.104;q.location.y=.013;q.location.z=-.1148
    if view=="press":
        for n,o in OB.items():
            if any(k in n for k in MOVE):o.location.y=.012
        for i,g in enumerate(curls(),1):model(f"H375 studio only decorative curl {i:02}",g,"witness",2)
    if view=="plate":
        for n,o in OB.items():
            if any(k in n for k in MOVE):o.location.y=-.069
    bpy.context.view_layer.update()

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,OB=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in OB.values())
    stage(OB,view);floor.location.z=-.00016
    p=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(.087,.057,.040,1.);p.inputs["Roughness"].default_value=.90
    p.inputs["Specular IOR Level"].default_value=.155
    V={"hero":((.157,-.202,.184),(.001,.000,.075),.199,1.16,-2.33,.115),
       "press":((.088,-.160,.090),(.002,-.022,.040),.140,.83,-2.19,.100),
       "refill":((.167,-.210,.242),(.036,.000,.079),.241,1.01,-2.37,.133),
       "plate":((.073,-.119,.137),(.000,-.071,.066),.117,.84,-2.12,.091)}
    P,A,S,R,E,s0=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    k=sc.world.node_tree.nodes["Background"]
    k.inputs["Strength"].default_value=.137;k.inputs["Color"].default_value=(.257,.220,.184,1.)
    side=s0*s0
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            o=(-1.06,-.62,.89);l.data.energy=580*side;l.data.size=.91*s0;l.data.size_y=.42*s0;l.data.color=(1.,.883,.798)
        elif l.location.y>0:
            o=(.73,.93,.94);l.data.energy=365*side;l.data.size=.83*s0;l.data.size_y=.45*s0;l.data.color=(.887,.938,1.)
        else:
            o=(1.13,-.88,.41);l.data.energy=173*side;l.data.size=.94*s0;l.data.size_y=.36*s0;l.data.color=(1.,.935,.857)
        l.location=tuple(x+s0*y for x,y in zip(A,o));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","press","refill","plate"),default="hero")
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
