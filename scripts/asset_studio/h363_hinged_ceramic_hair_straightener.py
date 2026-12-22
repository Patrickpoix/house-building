"""H363 original ceramic-face hinged hair straightening styling prop.

ghd Original 24 mm floating plate and Remington S9100 110 × 25 mm primary
manufacturer views establish the class. Smoky thyme and toasted oat arms;
two separate glazed sienna plates, inset cradles, true interleaved hinge,
recessed unlit controls, and an external molded swivel/cord/plug. Dry
disabled digital prop; no heat, power, benefit, insulation or usage claim.
"""
from pathlib import Path
from math import sin,cos,pi,copysign
import argparse,json,re,struct,sys
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H363"
L0="lower thyme structural arm"
U0="upper oat structural arm"
LP="lower copper ceramic platen"
UP="upper copper ceramic platen"
LF="lower open floating gasket"
UF="upper open floating gasket"
YP=.1748
W=.01230
YL=.05250
CB=.0122
CZ=-.00918
M={}
LOWER_GAP=.000425
NT=136

def E(t):
    t=max(0.,min(1.,float(t)));return t*t*(3.-2.*t)

def sqr(q):
    return q*q

def armprofile(y):
    P=((.0030,.00825,.00380,.00493),(.009,.01172,.00472,.00705),(.019,.01430,.00500,.00991),
       (.033,.01580,.00482,.01205),(.057,.01726,.00454,.01297),(.079,.01691,.00435,.01211),
       (.098,.01578,.00413,.01102),(.122,.01610,.00406,.01013),(.150,.01685,.00405,.01002),
       (.178,.01738,.00404,.01030),(.202,.01743,.00406,.01021),(.222,.01704,.00409,.00994),
       (.233,.01613,.00410,.00937),(.241,.01431,.00510,.00893),(.245,.0111,.0063,.00631),
       (.247,.0072,.00752,.00408),(.24816,.00351,.00839,.00270))
    for a,b in zip(P,P[1:]):
        if y<=b[0]:
            r=E((y-a[0])/(b[0]-a[0]))
            return tuple(x*(1.-r)+z*r for x,z in zip(a[1:],b[1:]))
    return P[-1][1:]

def pack(V,F,k=None,U=None):
    if U is None:
        U=[]
        for f in F:
            q=tuple((.5+V[i][0]/.110,.5+V[i][1]/.575) for i in f);U.append(q)
    return V,F,U,k if k is not None else [0]*len(F)

def loft(P,f,n=144,close=False):
    V=[f(z,r,2*pi*k/n) for z,r in P for k in range(n)]
    F=[];U=[];J=len(P)
    for i in range(J if close else J-1):
        j=(i+1)%J
        for a in range(n):
            b=(a+1)%n
            F.append((i*n+a,i*n+b,j*n+b,j*n+a))
            U.append(((a/n,i/J),((a+1)/n,i/J),((a+1)/n,(i+1)/J),(a/n,(i+1)/J)))
    if not close:
        for i in (0,J-1):
            p=len(V);V.append(tuple(np.mean(V[i*n:(i+1)*n],axis=0)))
            for a in range(n):
                b=(a+1)%n
                F.append((i*n+a,i*n+b,p))
                U.append(tuple((.5+.477*cos(2*pi*k/n),.5+.477*sin(2*pi*k/n)) for k in (a,b))+((.5,.5),))
    return pack(V,F,U=U)

def pocket(y,x):
    w,h,t=armprofile(y)
    u=E((y-.1155)/.0072)*(1.-E((y-.2268)/.0084))
    return .00436*u*(1.-E((abs(x)-.01070)/.00337))

def outer(y,x):
    w,h,t=armprofile(y)
    return h+t-.002995*E((abs(x)/w-.572)/.428)

