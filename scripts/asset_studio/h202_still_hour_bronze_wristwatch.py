"""H202 | 'Still Hour': original three-hand wristwatch.
Parchment dial, smoked-bronze satin case, petrol hands, a translucent
domed lens and a warm leather two-piece band with real adjustment
holes. Hand mesh positions display 10:08:34; a digital exhibit only,
not a running movement or a waterproof, wearing or engineering claim.
Product-type references only; non-branded design and original surfaces:
https://timex.com/products/marlin-1965-reissue-hand-wound-34mm-leather-strap-watch-TW2R47900
https://junghans.de/en/watches/junghans-max-bill/max-bill-handaufzug/max-bill-handaufzug
"""
import argparse
import json
import math
from pathlib import Path
import re
import struct
import sys
import tempfile

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

ASSET="H202"
ROLES=("Case","Rear","Lugs","Pins","Crown","Face","Indexes","Axle","Hour","Minute","Seconds",
       "Glass","Long","Short","Sleeves","Stitches","Buckle","Tongue","Keepers")
MATS=("H202 smoked bronze round case","H202 honey pearl dial","H202 deep oxidized petrol hands",
      "H202 warm copper seconds pointer","H202 toast brown split-grain leather",
      "H202 flax double-lay thread","H202 clear domed crystal")
N=128
HOURS=(10.+8./60.+34./3600.)/12.
MINUTES=(8.+34./60.)/60.
SECONDS=34./60.
HOLES=tuple(-58.5-6.0*i for i in range(7))
def check(ok,message):
    if not ok:raise RuntimeError(message)

def write_new(path,data):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(data)

def plain(name,rgb,rough):
    m=bpy.data.materials.new(name)
    m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(*rgb,1)
    sh.inputs["Roughness"].default_value=rough
    return m

def pbr(root,out):
    import numpy as np
    sys.path[:0]=[str(Path(__file__).resolve().parent),str(root/"scripts")]
    from camera_finish import material
    from texture_a019_study import RESOLUTION
    p=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=p[None,:],p[:,None];t=math.tau
    cloud=.56*np.sin(t*(4*x+3*y))+.23*np.cos(t*(12*x-7*y))
    hair=.64*np.cos(t*(317*y+3.7*x+.21*cloud))+.22*np.sin(t*(432*y-4.5*x))
    rad=np.hypot(x-.5,y-.5)
    radial=.60*np.sin(t*234*rad)+.31*np.cos(t*(404*rad+.19*cloud))
    grit=.57*np.sin(t*(152*x+137*y))+.30*np.cos(t*(273*x-169*y))
    fiber=np.sin(t*133*x)*np.cos(t*189*y)+.31*np.cos(t*175*x)*np.sin(t*185*y)
    pebb=.46*np.cos(t*(171*x+9*y+.85*cloud))*np.cos(t*(13*x+162*y))+.29*np.sin(t*(249*x-153*y+.43*cloud))
    B=((.461,.333,.228),(.591,.477,.332),(.055,.143,.170),(.437,.122,.063),(.253,.111,.062),(.572,.332,.158))
    R=(.35,.537,.317,.296,.583,.646)
    grains=(hair,radial,hair,grit,pebb,fiber)
    metal=(.83,.03,.61,.57,0.,0.)
    height=(.0035,.00175,.0026,.00275,.0089,.0092)
    M=[]
    for i,q in enumerate(B):
        g=grains[i]
        H=np.array(q,dtype=np.float32)*(1.+(.082*cloud+(.137 if i==4 else .073)*g)[...,None])
        m=material(out,MATS[i],H,R[i]+.049*g+.028*cloud,height[i]*(g+.2*cloud),57.)
        sh=m.node_tree.nodes["Principled BSDF"]
        sh.inputs["Metallic"].default_value=metal[i]
        sh.inputs["Coat Weight"].default_value=.18 if i<4 else .09
        M.append(m)
    m=plain(MATS[6],(.959,.987,.990),.032)
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["IOR"].default_value=1.449
    p.inputs["Transmission Weight"].default_value=.971
    return tuple(M)+(m,)

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set();self.labels=[];self.paint=0
    def loop(self,R):
        j=len(self.v)
        self.v.extend(R)
        return list(range(j,len(self.v)))
    def join(self,a,b,omit=()):
        n=max(len(a),len(b))
        for i in range(n):
            if i in omit:continue
            j=(i+1)%n
            if len(a)==1:f=(a[0],b[j],b[i])
            elif len(b)==1:f=(a[i],a[j],b[0])
            else:f=(a[i],a[j],b[j],b[i])
            self.f.append(f);self.labels.append(self.paint)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring));self.labels.append(self.paint)
    def put(self,role,M,uv_fn=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        for mat in (M if isinstance(M,tuple) else (M,)):me.materials.append(mat)
        if isinstance(M,tuple):
            for p,i in zip(me.polygons,self.labels):p.material_index=i
        uv=me.uv_layers.new(name="H202 dial, brushed grain and hand-finished leather UV")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*27.,.5+(y+.38*z)*18.)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            b.normal_update()
            check(b.calc_volume(signed=True)>0,role+" requires outward product winding")
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob



