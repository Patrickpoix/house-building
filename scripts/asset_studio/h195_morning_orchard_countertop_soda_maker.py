"""H195 | 'Morning Orchard': original countertop soda maker.
Sage sculpted enclosure, oat foot, brushed drip deck, operating-look palm
lever, and a separate clear bottle on a real tilting mechanical locator.
Only exterior/staging and benign fit are designed. No functioning gas
path, live pressure items, rated fill line, operating specification,
valve design, cylinder, equipment certification, or carbonation claim.
https://aarke.us/products/carbonator-3-steel
https://sodastream.com/products/terra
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

ASSET="H195"
ROLES=("Base","Tray","Feet","Case","RearDoor","DoorGrip","Head","Carrier","Locks",
       "Dummy","Pivot","Lever","Palm","Bottle","Boot","Band")
MATS=("H195 thyme-painted enclosure","H195 oat ceramic-look plinth","H195 pale brushed metal",
      "H195 dark slate elastomer","H195 pale transmitting bottle")
OPEN=("Carrier","Locks","Bottle","Boot","Band")
ACT=("Lever","Palm")
N=240
AXIS_B=(0.,-33.,334.)
AXIS_L=(0.,51.2,418.65)
TILT=math.radians(-12.42)
LEVER=math.radians(10.55)
CAM_LIFT=4.2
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
    a=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=a[None,:],a[:,None];t=math.tau
    cloud=.55*np.sin(t*(5.39*x-4.21*y))+.31*np.cos(t*(12.96*x+6.53*y))
    fleck=.52*np.sin(t*(149.41*x+230.79*y))+.28*np.cos(t*(389.86*x-191.54*y))
    satin=.54*np.cos(t*(168.45*y+6.14*x+.38*cloud))+.32*np.sin(t*(376.19*y+13.83*x))
    pits=np.clip(.66*np.sin(t*(167.53*x-83.31*y))+.51*np.cos(t*(143.81*x+284.993*y))-.872,0.,1.)
    def mat(i,c,rough,h,delta,metal=0.,coat=.15):
        m=material(out,MATS[i],np.array(c,dtype=np.float32)*(1.+delta[...,None]),rough,h,71.)
        w=m.node_tree.nodes["Principled BSDF"];w.inputs["Metallic"].default_value=metal
        w.inputs["Coat Weight"].default_value=coat;w.inputs["Coat Roughness"].default_value=.402
        return m
    sage=mat(0,(.166,.271,.201),.416+.043*cloud+.051*fleck,
             .0085*(.57*fleck+.27*pits),.156*cloud+.058*fleck-.18*pits,.148)
    oat=mat(1,(.456,.326,.227),.455+.047*cloud+.026*fleck,.0112*(.54*fleck+.29*pits),
            .092*cloud+.056*fleck-.181*pits,.11,.12)
    steel=mat(2,(.458,.391,.315),.338+.066*satin+.041*cloud,.0068*(.76*satin+.21*fleck),
              .075*satin+.053*cloud+.032*fleck,.934)
    slate=mat(3,(.063,.080,.070),.593+.052*fleck+.032*cloud,.0082*(.66*fleck+.31*pits),
              .131*cloud+.056*fleck-.134*pits,.03)
    bottle=plain(MATS[4],(.829,.937,.885),.125)
    w=bottle.node_tree.nodes["Principled BSDF"]
    w.inputs["Transmission Weight"].default_value=.917
    w.inputs["IOR"].default_value=1.47
    return sage,oat,steel,slate,bottle

class Mesh:
    def __init__(self):
        self.v=[];self.f=[];self.flat=set()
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
            self.f.append(f)
    def add(self,R,close=False):
        P=[self.loop(q) for q in R]
        for a,b in zip(P,P[1:]):self.join(a,b)
        if close:self.join(P[-1],P[0])
        else:
            for ring in (P[0][::-1],P[-1]):
                if len(ring)>1:self.flat.add(len(self.f));self.f.append(tuple(ring))
    def put(self,role,M,uv_fn=None,interior=None):
        me=bpy.data.meshes.new(ASSET+" "+role)
        V=[tuple(t*.001 for t in p) for p in self.v]
        me.from_pydata(V,[],self.f)
        check(not me.validate(),role+" has bad indexing")
        me.update()
        me.materials.append(M)
        if interior is not None:
            material,first=interior
            me.materials.append(material)
            for p in me.polygons:
                if p.index>=first:
                    p.material_index=1
        uv=me.uv_layers.new(name="Molded satin, rounded skirt, and lifting tabs")
        for p in me.polygons:
            p.use_smooth=p.index not in self.flat
            for i in p.loop_indices:
                q=V[me.loops[i].vertex_index]
                x,y,z=q
                ix=me.loops[i].vertex_index
                uv.data[i].uv=uv_fn(ix,x,y,z,p,me) if uv_fn else (.5+x*4.,.5+(y+.17*z)*8.)
        b=bmesh.new()
        try:
            b.from_mesh(me)
            bmesh.ops.recalc_face_normals(b,faces=list(b.faces))
            b.to_mesh(me)
        finally:
            b.free()
        ob=bpy.data.objects.new(me.name,me)
        bpy.context.scene.collection.objects.link(ob)
        return ob

def rad(r,t):
    return r*math.cos(t),r*math.sin(t)

def ease(a):
    v=min(1.,max(0.,a));return v*v*(3.-2.*v)

def xy(P,n=N):
    m=Mesh();T=[j*math.tau/n for j in range(n)]
    m.add([[(0.,y,z)] if x==0. else [(x*math.cos(t),y+r*math.sin(t),z) for t in T]
           for x,r,y,z in P],bool(P[0][0]))
    return m

def rounder(P,y=-33.,n=N):
    return xy([(r,r,y,z) for r,z in P],n)

def base():
    return xy(((0.,0.,6.,3.2),(33.3,45.8,6.,3.2),(61.1,78.2,6.,3.2),(72.2,92.8,6.,3.3),
      (77.9,99.3,6.,3.89),(80.1,102.7,6.,4.95),(81.37,104.2,6.1,6.97),
      (81.81,104.8,6.2,9.21),(81.8,104.9,6.3,12.41),(81.52,104.7,6.4,15.52),
      (80.88,104.1,6.42,19.02),(79.89,102.9,6.51,22.72),(78.48,100.9,6.61,25.18),
      (76.52,98.7,6.71,26.78),(73.91,94.9,6.77,27.29),(69.43,89.88,6.71,27.60),
      (65.31,83.31,2.98,27.62),(61.20,74.00,-3.82,27.68),(55.51,64.63,-12.32,27.72),
      (51.95,57.80,-19.56,27.61),(49.82,52.94,-25.61,27.52),(48.14,48.14,-33.,27.43),
      (47.89,47.89,-33.,27.29),(47.79,47.79,-33.,26.93),(47.68,47.68,-33.,26.31),
      (46.97,46.97,-33.,25.62),(45.99,45.99,-33.,25.50),(45.56,45.56,-33.,25.28),
      (45.01,45.01,-33.,24.61),(44.53,44.53,-33.,23.16),(43.57,43.57,-33.,21.32),
      (42.39,42.39,-33.,19.47),(40.02,40.02,-33.,18.29),(34.63,34.63,-33.,18.15),
      (26.90,26.90,-33.,18.15),(13.38,13.38,-33.,18.15),(0.,0.,-33.,18.15)))

def tray():
    m=Mesh();n=192
    P=(0.,5.9,13.9,21.7,27.5,31.7,33.2,35.01,37.21,39.12,40.6,43.11,45.95,47.21)
    T=[i*math.tau/n for i in range(n)]
    def ring(r,z):
        return [(0.,-33.,z)] if not r else [(r*math.cos(t),-33.+r*math.sin(t),z) for t in T]
    top=[m.loop(ring(r,28.19+.41*ease(r/46.))) for r in P]
    down=[m.loop(ring(r,25.69+.063*ease(r/43.))) for r in P]
    holes=[j*24+8 for j in range(8)]
    omit=[i%n for k in holes for i in range(k-5,k+5)]
    lo,hi=6,10
    for j in range(len(P)-1):
        O=omit if lo<=j<hi else ()
        m.join(top[j],top[j+1],O);m.join(down[j+1],down[j],O)
    rings=[top[-1],m.loop(ring(47.31,28.41)),m.loop(ring(47.34,27.81)),m.loop(ring(47.31,26.34)),down[-1]]
    for a,b in zip(rings,rings[1:]):m.join(a,b)
    for k in holes:
        ids=[i%n for i in range(k-5,k+6)]
        def wall(Q):
            return [Q[lo][j] for j in ids]+[a[ids[-1]] for a in Q[lo+1:hi]]+[
                Q[hi][j] for j in reversed(ids)]+[a[ids[0]] for a in Q[hi-1:lo:-1]]
        m.join(wall(top),wall(down))
    used=sorted({j for p in m.f for j in p});idx={j:i for i,j in enumerate(used)}
    m.v=[m.v[j] for j in used];m.f=[tuple(idx[j] for j in reversed(p)) for p in m.f]
    return m

def feet():
    m=Mesh()
    for x in (-55.4,55.4):
        for y in (-53.0,63.7):
            q=rounder(((0.,.14),(7.13,.14),(9.12,.19),(10.02,.51),(10.27,1.06),
                        (10.25,2.13),(9.87,2.78),(9.31,3.08),(8.61,3.10),(0.,3.10)),y,96)
            k=len(m.v);m.v.extend((X+x,Y,Z) for X,Y,Z in q.v)
            m.f.extend(tuple(k+i for i in f) for f in q.f)
    return m

def back(P,n=N):
    m=Mesh()
    def shape(s,h,t):
        a,b=rad(1.,t);p=4.08
        den=(abs(a)**p+abs(b)**p)**(-1./p)
        return s*a*den,213.+h*b*den
    m.add([[(0.,y,213.)] if not w else [(x,y,z) for x,z in (shape(w,h,t) for t in
          (i*math.tau/n for i in range(n)))] for w,h,y in P])
    m.f=[tuple(reversed(q)) for q in m.f]
    return m

def case():
    return back(((0.,0.,19.18),(17.90,165.5,19.18),(23.9,175.3,20.67),(31.5,180.8,24.53),
       (39.04,183.1,30.58),(45.91,183.9,41.87),(49.62,184.36,56.11),
       (50.19,184.43,71.33),(50.33,184.44,81.34),(50.23,184.41,89.13),
       (49.71,184.00,92.62),(48.54,182.84,94.50),(46.92,181.83,95.34),
       (45.26,180.66,95.34),(44.46,179.69,95.04),(43.90,178.90,94.27),
       (43.73,178.71,92.82),(43.68,178.62,87.18),(43.54,178.41,77.32),
       (42.99,177.10,63.74),(40.31,173.38,49.96),(34.84,170.38,39.31),
       (25.43,163.58,35.97),(16.12,153.29,34.99),(0.,0.,34.84)))

def door():
    return back(((0.,0.,93.85),(19.53,118.33,93.87),(34.72,154.91,93.97),
       (41.50,174.42,94.11),(42.71,176.90,94.55),(43.15,177.33,95.08),
       (43.47,178.05,95.48),(45.09,179.94,95.64),(46.26,181.01,96.01),
       (46.71,181.35,96.87),(46.63,180.96,97.66),(46.12,179.61,98.35),
       (44.65,176.95,98.72),(40.14,167.60,98.99),(33.06,145.61,99.31),
       (19.26,102.69,99.48),(0.,0.,99.55)))

def door_grip():
    m=Mesh();Q=[]
    for j in range(81):
        f=j/80.;x=-15.3+30.6*f
        y=98.27+9.82*math.sin(math.pi*f)**1.16
        z=310.08+4.31*math.sin(math.pi*f)**.791
        Q.append([(x,y+2.49*math.cos(t),z+3.32*math.sin(t)) for t in (i*math.tau/24 for i in range(24))])
    m.add(Q);return m

def head():
    return xy(((0.,0.,-18.6,347.99),(13.2,26.3,-18.0,347.98),(26.7,46.1,-13.8,348.01),
       (34.9,58.8,-7.9,348.21),(42.2,67.2,-2.89,349.12),(46.85,73.31,2.84,350.66),
       (50.15,77.74,7.08,353.68),(52.77,80.91,9.51,357.82),(53.96,81.74,9.70,362.92),
       (54.10,82.02,9.77,369.42),(53.95,82.39,9.85,381.01),(53.51,82.40,10.08,393.27),
       (52.31,81.53,10.31,401.28),(50.29,79.16,10.35,406.25),(46.97,75.17,10.4,409.74),
       (43.41,70.17,10.42,411.22),(40.12,64.35,10.43,412.15),(31.26,49.67,10.44,412.85),
       (21.21,35.84,10.46,413.37),(10.38,19.55,10.49,413.52),(0.,0.,10.55,413.59)))

def carrier():
    return rounder(((17.83,320.87),(18.47,320.63),(20.03,320.74),(21.57,321.14),
       (22.62,321.86),(23.29,322.77),(23.56,323.78),(23.62,326.26),(23.61,329.82),
       (23.59,333.28),(23.46,334.77),(22.88,336.14),(21.90,337.21),(20.56,337.73),(19.49,337.81),
       (18.65,337.50),(18.28,337.04),(18.10,336.10),(18.10,334.30),(17.99,332.16),
       (17.93,330.43),(17.91,328.22),(17.91,325.63),(17.91,323.88),(17.945,322.63)))

def locks():
    m=Mesh()
    for x in (-19.45,19.45):
        q=xy(((0.,0.,-33.,325.64),(1.99,3.19,-33.,325.64),(2.61,3.94,-33.,326.19),
             (2.79,4.16,-33.,327.19),(2.79,4.13,-33.,328.41),(2.71,3.88,-33.,329.35),
             (2.46,3.38,-33.,329.99),(1.91,2.61,-33.,330.14),(0.,0.,-33.,330.15)),88)
        k=len(m.v);m.v.extend((a+x,b,c) for a,b,c in q.v);m.f.extend(tuple(j+k for j in a) for a in q.f)
    return m

def dummy():
    return rounder(((0.,325.6),(1.67,325.62),(2.17,325.85),(2.48,326.25),
        (2.61,327.17),(2.64,332.78),(2.67,340.55),(2.71,343.67),(2.99,345.33),
        (3.76,346.58),(5.21,347.35),(7.58,347.64),(7.93,348.26),(0.,348.26)), -33.,112)

def xaxis(P,y,z,n=96):
    m=Mesh();T=[i*math.tau/n for i in range(n)]
    m.add([[(x,y,z)] if not q else [(x,y+q*math.cos(t),z+q*math.sin(t)) for t in T] for x,q in P])
    return m

def pivot():
    p=xaxis(((-49.51,0.),(-49.51,4.34),(-49.36,5.11),(-48.88,5.62),
       (-47.66,5.73),(-45.89,4.76),(-28.51,4.55),(0.,4.55),(28.51,4.55),
       (45.89,4.76),(47.66,5.73),(48.88,5.62),(49.36,5.11),(49.51,4.34),(49.51,0.)),51.2,418.65)
    for xx in (-36.5,36.5):
        q=xaxis(((xx-4.41,4.79),(xx-4.41,8.10),(xx-3.91,8.48),(xx-3.28,8.58),
                 (xx+3.28,8.58),(xx+3.91,8.48),(xx+4.41,8.1),(xx+4.41,4.79)),51.2,418.65)
        # Turn the open sleeve into a true annular solid with the section
        # inherently closed around the shaft. No fake internal gas hardware.
        N0=96
        q.join(list(range(len(q.v)-N0,len(q.v))),list(range(N0)))
        off=len(p.v);p.v+=q.v
        p.f.extend(tuple(k+off for k in f) for f in q.f if len(f)<N0)
    return p

def lever():
    m=Mesh();Q=[]
    P=((-81.21,1.30,2.13,421.55),(-79.78,5.72,2.91,421.52),(-76.67,12.97,3.06,421.29),
       (-71.12,17.76,3.14,421.22),(-62.96,20.11,3.04,421.47),(-53.11,20.37,2.96,421.96),
       (-41.56,18.53,3.04,422.81),(-28.67,17.02,3.19,423.08),(-11.16,15.85,3.39,422.48),
       (7.37,15.16,3.63,421.10),(22.46,14.13,3.82,418.04),(34.91,12.77,4.12,414.42),
       (42.16,11.88,4.23,410.88),(46.91,11.29,4.10,405.98),(50.14,10.67,3.72,402.14),
       (53.60,9.48,2.86,400.57),(54.73,8.15,2.16,399.91))
    for y,x,zr,z in P:
        Q.append([(x*math.cos(t),y,z+18.78+zr*math.sin(t)) for t in (j*math.tau/64 for j in range(64))])
    m.add([q[::-1] for q in Q]);return m

def palm():
    m=Mesh();R=[]
    for i in range(65):
        f=i/64.;y=-77.01+35.65*f
        w=2.2+13.17*math.sin(math.pi*f)**.61
        z=443.55+1.65*ease((y+77.)/35.7)
        R.append([(w*math.cos(t),y,z+1.13*(1.+math.sin(t))) for t in (j*math.tau/48 for j in range(48))])
    m.add([q[::-1] for q in R]);return m

def bottle():
    return rounder(((0.,29.22),(11.43,29.17),(23.48,29.13),(31.02,29.14),(34.65,29.35),
       (36.94,29.93),(38.10,31.08),(38.62,32.90),(38.78,35.40),(39.09,41.21),
       (39.55,52.82),(39.73,69.07),(39.72,97.84),(39.67,128.91),(39.60,160.36),
       (39.51,195.08),(39.39,220.92),(39.19,245.72),(38.91,264.87),(38.21,278.72),
       (36.89,289.47),(34.11,298.42),(29.68,305.39),(24.22,310.61),(20.09,313.78),
       (17.28,316.04),(16.37,317.83),(16.37,320.52),(17.13,321.01),(17.35,321.79),
       (17.34,322.71),(17.02,323.30),(16.39,323.59),(16.37,325.55),(16.43,327.41),
       (17.08,327.81),(17.21,328.41),(17.14,329.21),(16.91,329.64),(16.52,329.90),
       (15.36,330.29),(14.24,330.29),(13.81,329.99),(13.53,329.57),(13.46,328.41),
       (13.42,326.48),(13.38,322.73),(13.38,320.51),(13.57,317.96),(14.28,315.43),
       (17.78,312.05),(22.09,308.59),(27.38,303.13),(31.87,296.41),(34.59,288.23),
       (36.26,278.61),(37.03,264.45),(37.28,245.51),(37.48,220.63),(37.51,194.31),
       (37.60,159.86),(37.64,128.19),(37.67,97.39),(37.66,69.12),(37.43,52.23),
       (36.98,42.17),(36.35,36.88),(35.19,34.42),(33.39,33.13),(30.11,32.69),
       (24.72,32.62),(13.91,33.03),(0.,33.21)))

def boot():
    return rounder(((36.37,29.25),(36.88,28.92),(38.18,28.91),(39.34,29.13),
       (40.15,29.57),(40.66,30.39),(40.83,31.18),(40.94,33.58),(41.05,37.39),
       (41.03,40.74),(40.73,42.56),(40.14,43.44),(39.57,43.64),(39.28,43.36),(39.23,42.87),
       (39.23,40.91),(39.11,37.08),(38.99,34.83),(38.62,32.60),(37.88,31.11),(36.97,30.01)), -33.,220)

def band():
    return rounder(((39.548,258.50),(39.825,258.45),(40.012,258.72),(40.035,259.15),
       (39.98,259.72),(39.82,259.92),(39.561,259.89),(39.501,259.46)), -33.,160)

def turn_about(center,angle):
    c=tuple(.001*p for p in center)
    return Matrix.Translation(c)@Matrix.Rotation(angle,4,"X")@Matrix.Translation(tuple(-v for v in c))

def bottle_pose():
    return Matrix.Translation((0.,0.,CAM_LIFT*.001))@turn_about(AXIS_B,TILT)

def edit(o,k):
    P=bottle_pose() if k in OPEN else turn_about(AXIS_L,LEVER)
    o.shape_key_add(name="Basis")
    q=o.shape_key_add(name="Tilt bottle for service" if k in OPEN else "Press scenic lever")
    for v in q.data:v.co=P@v.co
    q.value=0.

def product(root,out):
    s,o,m,g,w=pbr(root,out)
    for k,q,c,title in (
        ("Base",base(),o,"real open limited drip pocket in warm oatmeal base"),
        ("Tray",tray(),m,"eight physically open drain slots in lift-out top"),
        ("Feet",feet(),g,"four separate low support pads"),
        ("Case",case(),s,"sculpted back shell with genuine empty service compartment"),
        ("RearDoor",door(),s,"separate spring-free removable cosmetic rear panel"),
        ("DoorGrip",door_grip(),m,"warm pull handle on the removable rear panel"),
        ("Head",head(),o,"plain exterior molded head without any gas plumbing"),
        ("Carrier",carrier(),m,"open visible bottle locating collar and real tilt pose"),
        ("Locks",locks(),g,"two scenic locating pads"),
        ("Dummy",dummy(),m,"solid blunt inert nozzle silhouette without bore or valve"),
        ("Pivot",pivot(),m,"full continuous appearance axle"),
        ("Lever",lever(),s,"visible actuating lever over the head"),
        ("Palm",palm(),g,"soft awake sculpted thumb landing"),
        ("Bottle",bottle(),w,"true open neck removable object never rated for pressure"),
        ("Boot",boot(),s,"independent soft protection base ring"),
        ("Band",band(),m,"decorative unlabeled texture ring, not fill or safety marking"),
    ):
        ob=q.put(k+" | "+title,c,lambda _,x,y,z,p,v:(.45+x*5.34+z*.79,.48+y*6.14+z*1.78))
        if k in OPEN or k in ACT:edit(ob,k)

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
          export_extras=True,export_morph=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H189 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==12 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K rose bronze and wool maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:4]]
        check(len(tex)==4 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual embedded bronze metal and wool PBR diffuse, roughness and normal")
        clear=[m for m in doc["materials"] if m["name"]==MATS[4]]
        check(len(clear)==1 and clear[0]["extensions"]["KHR_materials_transmission"]["transmissionFactor"]>.902,
              "True transmitting scene bottle rather than opaque filler or fake alpha")
        check(sum("weights" in m for m in doc["meshes"])==7,"Exactly seven intentionally editable pose parts")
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
def motion(sc):
    for k in ROLES:
        p=part(sc,k);q=p.data.shape_keys
        if k not in OPEN and k not in ACT:
            check(q is None,k+" is stationary");continue
        check(q is not None and len(q.key_blocks)==2,k+" editable position")
        a,b=q.key_blocks
        check(abs(b.value)<.0001,k+" is restored to canonical pose")
        P=bottle_pose() if k in OPEN else turn_about(AXIS_L,LEVER)
        frame=p.matrix_world
        dev=[1000.*(P@(frame@u.co)-(frame@v.co)).length for u,v in zip(a.data,b.data)]
        check(dev and len(dev)==len(p.data.vertices) and max(dev)<.016,
              f"{k} actual rotational edit survives reimport")

def fit(sc):
    X={k:surface(part(sc,k)) for k in ROLES};P={k:v for k,(_,v) in X.items()}
    for k,p in P.items():
        n={"Feet":4,"Locks":2,"Pivot":3}.get(k,1)
        chi={"Feet":8,"Locks":4,"Pivot":2,"Tray":-14,"Carrier":0,"Boot":0,"Band":0}.get(k,2)
        check(p["bodies"]==n and p["euler"]==chi,k+" actual required connected body or formed openings")
    B,T,C,D,H,Q,S,F=(X[k][0] for k in ("Base","Tray","Case","RearDoor","Head","Carrier","Dummy","Bottle"))
    U,V=(0.,0.,1.),(0.,0.,-1.)
    drains=0;cup=0;door=[];neck=[];support=[];mouth=[];body=[]
    for j in range(8):
        a=(j*24+8)*math.tau/192.
        for b in (-.059,.008,.047):
            x,y=rad(1.,a+b)
            for r in (34.58,36.71,38.99):
                check(clear(T,(x*r,y*r-33.,24.91),U,6.02),"Eight real pass-through drainage slots in removable tray")
                drains+=1
        x,y=rad(38.32,a)
        pd=24.-hit(B,x,y-33.,24.,V)
        check(18.1<pd<18.46,"True open catchment below the slotted tray")
        cup+=1
    for j in range(54):
        a=.017+j*math.tau/54;c,s=rad(1.,a)
        for z in (322.69,323.41,327.93,329.02):
            r=hit(Q,0.,-33.,z,(c,s,0.))
            e=22.1-hit(F,22.1*c,-33.+22.1*s,z,(-c,-s,0.))
            check(.505<r-e<1.98,f"Removable bottle opening sits inside the mechanical ring at {z}: {r-e:.5f}")
            neck.append(r-e)
        for z in (326.78,327.97,328.88):
            t=hit(F,0.,-33.,z,(c,s,0.))
            d=9.83-hit(S,9.83*c,-33.+9.83*s,z,(-c,-s,0.))
            check(10.18<t-d<11.15,"Solid demonstration tip stays within an open bottle mouth")
            mouth.append(t-d)
        for r in (6.33,18.43,29.73):
            xx,yy=rad(r,a);yy-=33.
            z=28.74+hit(F,xx,yy,28.74,U)
            h=31.-hit(T,xx,yy,31.,V)
            check(.621<z-h<1.06,f"Bottle underside supported by deck without crossing it {r}: {z-h:.6f} mm")
            support.append(z-h)
        x,y=rad(30.7,a)
        z=39.5-hit(F,x,y-33.,39.5,V)
        z1=25.+hit(F,x,y-33.,25.,U)
        check(3.15<z-z1<3.65,f"Continuous solid bottom below the true visible cavity: {z-z1:.6f} mm")
        body.append(z-z1)
    # Front-to-back opening is an actual large blind housing, not a
    # decal. Door is intentionally empty with no pressurized parts.
    for z in (92.1,147.8,213.37,282.81,322.82):
        for x in (-29.05,-17.1,0.02,17.4,29.06):
            q=(x,105.,z)
            h=105.-hit(C,x,105.,z,(0.,-1.,0.))
            ld=87.+hit(D,x,87.,z,(0.,1.,0.))
            check(34.0<h<52.1 and ld>93.8,"Independently liftable rear fascia opens an empty real compartment")
            door.append(ld-h)
    for x in (-3.,0.,3.):
        Z=357.-hit(H,x,-33.,357.,V)
        check(347.71<Z<349.21,"Sculpted head is exterior only")
    return dict(parts=P,actual_drain_open_rays=drains,real_catch_depth_witnesses=cup,
       real_open_bottle_location_radial_clearance_mm=[round(min(neck),5),round(max(neck),5)],
       open_bottle_to_solid_cosmetic_pin_min_gap_mm=round(min(mouth),5),
       geometric_deck_to_bottle_seat_gap_mm=[round(min(support),5),round(max(support),5)],
       independently_open_rear_chamber_depth_mm_min=round(min(door),5),
       bottle_release_tilt_degrees=round(math.degrees(TILT),2),bottle_service_camlift_mm=CAM_LIFT,palm_exterior_depression_degrees=round(math.degrees(LEVER),2))

def bubbles(mat):
    m=Mesh()
    for j in range(32):
        a=j*2.3999632+.41
        rr=11.21+23.53*(.5+.5*math.sin(1.679*j+.8))
        x,y=rad(rr,a);y-=33.
        z=87.1+124.6*(.5+.5*math.cos(1.211*j+.166))
        r=.34+1.29*(.5+.5*math.sin(j*6.131+.429))**2
        R=[[(x,y,z-r)]]
        for k in range(1,10):
            p=math.pi*k/10.
            R.append([(x+r*math.sin(p)*math.cos(g),y+r*math.sin(p)*math.sin(g),z-r*math.cos(p))
                      for g in (j*math.tau/16 for j in range(16))])
        R.append([(x,y,z+r)]);m.add(R)
    m.put("TMP small bubbles in tabletop visual witness",mat)

def water_stage():
    a=plain("TMP pale water visual witness",(.812,.942,.913),.098)
    q=a.node_tree.nodes["Principled BSDF"]
    q.inputs["Transmission Weight"].default_value=.918;q.inputs["IOR"].default_value=1.33
    b=plain("TMP bubble highlight",(.891,.954,.948),.111)
    q=b.node_tree.nodes["Principled BSDF"]
    q.inputs["Transmission Weight"].default_value=.357;q.inputs["IOR"].default_value=1.021
    rounder(((0.,36.84),(22.41,36.64),(30.19,36.77),(34.01,38.17),(35.19,43.60),
             (35.61,53.74),(35.89,72.57),(35.92,103.67),(35.92,147.22),(35.84,186.04),
             (35.75,215.81),(35.79,229.57),(35.71,230.66),(35.23,231.00),(34.43,231.03),
             (20.07,230.72),(0.,230.63)), -33.,220).put("TMP still water geometry for presentation only",a)
    bubbles(b)

SHOTS={
    "hero":((.000,.000,.228),(.293,-.478,.177),.704),
    "detail":((.004,-.035,.354),(.187,-.227,.108),.235),
    "use":((-.001,.001,.233),(.180,-.509,.180),.693),
    "load":((.000,-.021,.222),(.296,-.427,.184),.704),
    "rear":((.000,.070,.230),(.292,.404,.163),.708),
}

def stage_pose(sc,view):
    if view=="use":
        for k in ACT:part(sc,k).data.shape_keys.key_blocks[-1].value=1.
        water_stage()
    elif view=="load":
        for k in OPEN:part(sc,k).data.shape_keys.key_blocks[-1].value=1.
    elif view=="rear":
        for k in ("RearDoor","DoorGrip"):
            o=part(sc,k);o.matrix_world=Matrix.Translation((.018,.072,.022))@o.matrix_world

def audit(out,mode,record=True):
    sc=load(out,mode)
    motion(sc)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h195-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H195 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00002
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary dark mushroom-brown counter",(.088,.073,.064),.837))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    extra=0.
    for loc,power,sx,sy,tint in (
        ((-.349,-.374,.477),103.28,.325,.400,(1,.940,.859)),
        ((.356,.327,.499),115.21,.318,.448,(.908,.949,1)),
        ((.214,-.315,.256),36.78,.258,.317,(1,.954,.903))):
        bpy.ops.object.light_add(type="AREA",location=(loc[0],loc[1],loc[2]+extra))
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((.001,-.011,.218) if view!="detail" else (.006,-.037,.357))-ob.location).to_track_quat("-Z","Y").to_euler()
    focus,delta,scale=SHOTS[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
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
    scene.view_settings.exposure=-1.19
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h195-render-",dir=out) as tmpdir:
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
    print("H195 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use","load","rear"),nargs="?",default="hero")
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


# END H195 RECIPE