def shell(s):
    Ys=list(np.linspace(.00712,.24816,192))
    # Cross-structured shell closes on its own; the long plate pocket is
    # machined inward in that shell face, not hidden by intersecting planes.
    R=[];N=88
    R.extend((q,0.) for q in np.linspace(-.936,.936,N))
    R.extend(((.958,.02),(.978,.064),(.993,.138),(.999,.240),(1.,.415),
              (1.,.570),(.995,.736),(.985,.855),(.968,.943),(.944,.989)))
    R.extend((q,1.) for q in np.linspace(.921,-.922,N))
    R.extend(((-.944,.989),(-.968,.943),(-.985,.855),(-.995,.736),(-1.,.570),
              (-1.,.415),(-.999,.240),(-.993,.138),(-.978,.064),(-.958,.02)))
    V=[];F=[];U=[];K=[];J=len(R)
    for y in Ys:
        w,h,t=armprofile(y)
        for a,b in R:
            x=w*a;z=h+pocket(y,x)-.000055*sin(y*43.)+.001355*E((abs(a)-.63)/.37)
            A=outer(y,x)
            V.append((x,y,s*((1.-b)*z+b*A)))
    for i in range(len(Ys)-1):
        for a in range(J):
            b=(a+1)%J;F.append((i*J+a,i*J+b,(i+1)*J+b,(i+1)*J+a))
            U.append(((a/J,i/(len(Ys)-1)),((a+1)/J,i/(len(Ys)-1)),((a+1)/J,(i+1)/(len(Ys)-1)),(a/J,(i+1)/(len(Ys)-1))))
            x,z=R[a]
            K.append(int(z<.58 and (Ys[i]>.108 or abs(x)>.935)))
    for j in (0,len(Ys)-1):
        p=len(V);V.append(tuple(np.mean(V[j*J:(j+1)*J],axis=0)))
        for a in range(J):
            b=(a+1)%J;F.append((j*J+a,j*J+b,p));U.append(tuple((.5+.448*cos(2*pi*k/J),.5+.448*sin(2*pi*k/J)) for k in (a,b))+((.5,.5),));K.append(1)
    return V,F,U,K

def rectangle(w,b,ru,rv,a):
    # Rounded rectangle across the actual two linear axes, no fractal
    # superellipse ends; repeated enough to hold a crisp cream glaze edge.
    i=int((a%(2*pi))*2/pi)
    s,t=((1.,1.),(-1.,1.),(-1.,-1.),(1.,-1.))[i]
    return s*(w-ru)+ru*cos(a),t*(b-rv)+rv*sin(a)

def plate(s,gasket=False):
    if not gasket:
        P=((.000425,.695),(.000425,.86),(.000425,.930),(.000431,.960),(.000478,.978),
           (.000584,.990),(.00079,.998),(.00112,1.),(.00161,1.),(.00205,1.),
           (.00260,.997),(.00303,.990),(.00339,.974),(.00386,.967),(.00413,.961),
           (.00436,.944),(.00441,.910),(.00441,.777),(.00441,.464),(.00441,.097))
    else:
        P=((.00270,.966),(.00256,.989),(.00253,1.016),(.00269,1.051),(.00292,1.071),(.00341,1.079),
           (.00404,1.078),(.00462,1.067),(.00512,1.051),(.00558,1.021),(.00576,.993),
           (.00574,.973),(.00557,.955),(.00532,.939),(.00482,.934),
           (.00423,.936),(.00373,.947),(.00327,.957))
    def f(z,r,a):
        x,y=rectangle(W,YL,.00253,.0040,a)
        return x*r,YP+y*r,s*z
    v,f0,u,m=loft(P,f,n=320,close=gasket)
    if not gasket:
        for k,p in enumerate(f0):
            if np.mean([abs(v[i][2]) for i in p])<.00155:m[k]=1
    return v,f0,u,m

def bump(s,y):
    P=((.00388,.37),(.00388,.638),(.00396,.820),(.00422,.944),(.00489,.984),
       (.006,.997),(.00714,1.),(.00798,.988),(.00874,.952),(.00927,.89),(.00934,.46))
    return loft(P,lambda z,r,a:(.00745*r*cos(a),y+.00931*r*sin(a),s*z),n=144)

