"""H463 / Mallow, an original reversible gridded work-surface mat for paper and fabric crafts.
Five editable laminate plies, contrasting two face layouts, and softly molded true perimeter edges.
Category context only: https://olfa.com/blogs/craft/which-mat-is-right-for-your-next-project
https://olfa.com/products/rm-cg-aqa-12-x-18-double-sided-self-healing-rotary-mat-aqua
This is a visual asset of the self-healing mat category. No material healing, blade safety or durability claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|reverse|use|edge [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H463"
PLIES=("01 Terracotta reverse-facing soft layout skin",
       "02 Lower plum shock-spreading tie ply",
       "03 Warm oat stable center lamina",
       "04 Forest green upper resilient tie ply",
       "05 Sage primary face with metric paper registration")
CLAY="Fired clay matte reverse with sparse fabric grid"
PLUM="Dust plum low-luster laminate tie"
CORE="Peeking warm oat structural mat core"
FERN="Dark forest quiet laminate tie"
SAGE="Soft thyme matte face with dense metric guide"
OWN={n:m for n,m in zip(PLIES,(CLAY,PLUM,CORE,FERN,SAGE))}
RPROFILE=((.014,458.45,328.24,8.28),(.087,458.83,328.66,8.45),
 (.219,459.42,329.21,8.69),(.377,459.93,329.82,8.82),(.537,460.16,330.12,8.97),
 (.727,460.30,330.28,9.03),(1.107,460.39,330.37,9.09),(1.552,460.40,330.38,9.10),
 (1.950,460.40,330.39,9.10),(2.173,460.38,330.36,9.09),
 (2.371,460.32,330.31,9.05),(2.705,460.13,330.08,8.94),
 (2.936,459.87,329.79,8.79),(3.105,459.52,329.40,8.65),
 (3.221,459.08,328.97,8.51),(3.249,458.79,328.72,8.36))
CUTS=(0,4,6,9,11,15)
ZPLANES=tuple(RPROFILE[i][0] for i in CUTS)
MX=241.
MY=173.5
A3=(420.,297.)
GUIDE=np.asarray([33.5,-86.6])
TOPZ=3.249

class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([(x+241.)/482.,.5+(y if self.mode==1 else -y)/347.])
        self.F.append(ix)
    def join(self,A,B,loop=True):
        for i in range(len(A) if loop else len(A)-1):
            j=(i+1)%len(A);self.face(A[i],A[j],B[j]);self.face(A[i],B[j],B[i])
    def cap(self,A):
        c=np.mean(A,axis=0)
        for i in range(len(A)):self.face(c,A[i],A[(i+1)%len(A)])
    def data(self):
        P=np.asarray(self.P);F=np.asarray(self.F,np.int32);U=np.asarray(self.U).reshape(-1,3,2)
        E={};adj=[[] for _ in F]
        for i,(a,b,c) in enumerate(F):
            for j,k in ((a,b),(b,c),(c,a)):
                q=(min(j,k),max(j,k))
                if q not in E:E[q]=(i,j<k)
                else:
                    if E[q] is None:raise ValueError("Source edge shared by three faces")
                    l,p=E[q];v=p==(j<k);E[q]=None
                    adj[i].append((l,v));adj[l].append((i,v))
        if any(a is not None for a in E.values()):raise ValueError("Source shell has boundary")
        state={0:False};todo=[0]
        for i in todo:
            for j,t in adj[i]:
                s=state[i]^t
                if j in state:
                    if state[j]!=s:raise ValueError("Nonorientable source part")
                else:state[j]=s;todo.append(j)
        if len(todo)!=len(F):raise ValueError("Source component disconnected")
        k=np.array([state[i] for i in range(len(F))])
        F[k]=F[k][:,[0,2,1]];U[k]=U[k][:,[0,2,1],:]
        A=P[F];vol=np.einsum('ij,ij->i',A[:,0],np.cross(A[:,1],A[:,2])).sum()/6.
        if abs(vol)<1.e-8:raise ValueError("Zero authored body volume")
        if vol<0.:F=F[:,[0,2,1]];U=U[:,[0,2,1],:]
        return P,F.tolist(),U.reshape(-1,2)

def xy(P,z):
    return np.c_[P,np.broadcast_to(z,len(P))]

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()


def rr(w,h,r):
    q=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi/2,(j+1)*math.pi/2,18)
        q.extend(np.c_[x*(w/2-r)+r*np.cos(t),y*(h/2-r)+r*np.sin(t)])
    return np.asarray(q)

def place_rr(w,h,r,z,x=0.,y=0.):
    p=rr(w,h,r)+[x,y]
    return xy(p,z)

def box(x,y,z0,z1,w,h,r):
    k=min(.81,(z1-z0)*.20)
    return loft([place_rr(w*a,h*a,r*a,z,x,y) for z,a in (
            (z0,.976),(z0+k,1.),(z1-k,1.),(z1,.981))])






def section(z,w,h,r):
    # Rectangular work area with four tangent rounded corners.
    P=[]
    for j,(x,y) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        t=np.linspace(j*math.pi*.5,(j+1)*math.pi*.5,26)
        P.extend(np.c_[x*(w*.5-r)+r*np.cos(t),y*(h*.5-r)+r*np.sin(t)])
    return xy(np.asarray(P),z)

def parts():
    D={}
    for k,n in enumerate(PLIES):
        rings=[section(*r) for r in RPROFILE[CUTS[k]:CUTS[k+1]+1]]
        D[n]=loft(rings,mode=-1 if k==0 else 1)
    return D

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v




DIGITS=(
 ("01110","11011","11011","11011","11011","11011","01110"),
 ("00100","01100","00100","00100","00100","00100","01110"),
 ("01110","11011","00011","00110","01100","11000","11111"),
 ("11110","00011","00011","01110","00011","11011","01110"),
 ("00110","01110","11010","11010","11111","00010","00010"),
 ("11111","11000","11000","11110","00011","11011","01110"),
 ("01110","11000","11000","11110","11011","11011","01110"),
 ("11111","00011","00110","00110","01100","01100","01100"),
 ("01110","11011","11011","01110","11011","11011","01110"),
 ("01110","11011","11011","01111","00011","00011","01110"))


def artwork(U,V,face):
    mask=np.zeros_like(U);accent=np.zeros_like(U)
    X=2.*MX*(U[0]-.5);Y=2.*MY*(V[:,0]-.5)
    def rect(x,y,w,h,strength=1.,special=False):
        a,b=np.searchsorted(X,[x-w*.5-.18,x+w*.5+.18]);c,d=np.searchsorted(Y,[y-h*.5-.18,y+h*.5+.18])
        L=(accent if special else mask)[c:d,a:b]
        u=np.minimum(.53+(w*.5-abs(X[None,a:b]-x))/.142,
                     .53+(h*.5-abs(Y[c:d,None]-y))/.134)
        np.maximum(L,np.clip(u,0.,1.)*strength,out=L)
    def rule(p,q,w,strength=1.,special=False):
        p=np.asarray(p);q=np.asarray(q);v=q-p;s=float(v@v)
        a,b=np.searchsorted(X,[min(p[0],q[0])-w,min(max(p[0],q[0])+w,X[-1])])
        c,d=np.searchsorted(Y,[min(p[1],q[1])-w,min(max(p[1],q[1])+w,Y[-1])])
        A=X[None,a:b]-p[0];B=Y[c:d,None]-p[1]
        t=np.clip((A*v[0]+B*v[1])/s,0.,1.)
        u=np.hypot(A-t*v[0],B-t*v[1])
        L=(accent if special else mask)[c:d,a:b]
        np.maximum(L,np.clip(.51+(w*.50-u)/.161,0.,1.)*strength,out=L)
    def num(x,y,n,dx=.537,dy=.581,strength=.96,special=True):
        m=str(n)
        for j,k in enumerate(m):
          for p,row in enumerate(DIGITS[int(k)]):
            for i,a in enumerate(row):
                if a=="1":rect(x+((j-(len(m)-1)*.5)*6.+i-2.)*dx,y+(3.-p)*dy,dx*1.07,dy*1.06,strength,special)
    def scales(xe,ye,step):
        rect(0.,ye,2.*xe,.615,.91);rect(0.,-ye,2.*xe,.615,.91)
        rect(xe,0.,.620,2.*ye,.91);rect(-xe,0.,.620,2.*ye,.91)
        for x in np.arange(-xe,xe+.02,step):
            major=(abs((x+xe)%50.)<.03)
            for sign in (-1.,1.):
                L=3.0 if major else 1.66
                rect(x,sign*(ye+L*.43),.49 if major else .31,L,.84)
                if major:num(x,sign*(ye+6.02),int(round(x+xe))//10)
        for y in np.arange(-ye,ye+.02,step):
            major=(abs((y+ye)%50.)<.03)
            for sign in (-1.,1.):
                L=2.78 if major else 1.64
                rect(sign*(xe+L*.41),y,L,.52 if major else .32,.84)
                if major:num(sign*(xe+8.15),y,int(round(y+ye))//10)
    if face==1:
        scales(210.,140.,5.)
        for x in range(-210,211,10):
            if abs((x+210)%50)==0:w,k=.642,.72
            else:w,k=.43,.35
            rect(x,0.,w,280.,k)
        for y in range(-140,141,10):
            if abs((y+140)%50)==0:w,k=.64,.72
            else:w,k=.43,.35
            rect(0.,y,420.,w,k)
        for sx in (-1.,1.):
          for sy in (-1.,1.):
            x,y=sx*A3[0]*.5,sy*A3[1]*.5
            rect(x-sx*7.0,y,14.,.90,.89,True);rect(x,y-sy*3.55,.89,7.1,.89,True)
        for ang,r,n in ((30,63.4,30),(45,86.7,45),(60,62.2,60)):
            t=math.radians(ang);v=np.asarray([math.cos(t),math.sin(t)])
            a=GUIDE+v*r
            rule(GUIDE,a,.713,.89,True);num(*(a+v*5.34),n,.454,.504)
        for j in (-1.,1.):
            rect(-169.,j*153.,21.2,.66,.84,True)
            rect(-184.,j*153.,4.2,.66,.80,True)
            rect(-186.9,j*153.,1.01,.66,.71,True)
    else:
        scales(200.,125.,5.)
        for x in range(-200,201,25):
            if (x+200)%50==0:rect(x,0.,.73,250.,.84)
            else:
                for y in range(-124,125,6):rect(x,float(y),.53,2.54,.58)
        for y in range(-125,126,25):
            if (y+125)%50==0:rect(0.,y,400.,.73,.84)
            else:
                for x in range(-197,198,6):rect(float(x),y,2.43,.53,.58)
        for t in (25.,50.,75.,100.):
            for j in (-1.,1.):
                rect(j*t,0.,.69,13.22,.87,True);rect(0.,j*t,13.22,.69,.87,True)
        p0=np.asarray([-155.,-98.])
        for ang,r in ((30,88.0),(45,86.5),(60,70.0)):
            t=math.radians(ang);v=np.asarray([math.cos(t),math.sin(t)])
            rule(p0,p0+v*r,.75,.91,True);num(*(p0+v*(r+5.02)),ang,.51,.56)
        for j in (1.,-1.):
            rect(141.,j*147.6,32.6,.72,.81,True)
            rect(120.1,j*147.6,4.7,.65,.81,True)
    return mask,accent

def material_set(out):
    rng=np.random.default_rng(463386)
    q=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(q,q)
    a=lattice(rng,34);b=lattice(rng,140);c=lattice(rng,416);d=lattice(rng,17)
    M={}
    for face,n,col,shade,highlight in (
       (1,SAGE,(.108,.203,.158),(.522,.597,.422),(.740,.591,.335)),
       (0,CLAY,(.307,.140,.088),(.661,.468,.307),(.807,.603,.354))):
        g,k=artwork(U,V,face)
        # Fine molded stipple is a shallow normal finish, not cut damage or an inferred healing mechanism.
        P=np.maximum(0.,b*.63+c*.96-.614)**2
        C=np.array(col,np.float32)[None,None,:]*(1.+.043*a+.052*b+.073*c-.324*P)[...,None]
        C=C*(1.-g[...,None])+np.asarray(shade,np.float32)[None,None,:]*g[...,None]
        C=C*(1.-k[...,None])+np.asarray(highlight,np.float32)[None,None,:]*k[...,None]
        H=.0062*b+.0146*c-.0144*P+.00043*g
        M[n]=material(out,n,C,.758+.040*a+.019*b-.079*g-.096*k,H,461.0)
    M[PLUM]=solid(PLUM,(.224,.112,.094),.706)
    M[CORE]=solid(CORE,(.489,.290,.133),.727)
    M[FERN]=solid(FERN,(.079,.133,.104),.713)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Mallow physical grid physical UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=False
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r




def build(out):
    D=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for i,(k,d) in enumerate(D.items()):
        o=mesh(k,d,M[OWN[k]])
        o["design intent"]="Reversible craft-grid mat. No tests or claims about physical material healing."
        o["laminate physical thickness mm"]=ZPLANES[i+1]-ZPLANES[i]
        if i==4:o["paper outline register mm"]=[420.,297.]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
         export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (CLAY,SAGE):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    if m in (CLAY,SAGE):
        for i,f in enumerate(p.polygons):
            if i%29:continue
            for j in f.loop_indices:
                v=o.matrix_world@p.vertices[p.loops[j].vertex_index].co
                u=p.uv_layers.active.data[j].uv
                uv=np.asarray([.5+v.x*1000./(2.*MX),.5+v.y*(1. if m==SAGE else -1.)*1000./(2.*MY)])
                if np.max(np.abs(np.asarray(u)-uv))>3.e-6:
                    raise ValueError("Face artwork is not registered to physical metric coordinates")
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.



def mechanics(M):
    center_witnesses=[];seams=[];rim=[];a3=[]
    for i,n in enumerate(PLIES):
        T=M[n][1];strong=ZPLANES[i+1];low=ZPLANES[i]
        for x in (-211.17,-137.19,-90.3,-17.85,33.29,105.51,211.27):
            for y in (-152.21,-106.68,-61.43,-6.19,47.27,95.16,151.45):
                t=cast(T,(x,y,5.34),(0.,0.,-1.),8.)
                b=cast(T,(x,y,-1.72),(0.,0.,1.),7.)
                if t is None or b is None or abs(t[2]-strong)>.001 or abs(b[2]-low)>.001:
                    raise ValueError(f"Bad physical thickness at {n} {(x,y)}, wanted {(low,strong)}")
                center_witnesses.append(t[2]-b[2])
                if i:
                    lower=cast(M[PLIES[i-1]][1],(x,y,5.19),(0.,0.,-1.),8.)
                    if lower is None or abs(lower[2]-b[2])>.001:
                        raise ValueError("Layer skins are detached or overlap")
                    seams.append(b[2]-lower[2])
        Z=np.asarray(RPROFILE[CUTS[i]:CUTS[i+1]+1],float)
        for z in np.linspace(low,strong,7)[1:-1]:
            for j in (0,1):
              w=float(np.interp(z,Z[:,0],Z[:,j+1]))*.5
              for s in (-1.,1.):
                for k in range(-113,114,37):
                    p=np.array([0.,0.,z]);p[j]=s*245.;p[1-j]=k
                    d=np.zeros(3);d[j]=-s
                    h=cast(T,p,d,103.)
                    if h is None or abs(s*h[j]-w)>.004:raise ValueError(f"Exposed ply edge deformed or was removed {n} {j} {z:.4f}")
                    rim.append(float(s*h[j]))
    for x in (-210.,210.):
        for y in (-148.5,148.5):
            p=cast(M[PLIES[-1]][1],(x,y,7.),(0.,0.,-1.),6.)
            if p is None or abs(p[2]-TOPZ)>.001:raise ValueError("A3 working rectangle does not fit")
            a3.append(p)
    if ZPLANES[-1]-ZPLANES[0] <3.20:raise ValueError("Physical mat became too thin")
    return {"laminae":len(PLIES),"ply_gauges_mm":list(np.diff(ZPLANES)),
       "contact_plane_pair_witnesses":len(center_witnesses),"laminate_seam_witnesses":len(seams),
       "physical_edge_rays":len(rim),"A3_flat_register_witnesses":len(a3),"metric_rectangle_mm":list(A3)}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable reversible mat laminate inventory changed")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    V=np.concatenate([d[0] for d in M.values()]);E=np.ptp(V,axis=0)
    if np.max(np.abs(E-[460.40,330.39,3.235]))>.005:raise ValueError(f"Wrong overall mat sizes {E}")
    print("H463 actual "+fmt+" "+json.dumps(dict(mechanics(M),mm=list(E))))

def flat(P,z0,z1):
    A=np.asarray(P,float);C=A.mean(axis=0);Q=[]
    for z,s in ((z0,.996),(z0+.11*(z1-z0),1.),(z1-.17*(z1-z0),1.),(z1,.998)):
        Q.append(xy((A-C)*s+C,z))
    return loft(Q)

def proof():
    card=solid("Photo only thick matte oatmeal project card",(.632,.515,.348),.838)
    light=solid("Photo only fine cream linen fabric swatch",(.672,.552,.388),.872)
    ochre=solid("Photo only warm ginger patchwork scrap",(.521,.257,.115),.824)
    indigo=solid("Photo only lightly faded sage cloth swatch",(.276,.381,.295),.863)
    tag=solid("Photo only dark moss woven design",(.177,.227,.131),.888)
    maize=solid("Photo only original pale flax decoration",(.763,.619,.394),.842)
    Z=TOPZ+.005
    q=[(-160.,-61.32),(-159.0,-62.),(-41.,-62.),(-40.,-61.0),(-40.,37.12),(-40.72,38.),(-159.21,38.),(-160.,37.17)]
    mesh("Photo only 120 by 100 metric craft panel",flat(q,Z,Z+.496),card)
    a=math.pi*.25;R=np.asarray([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    P=np.asarray(((0.,0.),(72.,0.),(72.,43.),(0.,43.)))
    C=GUIDE.copy()
    U=P@R.T+C
    mesh("Photo only aligned forty-five degree plain linen swatch",flat(U,Z+.003,Z+.611),light)
    W=np.asarray(((0.,0.),(71.82,0.),(71.82,.842),(0.,.85)))
    U=W@R.T+C
    mesh("Photo only plain selvage on aligned linen swatch",flat(U,Z+.613,Z+.711),maize)
    for i in range(14):
       d=i*4.69+3.55
       a=np.asarray(((d,6.),(d+.463,6.12),(d+.31,38.35),(d-.11,38.45)))
       p=a@R.T+C
       mesh(f"Photo only lightweight woven stripes {i}",flat(p,Z+.612,Z+.646),tag if i%3 else ochre)
    q=np.array(((0.,0.),(79.,0.),(78.1,31.),(47.4,32.1),(26.,31.),(0.,31.)))+[-137.,61.13]
    mesh("Photo only sage scrap behind card",flat(q,Z+.014,Z+.393),indigo)
    r=np.asarray(((0.,0.),(71.,0.),(70.6,27.7),(42.4,28.9),(0.,27.6),(-.8,11.4)))+[83.3,69.1]
    mesh("Photo only ginger loose paper scrap",flat(r,Z+.015,Z+.381),ochre)
    for j in range(5):
        w=.705;h=j*5.7+71.411
        p=[(-133.47,h),(-66.21,h+.232),(-66.44,h+.232+w),(-133.36,h+w)]
        mesh(f"Photo only tiny woven edge threads {j}",flat(p,Z+.397,Z+.424),maize if j%2 else tag)

VIEWS={
 "hero":((.236466,-.448885,.57077),(.000466,-.000885,.00277),.744),
 "reverse":((-.146039,-.38071,.623066),(-.001039,-.00271,.006066),.729),
 "use":((.204388,-.338297,.589618),(.001388,-.002297,.005618),.765),
 "edge":((-.357,-.371,.151),(-.161,-.125,.003),.225)
}

def stage(s,v):
    if v=="reverse":
        T=Matrix.Translation((0.,0.,(TOPZ+.014)*.001))@Matrix.Rotation(math.pi,4,"X")
        for n in OWN:
            o=s.objects[n];o.matrix_world=T@o.matrix_world
    if v=="use":proof()

def lights(s,v):
    L=(
      ((-.342,-.426,.555),22.9,.231,.325,(1.,.873,.721),(-.016,-.021,.013)),
      ((.382,-.185,.238),9.56,.129,.200,(.886,.953,1.),(.035,-.003,.014)),
      ((.291,.366,.474),14.81,.210,.275,(1.,.895,.778),(.017,.005,.008)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.131,.123,.119,1.);B["Strength"].default_value=.429
    s.view_settings.exposure=-.283
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.249,.233,.190,1.)

def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*3//4;s.render.resolution_percentage=100
    s.cycles.samples=int(spp);s.cycles.max_bounces=8
    s.render.image_settings.file_format="PNG";s.render.filepath=str(f)
    bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=sys.argv[sys.argv.index("--")+1:]
    out=directory(a[0]);cmd=a[1]
    if cmd=="build":build(out)
    elif cmd=="audit" and len(a)==3 and a[2] in ("blend","glb"):audit(out,a[2])
    elif cmd=="render" and len(a) in (4,5,6) and a[2] in ("blend","glb") and a[3] in VIEWS:render(out,*a[2:])
    else:raise ValueError(__doc__)
