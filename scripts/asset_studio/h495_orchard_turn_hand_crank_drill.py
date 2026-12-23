"""H495 / Orchard Turn, original hand-cranked household detail drill.
Open bronze-ring face drive and small orthogonal pinion, oiled ash palm ends, real chuck aperture and blunt demonstration insert.
Appearance context: https://www.leevalley.com/en-us/shop/tools/hand-tools/drills/32294-traditional-hand-drill
https://collection.sciencemuseumgroup.org.uk/objects/co45691/bevel-gear-brace-drill
Inert independent prop geometry only. No fabrication, load, maximum speed, cutting or drilling-performance claims.
-- r01 build | r01 audit blend|glb | r01 render blend|glb hero|gear|chuck|work [width] [samples]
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

ASSET="H495"
ZG=131.48
NW=44
NP=11
KA=math.radians(53.27)
AX0=np.asarray([0.,0.,ZG])
XB=np.asarray([1.,0.,0.])
YB=np.asarray([0.,1.,0.])
UP=np.asarray([0.,0.,1.])
TH=np.arange(144)*math.tau/144.
DC=np.c_[np.sin(TH),np.cos(TH)]
HEAD="01 Sage offset continuous backbone"
PALM="02 Solid figured white ash thrust handle"
BAND="03 Toasted handle ferrule"
BEARING="04 Hollow body support for exposed crank axle"
CRANKPIN="05 Cylindrical face-drive axle and shoulders"
RING="06 Authentic forty-four scallop-tooth face-drive ring"
HUB="07 Bronze four-spoke ring bore"
SPOKES=tuple(f"{i+8:02d} Swept warm drive-wheel spoke" for i in range(4))
CRANK="12 Graphite crescent hand crank"
CAP="13 Turned warm ash crank palm grip"
CAP_PIN="14 Flush warm copper cap around crank grip end"
GUIDES=("15 Lower through-bored main shaft journal","16 Upper through-bored main shaft journal")
SHAFT="17 Continuous vertical output shaft"
PINION="18 Eleven-tooth actual conic-profile pinion"
CHUCK="19 Perforated dark knurled chuck collar"
JAWS=tuple(f"Jaw {i+1} separate visible chamfered collet shoe" for i in range(3))
INSERT="23 Decorative blunt fluted wood sample insert"
WOOD="Warm lightly oiled white ash fine grain"
SAGE="Moss and sage satin-cast body paint"
BRONZE="Aged honey-bronze muted hardware"
GRAPHITE="Warm pebbled charcoal steel"
NICKEL="Smoked brushed neutral nickel"
OWN={HEAD:SAGE,PALM:WOOD,BAND:BRONZE,BEARING:SAGE,CRANKPIN:NICKEL,RING:BRONZE,HUB:BRONZE,
     **dict.fromkeys(SPOKES,BRONZE),CRANK:GRAPHITE,CAP:WOOD,CAP_PIN:BRONZE,
     **dict.fromkeys(GUIDES,SAGE),SHAFT:NICKEL,PINION:NICKEL,CHUCK:GRAPHITE,
     **dict.fromkeys(JAWS,NICKEL),INSERT:GRAPHITE}
RINGS={BAND,BEARING,RING,HUB,*GUIDES,PINION,CHUCK}
WHEEL={RING,HUB,*SPOKES,CRANK,CAP,CAP_PIN}
PIN_GROUP={PINION,CHUCK,*JAWS,INSERT,SHAFT}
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


def uv(d,k=0):
    p,f,u=d;V=p[np.asarray(f)]
    sx=.5+(V[:,:,0]+.39*V[:,:,1])/127.;sy=(V[:,:,2]-.16*V[:,:,1])/255.
    if k==1:
        sx=.5+(V[:,:,0]+.63*V[:,:,2]-116.)/141.;sy=.5+V[:,:,1]/71.
    elif k==2:
        sx=.5+(V[:,:,0]+.46*V[:,:,1])/144.;sy=.5+(V[:,:,2]-133.)/141.
    return p,f,np.stack((sx,sy),axis=-1).reshape(-1,2)

def yc(y,r,x=0.,z=ZG):
    rr=np.asarray(r);q=DC*(rr if rr.ndim==0 else rr[:,None])
    return np.c_[x+q[:,0],np.full(len(q),y),z-q[:,1]]

def zc(z,r,x=0.,y=0.,tag=0):
    rr=np.asarray(r);q=DC*(rr if rr.ndim==0 else rr[:,None])
    return np.c_[x+q[:,0]*(1. if not tag else .946),y+q[:,1],np.full(len(q),z)]

def ysolid(Q,x=0.,z=ZG,hole=False,mode=0):
    return uv(loft([yc(y,r,x,z) for y,r in Q],hole),mode)

def zsolid(Q,x=0.,y=0.,hole=False,mode=0):
    return uv(loft([zc(z,r,x,y) for z,r in Q],hole),mode)

def backbone():
    # Off-centred strong-looking spine stays behind both rotating axes.
    P=((69.83,-8.91,5.22,4.01),(70.52,-11.04,8.21,6.19),(73.12,-12.71,9.28,7.71),
       (78.32,-12.79,8.68,7.85),(85.78,-11.77,6.56,6.83),(92.01,-15.88,5.71,6.09),
       (93.21,-16.79,5.11,5.99),(101.14,-16.96,5.18,6.07),(102.36,-16.32,5.44,6.21),
       (106.18,-12.82,7.12,7.72),(110.45,-11.96,6.68,6.80),
       (119.14,-12.71,6.17,6.51),(124.31,-12.63,7.68,6.88),(128.07,-12.46,8.53,7.14),
       (137.32,-12.15,8.35,6.87),(149.95,-12.55,7.12,6.32),(161.38,-12.8,6.95,6.75),
       (167.44,-12.53,7.95,7.67),(172.58,-11.46,8.73,8.36),(177.28,-10.82,8.99,8.91),
       (180.0,-10.6,8.31,7.74),(181.14,-10.5,6.81,6.66))
    d=np.sign(DC)*np.abs(DC)**.84
    def back_offset(z):
        return np.interp(z,[69.,107.8,110.45,119.14,124.31,128.07,137.32,149.95,161.38,172.58,181.14],
            [0.,0.,-.44,-4.90,-10.43,-13.65,-13.76,-7.34,-1.7,0.,0.])
    return uv(loft([np.c_[back_offset(z)+d[:,0]*a,y+d[:,1]*b,np.full(len(d),z)] for z,y,a,b in P]))

def palm():
    Q=[]
    R=np.sign(DC)*np.abs(DC)**.913
    for z,y,a,b in ((176.32,-10.45,7.5,7.61),(177.09,-10.49,8.43,8.7),(179.1,-10.54,9.4,9.51),
     (182.78,-10.46,10.88,10.89),(188.41,-10.18,13.21,12.47),(194.11,-9.81,14.90,13.58),
     (201.92,-9.67,15.86,14.24),(210.30,-9.28,16.39,14.82),(218.38,-8.76,16.52,14.91),
     (225.68,-8.23,16.09,14.72),(232.02,-7.80,15.17,14.11),(237.18,-7.49,13.57,12.89),
     (241.83,-7.22,10.93,10.73),(244.71,-7.14,7.62,7.74),(246.13,-7.10,4.29,4.52),
     (246.68,-7.06,2.15,2.34)):
        Q.append(np.c_[a*R[:,0],y+b*R[:,1],np.full(len(R),z)])
    return uv(loft(Q),1)

def ferrule():
    return zsolid(((174.09,8.1),(174.54,8.82),(177.1,9.28),(180.78,9.96),
       (181.58,9.99),(181.68,9.61),(181.68,9.22),(176.21,8.28),(174.09,7.98)),
       y=-10.48,hole=True)

def bearing():
    Q=((-15.01,7.41),(-14.67,7.91),(-13.52,8.47),(-4.78,8.55),(-3.21,8.29),(-2.15,7.64),
       (-2.15,4.68),(-2.63,4.375),(-14.55,4.375),(-15.01,4.72))
    return ysolid(Q,hole=True)

def crankpin():
    return ysolid(((-17.31,3.96),(-16.99,4.222),(-15.39,4.222),(-1.91,4.222),(3.08,4.213),
       (10.4,4.222),(14.95,4.245),(18.07,4.259),(19.11,4.73),(19.72,5.33),(20.43,5.2),(20.65,4.68)))

def place_y(Y,r,theta):
    a=np.asarray(r);return np.c_[a*np.sin(theta),np.broadcast_to(Y,len(theta)),ZG-a*np.cos(theta)]

def lf(t):
    return np.interp(t%1.,[0.,.108,.374,.612,.879,1.],[0.,0.,1.,1.,0.,0.])

def hp(a,r):
    return r*.25/8.43*(7.63+1.57*lf(a))+.242

def wheel():
    T=np.arange(NW*29)*math.tau/(NW*29)
    C=T*NW/math.tau+.059
    Q=[]
    for r,bevel in ((30.28,.61),(30.71,.24),(31.24,.062),(32.13,0.),(33.39,0.),
      (34.18,0.),(35.29,0.),(36.41,.076),(37.13,.271),(37.48,.63)):
        Q.append(place_y(hp(C,r)+bevel,r,T))
    for y,r in ((12.47,37.48),(13.14,36.92),(13.44,36.29),(13.57,35.83),(13.57,31.12),
       (13.32,30.52),(12.75,30.28)):
        Q.append(place_y(y,r,T))
    return uv(loft(Q,True),2)

def hub():
    return ysolid(((6.82,7.86),(7.18,8.43),(8.28,8.91),(12.94,8.98),(15.04,8.61),(15.56,8.1),
       (15.56,4.66),(15.29,4.379),(7.19,4.379),(6.82,4.72)),hole=True,mode=2)

def spoke(i):
    a=i*math.tau/4.+.33
    Q=[]
    for r,y,t,b,off in ((7.06,10.29,3.64,1.71,-.08),(8.6,10.44,4.31,1.98,-.052),
       (12.97,10.83,3.37,1.74,.013),(19.54,11.17,2.59,1.49,.076),
       (26.17,11.29,2.75,1.51,.109),(30.39,11.19,3.21,1.49,.133),
       (32.48,11.21,3.91,1.44,.141),(34.02,11.23,2.85,1.26,.147)):
        q=a+off;R=np.asarray([math.sin(q),0.,-math.cos(q)]);T=np.asarray([math.cos(q),0.,math.sin(q)])
        C=AX0+r*R+np.asarray([0.,y,0.])
        Q.append(C+DC[:,0,None]*T*t+DC[:,1,None]*YB*b)
    return uv(loft(Q),2)

def crank():
    V=[]
    for r,y,t,b,off in ((0.81,17.19,5.39,2.09,-.11),(3.34,17.49,5.93,2.42,-.10),
       (8.13,17.72,5.63,2.47,-.04),(15.07,17.92,4.74,2.26,.031),
       (23.94,18.11,4.20,2.22,.066),(30.92,18.32,4.08,2.29,.055),
       (39.12,18.55,4.22,2.33,.023),(45.88,18.82,4.95,2.61,.0),
       (49.47,19.18,5.24,2.76,-.0),(52.14,19.33,4.71,2.65,-.005),
       (53.54,19.44,3.02,1.98,-.009)):
        q=KA+off;R=np.asarray([math.sin(q),0.,-math.cos(q)]);T=np.asarray([math.cos(q),0.,math.sin(q)])
        V.append(AX0+r*R+np.asarray([0.,y,0.])+DC[:,0,None]*T*t+DC[:,1,None]*YB*b)
    return uv(loft(V),2)

def handle_cap():
    l=48.87
    x,z=l*math.sin(KA),ZG-l*math.cos(KA)
    return ysolid(((19.98,4.67),(21.07,5.33),(22.93,6.21),(25.13,6.76),(28.12,7.31),
       (31.31,8.03),(34.64,8.57),(38.41,8.88),(42.04,8.75),(45.25,8.22),
       (47.33,7.45),(49.13,6.20),(50.47,4.96),(51.12,3.73)),x,z,mode=1)

def cap_pin():
    l=48.87
    return ysolid(((48.79,1.94),(49.19,3.04),(50.47,3.12),(50.91,3.86),(51.29,4.16),(51.56,3.89),
       (51.75,3.24),(51.78,2.72)),l*math.sin(KA),ZG-l*math.cos(KA),mode=2)

def guide(i):
    q=0. if i==0 else 36.33
    return zsolid(tuple((z+q,r) for z,r in ((68.33,5.79),(68.65,6.54),(69.57,7.33),(71.43,7.61),
       (75.56,7.56),(76.94,7.19),(78.27,6.56),(78.27,4.53),(77.87,4.147),(68.71,4.147),
       (68.33,4.53))),hole=True)

def axle():
    return zsolid(((51.12,3.65),(51.51,3.909),(55.46,3.909),(63.92,3.909),(69.04,3.909),
       (83.16,3.909),(91.69,3.909),(99.61,3.909),(111.83,3.909),(113.04,3.62)))

def pinion():
    T=np.arange(NP*48)*math.tau/(NP*48);D=np.c_[np.sin(T),np.cos(T)]
    c=NP*T/math.tau+.059
    L=[]
    def a(z,r):
        r=np.asarray(r);v=D*(r if r.ndim==0 else r[:,None])
        return np.c_[v,np.full(len(D),z)]
    L.extend([a(z,r) for z,r in ((93.89,4.65),(94.03,5.19),(94.19,5.79))])
    for r,e in ((37.13,.27),(36.43,.08),(35.32,0.),(34.21,0.),(33.37,0.),(32.16,0.),
        (31.30,.06),(30.57,.29)):
        v=r*.25/8.43*(7.63+1.57*lf(c))-e
        L.append(a(ZG-r,v))
    L.extend([a(z,r) for z,r in ((101.27,5.45),(101.64,4.88),(101.64,4.425),
       (101.26,4.15),(94.14,4.15),(93.89,4.414))])
    return uv(loft(L,True),2)

def chuck():
    Q=[]
    for z,r,k in ((36.45,10.89,.0),(36.59,11.82,.0),(37.18,12.53,.0),(38.37,13.33,.0),
       (39.89,13.81,.14),(41.33,14.28,.51),(43.44,14.46,.76),(46.48,14.51,.91),(49.57,14.53,.91),
       (51.89,14.35,.72),(53.81,13.97,.43),(55.83,13.43,.0),(58.37,12.21,.0),
       (60.77,10.92,.0),(63.14,9.97,.0),(65.86,8.84,.0),(66.69,8.01,.0),
       (66.69,4.799,.0),(66.31,4.299,.0),(62.97,4.299,.0),(62.81,6.62,.0),
       (61.98,8.091,.0),(60.07,8.872,.0),(57.07,9.62,.0),(42.51,9.62,.0),(37.25,9.62,.0),
       (36.45,10.14,.0)):
        q=r+k*(.38*np.cos(36*TH)+.054*np.cos(72*TH))
        Q.append(zc(z,q))
    return uv(loft(Q,True))

def jaws(i):
    phi=i*math.tau/3.+.31
    Q=[]
    for z,ri,ro,k in ((33.14,1.734,3.801,.91),(33.52,1.724,4.33,1.0),(35.17,1.724,5.21,1.0),
        (38.69,1.724,6.84,1.0),(42.48,1.724,8.64,1.0),(47.99,1.753,9.29,1.0),
        (53.49,1.84,9.31,1.0),(57.12,2.25,8.72,.93),(59.11,3.21,7.82,.88),(59.47,3.65,7.04,.82)):
        a=phi+np.linspace(-.812,.812,37)*k
        b=phi+np.linspace(.806,-.806,37)*k
        p=np.r_[np.c_[ro*np.sin(a),ro*np.cos(a)],np.c_[ri*np.sin(b),ri*np.cos(b)]]
        Q.append(np.c_[p,np.full(len(p),z)])
    return uv(loft(Q))

def bit():
    Q=[]
    for z in np.linspace(8.96,51.13,360):
        v=.5+.5*np.cos(2.*TH+z*.447)
        f=np.clip((32.01-z)/3.08,0.,1.)*np.clip((z-9.55)/1.47,0.,1.)
        shape=(1.57-.533*(v**2.2)*f)*(.47+.53*np.clip((z-8.96)/1.48,0.,1.))
        Q.append(zc(z,shape))
    return uv(loft(Q))

def parts():
    return {HEAD:backbone(),PALM:palm(),BAND:ferrule(),BEARING:bearing(),CRANKPIN:crankpin(),
       RING:wheel(),HUB:hub(),**{n:spoke(i) for i,n in enumerate(SPOKES)},
       CRANK:crank(),CAP:handle_cap(),CAP_PIN:cap_pin(),
       **{n:guide(i) for i,n in enumerate(GUIDES)},SHAFT:axle(),PINION:pinion(),CHUCK:chuck(),
       **{n:jaws(i) for i,n in enumerate(JAWS)},INSERT:bit()}

def material_set(out):
    rng=np.random.default_rng(495043);t=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    U,V=np.meshgrid(t,t);a=lattice(rng,21);b=lattice(rng,81);c=lattice(rng,217);d=lattice(rng,631)
    grain=np.cos(math.tau*(89.*U+.35*a+.2*b+.22*np.cos(math.tau*(U*.64+V*.94))))
    growth=np.cos(math.tau*(43.*U+.42*a+.12*c+.51*np.cos(math.tau*(V*.88+U*.6))))
    metal=np.cos(math.tau*(121.*V+.33*a+.25*b))
    M={}
    for n,col,r,f,h,mm in (
       (WOOD,(.493,.312,.149),.534,.132*growth+.052*grain+.064*a+.049*d,.0083*growth+.0109*grain+.0083*d,.019),
       (SAGE,(.189,.301,.242),.574,.049*a+.046*b+.070*c+.037*d,.0093*b+.0124*c+.0098*d,.049),
       (GRAPHITE,(.138,.133,.115),.501,.072*a+.05*b+.053*metal+.042*d,.0053*metal+.0081*d,.612)):
        K=np.asarray(col,np.float32)[None,None,:]*(1.+f)[...,None]
        m=material(out,n,K,r+.032*a+.041*c,h,448.)
        m.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=mm;M[n]=m
    M[BRONZE]=solid(BRONZE,(.489,.301,.149),.475,.653)
    M[NICKEL]=solid(NICKEL,(.389,.364,.304),.445,.702)
    return M

def mesh(n,d,M):
    P,F,U=d
    q=bpy.data.meshes.new(n);q.from_pydata((P*.001).tolist(),[],F)
    if q.validate():raise ValueError("Invalid authored mesh "+n)
    q.materials.append(M);q.uv_layers.new(name="Orchard Turn authored finish").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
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
       o["design intent"]="Home hand-cranked woodwork prop. Flat sample and open chuck geometry are staged only."
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
       export_normals=True,export_texcoords=True,export_apply=False,export_extras=True)

def inspect(o,m,fmt):
    mats=[s.material for s in o.material_slots]
    if len(mats)!=1 or mats[0] is None or mats[0].name!=m or not o.data.uv_layers or {p.material_index for p in o.data.polygons}!={0}:
        raise ValueError("Wrong material surface or physical UV "+o.name)
    if fmt=="blend" and m in (WOOD,SAGE,GRAPHITE):
        images=[n.image for n in mats[0].node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
        if len(images)<3 or not all(i.packed_file and min(i.size)>=2048 for i in images):raise ValueError("Missing packed finish")
    q=o.evaluated_get(bpy.context.evaluated_depsgraph_get());p=q.to_mesh()
    b=bmesh.new();b.from_mesh(p);b.transform(o.matrix_world);q.to_mesh_clear()
    if fmt=="glb" and any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8.e-9)
    bad=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    n=sum(f.calc_area()<1.e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if bad or n or v<=0:raise ValueError(f"Inward shell {o.name}: edges={bad}, tiny={n}, signed_mm3={v*1.e9:.9f}")
    g=0 if o.name in RINGS else 2
    if len(b.verts)-len(b.edges)+len(b.faces)!=g:raise ValueError("A repaired seam or real fastener cavity was lost: "+o.name)
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def cast(T,p,d,l):
    q,_,_,_=T.ray_cast(Vector(np.asarray(p,dtype=np.float64)*.001),Vector(d),l*.001)
    return None if q is None else np.asarray(tuple(q))*1000.







def ray_y(a):
    return np.asarray([math.sin(a),0.,-math.cos(a)])

def ray_z(a):
    return np.asarray([math.sin(a),math.cos(a),0.])

def mechanics(M):
    def hit(n,p,d,l):return cast(M[n][1],p,d,l)
    def must(n,p,d,l):
        q=hit(n,p,d,l)
        if q is None:raise ValueError("Actual geometric witness missed "+n+" at "+str(np.round(p,3)))
        return q
    journal=[];drive=[];guide_fit=[];chuck_fit=[];openers=[];tooth=[];depth=[];core=[]
    for y,n in ((-9.65,BEARING),(9.42,HUB)):
        p=np.asarray([0.,y,ZG])
        for j in range(69):
            a=(j+.391)*math.tau/69.;d=ray_y(a)
            journal.append(float((must(n,p,d,9.)-must(CRANKPIN,p,d,9.))@d))
        for j in range(43):
            a=(j+.171)*math.tau/43.;d=ray_y(a)
            p=np.asarray([0.,-16.19 if y<0 else 5.79,ZG])+4.11*d
            if hit(n,p,YB,13.19 if y<0 else 10.3) is not None:
                raise ValueError("Rotation joint bore was capped")
            openers.append(1)
    for z,n in ((72.21,GUIDES[0]),(106.16,GUIDES[1]),(96.22,PINION),(64.30,CHUCK)):
        p=np.asarray([0.,0.,z])
        for k in range(67):
            a=(k+.27)*math.tau/67.;d=ray_z(a)
            x=must(n,p,d,10.5);v=must(SHAFT,p,d,8.)
            guide_fit.append(float((x-v)@d))
    stationary_pass=0
    for j in range(75):
        a=(j+.241)*math.tau/75.
        if hit(HEAD,np.asarray([0.,0.,65.48])+4.283*ray_z(a),UP,48.2) is not None:
            raise ValueError("Backbone intersects the continuous output journal travel envelope")
        if hit(HEAD,np.asarray([0.,-23.22,ZG])+4.29*ray_y(a),YB,30.) is not None:
            raise ValueError("Curved rear backbone occludes the transverse hand-crank pin")
        stationary_pass+=2
    rear_fit=[]
    for z in (94.94,95.52,96.26,96.92,97.69,98.39,99.44,100.2,100.86):
        for x in (-2.31,-1.25,0.,1.21,2.49):
            p=np.asarray([x,-4.38,z])
            a=must(HEAD,p,-YB,9.);b=must(PINION,p,-YB,9.)
            rear_fit.append(float((b-a)@YB))
    if not .825<min(rear_fit)<=max(rear_fit)<5.35:
        raise ValueError(f"Backbone relief for the live output pinion changed: {min(rear_fit),max(rear_fit)}")
    for i,n in enumerate(JAWS):
        a=i*math.tau/3.+.31
        for z in (33.92,36.81,39.86,44.29,47.80):
            p=np.asarray([0.,0.,z])
            for o in (-.44,-.23,.028,.26,.47):
                d=ray_z(a+o)
                x=must(n,p,d,5.2);v=must(INSERT,p,d,5.)
                chuck_fit.append(float((x-v)@d))
    for k in range(NW):
        rr=33.39
        t=[]
        for f in (.0,.45):
            a=(k+f)*math.tau/NW
            d=ray_y(a);p=AX0+4.2*YB+rr*d
            t.append(must(RING,p,YB,10.)[1])
        tooth.append(t[1]-t[0])
    for k in range(NP):
        t=[]
        for f in (.0,.45):
            a=(k+f)*math.tau/NP
            p=np.asarray([0.,0.,98.05])+5.28*ray_z(a)
            t.append(float((must(PINION,p,ray_z(a),5.)-p)@ray_z(a)))
        depth.append(t[1]-t[0])
    for x in (-3.03,-2.19,-1.33,-.61,.11,.82,1.61,2.42,3.22):
        for z in (95.92,96.69,97.19,97.87,98.51,99.05,99.90):
            p=np.asarray([x,4.37,z])
            v=must(RING,p,YB,8.8);u=must(PINION,p,YB,8.)
            clearance=float((v-u)@YB)
            drive.append(clearance)
            if abs(x)<1.4:core.append(clearance)
    if not .144<min(journal)<=max(journal)<.165 or not .229<min(guide_fit)<=max(guide_fit)<.401:
        raise ValueError(f"Actual crank joint or output bearing clearance changed: {min(journal),max(journal),min(guide_fit),max(guide_fit)}")
    if not .145<min(chuck_fit)<=max(chuck_fit)<.211:
        raise ValueError(f"Actual removable display insert does not fit its separate collet jaws: {min(chuck_fit),max(chuck_fit)}")
    if not 1.495<min(tooth)<=max(tooth)<1.585 or not 1.49<min(depth)<=max(depth)<1.575:
        raise ValueError(f"Real opposed face-drive relief lost: {min(tooth),max(tooth),min(depth),max(depth)}")
    if not .172<min(drive)<.315 or not .18<min(core)<=max(core)<.713 or max(drive)>1.735:
        raise ValueError(f"Actual perpendicular contact-center and flank relief changed: {min(drive),max(drive),min(core),max(core)}")
    return dict(actual_face_teeth=len(tooth),actual_pinion_teeth=len(depth),orientation_ratio_from_counts=NW/NP,
       true_axle_pass_rays=len(openers),actual_hand_axle_fit_samples=len(journal),actual_vertical_shaft_fit_samples=len(guide_fit),
       nonintersecting_stationary_spine_path_rays=stationary_pass,actual_rear_pinion_clearance_mm=[min(rear_fit),max(rear_fit)],
       core_contact_clearance_mm=[min(core),max(core)],checked_cone_contact_points=len(drive),
       face_outer_flank_clearance_mm=[min(drive),max(drive)],
       actual_collet_fit_probes=len(chuck_fit),actual_removable_prop_insert_gap_mm=[min(chuck_fit),max(chuck_fit)],
       real_positive_wood_drilling_or_strength_not_tested=True)

def audit(out,fmt):
    sc=load(out,ASSET,fmt);objects={o.name:o for o in sc.objects if o.type=="MESH"}
    if set(objects)!=set(OWN):raise ValueError("Editable handle, open face gear and output spindle are all required")
    M={n:inspect(objects[n],m,fmt) for n,m in OWN.items()}
    E=np.ptp(np.concatenate([v[0] for v in M.values()]),axis=0)
    if not 84.2<E[0]<87.4 or not 75.2<E[1]<77.1 or not 237.68<E[2]<237.78:
        raise ValueError(f"Overall authored hand drill extent changed: {E}")
    print("H495 actual "+fmt+" "+json.dumps(dict(mechanics(M),parts=len(M),mm=list(E))))

def rx(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[1.,0.,0.],[0.,c,-s],[0.,s,c]])

def ry(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,0.,-s],[0.,1.,0.],[s,0.,c]])

def rz(a):
    c,s=math.cos(a),math.sin(a)
    return np.asarray([[c,s,0.],[-s,c,0.],[0.,0.,1.]])

def tf(d,T,z=None):
    p,f,u=d
    return (p if z is None else p@z.T)+np.asarray(T),f,u

def about(d,pos,R):
    o=np.asarray(pos)
    return tf(d,o-o@R.T,R)

def gear_pose(P,angle):
    return {n:about(d,AX0,ry(angle)) if n in WHEEL else about(d,(0.,0.,0.),rz(angle*NW/NP))
       if n in PIN_GROUP else d for n,d in P.items()}

def coupon():
    def outer(z,w,h,r):
        G=[]
        for k,(i,j) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=k*math.pi/2.+np.linspace(0.,math.pi/2.,31)
            G.append(np.c_[i*(w-r)+r*np.cos(a)-1.6,j*(h-r)+r*np.sin(a)+.4])
        R=[]
        for k,Q in enumerate(G):
            R.extend(Q)
            R.extend(np.linspace(Q[-1],G[(k+1)%len(G)][0],81)[1:-1])
        return np.c_[np.asarray(R),np.full(len(R),z)]
    C=Stitch();G=[outer(z,w,h,r) for z,w,h,r in ((.022,41.69,25.52,4.18),(.36,42.30,26.09,4.58),
       (.83,42.49,26.28,4.64),(11.94,42.49,26.28,4.64),(12.37,42.23,26.02,4.47),(12.54,41.73,25.57,4.24))]
    for a,b in zip(G[:-1],G[1:]):C.join(a,b)
    d=G[0][:,:2].copy();d/=np.linalg.norm(d,axis=1,keepdims=True)
    H=[np.c_[r*d,np.full(len(d),z)] for z,r in ((.022,2.183),(.391,1.893),
       (12.09,1.893),(12.54,2.184))]
    for a,b in zip(H[:-1],H[1:]):C.join(a,b)
    C.join(G[-1],H[-1]);C.join(H[0],G[0])
    return uv(C.data(),1)

def stage_data(view,P):
    a=.416 if view=="gear" else .113 if view=="work" else .0
    Q=gear_pose(P,a)
    if view=="chuck":
        Q[CHUCK]=tf(Q[CHUCK],(28.61,5.14,-.62))
        Q[INSERT]=tf(Q[INSERT],(-.03,0.,-20.41))
    if view=="work":
        Q={n:(d,OWN[n]) for n,d in Q.items()}
        Q["Temporary only horizontal plank with preformed recess"]=(coupon(),"PhotoWood")
        return Q
    R=rx(math.radians(86.61))
    Z=.033-min(np.min(d[0]@R[2]) for d in Q.values())
    return {n:(tf(d,(.0,.0,Z),R),OWN[n]) for n,d in Q.items()}

VIEWS={
   "hero":((.159,-.031,.311),(.007,-.125,.021),.345,4,5),
   "gear":((.126,-.060,.251),(.008,-.132,.033),.155,4,5),
   "chuck":((.116,.037,.186),(.007,-.041,.031),.145,4,5),
   "work":((.217,-.356,.277),(.004,.004,.124),.421,4,5)
}

def stage(s,v):
    Q={m:s.objects[n].data.materials[0] for n,m in OWN.items()}
    if v=="work":Q["PhotoWood"]=solid("Photo only warm display wood coupon",(.445,.317,.192),.667)
    for n in OWN:s.objects[n].hide_render=True
    for n,(d,m) in stage_data(v,parts()).items():mesh("Photo only "+n,d,Q[m])

def lights(s,v):
    if v=="work":
        L=(
          ((-.305,-.426,.482),55.1,.304,.372,(1.,.916,.766),(-.01,-.014,.112)),
          ((.395,-.150,.327),27.5,.243,.299,(.882,.938,1.),(.01,.004,.098)),
          ((-.028,.278,.437),49.7,.282,.367,(1.,.928,.765),(-.017,.008,.110)))
    else:
        L=(
          ((-.314,-.289,.384),51.3,.278,.349,(1.,.902,.751),(-.022,-.135,.028)),
          ((.342,-.162,.311),25.3,.236,.307,(.871,.941,1.),(.021,-.095,.033)),
          ((.027,.188,.335),44.9,.274,.353,(1.,.916,.752),(-.013,-.113,.044)))
    for o,(p,w,a,b,c,q) in zip([o for o in s.objects if o.type=="LIGHT"],L):
        o.location=p;o.data.energy=w;o.data.size=a;o.data.size_y=b;o.data.color=c;orient(o,q)
    B=s.world.node_tree.nodes["Background"].inputs;B["Color"].default_value=(.129,.146,.142,1.);B["Strength"].default_value=.286
    s.view_settings.exposure=-.308
    M=bpy.data.materials.get("Temporary - matte gray")
    if M:M.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.163,.187,.175,1.)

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