def ear(s):
    P=((-.00383,.00238),(-.00336,.00233),(.00336,.00233),(.00383,.00238),
       (.00417,.00250),(.00431,.00279),(.00430,.00475),(.00422,.00563),
       (.00405,.00606),(.00370,.00633),(.00332,.00643),(-.00330,.00643),
       (-.00370,.00634),(-.00405,.00604),(-.00422,.00564),(-.00430,.00468),
       (-.00431,.00280),(-.00417,.00250))
    if s==0:
        xs=0.;w=1.697
    else:
        xs=s*.0128;w=.85
    return loft(P,lambda x,r,a:(xs+x*w,r*cos(a),r*sin(a)),n=144,close=True)

def pin():
    P=((-.01878,.00157),(-.01864,.00229),(-.01846,.00277),(-.01823,.00314),
       (-.01782,.00321),(-.01755,.00308),(-.01748,.00203),(-.01722,.00205),
       (.01722,.00205),(.01748,.00203),(.01755,.00308),(.01782,.00321),
       (.01823,.00314),(.01846,.00277),(.01864,.00229),(.01878,.00157))
    return loft(P,lambda x,r,a:(x,r*cos(a),r*sin(a)),n=128)

def heel(s):
    if s>0:
        # Moving heel sits specifically on the center sleeve above the bore.
        P=((.00230,.241),(.00268,.394),(.00317,.588),(.00396,.805),(.00491,.931),
           (.00617,.996),(.00846,1.),(.01225,.963),(.01670,.861),(.02004,.714),
           (.02309,.535),(.0246,.341),(.0250,.211))
        def fn(y,r,a):
            k=2./2.7; c=.00518+.00451*E((y-.006)/.018)
            return .0093*r*copysign(abs(cos(a))**k,cos(a)),y,c+.00230*r*copysign(abs(sin(a))**k,sin(a))
    else:
        # Wide one-piece stationary lower bridge carried by both outer ears.
        P= ((-.0171,.352),(-.0168,.443),(-.0159,.565),(-.0145,.663),(-.0123,.730),
            (-.008,.798),(-.0059,.831),(-.002,.919),(.0009,.979),(.0038,1.),
            (.0078,.985),(.0134,.927),(.0184,.842),(.0220,.695),(.0247,.482),(.0264,.231))
        def fn(y,r,a):
            k=2./3.1;c=-.00950+.00585*E((y+.007)/.020)
            w=.01667 if y>-.008 else .01355+.00312*E((y+.017)/.009)
            x=w*r*copysign(abs(cos(a))**k,cos(a))
            relief=.00759*E((.00950-abs(x))/.00205)*E((.012-abs(y))/.005)
            return x,y,c+.00507*r*copysign(abs(sin(a))**k,sin(a))-relief
    return loft(P,fn,n=184)

def socket():
    P=((- .02714,.00472),(-.02691,.00458),(-.02582,.00453),(-.0222,.00453),
       (-.01912,.00454),(-.0181,.00463),(-.0174,.00483),(-.01692,.00525),
       (-.01692,.00664),(-.01748,.00712),(-.01930,.00741),(-.02179,.00742),
       (-.02489,.00732),(-.02623,.00697),(-.02692,.00637),(-.02715,.00559))
    return loft(P,lambda y,r,a:(r*cos(a),y,CZ+r*sin(a)),n=152,close=True)

def boot():
    P=((- .0476,.00194),(-.04721,.00219),(-.04682,.00227),(-.04483,.00234),
       (-.0434,.00249),(-.04253,.00252),(-.04170,.00248),(-.04082,.00254),
       (-.04009,.00285),(-.03939,.00290),(-.03853,.00277),(-.03772,.00282),
       (-.03712,.00308),(-.03619,.00312),(-.03535,.00296),(-.03451,.00300),
       (-.03357,.00327),(-.03278,.00335),(-.03188,.00317),(-.03105,.00327),
       (-.03032,.00348),(-.02951,.00351),(-.02875,.00335),(-.02766,.00341),
       (-.02690,.00366),(-.02555,.00385),(-.02462,.00421),(-.02345,.00423),
       (-.02279,.00413),(-.02162,.00415),(-.02046,.00419),(-.01985,.00376),(-.0196,.00225))
    return loft(P,lambda y,r,a:(r*cos(a),y,CZ+r*sin(a)),n=108)