def ellipse(x,y,z,rx,ry,p=1.,n=N):
    if not rx:return [(x,y,z)]
    return [(x+rx*math.copysign(abs(math.cos(t))**p,math.cos(t)),
             y+ry*math.copysign(abs(math.sin(t))**p,math.sin(t)),z)
            for t in (math.tau*k/n for k in range(n))]

def disk(R,closed=False):
    m=Mesh();m.add([ellipse(0,0,z,r,r) for z,r in R],closed)
    return m

def casing():
    R=((2.05,15.95),(2.05,17.66),(2.33,18.08),(2.88,18.52),(3.66,18.80),
       (8.72,18.80),(9.15,18.65),(9.80,18.24),(10.25,17.86),(10.52,17.36),
       (10.53,16.71),(10.28,16.56),(9.74,16.48),(9.35,16.49),(9.35,16.83),
       (7.16,16.83),(7.16,16.44),(6.72,16.40),(2.64,16.27),(2.36,16.10))
    return disk(R,True)

def rear():
    return disk(((.81,0),(.81,13.91),(.89,14.37),(.90,14.77),(.84,14.95),(.94,15.22),
                 (1.33,16.21),(1.67,16.55),(2.19,16.55),(2.47,16.28),(2.57,15.92),(2.57,0)))

def xring(x,y,z,ry,rz,grip=0.,sgn=0.,n=N):
    if not ry:return [(x,y,z)]
    R=[]
    for i in range(n):
        t=i*math.tau/n;c,s=math.cos(t),math.sin(t)
        f=1.+grip*math.cos(36.*t)+.18*grip*math.cos(72.*t)
        R.append((x,y+ry*c*f*(1.-.58*sgn*c),z+rz*s*f))
    return R

def axle_x(m,a,b,y,z,r):
    m.add([xring(x,y,z,r*f,r*f) for x,f in ((a,0),(a,.73),(a+.10,.91),(a+.21,1.),
                        (b-.21,1.),(b-.10,.91),(b,.73),(b,0))])

Y_PIN=22.16
Z_PIN=5.16
def lugs():
    m=Mesh()
    for y in (-1,1):
        for x in (-11.0,11.0):
            R=[]
            for edge,ry,rz,s in ((-1.27,.84,.85,0),(-1.27,4.60,2.47,1),(-.93,4.90,2.71,1),
                   (.96,4.90,2.71,1),(1.27,4.60,2.47,1),(1.27,.84,.85,0),
                   (1.09,.70,.70,0),(-1.09,.70,.70,0)):
                R.append(xring(x+edge,y*Y_PIN,Z_PIN,ry,rz,sgn=s*y))
            m.add(R,True)
    return m

def pins():
    m=Mesh()
    for y in (-Y_PIN,Y_PIN):axle_x(m,-12.33,12.33,y,Z_PIN,.594)
    return m

def crown():
    R=((18.12,0.,0.),(18.12,1.16,0.),(19.22,1.16,0.),(19.42,1.50,0.),
       (19.48,2.61,0.),(19.71,2.93,.018),(20.13,2.99,.045),(21.63,2.99,.045),
       (22.02,2.82,.027),(22.21,2.55,0),(22.30,2.28,0),(22.32,1.76,0),(22.37,0.,0.))
    m=Mesh();m.add([xring(x,0,5.37,r,r,g,n=288) for x,r,g in R]);return m

