"""H099 / Linseed. Compact stationary exercise bike with an actual folding X.

Four bent steel frame rails, a through-pinned crossing with two lock positions,
opposed pedals, a grooved captive belt over two sheaves and a separate flywheel.
The oatmeal case separates into two wall-thickness cups for an archival view.
Photographic poses illustrate unloaded geometry only; no load, resistance,
performance, construction, or equipment safety claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png
from h002_boot_jack import blank,flat,rounded

ID="H099"
REFS=("https://www.decathlon.co.uk/p/exercise-bike-x-bike-100-v2-black/381526/c1m9002014",
      "https://sunnyhealthfitness.com/collections/x-bikes/products/foldable-magnetic-exercise-x-bike-sf-b223011",
      "https://sunnyhealthfitness.com/products/stationary-exercise-foldable-bike-sf-b2989")
VIEWS=("hero","open","folded","lock","drive","pedals","saddle","rear")
PZ=540.;FOLD=math.radians(19.);FOOT=322.
D0=(219.,229.);D1=(169.,324.);R0=56.4;R1=27.1
LOCKR=43.7;LOCKA=math.radians(156.)
PIVOT="X Full captive folding pivot axle"
PULL="B Copper setting pin latches both true detents"
RAIL=[("A Seat side L bent tube","A Seat side R bent tube"),("B Cockpit side L bent tube","B Cockpit side R bent tube")]
EYES=(("A L main pivot journal","A R main pivot journal"),("B L nested pivot journal","B R nested pivot journal"))
SOCK=("A Running lock eye always open throughout bore","A Folded lock eye always open throughout bore")
FEET=(("A L stabilizer nonslip shoe","A R stabilizer nonslip shoe"),("B L stabilizer nonslip shoe","B R stabilizer nonslip shoe"))
CASE=("A L physical pocket-thickness transmission cup","A R physical pocket-thickness transmission cup")
BELT="A True endless matte guarded belt"
SHEAVES=("A Drive sheave with real belt seat","A Flywheel sheave with real belt seat")
WHEEL="A Independent flywheel heavy outer ring"
SADDLE="A Contoured tan stitched saddle cushion"
BRAKE="A Copper knurled graduated resistance dial"
PEDALS=("A L independent pedal tread","A R independent pedal tread")
ARMS=("A L closed bended 140 crank arm","A R closed bended 140 crank arm")
EE=(*EYES[0],*EYES[1],*SOCK,*CASE,BELT,WHEEL)
XRAIL=(-52.,52.);XIN=(-24.,24.)
PA=((322.,37.),(278.,104.),(219.,221.),(115.,381.),(0.,PZ),(-114.,716.),(-198.,859.))
PB=((-322.,37.),(-275.,114.),(-213.,216.),(-107.,372.),(0.,PZ),(131.,753.),(228.,927.))

EXPECTED=102

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=VIEWS,default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a



def outward(n,V,F,U):
    # Establish one coherent orientation per closed component, then use its
    # signed tetrahedral sum after the world-axis/reflection mapping.
    # Reverse corresponding UV loops as well; there is no normal-only fix.
    edges={};adj=[[] for _ in F]
    for i,q in enumerate(F):
        for a,b in zip(q,q[1:]+q[:1]):
            if a==b:raise ValueError("collapsed face edge "+n)
            e=(min(a,b),max(a,b))
            edges.setdefault(e,[]).append((i,a<b))
    for p in edges.values():
        if len(p)!=2:raise ValueError("nonmanifold generator edge "+n)
        (i,a),(j,b)=p
        adj[i].append((j,a==b));adj[j].append((i,a==b))
    A=np.asarray(V,dtype=np.float64);flags={}
    for i in range(len(F)):
        if i in flags:continue
        flags[i]=False;queue=[i]
        for j in queue:
            for k,swap in adj[j]:
                wanted=bool(flags[j]^swap)
                if k not in flags:flags[k]=wanted;queue.append(k)
                elif flags[k]!=wanted:raise ValueError("nonorientable generator "+n)
        start=A[F[i][0]];vol0=[]
        for j in queue:
            p=A[list(F[j])]-start
            a,b=np.cross(p[1:-1],p[2:]),p[0]
            vol0.append(float(np.sum(a@b))*(-1. if flags[j] else 1.))
        vol=math.fsum(vol0)
        if abs(vol)<1.e-6:raise ValueError("zero oriented generator volume "+n)
        if vol<0.:
            for j in queue:flags[j]=not flags[j]
    return ([tuple(q[::-1] if flags[i] else q) for i,q in enumerate(F)],
            [tuple(q[::-1] if flags[i] else q) for i,q in enumerate(U)])

def faces_to_uv(V,F,s=113.):
    out=[]
    for q in F:
        a=np.asarray([V[k] for k in q]);b=np.sum(np.cross(a,np.roll(a,-1,axis=0)),axis=0)
        # Seam-free face islands; choose a physical-size projection with nonzero area.
        if abs(b[2])>=max(abs(b[0]),abs(b[1])):i,j=0,1
        elif abs(b[1])>abs(b[0]):i,j=0,2
        else:i,j=1,2
        out.append(tuple((.5+float(a0[i])/s,.5+float(a0[j])/s) for a0 in a))
    return out
def mesh(c,n,V,F,m,uv=None,smooth=False,flags=None):
    # Native build explicitly orients the casing cups, through eyes, and
    # continuous transmission belt before exporting either format.
    U=faces_to_uv(V,F) if uv is None else uv
    Q,U=outward(n,V,F,U)
    me=bpy.data.meshes.new(n+" / mm authored editable")
    me.from_pydata([tuple(float(t)*.001 for t in p) for p in V],[],Q);me.update()
    for mm in (m if flags is not None else (m,)):me.materials.append(mm)
    L=me.uv_layers.new(name="UVMap")
    for p,W in zip(me.polygons,U,strict=True):
        for i,w in zip(p.loop_indices,W,strict=True):L.data[i].uv=w
        p.use_smooth=bool(smooth and len(p.vertices)==4)
        if flags is not None:p.material_index=int(flags[p.index])
    o=bpy.data.objects.new(n,me);c.objects.link(o)
    return o




def norm(v):
    a=np.asarray(v,dtype=float);return a/max(1.e-15,float(np.linalg.norm(a)))
def arc(C,r,t):return np.asarray(C)+r*np.array((math.cos(t),math.sin(t)))
def capxy(C,D,r,s,N=68):
    a=np.asarray(C);b=np.asarray(D);delta=b-a;n=norm(delta);v=np.array((-n[1],n[0]))
    t=math.acos((r-s)/float(np.linalg.norm(delta)))
    F=[]
    for c,R,l,h in ((b,s,-t,t),(a,r,t,math.tau-t)):
        for q in np.linspace(l,h,N//2+1):F.append(c+R*(n*math.cos(q)+v*math.sin(q)))
    return np.asarray(F)
def shell(c,n,A,m,closed=True,smooth=True):
    P=np.asarray(A,dtype=float);J,K,_=P.shape;V=P.reshape(-1,3);F=[];U=[]
    E=np.linalg.norm(np.roll(P,-1,axis=0)-P,axis=2).mean(axis=1)
    E=np.r_[0.,np.cumsum(E[:J if closed else J-1])]
    for j in range(J if closed else J-1):
        k=(j+1)%J
        for i in range(K):
            h=(i+1)%K
            F.append((j*K+i,j*K+h,k*K+h,k*K+i))
            U.append(((i/K,E[j]/E[-1]),((i+1)/K,E[j]/E[-1]),((i+1)/K,E[j+1]/E[-1]),(i/K,E[j+1]/E[-1])))
    if not closed:
        G=(tuple(range(K-1,-1,-1)),tuple((J-1)*K+i for i in range(K)))
        F.extend(G);U.extend(faces_to_uv(V,G))
    return mesh(c,n,V,F,m,U,smooth=smooth)
def stem(c,n,X,A,m,closed=True,N=64):
    return shell(c,n,[[X(z,r*math.cos(t),r*math.sin(t)) for t in np.arange(N)*math.tau/N]
                      for z,r in A],m,closed)
def xs(c,n,YZ,A,m,closed=True,N=64):
    y,z=YZ
    return stem(c,n,lambda u,v,w:(u,y+v,z+w),A,m,closed,N)
def vs(c,n,x,y,A,m,closed=False,N=64):
    return stem(c,n,lambda a,b,d:(x+b,y+d,a),A,m,closed,N)
def xa(c,n,YZ,l,h,r,k,m):
    f=min((r-k)*.219,(h-l)*.16,.57)
    return xs(c,n,YZ,((l,r-f),(l+f,r),(h-f,r),(h,r-f),(h,k+f),(h-f,k),(l+f,k),(l,k+f)),m)
def bx(c,n,x,y,z,r,m):
    V,F,U=blank(rounded(x[0],x[1],y[0],y[1],r),flat(z[0]),flat(z[1]))
    return mesh(c,n,V,F,m,U)
def curve(Q,N=12):
    A=np.array(Q,dtype=float);R=[]
    for i in range(len(A)-1):
        a=A[i];b=A[i+1];d=.5*(b-A[max(i-1,0)]);e=.5*(A[min(i+2,len(A)-1)]-a)
        for t in np.linspace(0.,1.,N,endpoint=False):
            s=t*t*(3.-2.*t);R.append((1.-s)*a+s*b+(t*t*t-2.*t*t+t)*d+(t*t*t-t*t)*e)
    return np.array(R+[A[-1]])
def railpoints(seq,x):
    return curve([(x,y,z) for y,z in seq])
def pipe(c,n,Q,r,m,N=24):
    A=np.asarray(Q,dtype=float);G=[]
    T=[norm(A[1]-A[0])]+[norm(b-a) for a,b in zip(A[:-2],A[2:])]+[norm(A[-1]-A[-2])]
    B=np.array((1.,0.,0.)) if abs(T[0][0])<.87 else np.array((0.,0.,1.))
    for j,(t,a) in enumerate(zip(T,A,strict=True)):
        B=norm(B-np.dot(t,B)*t);D=np.cross(t,B)
        d=float(r[j] if hasattr(r,"__len__") else r)
        G.append([tuple(a+d*(B*math.cos(q)+D*math.sin(q))) for q in np.arange(N)*math.tau/N])
    return shell(c,n,G,m,False)
def footer(c,M):
    sage,cream,matte,tan,pin,bronze=M
    for j,sg in enumerate((1,-1)):
        q="A" if j==0 else "B";Q=PA if j==0 else PB;X=XRAIL if j==0 else XIN
        for k,x in enumerate(X):
            P=railpoints(Q,x)
            R=[(15.3 if j==0 else 13.2)-2.80*math.exp(-((z-PZ)/110.)**2) for _,_,z in P]
            pipe(c,RAIL[j][k],P,R,sage)
            xa(c,EYES[j][k],(0.,PZ),x-11.6,x+11.6,20.4 if j==0 else 18.7,8.31,pin)
        y=sg*FOOT
        xs(c,q+" full floor spreading beam",(y,34.0),((-216.,21.),(-212.,23.1),(211.,23.1),(216.,20.7)),sage,False)
        for k,s in enumerate((-1,1)):
            x=187.7*s
            bx(c,FEET[j][k],(x-40.,x+40.),(y-33.2,y+33.2),(0.,42.2),17.7,matte)
            # The metal tube seats above the true lowest elastomer pads.
            for u in (-1,1):
                xx=x+18.9*u
                bx(c,q+f" molded tactile bottom foot mark {k} {u}",(xx-1.7,xx+1.7),
                   (y-18.5,y+18.5),(40.4,42.8),1.27,matte)
        q0=Q[-1]
        xs(c,q+" top structural bridge",q0,((-62.,9.3),(-57.,11.3),(57.,11.3),(62.,9.3)),sage,False)
    xs(c,PIVOT,(0.,PZ),((-72.7,13.),(-70.0,16.4),(-64.8,16.4),(-62.3,7.88),
                        (62.5,7.88),(64.2,16.4),(70.4,16.4),(73.,13.1)),pin,False)
    for j in (-1,1):
        x=j*38.
        xa(c,"X floating hinge thrust bearing "+str(j),(0.,PZ),x-2.3,x+2.3,12.8,8.31,bronze)
    L=[tuple(arc((0.,PZ),LOCKR,t)) for t in (LOCKA,LOCKA+2*FOLD)]
    for j,u in enumerate(L):
        xa(c,SOCK[j],u,67.9,79.4,13.3,4.66,bronze)
    pipe(c,"A forged curved body connecting two open lock eyes",
         curve([(57.,-9.,PZ+8.),(67.,-29.,PZ+8.),(73.,-52.,PZ+7.),
                (73.,-56.,PZ+1.),(73.,-52.,PZ-7.)]),6.0,sage)
    pipe(c,"B hinge finger under actual radial lock withdrawal axis",
         curve([(26.,-2.,PZ+7.),(47.,-16.,PZ+9.),(57.,L[0][0]+4.5,L[0][1]),(60.5,L[0][0],L[0][1])]),6.2,sage)
    L0=L[0]
    xs(c,PULL,L0,((63.6,3.96),(64.1,4.25),(80.7,4.25),(81.6,7.86),(84.2,8.82),
                     (89.9,8.82),(91.3,8.10),(92.0,6.86)),bronze,False)
def collarprofile(l,h,r,k):
    return [(l,r-.43),(l+.39,r),(h-.40,r),(h,r-.44),(h,k+.41),(h-.38,k),(l+.36,k),(l,k+.46)]
def pan(c,n,j,m):
    s=(-1,1)[j];Mid=np.asarray(D0)
    a=capxy(D0,D1,93.,87.);T0=np.arctan2(a[:,1]-Mid[1],a[:,0]-Mid[0])
    # Ordered orbit is the convex perimeter. Its radial angle parameter also
    # traces the spindle port, so every x section is an open annulus.
    def loop(x,k,p=0.):
        Z=Mid+k*(a-Mid) if not p else Mid+np.column_stack((np.cos(T0),np.sin(T0)))*p
        return [(s*x,float(y),float(z)) for y,z in Z]
    A=[loop(.62,.956),loop(4.21,1.),loop(33.3,1.),loop(39.5,.990),loop(44.2,.955),
       loop(46.35,.903),loop(47.21,.803),loop(47.61,1.,15.52),loop(47.15,1.,14.33),
       loop(41.90,1.,14.33),loop(40.92,1.,15.54),loop(40.57,.789),
       loop(39.62,.914),loop(34.9,.949),loop(4.52,.949),loop(.62,.910)]
    return shell(c,n,A,m)
def drive(c,M):
    sage,cream,matte,tan,pin,bronze=M
    for j,n in enumerate(CASE):pan(c,n,j,cream)
    for j,C in enumerate((D0,D1)):
        r=(R0,R1)[j]
        xs(c,SHEAVES[j],C,((-10.1,r+1.7),(-9.,r+2.2),(-7.0,r+.89),(-5.65,r),(6.15,r),
                 (7.3,r+.89),(8.3,r+2.21),(10.,r+1.60)),pin,False,80)
    Z0=capxy(D0,D1,R0+.31,R1+.31);Z1=capxy(D0,D1,R0+4.11,R1+4.11)
    shell(c,BELT,[[(x,*tuple(v)) for v in p] for x,p in ((-5.21,Z1),(5.75,Z1),(5.75,Z0),(-5.21,Z0))],matte)
    y,z=D1
    xa(c,WHEEL,D1,13.6,30.2,76.4,57.1,pin)
    xs(c,"A Flywheel central hub physically sharing driven spindle",D1,((-20.2,8.35),(-19.,12.64),
          (30.4,15.7),(31.,14.3)),bronze,False)
    for j,t in enumerate(np.linspace(0.,math.tau,7,endpoint=False)):
        P=[(21.,*arc(D1,13.,t)),(21.,*arc(D1,32.,t+.089)),(21.,*arc(D1,59.8,t+.238))]
        pipe(c,"A Flywheel swept cast spoke "+str(j),curve(P,8),5.38,pin,N=20)
    for j,t in enumerate((.38,.61,.84,1.07)):
        p=arc(D1,82.52,t);q=arc(D1,84.9,t)
        pipe(c,"A Dark noncontact resistance shoe "+str(j),[(27.3,*p),(27.3,*q)],2.84,matte,N=22)
    vs(c,BRAKE,33.,145.,((430.,12.),(433.,16.2),(449.,16.2),(453.,15.05)),bronze,False)
    pipe(c,"A Dedicated internal resistance routing",
         curve([(33.,145.,431.),(34.,151.,410.),(27.3,199.,399.)],9),2.0,matte,N=16)
    xs(c,"A Independent crank through axle",D0,((-100.2,10.31),(-99.2,11.58),(99.2,11.58),(100.2,10.31)),pin,False)
    for j,s in enumerate((-1,1)):
        t=.624+(math.pi*j);C=arc(D0,140.0,t);y,z=C
        P=[(s*88.,*D0),(s*98.1,*arc(D0,26.,t)),(s*102.8,*arc(D0,112.,t)),(s*109.,y,z)]
        pipe(c,ARMS[j],curve(P,10),9.10,pin,N=28)
        xs(c,"A pedal turning axle "+str(j),C,((s*108.,5.64),(s*109.4,7.11),(s*210.6,7.11),
                    (s*213.2,5.73)),pin,False)
        v=sorted([s*116.6,s*216.8]);z0=(z-11.8,z+12.4)
        bx(c,PEDALS[j],v,(y-36.,y+36.),z0,12.5,matte)
        for k in range(5):
            yy=y-25.+k*12.5
            bx(c,f"A pedal {j} geometric grip bar {k}",(v[0]+8.,v[1]-8.),(yy-1.43,yy+1.43),
               (z+11.75,z+14.29),1.1,tan)
        q=curve([(v[0]+10.,y,z+9.),(v[0]+19.,y,z+44.),
                 ((v[0]+v[1])*.5,y,z+56.),(v[1]-17.,y,z+39.),(v[1]-10.,y,z+9.)])
        pipe(c,f"A pedal arch independent foot strap {j}",q,4.3,matte,N=22)


def rider(c,M):
    sage,cream,matte,tan,pin,bronze=M
    pipe(c,"A Lower clear outer seat mast",[(0.,-196.,849.),(0.,-202.,923.)],18.4,sage)
    pipe(c,"A Raised brushed adjustable saddle post",[(0.,-204.,904.),(0.,-212.,962.)],11.13,pin)
    xs(c,"A Real under-saddle horizontal clamp pin",(-212.,948.),((-46.,6.1),(-42.,8.2),(42.,8.2),(46.,6.1)),pin,False)
    for s in (-1,1):
        pipe(c,"A Undersaddle steel rail "+str(s),curve([(18.*s,-269.,949.),(26.*s,-230.,943.),
                    (23.*s,-198.,945.),(11.*s,-153.,955.)]),4.5,pin,N=20)
        f=s
        xa(c,"A bronze crank outer radial support "+str(s),D0,min(46.6*f,55.2*f),max(46.6*f,55.2*f),
           19.4,12.12,bronze)
    def padloop(scale,z,b=0.):
        V=[]
        for t in np.linspace(0.,math.tau,112,endpoint=False):
            y=80.*scale*math.sin(t)
            # Broad sit wings and smoothly narrowed front nose.
            a=(.80-.30*math.sin(t)+.10*math.cos(2.*t))
            x=92.*scale*math.cos(t)*a
            e=b*(.26*math.cos(t)**2-.11*math.sin(t)-.20*math.exp(-(x/19.)**2))
            V.append((x,-212.+y,z+e))
        return V
    shell(c,"A Satin backed saddle base",[
        padloop(.89,952.),padloop(.98,956.),padloop(1.004,961.),padloop(1.0,965.)],matte,False)
    shell(c,SADDLE,[padloop(.984,961.),padloop(1.013,965.3,2.),padloop(1.012,972.4,6.5),
        padloop(.978,978.6,11.),padloop(.863,983.6,24.),padloop(.64,985.8,27.),
        padloop(.36,985.9,25.),padloop(.118,985.3,21.)],tan,False)
    shell(c,"A Physically raised contrasting saddle perimeter welt",[
        padloop(.999,961.86,1.93),padloop(1.009,962.36,1.94),padloop(1.014,963.31,2.),
        padloop(1.008,964.00,2.),padloop(1.001,963.35,2.)],bronze)
    for j,s in enumerate((-1,1)):
        v=curve([(s*24.,228.,922.),(s*27.,241.,953.),(s*84.,242.,987.),
                 (s*137.,226.,993.),(s*154.,193.,987.),(s*158.,153.,983.)])
        pipe(c,"B Curved independent cockpit handrail "+str(j),v,11.5,sage)
        V=curve([(s*149.,215.,991.),(s*155.,197.,988.),(s*158.,154.,983.)])
        pipe(c,"B Warm black textured grip boot "+str(j),V,15.0,matte)
        for k in range(5):
            u=161.+9.0*k
            pipe(c,"B Grip low olive bump line "+str(j)+" "+str(k),
                 [(s*148.,u,991.1),(s*158.7,u,997.5),(s*169.6,u,990.5)],1.28,tan,N=16)
    tube=curve([(0.,228.,925.),(0.,233.,964.),(0.,229.,999.)],9)
    pipe(c,"B Actual mounted central console riser",tube,12.8,sage)
    bx(c,"B Oat temperature-neutral console housing",(-66.,66.),(178.,277.),(981.,1009.1),18.,cream)
    bx(c,"B Extremely dark inactive physical screen",(-52.,52.),(198.,257.),(1007.1,1011.4),8.8,matte)
    for j in range(3):
        x=-27.+j*27.
        vs(c,"B Separate warm tactile console control "+str(j),x,188.,
           ((1008.1,6.5),(1010.5,6.8),(1012.35,5.8)),bronze,False,N=36)
    vs(c,"A Real lowered resistance turret sleeve",33.,145.,
       ((405.,10.8),(414.,13.0),(434.,14.9),(435.8,13.8)),sage,False)
def product(c,M):footer(c,M);drive(c,M);rider(c,M)


def pbr(N,k):
    rng=np.random.default_rng(812421+37411*k);X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    a=lattice(rng,11,N);b=lattice(rng,39,N);c=lattice(rng,106,N);d=lattice(rng,220,N)
    if k==0:
        G=.053*a+.057*b+.062*c+.052*d;C=(.432,.485,.358);h=.125*G
    elif k==1:
        G=.036*a+.048*b+.069*c+.048*d;C=(.725,.624,.471);h=.123*G
    elif k==2:
        G=.062*a+.060*b+.085*c+.074*d;C=(.245,.228,.196);h=.198*G
    else:
        g=np.maximum(0.,.52*b+.48*c-.315)
        G=.075*a+.062*b+.096*c+.068*d-.095*g;C=(.625,.418,.287);h=.166*G
    dy,dx=np.gradient(h);z=np.sqrt(1.+(dx*5.45)**2+(dy*5.45)**2)
    rgb=np.asarray(C)[None,None,:]*(.956+G[:,:,None])
    nm=np.stack((.5-2.725*dx/z,.5+2.725*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q,0.,1.).astype(np.float32) for q in (rgb,nm)]

def materials(out):
    g=mapped(out,"H099 sage textured structural powder coated tubes",.548,(.432,.485,.358),0)
    a=mapped(out,"H099 warm oatmeal injection-molded cups",.612,(.725,.624,.471),1)
    k=mapped(out,"H099 dark graphite grained elastomer",.841,(.245,.228,.196),2)
    t=mapped(out,"H099 cognac tactile saddle and grip molding",.794,(.625,.418,.287),3)
    p=mat("H099 warm dark brushed linkage steel",.435,(.357,.318,.269),.659)[0]
    b=mat("H099 age warmed satin bronze turnings",.520,(.520,.287,.132),.546)[0]
    return g,a,k,t,p,b

def mapped(out,n,rough,c,k):
    m,b=mat(n,rough,c);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as p:
        for A,B in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(p)/("H099_"+str(k)+"_"+A+".png");png(f,B)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H099 Linseed "+str(k)+" "+A
            if A=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.529
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m



def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H099 Linseed • compact stationary fold bike",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original folding indoor X cycle, dual lock detents, independently modeled transmission and flywheel. Active camera-only poses do not alter the archived asset. Unloaded geometric appearance only."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None

def Xrot(A,t):
    A=np.asarray(A,dtype=float);v=A[:,2]-PZ
    return np.column_stack((A[:,0],A[:,1]*math.cos(t)-v*math.sin(t),PZ+A[:,1]*math.sin(t)+v*math.cos(t)))
def hit(ray,n,p,d,L):
    q=ray(n,tuple(p),tuple(d),L)
    if q is None:raise ValueError("missed real surface "+n+" at "+str(p))
    return np.asarray(q)
def close(n,k,u,e):
    if abs(k-u)>e:raise ValueError(f"{n}: {k:.7f} expected {u:.7f} ± {e:.7f}")
def twofit(W):
    # Real projected rail vertices against the authored outer casing profile.
    # This checks the one close neighboring larger part across the X width.
    vx=W[CASE[1]]
    q=vx[np.abs(vx[:,0]-4.21)<.001,1:]
    if len(q)<65:raise ValueError("actual exterior casing silhouette samples missing")
    mean=q.mean(axis=0);q=q[np.argsort(np.arctan2(q[:,1]-mean[1],q[:,0]-mean[0]))]
    E=np.roll(q,-1,axis=0)-q
    m=np.linalg.norm(E,axis=1)
    if min(m)<.05:raise ValueError("casing outline seam duplicate")
    B=np.concatenate([W[k] for k in RAIL[1]],axis=0)
    B=B[(B[:,2]>105.) & (B[:,2]<520.) & (abs(B[:,0])<46.3)]
    sides=[];foot=[];gap=[]
    for t in np.linspace(0.,FOLD,35):
        H=Xrot(B,2.*t)[:,1:]
        D=H[:,None,:]-q
        C=(E[:,0]*D[:,:,1]-E[:,1]*D[:,:,0])/m
        gap.append(float(np.min(np.max(-C,axis=1))))
        f=[min(Xrot(W[k],sg*t)[:,2].min() for k in a) for sg,a in zip((-1.,1.),FEET)]
        foot.append(abs(f[1]-f[0]))
        a0=Xrot(W[FEET[0][0]],-t);b0=Xrot(W[FEET[1][0]],t)
        sides.append(float(a0[:,1].mean()-b0[:,1].mean()))
    if min(gap)<.75 or max(foot)>.011 or sides[0]-sides[-1]<239.:
        raise ValueError(f"sampled fold clearance, real grounded feet and reduction: {min(gap)} / {max(foot)} / {sides[0]-sides[-1]}")
    return gap,foot,sides
def proof(W,ray):
    clearance=[]
    for j in (0,1):
        for k,x in enumerate(XRAIL if j==0 else XIN):
            n=EYES[j][k]
            for t in (.12,1.19,2.86,4.91):
                d=(0.,math.cos(t),math.sin(t));p=np.array((x,0.,PZ))
                a=float(np.linalg.norm(hit(ray,n,p,d,14.)-p))
                b=float(np.linalg.norm(hit(ray,PIVOT,p,d,14.)-p))
                close("true through pivot bearing",a,8.31,.015)
                close("real folding axle",b,7.88,.014)
                clearance.append(a-b)
    lock=[]
    for j,t in enumerate((LOCKA,LOCKA+2*FOLD)):
        y,z=arc((0.,PZ),LOCKR,t)
        if ray(SOCK[j],(59.,y,z),(1.,0.,0.),25.) is not None:
            raise ValueError("open two-location lock eye")
        for a in (.22,1.7,4.8):
            h=hit(ray,SOCK[j],(72.5,y,z),(0.,math.cos(a),math.sin(a)),10.)
            r=math.hypot(h[1]-y,h[2]-z)
            close("genuine circular detent bore",r,4.66,.009);lock.append(r)
        new=Xrot(np.array([(73.,*arc((0.,PZ),LOCKR,LOCKA))]),(0.,2.*FOLD)[j])[0]
        close("fold moving center registers with alternate physical bore",float(np.linalg.norm(new[1:]-np.array((y,z)))),0.,.001)
    t=math.atan2(D1[1]-D0[1],D1[0]-D0[0]);T=[]
    for j,(C,r,n,s) in enumerate(zip((D0,D1),(R0,R1),SHEAVES,(-1.,1.),strict=True)):
        p=np.array((.2,*C));theta=t+(math.pi if s<0. else 0.);d=(0.,math.cos(theta),math.sin(theta))
        a=float(np.linalg.norm(hit(ray,n,p,d,90.)-p))
        b=float(np.linalg.norm(hit(ray,BELT,p,d,96.)-p))
        h=hit(ray,BELT,p+np.array(d)*88.,tuple(-x for x in d),90.)
        th=float(np.linalg.norm(h-p))
        if not .24<b-a<.38 or not 3.78<th-b<3.82:raise ValueError("actual sheave/continuous belt tangent fit and wall")
        T.append((b-a,th-b))
    walls=[]
    for j,s in enumerate((-1,1)):
        n=CASE[j]
        for y,z in ((219.,298.),(185.,329.),(168.,356.),(192.,306.)):
            a=hit(ray,n,(52.*s,y,z),(-s,0.,0.),18.);b=hit(ray,n,(32.*s,y,z),(s,0.,0.),19.)
            t=abs(a[0]-b[0]);walls.append(t)
            if not 3.5<t<9.4:raise ValueError("true continuous casing wall thickness: "+str(t))
        if ray(n,(-59.,*D0),(1.,0.,0.),118.) is not None:
            raise ValueError("crank authentic through aperture")
    P=[]
    for j,s in enumerate((-1,1)):
        c=arc(D0,140.,.624+j*math.pi);v=(s*173.,c[0],c[1]+21.)
        q=hit(ray,PEDALS[j],v,(0.,0.,-1.),28.);close("actual opposed pedal flat",q[2]-c[1],12.4,.006)
        P.append(c-np.asarray(D0))
    close("two physically opposite crank phase vectors",float(np.linalg.norm(P[0]+P[1])),0.,1.e-8)
    G,F,B=twofit(W)
    h=np.concatenate(list(W.values()))
    return {"grounded_dimensions_mm":[round(v,6) for v in np.ptp(h,axis=0)],
        "real_pivot_lateral_clearance_mm":[round(min(clearance),6),round(max(clearance),6)],
        "two_alt_detent_hole_diameters_mm":[round(2*min(lock),6),round(2*max(lock),6)],
        "real_press_paired_belt_gap_and_thickness_mm":[list(map(lambda t:round(t,6),p)) for p in T],
        "real_case_wall_mm":[round(min(walls),6),round(max(walls),6)],"crank_radius_mm":140.0,
        "folded_relative_rotation_deg":38.0,"fold_sample_poses":len(G),
        "folded_projected_near_rail_to_case_min_mm":round(min(G),6),
        "feet_equal_contact_max_error_mm":round(max(F),7),
        "feet_spread_open_folded_mm":[round(B[0],5),round(B[-1],5)]}
def verify(label):
    O={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or not {PIVOT,*SOCK,*CASE,BELT,*PEDALS,*FEET[0],*FEET[1]}.issubset(O) or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in bpy.context.scene.objects):
        raise ValueError("only independent production parts, got "+str(len(O)))
    W={};A=[]
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-8)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            u=min((f.calc_area() for f in b.faces),default=0.)
            E=len(b.verts)-len(b.edges)+len(b.faces)
            expected=0 if n in EE or n.startswith(("X floating hinge","A bronze crank","A Physically raised")) else 2
            if e or v<=0. or u<1.e-14 or not o.data.uv_layers or E!=expected:
                raise ValueError(f"{n}: open={e}, volume={v}, face={u}, UV={len(o.data.uv_layers)}, Euler={E} expected {expected}")
            W[n]=np.array([tuple(float(t)*1000. for t in q.co) for q in b.verts])
            A.append((n,len(b.verts),raw,round(v,15)))
        finally:b.free()
    return {"format":label,"parts":A,"live_assembly_checks":proof(W,lambda n,p,d,L:cast(O[n],p,d,L)), "passed":True}

def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H099 Linseed")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed PBR images")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("eight embedded images and actual asset-only meshes")
    print("H099 QA "+json.dumps(R),flush=True)





CAM={
 "hero":((1.64,-1.71,1.27),(.008,-.020,.500),1.44,.912),
 "open":((2.17,-.023,.967),(0.,0.,.559),1.43,.938),
 "folded":((2.17,-.023,.967),(0.,0.,.559),1.43,.938),
 "lock":((.497,-.171,.662),(.064,-.030,.552),.177,.861),
 "drive":((-.992,.460,.592),(-.001,.180,.287),.398,.833),
 "pedals":((.881,.724,.465),(.020,.207,.220),.590,.810),
 "saddle":((-.453,-.662,1.218),(0.,-.212,.960),.320,.845),
 "rear":((-.915,-2.01,1.18),(0.,-.046,.500),1.41,.907)}
def tr(x,y,z):return Matrix.Translation(Vector((x*.001,y*.001,z*.001)))
def tilt(t):return tr(0.,0.,PZ)@Matrix.Rotation(t,4,"X")@tr(0.,0.,-PZ)
def pose(sc,v):
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    if v=="folded":
        for n,o in O.items():
            if n.startswith(("A ","B ")):o.matrix_world=tilt((-1. if n.startswith("A ") else 1.)*FOLD)@o.matrix_world
        z=min((o.matrix_world@q.co).z for o in O.values() for q in o.data.vertices)
        for o in O.values():o.matrix_world=tr(0.,0.,-1000.*z)@o.matrix_world
    if v=="drive":
        for n in (CASE[0],RAIL[0][0],ARMS[0],PEDALS[0],"A bronze crank outer radial support -1",
                  "A pedal turning axle 0","A pedal arch independent foot strap 0",*[f"A pedal 0 geometric grip bar {k}" for k in range(5)]):
            O[n].hide_render=True
    if v=="lock":O[PULL].matrix_world=tr(15.9,0.,0.)@O[PULL].matrix_world
def photo(c,v):
    f=mat("Photo only toasted mineral floor",.89,(.195,.170,.130))[0]
    w=mat("Photo only shadow sage coffee wall",.917,(.175,.193,.148))[0]
    bx(c,"Photo only warm stage floor",(-2290.,2200.),(-2140.,2200.),(-35.,-.079),59.,f)
    bx(c,"Photo only studio wall",(-2090.,2100.),(866.,933.),(-.27,2420.),44.,w)

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view);bpy.context.view_layer.update()
    photo(collection("Photo only • warm muted room and geometric contact only",sc.collection),a.view)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,r=CAM[a.view];sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*r)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.23
    sc.world=bpy.data.worlds.new("Photo only warm muted apartment ambient ceiling")
    sc.world.use_nodes=True;q=sc.world.node_tree.nodes["Background"]
    q.inputs["Color"].default_value=(.531,.508,.457,1.);q.inputs["Strength"].default_value=.347
    for n,P,w,W,H,c,K in (
        ("broad tungsten-tinted key across saddle and shaped tubing",(.454,-.829,1.522),399.8,.548,.759,(1.,.891,.743),(.019,.103,.492)),
        ("quiet warm opening into the visible transmission cavity",(-.749,.183,.700),122.9,.403,.486,(1.,.932,.831),(.015,.171,.446)),
        ("soft atelier cool outline along folding tube shoulders",(.463,.842,1.415),331.1,.507,.696,(.824,.905,1.),(-.041,.042,.483)),
        ("neutral low reflection for the lower two floor beams",(-.085,-.782,.481),55.2,.341,.490,(.959,.928,.842),(.005,-.027,.270))):
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object
        o.name="Photo only • "+n;o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=W;o.data.size_y=H;o.data.color=c;aim(o,K)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