def collar_face():
    # Rotating stop flange, captured outside the separate socket.
    p=((- .02834,.00299),(-.02831,.00445),(-.02803,.00481),(-.02772,.00494),
       (-.02747,.00493),(-.02738,.00470),(-.02738,.00336),(-.02757,.00298))
    return loft(p,lambda y,r,a:(r*cos(a),y,CZ+r*sin(a)),n=144,close=True)

def path(points,rs,m=10,n=36):
    P=np.asarray(points,dtype=float);M=len(P)
    rs=np.asarray(rs if not np.isscalar(rs) else [rs]*M,dtype=float)
    v=[];f=[];u=[]
    Q=[];R=[]
    for i in range(M-1):
        p,q=P[i:i+2];A=(q-P[max(0,i-1)])*.5;B=(P[min(M-1,i+2)]-p)*.5
        # chord-length bounded Hermite, so the strain relief never kinks.
        L=.97*np.linalg.norm(q-p)
        if np.linalg.norm(A)>L:A=A*L/np.linalg.norm(A)
        if np.linalg.norm(B)>L:B=B*L/np.linalg.norm(B)
        for j in range(m):
            t=j/m;b=t*t;c=b*t
            Q.append(p*(2*c-3*b+1)+A*(c-2*b+t)+q*(-2*c+3*b)+B*(c-b))
            R.append(rs[i]*(1.-t)+rs[i+1]*t)
    Q.append(P[-1]);R.append(rs[-1])
    H=len(Q)
    for i,p in enumerate(Q):
        d=Q[min(H-1,i+1)]-Q[max(0,i-1)];d/=np.linalg.norm(d)
        s=np.cross(d,[0.,0.,1.])
        if np.linalg.norm(s)<1.e-7:s=np.cross(d,[0.,1.,0.])
        s/=np.linalg.norm(s);z=np.cross(d,s)
        for j in range(n):
            a=j*2*pi/n;v.append(tuple(p+R[i]*(s*cos(a)+z*sin(a))))
    for i in range(H-1):
        for j in range(n):
            k=(j+1)%n;f.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
            u.append(((j/n,i/(H-1)),((j+1)/n,i/(H-1)),((j+1)/n,(i+1)/(H-1)),(j/n,(i+1)/(H-1))))
    for i in (0,H-1):
        s=len(v);v.append(tuple(Q[i]))
        for j in range(n):
            k=(j+1)%n;f.append((i*n+j,i*n+k,s));u.append(((.5+.48*cos(2*pi*j/n),.5+.48*sin(2*pi*j/n)),(.5+.48*cos(2*pi*k/n),.5+.48*sin(2*pi*k/n)),(.5,.5)))
    return pack(v,f,U=u)

def cord():
    Q=[(0.,-.0463,CZ),(-.0012,-.0541,CZ-.0005),(-.0060,-.0649,-.0118),
       (-.0136,-.0778,-.0177),(-.0197,-.0873,-.01925)]
    ang0=-.181;CX=-.085;CY=-.085;N=199
    for k in range(N):
        u=k/(N-1);a=ang0-2*pi*3.*u
        r=.0620-.0230*u
        Q.append((CX+r*cos(a),CY+1.005*r*sin(a),-.01936+.00078*sin(2*pi*u+.17)+.00013*u))
    # Finish inward at a plug resting in the roomy center of the coil.
    Q.extend(((-.0500,-.1008,-.0195),(-.0574,-.1050,-.0189),(-.0662,-.1033,-.0178),
              (-.0719,-.0973,-.0162),(-.0740,-.0918,-.0150),(-.0745,-.0854,-.0147)))
    return path(Q,.00203,m=4,n=32)