def face():
    return disk(((6.93,0),(6.93,16.44),(7.02,16.63),(7.20,16.63),(7.31,16.42),
                 (7.385,15.98),(7.386,14.77),(7.41,13.02),(7.40,8.03),(7.40,0.)))

def glass():
    return disk(((10.01,0.),(10.01,11.2),(9.93,15.47),(9.91,16.22),(10.01,16.51),
                 (10.34,16.68),(10.65,16.56),(11.11,15.81),(11.42,14.57),
                 (11.66,12.78),(11.89,10.08),(12.12,6.32),(12.23,2.51),(12.25,0.)))

def arbor():
    return disk(((7.25,0),(7.25,1.01),(7.48,1.01),(7.56,.66),(9.43,.64),(9.52,.55),(9.56,0.)))

def triangulator(P):
    # Deterministic ear clipping: thin pointed hand profiles can be non-convex.
    def side(a,b,c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    Q=list(range(len(P)));T=[]
    while len(Q)>3:
        for p,k in enumerate(Q):
            j,l=Q[p-1],Q[(p+1)%len(Q)]
            a,b,c=P[j],P[k],P[l]
            if side(a,b,c)<=1.e-8:continue
            if any(min(side(a,b,P[z]),side(b,c,P[z]),side(c,a,P[z]))>=-1.e-8
                   for z in Q if z not in (j,k,l)):continue
            T.append((j,k,l));Q.pop(p);break
        else:raise RuntimeError("Invalid hand profile")
    T.append(tuple(Q))
    return T

def blade(m,angle,P,z,depth,e=.84):
    # CCW in XY for every solid marker, with eased edges at four bevels.
    x=sum(p[0] for p in P)/len(P);y=sum(p[1] for p in P)/len(P)
    c,s=math.cos(angle),math.sin(angle)
    R=[]
    for q,k in ((0.,e),(.21,1.),(.79,1.),(1.,e)):
        R.append(m.loop([((x+k*(a-x))*c+(y+k*(b-y))*s,-(x+k*(a-x))*s+(y+k*(b-y))*c,z+depth*q) for a,b in P]))
    for a,b in zip(R,R[1:]):m.join(a,b)
    for f in triangulator(P):
        for j,F in ((0,f[::-1]),(-1,f)):
            m.flat.add(len(m.f));m.labels.append(m.paint);m.f.append(tuple(R[j][k] for k in F))

def index_mesh():
    m=Mesh()
    for i in range(60):
        major=i%5==0;w=.42 if major else .105
        if i==0:w=.64
        a=13.38 if major else 14.76
        b=15.41 if major else 15.58
        q=.14 if major else .055
        P=((-w+q,a),(w-q,a),(w,a+q),(w,b-q),(w-q,b),(-w+q,b),(-w,b-q),(-w,a+q))
        m.paint=1 if major else 0
        blade(m,math.tau*i/60,P,7.35 if major else 7.363,.345 if major else .178)
    return m

def needle(kind):
    m=Mesh()
    spec=(
      (HOURS,7.94,.31,((-.57,-2.87),(.57,-2.87),(.90,-.94),(.91,1.88),(.68,7.74),(.26,9.22),(0,9.56),(-.26,9.22),(-.68,7.74),(-.91,1.88),(-.90,-.94))),
      (MINUTES,8.46,.263,((-.39,-2.15),(.39,-2.15),(.62,-.31),(.59,2.55),(.37,11.53),(.20,12.92),(0,13.26),(-.20,12.92),(-.37,11.53),(-.59,2.55),(-.62,-.31))),
      (SECONDS,8.99,.176,((-.35,-5.15),(.35,-5.15),(.40,-4.52),(.18,-1.01),(.144,3.07),(.14,13.93),(0,14.49),(-.14,13.93),(-.144,3.07),(-.18,-1.01),(-.40,-4.52))))
    a,z,h,P=spec[kind]
    blade(m,math.tau*a,P,z,h,.94)
    return m

def sbounds(y):
    d=abs(y);end=100. if y<0 else 73.06
    edge=min(1.,max(0.,(end-d)/3.16))
    return (9.45-1.22*(1.-math.exp(-max(0.,d-22.0)/22.0)))*(0.69+.31*math.sqrt(edge*(2.-edge)))

def sz(y):
    d=abs(y)
    return 5.16-2.65*(1.-math.exp(-((d-22.53)/15.)**2))+.46*math.sin(.073*(d-31.))

def rim(nx,ny):
    P=[(i,0) for i in range(nx)]
    P.extend((nx,j) for j in range(ny))
    P.extend((i,ny) for i in range(nx,0,-1))
    P.extend((0,j) for j in range(ny,0,-1))
    return P

def strip(short=False):
    R=[21.94,24.75,27.61,31.76,36.53,42.21,47.78,52.35,58.9,65.8,69.90,71.9,72.66,73.06] if short else [
       -100.,-99.63,-98.78,-97.12,-96.51,-93.50,-90.49,-88.51,-87.50,-86.49,-84.51,-81.50,
       -78.49,-76.51,-75.50,-74.49,-72.51,-69.50,-66.49,-64.51,-63.50,-62.49,-60.51,-57.50,
       -54.49,-52.51,-51.50,-50.49,-48.51,-45.50,-42.49,-38.50,-34.60,-30.51,-27.1,-24.3,-21.94]
    if not short:
        R=sorted(set(R+[cy+d for cy in HOLES for d in (-1.79,0,1.79)]))
    X=(-1.,-.915,-.69,-.41,-.235,0.,.235,.41,.69,.915,1.)
    nx,ny=len(X)-1,len(R)-1
    m=Mesh();L=[]
    H=[] if short else [(R.index(c-1.79),R.index(c+1.79),c) for c in HOLES]
    for k in (-1.,1.):
        G={}
        for j,y in enumerate(R):
            for i,x in enumerate(X):
                if i==5 and any(a<j<b for a,b,_ in H):continue
                esp=abs(x)
                th=1.15-.32*esp**8
                G[i,j]=len(m.v)
                m.v.append((sbounds(y)*x,y,sz(y)+k*th+.1*(1-x*x)))
        for j,y in enumerate(R[:-1]):
            for i,v in enumerate(X[:-1]):
                if i in (4,5) and any(a<=j<b for a,b,_ in H):continue
                f=[G[i,j],G[i+1,j],G[i+1,j+1],G[i,j+1]]
                m.f.append(tuple(f if k>0 else f[::-1]));m.labels.append(0)
        L.append(G)
    low,top=L[0],L[1]
    P=rim(nx,ny)
    m.join([low[p] for p in P],[top[p] for p in P])
    for a,b,c in H:
        W=[(i+4,j+a) for i,j in rim(2,b-a)]
        U=[math.atan2(m.v[top[p]][1]-c,m.v[top[p]][0]) for p in W]
        layers=[[top[p] for p in W]]
        for z,r in ((.75,1.02),(.50,.961),(-.50,.961),(-.75,1.02)):
            layers.append(m.loop([(r*math.cos(t),c+r*math.sin(t),sz(c+r*math.sin(t))+z+.10) for t in U]))
        layers.append([low[p] for p in W])
        for a,b in zip(layers,layers[1:]):m.join(a,b)
    return m

def sleeves():
    m=Mesh()
    for y in (-Y_PIN,Y_PIN):
        m.add([xring(x,y,Z_PIN,r,ry) for x,r,ry in ((-9.29,.89,.88),(-9.29,1.62,1.49),
               (-8.91,1.89,1.78), (8.91,1.89,1.78),(9.29,1.62,1.49),
               (9.29,.89,.88),(8.91,.73,.73),(-8.91,.73,.73))],True)
    return m

def stitch():
    m=Mesh()
    for sg in (-1,1):
        for d in ((26+1.76*i for i in range(40)) if sg<0 else (26+1.76*i for i in range(25))):
            y0=sg*d
            for side in (-1,1):
                R=[]
                for n in range(9):
                    y=y0-.61+n*.1525
                    x=(sbounds(y)-1.05)*side;z=sz(y)+1.055
                    r=.117*math.sin(math.pi*n/8)**.5 if n not in (0,8) else 0.
                    R.append([(x,y,z-.049)] if not r else
                       [(x+r*math.cos(t),y,z+r*math.sin(t)) for t in (-math.tau*k/12 for k in range(12))])
                m.add(R)
    return m

BUCK_Y=78.72
def buckle():
    m=Mesh()
    m.add([ellipse(0,BUCK_Y,z,x,y,.43,96) for z,x,y in (
      (3.19,7.93,6.59),(3.14,9.82,8.67),(3.35,10.28,9.11),(3.72,10.44,9.80),
      (4.84,10.44,9.80),(5.27,10.24,9.46),(5.56,9.86,8.99),(5.62,8.08,7.06),
      (5.33,7.68,6.74),(4.93,7.62,6.69),(3.65,7.62,6.69))],True)
    return m

def tongue():
    m=Mesh()
    P=((-1.23,71.5),(1.23,71.5),(1.18,73.23),(.75,80.44),(.65,86.54),(.42,88.67),
       (-.42,88.67),(-.65,86.54),(-.75,80.44),(-1.18,73.23))
    blade(m,0,P,4.68,.82,.96)
    return m

def keepers():
    m=Mesh()
    for y in (59.12,66.69):
        R=[]
        for q,x,z,d in ((-1.31,7.83,1.62,.67),(-1.36,8.91,2.15,.66),(-.96,9.08,2.32,.66),
                       (.94,9.09,2.32,.66),(1.34,8.88,2.15,.66),(1.31,7.84,1.62,.67),
                       (.96,7.79,1.48,.67),(-.96,7.78,1.48,.67)):
            R.append([(x*math.copysign(abs(math.cos(t))**.58,math.cos(t)),y+q,sz(y)+d+z*math.copysign(abs(math.sin(t))**.46,-math.sin(t)))
                     for t in (math.tau*i/64 for i in range(64))])
        m.add(R,True)
    return m

def dial_uv(i,x,y,z,p,me):
    return .5+x*28.,.5+y*28.

def product(root,out):
    M=pbr(root,out)
    cases=(("Case | satin bronze hollow bezel and body",casing(),M[0]),
      ("Rear | solid separate shallow concave back",rear(),M[0]),("Lugs | four hollow strap end attachments",lugs(),M[0]),
      ("Pins | two independent through axle pins",pins(),M[0]),("Crown | sculpted regulator with 36 fine flutes",crown(),M[0]),
      ("Face | pearl parchment dial with gently dished perimeter",face(),M[1]),
      ("Indexes | sixty individually machined cut index blocks",index_mesh(),(M[0],M[2])),
      ("Axle | central arbor",arbor(),M[0]),("Hour | editable petrol hour pointer",needle(0),M[2]),
      ("Minute | editable petrol minute pointer",needle(1),M[2]),("Seconds | editable copper seconds pointer",needle(2),M[3]),
      ("Glass | separately editable domed transparent crystal",glass(),M[6]),
      ("Long | shaped leather strap and seven real holes",strip(),M[4]),
      ("Short | dressed short buckle-end strap",strip(True),M[4]),
      ("Sleeves | two transverse leather spring-bar sleeves",sleeves(),M[4]),
      ("Stitches | hand sewn parallel flax seam runs",stitch(),M[5]),
      ("Buckle | open bronze buckle rectangle",buckle(),M[0]),("Tongue | real bronze clasp pin",tongue(),M[0]),
      ("Keepers | two open rectangular leather retaining loops",keepers(),M[4]))
    for role,a,m in cases:
        o=a.put(role,m,dial_uv if role.startswith("Face") else None)
        if role.split(" ")[0] in ("Hour","Minute","Seconds"):
            o["Static face setting"]="10:08:34; center of object is the common independent rotational pivot"

def path(root,rev):
    check(re.fullmatch(r"r[0-9]{2,}",rev),"Expected revision rNN")
    check((root/"DOT_TASK.md").is_file() and (root/"assets"/"README.md").is_file(),
          "Use original Blender project, not text-only copy")
    return root/"assets"/"Studio"/ASSET/rev

def build(root,out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    out.parent.mkdir(parents=True,exist_ok=True)
    ignore=out.parent/".gitignore"
    if not ignore.exists():
        write_new(ignore,"*\n")
    check(ignore.read_text(encoding="utf8").strip()=="*","Local-only ignore contract")
    out.mkdir(exist_ok=False)
    product(root,out)
    check(bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,
          relative_remap=False)=={"FINISHED"},"Native save error")
    check(bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_extras=True,export_morph=False,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H202 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==18 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K leather, metal, opaline dial and flax materials")
        p=bpy.data.materials[MATS[6]].node_tree.nodes["Principled BSDF"]
        check(p.inputs["Transmission Weight"].default_value>.96,"Native crystal retains transparent material")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:6]]
        check(len(tex)==6 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded color, roughness and normal channels")
        crystal=[m for m in doc["materials"] if m["name"]==MATS[6]]
        check(len(crystal)==1 and crystal[0]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.96,
              "Domed crystal retains actual GLB transmission")
        preset={("Cube","MESH"),("Camera","CAMERA"),("Light","LIGHT")}
        for ob in tuple(bpy.context.scene.objects):
            check((ob.name,ob.type) in preset,"Expected a clean GLB-only verification scene")
            bpy.data.objects.remove(ob,do_unlink=True)
        bpy.ops.import_scene.gltf(filepath=str(f),merge_vertices=True)
    sc=bpy.context.scene
    check(len(sc.objects)==len(ROLES) and all(o.type=="MESH" for o in sc.objects),"Only intended product meshes")
    return sc

def surface(ob):
    bm=bmesh.new()
    try:
        bm.from_mesh(ob.data)
        bm.transform(ob.matrix_world)
        raw=sum(not e.is_manifold for e in bm.edges)
        if raw:
            bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        bm.normal_update()
        check(all(e.is_manifold for e in bm.edges),ob.name+" must be manifold")
        check(all(f.calc_area()>1.e-13 for f in bm.faces),ob.name+" degeneracy")
        check(bm.calc_volume(signed=True)>0 and bool(ob.data.uv_layers),ob.name+" positive closed UV solid")
        unseen=set(bm.verts)
        chunks=[]
        while unseen:
            seed=unseen.pop()
            todo=[seed]
            size=0
            while todo:
                v=todo.pop()
                size+=1
                for e in v.link_edges:
                    w=e.other_vert(v)
                    if w in unseen:
                        unseen.remove(w)
                        todo.append(w)
            chunks.append(size)
        coords=[v.co for v in bm.verts]
        stats=dict(faces=len(bm.faces),uv_seam_edges_before_weld=raw,bodies=len(chunks),
                   volume_cm3=round(1.e6*bm.calc_volume(signed=True),4),euler=len(bm.verts)-len(bm.edges)+len(bm.faces),
                   lo_mm=[1000*min(v[i] for v in coords) for i in range(3)],
                   hi_mm=[1000*max(v[i] for v in coords) for i in range(3)])
        return BVHTree.FromBMesh(bm),stats
    finally:
        bm.free()

def part(sc,role):
    hits=[ob for ob in sc.objects if ob.name.startswith(ASSET+" "+role+" |")]
    check(len(hits)==1,"Missing or repeated component "+role)
    return hits[0]

def hit(tree,x,y,z,a):
    _,_,_,d=tree.ray_cast(Vector((.001*x,.001*y,.001*z)),Vector(a),1.)
    check(d is not None,f"Ray missed {x:.2f},{y:.2f},{z:.2f}, direction={a}")
    return 1000*d

def clear(tree,q,v,L):
    _,_,_,d=tree.ray_cast(Vector([w*.001 for w in q]),Vector(v),L*.001)
    return d is None


def magnitude_angle(o):
    pts=[o.matrix_world@p.co for p in o.data.vertices]
    p=max(pts,key=lambda w:w.x*w.x+w.y*w.y)
    return math.atan2(p.x,p.y)%math.tau,1000.*math.hypot(p.x,p.y)

def fit(sc):
    allpart={k:surface(part(sc,k)) for k in ROLES}
    t={k:p[0] for k,p in allpart.items()};data={k:p[1] for k,p in allpart.items()}
    topology={"Case":(1,0),"Lugs":(4,0),"Pins":(2,4),"Indexes":(60,120),"Long":(1,-12),
              "Sleeves":(2,0),"Stitches":(130,260),"Buckle":(1,0),"Keepers":(2,0)}
    for k,s in data.items():
        check((s["bodies"],s["euler"])==topology.get(k,(1,2)),k+" unexpected connectivity")
    down,up=(0.,0.,-1.),(0.,0.,1.)
    check(clear(t["Case"],(0.,0.,17.),down,20.),"Real annular case seat")
    check(not clear(t["Rear"],(0.,0.,0.),up,5.),"Separate rear plate closes back")
    widths=[];arbors=[];angles={}
    for kind,f,a,b in (("Hour",HOURS,9.53,9.58),("Minute",MINUTES,13.22,13.29),("Seconds",SECONDS,14.45,14.53)):
        m,value=magnitude_angle(part(sc,kind));error=abs((m-f*math.tau+math.pi)%math.tau-math.pi)
        check(error<3.e-6 and a<value<b,"Wrong face reading or pointer extent "+kind)
        angles[kind]=[math.degrees(m),math.degrees(error),value]
        for r in (0.,2.7,5.5,8.6):
            x,y=r*math.sin(m),r*math.cos(m)
            top=12.-hit(t[kind],x,y,12.,down)
            inner=9.+hit(t["Glass"],x,y,9.,up)
            arbors.append(inner-top)
    check(.70<min(arbors)<max(arbors)<2.50,"Hands remain underneath the clear lens")
    layer=[min(data[k]["lo_mm"][2],100.) for k in ("Hour","Minute","Seconds")]
    spacing=[layer[i+1]-data[k]["hi_mm"][2] for i,k in enumerate(("Hour","Minute"))]
    check(min(spacing)>.18,"Three hand planes must not overlap")
    D=18.90
    check(data["Case"]["hi_mm"][0]<D and data["Case"]["hi_mm"][0]>18.70,"Original watch-scale diameter")
    for i in range(60):
        m=i*math.tau/60;x,y=15.09*math.sin(m),15.09*math.cos(m)
        n=(i+.5)*math.tau/60;a,b=15.09*math.sin(n),15.09*math.cos(n)
        z=9.-hit(t["Indexes"],x,y,9.,down)
        check(7.49<z<7.72 and clear(t["Indexes"],(a,b,9.),down,2.),"Each real tick and adjacent gap")
    for cy in HOLES:
        for dx in (-.70,-.36,0.,.36,.70):
            check(clear(t["Long"],(dx,cy,7.),down,10.),"Buckle must pass a real strap aperture")
        rx=hit(t["Long"],0.,cy,sz(cy)+.10,(1.,0.,0.))
        rt=hit(t["Long"],0.,cy,sz(cy)+.10,(-1.,0.,0.))
        widths.append(rx+rt)
        check(.91<min(rx,rt)<max(rx,rt)+.0001<1.017,"Through-hole wall checked in strap substance")
        check(not clear(t["Long"],(1.46,cy,7.),down,10.),"Solid web remains alongside each aperture")
    for y in (-Y_PIN,Y_PIN):
        for k in ("Lugs","Sleeves"):
            check(clear(t[k],(-14.,y,Z_PIN),(1.,0.,0.),29.),k+" pin channel failed")
        check(1.3<hit(t["Pins"],-14.,y,Z_PIN,(1.,0.,0.))<2.2,"True spring axle")
        check(not clear(t["Lugs"],(-14.,y+.85,Z_PIN),(1.,0.,0.),29.),"Lug sidewall intact")
    check(clear(t["Buckle"],(4.,BUCK_Y,10.),down,10.) and
          not clear(t["Buckle"],(9.3,BUCK_Y,10.),down,10.),"Rectangular buckle aperture retains side wall")
    check(not clear(t["Tongue"],(0.,BUCK_Y,10.),down,10.) and
          clear(t["Tongue"],(2.0,BUCK_Y,10.),down,10.),"Independent slim center tongue")
    for y in (59.12,66.69):
        check(clear(t["Keepers"],(0.,y-2.,sz(y)+.65),(0.,1.,0.),3.8), "Real retaining loops")
        check(not clear(t["Keepers"],(0.,y,8.),down,8.), "Keeper top strap bar")
    stitches=[]
    for side,strap,count in ((-1,"Long",40),(1,"Short",25)):
        for i in range(count):
            y=side*(26.+i*1.76)
            for sign in (-1.,1.):
                x=sign*(sbounds(y)-1.05)
                c=11.-hit(t[strap],x,y,11.,down)
                z=11.-hit(t["Stitches"],x,y,11.,down)
                check(.065<z-c<.225 and not clear(t["Stitches"],(x,y,c-.015),up,.26),
                      "Visible stitch must also seat into leather")
                stitches.append(z-c)
    return dict(parts=data,static_setting="10:08:34",pointer_angles_deg_extent_mm=angles,
         fixed_dial_index_count=60,glass_gap_mm=[min(arbors),max(arbors)],hand_spacing_min_mm=min(spacing),
         through_hole_count=7,strap_hole_clear_width_mm=[min(widths),max(widths)],
         lug_aligned_pin_channels=4,retaining_loops=2,stitches=130,stitch_rise_mm=[min(stitches),max(stitches)])

def stage_pose(sc,view):
    if view=="back":
        # Context-free underside review; never saved or exported.
        r=Matrix.Translation(Vector((0,0,.01304)))@Matrix.Rotation(math.pi,4,"Y")
        for ob in sc.objects:ob.matrix_world=r@ob.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"fit":fit(sc)}
    if record:write_new(out/f"h202-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H202 QA",json.dumps(q),flush=True)
    return sc,q

