"""H500 / Claywash, original one-ended architectural paint roller with a removable napped sleeve.
Independent five-rib frame cage, axle and tapered core, no brush chemistry or coating performance assumed.
Appearance only: https://www.purdy.com/en/products/rollers/whitedove
https://www.woosterbrush.com/roller-frames/magikage-frames/
The painted wall swatch is a photo witness, not an archived part or a material-remediation claim.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|sleeve|cage|wall [width] [samples]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio


ASSET="H500"
A=np.arange(144)*math.tau/144
CO=np.cos(A);SI=np.sin(A)
DX=np.asarray([1.,0.,0.])
DY=np.asarray([0.,1.,0.])
UP=np.asarray([0.,0.,1.])
NAPS=154
BORE=16.22
WALL=24.86
PHOTO_X=177.
Z_WALL=112.
RIB_ANGLES=tuple((i+.13)*math.tau/5. for i in range(5))
WOOD="Warm pale birch longitudinal grain"
COAT="Muted thyme enamel fine grain"
NAPMAT="Soft oat architectural paint roller nap"
GLASS="Deep cinnamon brown polymer core"
BUSH="Warm charcoal acetal sleeve cage hub"
METAL="Satin champagne parked steel frame"
WIRE="Warm brushed stainless convex cage ribs"
END="Burnt-clay orange ferrule"
AXLE="01 One-piece bent and straight cantilever rod"
GRIP="02 Shaped birch grip with real axial opening"
FERRULE="03 Terracotta front receiver collar"
HEEL="04 Sage butt collar with recessed open heel"
ROOT="05 End thrust washer at shoulder"
NOSE="06 Chamfered retaining nib at free tip"
HUB0="07 Left grooved cage end hub and rolled stop flange"
HUB1="08 Right grooved cage guide hub"
CORE="09 Open tubular warm rust-brown sleeve core"
NAP="10 Contoured open flocked architectural nap"
RIBS=tuple(f"{11+i:02d} Spring cage support rib {i+1}" for i in range(5))
OWN={AXLE:METAL,GRIP:WOOD,FERRULE:END,HEEL:COAT,ROOT:METAL,NOSE:BUSH,
     HUB0:BUSH,HUB1:BUSH,CORE:GLASS,NAP:NAPMAT,**dict.fromkeys(RIBS,WIRE)}
TUBE={GRIP,FERRULE,HEEL,ROOT,NOSE,HUB0,HUB1,CORE,NAP}
SLEEVE=(CORE,NAP)
CAGE=(ROOT,NOSE,HUB0,HUB1,*RIBS)

class Stitch:
    def __init__(self,mode=1):
        self.mode=mode
        self.P=[];self.F=[];self.U=[];self.I={}
    def face(self,*pp):
        ix=[]
        for q in pp:
            x,y,z=q=tuple(round(float(v),8) for v in q)
            if q not in self.I:self.I[q]=len(self.P);self.P.append(q)
            ix.append(self.I[q]);self.U.append([.5+x/163.,.5+y/163.])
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

def loft(RR,ring=False,mode=1):
    A=Stitch(mode)
    for a,b in zip(RR[:-1],RR[1:]):A.join(a,b)
    if ring:A.join(RR[-1],RR[0])
    else:A.cap(RR[0]);A.cap(RR[-1])
    return A.data()

def solid(n,c,r,m=0.):
    v=bpy.data.materials.new(n);v.use_nodes=True;v.diffuse_color=(*c,1.)
    p=v.node_tree.nodes["Principled BSDF"].inputs
    p["Base Color"].default_value=(*c,1.);p["Roughness"].default_value=r;p["Metallic"].default_value=m
    return v





def xyz(x,y,z):return np.asarray([x,y,z])

def yz(a):
    return xyz(0.,math.cos(a),math.sin(a))

def textured(d,axis):
    P,F,_=d
    C=P[np.asarray(F,int)]
    if axis=="roller":
        U=(C[:,:,0]+74.4)/148.8
        V=np.mod(np.arctan2(C[:,:,2],C[:,:,1])/math.tau,1.)
        seam=np.ptp(V,axis=1)>.5
        V[seam]=np.where(V[seam]<.5,V[seam]+1.,V[seam])
    elif axis=="grip":
        U=(C[:,:,1]+228.8)/95.7
        V=np.mod(np.arctan2(C[:,:,2],C[:,:,0]-1.4)/math.tau,1.)
        seam=np.ptp(V,axis=1)>.5
        V[seam]=np.where(V[seam]<.5,V[seam]+1.,V[seam])
    else:
        U=.5+C[:,:,0]/289.
        V=.5+(C[:,:,1]+.71*C[:,:,2])/326.
    return P,F,np.stack((U,V),axis=-1).reshape(-1,2)

def cylinder(Q,closed=False):
    return textured(loft([np.c_[np.full(len(A),x),r*CO,r*SI] for x,r in Q],closed),"roller")

def compose_cubic(a,b,c,d,n,stop=False):
    t=np.linspace(0.,1.,n,endpoint=stop)[:,None]
    return (1.-t)**3*np.asarray(a)+3.*t*(1.-t)**2*np.asarray(b)+3.*t*t*(1.-t)*np.asarray(c)+t**3*np.asarray(d)

def steel():
    q=[(1.4,-229.5),(1.4,-137.45)]
    N=compose_cubic(q[-1],(1.4,-115.5),(-23.8,-101.4),(-41.1,-83.3),24)
    M=compose_cubic((-41.1,-83.3),(-61.42,-62.04),(-93.65,-58.20),(-96.68,-28.8),28)
    K=compose_cubic((-96.68,-28.8),(-97.86,-17.33),(-96.04,0.),(-76.8,0.),32)
    P=np.array([q[0],(1.4,-225.67),*N,*M,*K,(-76.8,0.),(-68.48,0.),(66.79,0.),(70.81,0.),(72.23,0.),(73.52,0.)])
    radii=np.full(len(P),3.047);radii[0]=2.860;radii[-2:]=[2.605,2.49]
    C=np.gradient(P,axis=0)
    # Explicit endpoint tangents, plus exact horizontal at the beginning of the long rolling journal.
    C[:3]=[0.,1.]
    C[-6:]=[1.,0.]
    C=C/np.linalg.norm(C,axis=1)[:,None]
    W=[np.c_[x+CO*r*v,y-CO*r*u,r*SI] for (x,y),(u,v),r in zip(P,C,radii)]
    return textured(loft(W),"flat")

def ygrip(Q,rin,shape=.83):
    P=[]
    for y,a,b in Q:
        P.append(np.c_[1.4+a*np.sign(CO)*abs(CO)**shape,np.full(len(A),y),b*np.sign(SI)*abs(SI)**shape])
    for y,r in rin:P.append(np.c_[1.4+r*CO,np.full(len(A),y),r*SI])
    return textured(loft(P,True),"grip")

def grip():
    a=[(-225.14,9.12,8.83),(-224.65,10.24,9.61),(-223.81,11.27,10.07),(-221.67,12.11,10.41),
       (-216.45,13.08,11.14),(-210.81,14.35,11.91),(-202.71,15.08,12.16),(-192.81,14.89,12.22),
       (-181.2,13.83,11.49),(-169.34,12.05,10.51),(-159.81,11.04,9.92),(-149.67,9.60,8.83),
       (-141.16,9.46,8.68),(-139.84,9.34,8.52),(-139.41,8.87,8.14)]
    return ygrip(a,[(-139.41,3.63),(-140.61,3.27),(-221.69,3.27),(-224.91,3.41),(-225.14,3.68)])

def ferrule():
    return ygrip([(-139.29,9.21,8.54),(-139.09,9.64,8.87),(-136.77,9.35,8.59),
       (-134.62,7.81,7.62),(-133.14,5.56,5.39),(-132.83,4.46,4.31)],
       [(-132.83,3.45),(-133.77,3.30),(-138.75,3.30),(-139.29,3.63)])

def heel():
    # Short end cuff and recessed axial relief.
    Q=[(-238.71,6.25,4.9),(-238.04,7.49,5.52),(-236.4,8.41,5.91),(-232.61,9.21,6.19),
       (-228.57,10.22,7.14),(-225.36,9.83,8.72),(-225.29,9.21,8.34)]
    return ygrip(Q,[(-225.29,3.64),(-227.55,3.48),(-233.90,3.48),(-238.71,3.76)])

def hs(x,r,bay):
    v=np.zeros(len(A))
    for q in RIB_ANGLES:v+=np.maximum(np.cos(A-q),0.)**92
    R=r-bay*v
    return np.c_[np.full(len(A),x),CO*R,SI*R]

def hub(right):
    if right:
        q=[(61.8,13.82,.84),(62.17,14.64,1.12),(64.1,15.45,1.47),(68.86,15.45,1.47),
           (71.01,15.34,1.21),(72.31,14.42,.66),(72.55,12.99,.17),(72.55,3.68,0.),
           (71.44,3.28,0.),(62.66,3.28,0.),(61.8,3.67,0.)]
    else:
        q=[(-73.72,17.42,0.),(-73.55,17.64,0.),(-73.37,17.83,0.),(-73.13,17.85,0.),
          (-72.93,17.61,0.),(-72.93,15.37,.30),(-70.4,15.51,1.53),(-64.54,15.51,1.53),
          (-62.05,14.71,1.11),(-61.73,13.28,.66),(-61.73,3.69,0.),(-62.93,3.28,0.),
          (-72.72,3.28,0.),(-73.72,3.85,0.)]
    return textured(loft([hs(*v) for v in q],True),"roller")

def cage_rib(a):
    r=yz(a);v=yz(a+math.pi/2.)
    B=np.arange(48)*math.tau/48.
    Q=[]
    for x in np.linspace(-71.83,72.01,92):
        ed=np.clip((abs(x)-57.2)/13.5,0.,1.)
        seat=np.clip(max((-69.18-x)/2.54,(x-69.12)/2.72),0.,1.)
        seat=seat*seat*(3.-2.*seat)
        y=14.83+.205*math.cos(math.pi*x/141.)+.18*ed-3.02*seat
        s=.80-.037*ed+.022*math.sin((x+52.)*math.pi/171.)
        Q.append(np.c_[np.full(len(B),x),np.outer(y+s*np.cos(B),r[1:])+np.outer(.595*np.sin(B),v[1:])])
    return textured(loft(Q),"roller")

def core():
    return cylinder(((-72.75,17.22),(-72.49,17.80),(-71.82,18.040),(71.79,18.040),(72.47,17.78),(72.73,17.20),
        (72.73,16.67),(72.13,BORE),(69.83,BORE),(-70.22,BORE),(-72.25,BORE),(-72.75,16.59)),True)

def nap():
    tx=np.linspace(-73.85,73.85,NAPS)
    R=[np.c_[np.full(len(A),-73.85),18.07*CO,18.07*SI]]
    for x in tx:
        t=np.clip((73.89-abs(x))/2.54,0.,1.)
        t=t*t*(3.-2.*t)
        rad=19.84+4.62*t
        p=(.086*np.sin(31*A+.33*x)+.073*np.sin(55*A-.683*x)+.063*np.cos(39*A+.795*x)
            +.068*np.cos(16*A-.481*x)+.031*np.cos(71*A+1.28*x))
        u=rad+(t*.70+.30)*p
        R.append(np.c_[np.full(len(A),x),u*CO,u*SI])
    for x,s in ((73.85,18.07),(72.27,18.064),(-72.27,18.064)):
        R.append(np.c_[np.full(len(A),x),s*CO,s*SI])
    return textured(loft(R,True),"roller")

def parts():
    return {AXLE:steel(),GRIP:grip(),FERRULE:ferrule(),HEEL:heel(),ROOT:cylinder(((-76.29,5.25),(-76.14,6.65),
       (-75.8,7.28),(-74.39,7.28),(-74.16,6.89),(-74.16,3.30),(-74.44,3.21),(-76.29,3.21)),True),
       NOSE:cylinder(((72.69,4.72),(72.81,5.04),(73.20,5.07),(74.20,4.83),(74.76,4.23),(74.93,3.79),
          (74.93,2.85),(74.47,2.76),(72.85,2.76),(72.69,3.17)),True),
       HUB0:hub(False),HUB1:hub(True),CORE:core(),NAP:nap(),
       **{n:cage_rib(a) for n,a in zip(RIBS,RIB_ANGLES)}}


def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Claywash authored surface").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in q.polygons:
        f.material_index=0;f.use_smooth=True
    q.update();o=bpy.data.objects.new(n,q);bpy.context.scene.collection.objects.link(o);return o

def directory(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Start in main repository")
    return Path.cwd()/"assets"/"Studio"/ASSET/r

def build(out):
    P=parts();out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    M=material_set(out)
    for n,d in P.items():
       o=mesh(n,d,M[OWN[n]])
       o["design intent"]="Architectural roller form; wall and paint are non-archived photography witnesses."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,COAT,NAPMAT):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in TUBE else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.

def material_set(out):
    rng=np.random.default_rng(500621)
    t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t)
    a=lattice(rng,18);b=lattice(rng,51);c=lattice(rng,174);d=lattice(rng,687)
    h=np.cos(math.tau*(61.*V+.52*a+.40*b+.21*np.cos(math.tau*(1.11*U+.46*V))))
    j=np.cos(math.tau*(123.*U+221.*V+.6*c+.33*d))
    k=np.cos(math.tau*(159.*U-193.*V+.49*c+.48*d))
    loop=np.clip(.44*j+.47*k+.30*d+.16*b,-.8,.86)
    M={}
    for name,col,r,f,e,m in (
       (WOOD,(.52,.329,.153),.555,.132*h+.074*b+.045*d,.007*h+.0078*d+.0047*c,.02),
       (COAT,(.172,.287,.211),.622,.047*a+.047*b+.054*c+.034*d,.0064*b+.009*d+.004*c,.07),
       (NAPMAT,(.571,.465,.322),.786,.18*loop+.089*b+.058*d,.017*loop+.011*c+.0077*d,.0)):
        C=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        q=material(out,name,C,r+.024*c+.059*d,e,438.)
        q.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=m
        if name==NAPMAT:
            q.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.31
            q.node_tree.nodes["Principled BSDF"].inputs["Sheen Roughness"].default_value=.41
        M[name]=q
    M.update({m:solid(m,c,r,x) for m,c,r,x in (
       (GLASS,(.290,.121,.066),.664,.025),(BUSH,(.107,.099,.083),.541,.172),
       (METAL,(.411,.353,.282),.359,.711),(WIRE,(.561,.419,.264),.429,.604),
       (END,(.429,.174,.091),.617,.022))})
    return M


def mechanics(M):
    def hit(n,p,d,l):
        return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual ray missed "+n+" "+str(np.round(p,4)))
        return q
    through=[];clear=[];backing=[];journal=[];ribs=[];end=[];blank=[];bond=[];slide=[]
    for a in (np.arange(63)+.269)*math.tau/63.:
        d=yz(a)
        for n,rad in ((CORE,15.37),(NAP,17.81),(HUB0,3.09),(HUB1,3.09)):
            if hit(n,-DX*76.+rad*d,DX,152.) is not None:raise ValueError("A genuine open axial passage became blocked "+n)
            through.append(n)
        for x in (-69.27,-64.90,-46.68,-18.81,.091,28.41,48.71,64.73,69.86):
            p=DX*x
            c=must(CORE,p,d,17.64);o=must(NAP,p,d,19.93)
            k=must(CORE,p+d*22.,-d,5.93)
            clear.append(float((c-p)@d))
            backing.append(float((o-k)@d))
        for n,x in ((HUB0,-65.8),(HUB1,66.38)):
            p=DX*x
            r=must(n,p,d,5.0);s=must(AXLE,p,d,4.0)
            journal.append(float((r-s)@d))
        for h,k,x,r in ((ROOT,HUB0,-74.,5.25),(HUB1,NOSE,72.61,4.26),(HUB0,CORE,-72.84,17.03)):
            p=x*DX+d*r
            f=must(h,p,-DX,4.07);t=must(k,p,DX,5.17)
            end.append(float((t-f)@DX))
    for i,(n,a) in enumerate(zip(RIBS,RIB_ANGLES)):
        for x in np.linspace(-68.98,68.89,78):
            for u in (-.0135,.0,.0142):
                d=yz(a+u);p=DX*x
                c=must(CORE,p,d,17.6)
                g=must(n,p+18.02*d,-d,4.4)
                ribs.append(float((c-g)@d))
        d=yz(a)
        for hub_name,xx in ((HUB0,-68.82),(HUB1,67.51)):
            p=DX*xx
            hubtop=must(hub_name,p+16.01*d,-d,3.7)
            wirebottom=must(n,p,d,17.02)
            blank.append(float((wirebottom-hubtop)@d))
        for hub_name,xx in ((HUB0,-71.53),(HUB1,71.72)):
            p=DX*xx
            h=must(hub_name,p+16.01*d,-d,4.7)
            w=must(n,p+16.01*d,-d,4.7)
            bond.append(float((h-w)@d))
        # Every individual rib leaves a free bay between the roller journal and its skin.
        for x in (-54.81,-23.83,11.28,49.35):
            if hit(n,DX*x+yz(a+.17)*18.06,-yz(a+.17),6.75) is not None:
                raise ValueError("Five separate spring supports no longer form an open cage")
    for travel in (.29,2.92,6.07,9.11,14.89,20.29,31.29,47.11,64.37,83.11,101.73,122.71,146.66):
        lo=-72.72+travel;hi=min(74.90,72.68+travel)
        for x in np.linspace(lo+.011,hi-.011,6) if hi>lo+.022 else ():
            for n,a in zip(RIBS,RIB_ANGLES):
                d=yz(a)
                hull=[hit(k,DX*x+19.26*d,-d,19.26) for k in (n,HUB0,HUB1,NOSE,AXLE)]
                outer=[float(q@d) for q in hull if q is not None]
                if not outer:raise ValueError("Expected an actual inner frame section during sleeve draw-off")
                h=must(CORE,DX*(x-travel),d,17.81)+DX*travel
                slide.append(float(h@d-max(outer)))
    wood=[]
    for a in (np.arange(59)+.33)*math.tau/59.:
        d=xyz(math.cos(a),0.,math.sin(a));p=xyz(1.4,-180.03,0.)
        h=must(GRIP,p,d,4.96);x=must(AXLE,p,d,4.09)
        wood.append(float((h-x)@d))
        if hit(GRIP,xyz(1.4,-226.,0.)+d*3.033,DY,87.6) is not None:
            raise ValueError("The grip is no longer a true sleeve")
    checks=(("open cylindrical core radius",clear,16.19,16.23),("fabric/liner offset",backing,.018,.033),
       ("free axle journal",journal,.224,.241),("five actual cage support clearance",ribs,.342,.85),
       ("axial part retention",end,.095,.474),("end hub grooved rib relief",blank,.04,.57),
       ("birch through handle ferrule path",wood,.214,.235),
       ("bonded rib anchors in both hubs",bond,.65,1.72),("13 staged hollow-sleeve draw-off positions",slide,.343,13.8))
    for what,v,a,b in checks:
        if not a<min(v)<=max(v)<b:raise ValueError(f"{what}: measured {min(v):.6f} {max(v):.6f}; design {a} {b}")
    return {label:dict(rays=len(v),range_mm=[min(v),max(v)]) for label,v,_,_ in checks} | {
       "true_through":len(through),"separate_ribs":len(RIBS),"no_load_friction_or_coating_claim":True}

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Every sleeve, exposed support and cantilever part is required")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 174.<E[0]<178. or not 262.50<E[1]<263.85 or not 49.00<E[2]<49.61:
        raise ValueError(f"Original roller geometry changed: {E}")
    print("H500 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))


def tf(d,T,R=None):
    p,f,u=d;return (p if R is None else p@R.T)+np.asarray(T),f,u

def panel():
    t=np.arange(26)*math.pi/50.
    Q=[]
    for y,w,h,r in ((WALL,101.0,119.8,3.81),(WALL+.4,101.4,120.2,4.03),
                    (WALL+5.54,101.4,120.2,4.03),(WALL+6.0,101.01,119.81,3.83)):
        V=[]
        for i,(sx,sz) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=t+math.pi*.5*i
            V.extend(np.c_[sx*(w-r)+r*np.cos(a),np.full(len(a),y),120.35+sz*(h-r)+r*np.sin(a)])
        Q.append(np.asarray(V))
    return textured(loft(Q),"flat")

def painted():
    # Closed scenic coating and a genuinely rippled terminal edge, not an alpha overlay.
    z=np.linspace(Z_WALL+.013,225.7,119)
    u=(z-z.min())/(z.max()-z.min())
    v=np.linspace(-1.,1.,43)
    e=np.clip((u-.841)/.159,0.,1.)
    Q=[]
    for y,w,dz in ((WALL-.233,70.1,.18),(WALL-.186,70.6,.08),(WALL-.129,71.31,.0),(WALL+.022,71.35,.0)):
        x=w-4.53*e**1.43+.37*np.sin(z*.97)+.29*np.cos(z*2.167)+.511*np.sin(z*.142)
        a=.58*np.sin(z*.136)+x;b=.29*np.cos(z*.267)-x
        X=(b[:,None]*(1-v)+a[:,None]*(1+v))*.5
        rip=-6.3*v**4+1.42*np.cos(13.1*v)+.59*np.sin(87.5*v)+.42*np.sin(34.3*v)
        Z=z[:,None]+dz+e[:,None]**1.12*rip[None,:]
        Y=y+(.015*np.cos(5.3*X+Z*2.4)+.010*np.sin(4.4*X-Z*2.77))*(y<WALL)
        Q.append(np.stack((X,Y,Z),axis=-1))
    R=Stitch()
    for g in (Q[0],Q[-1]):
        for a,b in zip(g[:-1],g[1:]):R.join(a,b,False)
    for a,b in zip(Q[:-1],Q[1:]):
        for q,t in ((a[0,:],b[0,:]),(a[-1,:],b[-1,:]),(a[:,0],b[:,0]),(a[:,-1],b[:,-1])):
            R.join(q,t,False)
    return textured(R.data(),"flat")

def prepare(v,P):
    def roll(a):
        c=math.cos(a);s=math.sin(a)
        return np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
    if v=="wall":
        R=roll(.345)
        Q={n:tf(d,(0.,0.,Z_WALL),R) for n,d in P.items()}
        return {n:(d,OWN[n]) for n,d in Q.items()} | {
          "Photo only warm ivory plaster upright swatch":(panel(),"PropPlaster"),
          "Photo only actual pale terracotta paint swath":(painted(),"PropPaint")}
    Q={n:d for n,d in P.items() if v=="hero" or n not in SLEEVE}
    lower,upper=0.,.145
    front=Q[NAP if v=="hero" else HUB0][0]
    rear=np.concatenate([Q[n][0] for n in (GRIP,FERRULE,HEEL)])
    # Equal floor registration of the actual near rim and the grip, not a hanging assembly.
    for i in range(26):
        a=(lower+upper)*.5
        Z=roll(a)[2]
        if np.min(rear@Z)>np.min(front@Z):lower=a
        else:upper=a
    R=roll((lower+upper)*.5)
    z=.029-min(np.min(d[0]@R[2]) for d in Q.values())
    D={n:(tf(d,(0.,0.,z),R),OWN[n]) for n,d in Q.items()}
    if v=="sleeve":
        dz=.029-np.min(P[NAP][0]@R[2])
        D.update({n:(tf(P[n],(PHOTO_X,0.,dz),R),OWN[n]) for n in SLEEVE})
    return D

VIEWS={
  "hero":((.245,-.312,.407),(-.003,-.113,.026),.388,4,5),
  "sleeve":((.305,-.385,.555),(.061,-.071,.024),.522,4,5),
  "cage":((-.184,-.121,.218),(-.007,-.014,.018),.214,4,5),
  "wall":((.271,-.478,.244),(-.012,-.077,.114),.479,5,6)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="wall":
        Q["PropPlaster"]=solid("Photo only bone limestone swatch",(.465,.419,.331),.851)
        Q["PropPaint"]=solid("Photo only warm clay matte paint strip",(.359,.152,.099),.748)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in prepare(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    L=(
      ((-.291,-.303,.431),58.,.326,.311,(1.,.900,.758),(-.023,-.028,.070)),
      ((.374,-.210,.192),27.2,.220,.292,(.861,.929,1.),(.031,-.041,.081)),
      ((.081,.215,.399),49.,.249,.358,(1.,.868,.690),(-.007,-.026,.054)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs
    B["Color"].default_value=(.130,.148,.142,1.);B["Strength"].default_value=.274
    s.view_settings.exposure=-.348
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.129,.155,.138,1.)


def render(out,fmt,view,w="1920",spp="64"):
    f=out/(fmt+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    s=load(out,ASSET,fmt);stage(s,view)
    c=studio(s);lights(s,view);p,t,z,y,x=VIEWS[view]
    c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=z;c.data.clip_start=.001
    s.render.resolution_x=int(w);s.render.resolution_y=int(w)*y//x;s.render.resolution_percentage=100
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