def plug():
    P=((- .16660,.52),(-.16647,.676),(-.16632,.805),(-.16584,.902),(-.16523,.974),
       (-.16400,.998),(-.16149,1.),(-.15545,1.),(-.14910,.997),(-.14389,.918),
       (-.1385,.767),(-.13434,.640),(-.13110,.506),(-.12914,.391),(-.12769,.322),
       (-.12704,.308),(-.12665,.249),(-.12633,.172))
    return loft(P,lambda y,r,a:(-.0745+.01225*r*copysign(abs(cos(a))**.645,cos(a)),
                                -.0868-.60*(y+.12633),-.0147+.00711*r*copysign(abs(sin(a))**.682,sin(a))),n=144)

def contact_pin(s):
    P=((- .17904,.27),(-.17875,.711),(-.17827,.881),(-.17770,.969),(-.17679,1.),
       (-.17590,1.),(-.1660,1.),(-.16546,.891),(-.16531,.43))
    return loft(P,lambda y,r,a:(-.0745+s*.00622+.001307*r*cos(a),-.0868-.60*(y+.12633),-.0147+.001303*r*sin(a)),n=92)

def touch(which):
    if which==0:W=.01020;h=.02866;y0=.06010
    elif which==1:W=.00374;h=.00423;y0=.06375
    else:W=.00130;h=.00169;y0=.09431
    P=((-.00046,.24),(-.00040,.673),(-.00035,.857),(-.00024,.946),(-.00007,.982),(.00015,1.),
       (.00039,1.),(.00051,.975),(.00062,.934),(.00069,.888),(.00073,.773),(.00072,.555),(.00071,.253))
    if which==1:
        P=((.00055,.22),(.00053,.811),(.00054,.935),(.00068,.980),(.00084,1.),(.00099,1.),
           (.00115,.975),(.00126,.92),(.00130,.827),(.00131,.599),(.00130,.27))
    if which==0:
        P+=((.000706,.13),(.000714,.060))
    def fn(z,r,a):
        x=W*r*copysign(abs(cos(a))**.81,cos(a));y=y0+h*r*copysign(abs(sin(a))**.70,sin(a))
        u=(.000091*(.5+.5*cos(2*pi*(y+.50*x)/.00284))**4*E(z/.00063)*E((1.-r)/.31)) if which==0 else 0.
        return x,y,outer(y,x)+z-u
    return loft(P,fn,n=180 if which!=2 else 110)

def parts():
    P=[(L0,shell(-1.),("moss","frame"),2),(U0,shell(1.),("oat","frame"),2),
       (LP,plate(-1.),("ceram","glaze"),2),(UP,plate(1.),("ceram","glaze"),2),
       (LF,plate(-1.,True),("pad",),0),(UF,plate(1.,True),("pad",),0),
       ("lower floating rest rear",bump(-1.,.145),("pad",),2),("lower floating rest front",bump(-1.,.2050),("pad",),2),
       ("upper floating rest rear",bump(1.,.145),("pad",),2),("upper floating rest front",bump(1.,.2050),("pad",),2),
       ("lower right annular hinge eye",ear(1.),("bronze",),0),("lower left annular hinge eye",ear(-1.),("bronze",),0),
       ("upper middle annular hinge eye",ear(0),("bronze",),0),
       ("lower full held hinge and swivel bridge",heel(-1.),("frame",),2),("upper molded hinge tongue",heel(1.),("frame",),2),
       ("through neutral hinge axle",pin(),("bronze",),2),("lower blind supporting swivel sleeve",socket(),("frame",),0),
       ("heel rotary stop flange",collar_face(),("bronze",),0),("heel molded strain relief",boot(),("pad",),2),
       ("loose coiled cocoa cord",cord(),("cord",),2),("dry disconnected plug overmold",plug(),("frame",),2),
       ("plug terminal S1",contact_pin(-1.),("bronze",),2),("plug terminal S2",contact_pin(1.),("bronze",),2),
       ("upper cinnamon tactile island",touch(0),("clay",),2),("upper dark button within island",touch(1),("pad",),2),
       ("upper tiny unlit amber lens",touch(2),("bronze",),2)]
    return [("H363 "+n,g,k,e) for n,g,k,e in P]