SHOTS={
 "hero":((0.,-.005,.004),(.092,-.113,.151),.213),
 "dial":((.001,0.,.007),(.018,-.015,.131),.064),
 "buckle":((.001,.072,.005),(.038,.021,.087),.062),
 "back":((0.,-.005,.007),(-.082,-.121,.157),.218),
}

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=.000786
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary muted slate and warm walnut counter",(.085,.108,.117),.837))
    world=bpy.data.worlds.new("Temporary soft window studio")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.138,-.124,.156),12.6,.071,.056,(1,.922,.846)),
        ((.116,.155,.123),13.9,.078,.064,(.886,.949,1)),
        ((.052,-.167,.099),5.1,.083,.064,(1,.940,.866))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector(SHOTS[view][0])-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.00035
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    camera.rotation_euler=orient.to_euler()
    scene.camera=camera
    scene.render.engine="CYCLES"
    if dev=="OPTIX":
        prefs=bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type="OPTIX"
        prefs.refresh_devices()
        for d in prefs.devices:
            d.use=d.type=="OPTIX" and "RTX" in d.name
        check(any(d.use for d in prefs.devices),"No OptiX RTX device")
        scene.cycles.device="GPU"
    else:
        scene.cycles.device="CPU"
    scene.cycles.samples=samples
    scene.cycles.use_denoising=True
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.adaptive_threshold=.011
    scene.cycles.max_bounces=12
    scene.cycles.transmission_bounces=9
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium High Contrast"
    scene.view_settings.exposure=-.96
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h202-render-",dir=out) as tmpdir:
        tmp=Path(tmpdir)/"render.png"
        scene.render.filepath=str(tmp)
        bpy.ops.render.render(write_still=True)
        with tmp.open("rb") as f:
            f.seek(-12,2)
            check(f.read()==bytes.fromhex("0000000049454E44AE426082"),"Incomplete PNG")
        check(not dest.exists(),f"Refusing overwrite: {dest}")
        if sys.platform=="win32":
            tmp.rename(dest)
        else:
            import os
            os.link(tmp,dest)
    print("H202 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","dial","buckle","back"),nargs="?",default="hero")
    p.add_argument("--root",type=Path,default=Path.cwd())
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    p.add_argument("--size",type=int,default=1600)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    check(320<=a.size<=4096 and 1<=a.samples<=512,"Render arguments out of bounds")
    root=a.root.resolve()
    out=path(root,a.revision)
    if a.action=="build":
        build(root,out)
    elif a.action=="audit":
        audit(out,a.mode)
    else:
        render(out,a.mode,a.view,a.device,a.size,a.samples)


if __name__=="__main__":
    main()


# END H202 RECIPE