def materials(out):
    T=out/"textures";T.mkdir()
    U=np.linspace(0.,1.,1536,dtype=np.float32)[None,:];V=np.linspace(0.,1.,640,dtype=np.float32)[:,None]
    a=.580+.039*np.sin(2*pi*(125*U-241*V))+.030*np.cos(2*pi*(323*U+159*V))+.018*np.cos(2*pi*(222*U-271*V))
    b=.420+.053*np.sin(2*pi*(7*U+276*V))+.025*np.sin(2*pi*(83*U-311*V))
    c=.310+.026*np.cos(2*pi*(205*U+43*V))+.045*np.sin(2*pi*(4.4*U+227*V))
    A=image_from_values(ID+" polymer dry grain",a,T/"oat-thyme-micrograin.png","Non-Color")
    B=image_from_values(ID+" brushed warm bronze",b,T/"satin-bronze-grain.png","Non-Color")
    C=image_from_values(ID+" warm ceramic glaze",c,T/"warm-ceramic-finish.png","Non-Color")
    for k,n,col,r,m,im in (
         ("moss","dry thyme outer sleeve",(.128,.212,.155),.521,.045,A),
         ("oat","toasted oat upper lacquer",(.385,.283,.193),.530,.079,A),
         ("frame","deep charcoal moss structure",(.082,.119,.084),.651,.043,A),
         ("ceram","amber warm ceramic sides",(.437,.281,.157),.448,.174,C),
         ("glaze","satin roasted sienna heater faces",(.428,.288,.171),.36,.242,C),
         ("pad","burnt moss compliant surfaces",(.051,.071,.047),.70,.022,None),
         ("clay","cinnamon fingertip insert",(.277,.123,.073),.626,.033,A),
         ("cord","dark warm umber cord",(.041,.031,.023),.730,.018,None),
         ("bronze","warm satin hardware without shine clipping",(.317,.215,.125),.43,.71,B)):
        m0=bpy.data.materials.new(ID+" "+n);m0.use_nodes=True;m0.diffuse_color=(*col,1.)
        f=m0.node_tree;p=f.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=m0.diffuse_color;p.inputs["Roughness"].default_value=r
        p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.280
        if im:
            k0=f.nodes.new("ShaderNodeTexImage");k0.image=im;f.links.new(k0.outputs["Color"],p.inputs["Roughness"])
        M[k]=m0

def mesh(n,g,ks,ch):
    V,F,U,K=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    q=d.uv_layers.new(name="H363 satin plate path UV")
    for k in ks:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for k,u in zip(p.loop_indices,U[j]):q.data[k].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o)
    o["move_as_upper_arm"]=upper(n)
    return o

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    p=out/(ID+"."+fmt)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(p),merge_vertices=True)
    bpy.context.view_layer.update();s=bpy.context.scene
    return s,{o.name:o for o in s.objects if o.type=="MESH"}

def upper(n):
    return "H363 upper" in n

def get(O,k):
    q=[o for n,o in O.items() if k in n]
    if len(q)!=1:raise ValueError(f"wrong transform group / parts missing {k}")
    return q[0]

def tree(o,angle=0.):
    W=(Matrix.Rotation(angle*pi/180,4,"X") if upper(o.name) else Matrix.Identity(4))@o.matrix_world
    return BVHTree.FromPolygons([W@v.co for v in o.data.vertices],[tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=26:raise ValueError("body and separate functional parts expected")
    W=[];nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        want=0 if any(k in n for k in ("floating gasket","annular hinge eye","swivel sleeve","rotary stop flange")) else 2
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        if chi!=want or any(not e.is_manifold for e in b.edges) or any(p.calc_area()<1.e-16 for p in b.faces) or not o.data.uv_layers.active or b.calc_volume(signed=True)<=0:
            raise ValueError(f"invalid real closed structure {n,chi,want}")
        nv+=len(b.verts);b.free()
        if not any(k in n for k in ("cocoa cord","plug overmold","plug terminal")):
            W.extend(tuple(o.matrix_world@v.co) for v in o.data.vertices)
    dm=np.ptp(W,axis=0)*1e3
    if not (36.<dm[0]<40. and 294.<dm[1]<299. and 34.<dm[2]<41.):raise ValueError(f"bad closed body scale {dm}")
    L=tree(get(O,L0));U0_=get(O,U0);LOW=tree(get(O,LP));UPO=get(O,UP)
    F=tree(get(O,LF));UF_=get(O,UF)
    E0=tree(get(O,"lower left annular hinge eye"));E1=tree(get(O,"lower right annular hinge eye"));A=tree(get(O,"neutral hinge axle"))
    D=tree(get(O,"lower full held hinge and swivel bridge"));S=tree(get(O,"swivel sleeve"));T=tree(get(O,"molded strain relief"))
    R=tree(get(O,"rotary stop flange"));C=tree(get(O,"cocoa cord"));P=tree(get(O,"disconnected plug overmold"))
    if not all((L.overlap(D),E0.overlap(D),E1.overlap(D),D.overlap(S),R.overlap(T),T.overlap(C),P.overlap(C),
                P.overlap(tree(get(O,"terminal S1"))),P.overlap(tree(get(O,"terminal S2"))))):
        raise ValueError("part fit not credible before opening")
    if A.overlap(E0) or A.overlap(E1) or S.overlap(T):raise ValueError("axle or external swivel cannot move in open bore")
    fg=0
    for x in (-.014,-.011,-.006,0.,.006,.011,.014):
        for a in np.linspace(0.,2*pi,12,endpoint=False):
            r=.00224
            for t in (E0,E1):
                if t.ray_cast((x,0.,0.),(0.,cos(a),sin(a)),r)[0] is not None:raise ValueError("false hinge bore")
            fg+=2
    samples=[];dims=0;gaps=[]
    for deg in (0.,3.,6.,9.,12.,16.,20.,24.,28.):
        U=tree(U0_,deg);UP_=tree(UPO,deg);F1=tree(UF_,deg)
        H=tree(get(O,"upper middle annular hinge eye"),deg)
        K=tree(get(O,"upper molded hinge tongue"),deg)
        if not H.overlap(K) or not K.overlap(U) or A.overlap(H) or H.overlap(E0) or H.overlap(E1):
            raise ValueError(f"hinge not interleaved and free {deg}")
        if any(q.overlap(t) for q in (L,LOW,F) for t in (U,UP_,F1)):
            raise ValueError(f"plates, gaskets or structural arms colliding {deg}")
        for l,u in (("lower floating rest rear","upper floating rest rear"),("lower floating rest front","upper floating rest front")):
            p=tree(get(O,l));q=tree(get(O,u),deg)
            if not all((p.overlap(L),p.overlap(LOW),q.overlap(U),q.overlap(UP_))):
                raise ValueError(f"floating supports are detached {deg,l}")
        if not LOW.overlap(F) or not UP_.overlap(F1):raise ValueError("unseated border gasket")
        out0=[]
        for x in (-.0090,-.006,-.003,0.,.003,.006,.009):
            for y in (.128,.145,.163,.184,.196):
                p=LOW.ray_cast((x,y,.000),(0.,0.,-1.),.014)[0]
                q=UP_.ray_cast((x,y,.000),(0.,0.,1.),.130)[0]
                if p is None or q is None or q[2]<=p[2]:raise ValueError(f"true opposed plates missing {deg,x,y,p,q}")
                a=(q[2]-p[2])*1e3;out0.append(a);dims+=2
                if deg==0. and not .79<a<.93:raise ValueError(f"closed cosmetic plate land fit incorrect {x,y,a}")
        samples.append((deg,min(out0),max(out0)));gaps.extend(out0)
    if any(a[1]>=b[1] for a,b in zip(samples,samples[1:])):raise ValueError("geometry gap fails monotonic closing")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as f:
            mag,ver,sz,n,k=struct.unpack("<4sIIII",f.read(20));J=json.loads(f.read(n))
        if mag!=b"glTF" or ver!=2 or k!=0x4e4f534a or len(J.get("meshes",[]))!=26 or len(J.get("images",[]))<3:
            raise ValueError("missing local geometry/PBR texture")
        if any("bufferView" not in q for q in J["images"]):raise ValueError("external finish file in GLB")
    return {"format":fmt,"parts":len(O),"welded_vertices":nv,"closed_body_without_cord_mm":np.round(dm,5).tolist(),
            "nine_actual_rigid_angle_clearances_mm":samples,"actual_opposed_ceramic_rays":dims,
            "unblocked_real_hinge_bore_rays":fg,"unheated_disabled_shape":True,
            "scope":"digital fit only; no temperatures, insulation, hair efficacy or skin use claims"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;s.unit_settings.system="METRIC";s.unit_settings.scale_length=1.
    materials(out);p=[mesh(*g) for g in parts()]
    p[0]["scope"]="Original electric-form grooming prop. Both glazed surface plates are cold and there are no hidden real electrical parts. Secondary arm may be posed about the true transverse X-axis."
    p[0]["references"]="https://www.ghdhair.com/hair-straighteners/ghd-original-p-580 ; https://uk.remington-europe.com/proluxe-hair-straightener-s9100-uk"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=p[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(A),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    mm=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    mm.inputs["Base Color"].default_value=(.093,.067,.046,1.)
    mm.inputs["Roughness"].default_value=.904;mm.inputs["Specular IOR Level"].default_value=.173
    ang={"hero":24.,"plate":28.,"closed":0.,"heel":15.}[view]
    for n,o in O.items():
        if upper(n):o.matrix_world=Matrix.Rotation(ang*pi/180,4,"X")@o.matrix_world
        if view=="plate" and any(k in n for k in ("cocoa cord","plug overmold","plug terminal")):o.hide_render=True
    bpy.context.view_layer.update()
    f.location.z=min((o.matrix_world@p.co)[2] for o in O.values() if not o.hide_render for p in o.data.vertices)-.00030
    V={"hero":((.475,.237,.392),(-.041,.042,.015),.456,.70,-1.68),
       "plate":((.153,.316,.084),(.000,.168,.039),.237,.75,-1.59),
       "closed":((.428,.166,.374),(-.052,.039,.003),.465,.70,-1.68),
       "heel":((.095,-.118,.052),(-.001,-.003,.001),.108,.79,-1.72)}
    P,A,S,R,e=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=e
    p=sc.world.node_tree.nodes["Background"];p.inputs["Strength"].default_value=.168
    p.inputs["Color"].default_value=(.250,.207,.164,1.)
    for o in sc.objects:
        if o.type!="LIGHT":continue
        iswide=view in ("hero","closed")
        if o.location.x<0:
            u=(-.349,-.209,.255) if iswide else (-.106,-.110,.081)
            o.data.energy=51.4 if iswide else 17.0
            o.data.size=.289 if iswide else .103;o.data.size_y=.092 if iswide else .043
            o.data.color=(1.,.899,.798)
        elif o.location.y>0:
            u=(.251,.233,.232) if iswide else (.100,.128,.093)
            o.data.energy=37.4 if iswide else 11.5
            o.data.size=.213 if iswide else .089;o.data.size_y=.081 if iswide else .035
            o.data.color=(.871,.938,1.)
        else:
            u=(.258,-.265,.092) if iswide else (.112,-.110,.040)
            o.data.energy=17.9 if iswide else 6.3
            o.data.size=.220 if iswide else .084;o.data.size_y=.073 if iswide else .029
        o.location=tuple(x+y for x,y in zip(A,u));orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","plate","closed","heel"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    t=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",t.revision) or not 400<=t.size<=4096 or not 1<=t.samples<=256:
        p.error("invalid revision or render quality")
    root=t.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=root/"assets"/"Studio"/ID/t.revision
    if t.operation=="build":build(out)
    elif t.operation=="audit":print(ID+" "+json.dumps(audit(out,t.format),indent=2))
    else:render(out,t.format,t.view,t.size,t.samples)

if __name__=="__main__":main()
