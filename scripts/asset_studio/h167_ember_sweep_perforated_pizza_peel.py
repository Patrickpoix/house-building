"""H167 | "Ember Sweep": perforated pizza placing peel, original design.
One continuous formed and eased transfer surface, actual flour shedding slots,
a separate tang and bolster, and long sculpted walnut grip with a hanging hole.
Pizza is a temporary photo witness. Dimensions and finish are decorative
asset targets, not food-contact or oven certification. Function references:
https://ooni.com/products/ooni-perforated-pizza-peel
https://us.gozney.com/products/balance-placement-peel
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
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

ASSET="H167"
X=tuple(32.*(j-5) for j in range(11))
Y=(-171.4,-150.,-113.,-75.8,-38.7,-1.5,35.7,72.9,109.1,132.8,151.4,170.8)
ROLES=("Head","Shank","Ferrule","Rivets","Grip")
MATS=("H167 brushed champagne hard anodized metal","H167 warm walnut","H167 darker metallic bolster")
STATIONS=((-171.4,.812),(-165.4,.898),(-155.9,.965),(-140.,1.),(68.,1.),
          (99.,.947),(124.,.721),(145.,.462),(154.,.339),(170.8,.209))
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
    u=(np.arange(RESOLUTION,dtype=np.float32)+.5)/RESOLUTION
    x,y=u[None,:],u[:,None]
    t=math.tau
    cloud=.54*np.cos(t*(4.37*x-4.92*y))+.29*np.sin(t*(8.18*x+7.21*y))
    scratch=.56*np.sin(t*(389*x+2.76*y+.26*cloud))+.31*np.cos(t*(609*x+5.34*y))
    fleck=.49*np.sin(t*(257*x-181*y))+.27*np.cos(t*(349*x+283*y))
    g=.54*np.sin(t*(46.32*x+3.17*y+.44*cloud))+.30*np.sin(t*(98.7*x+7.42*y))
    pores=(.5+.5*np.cos(t*(172*x+25.1*y+.46*g)))**12
    metal=material(out,MATS[0],np.array((.488,.420,.315),dtype=np.float32)*
                   (1+(.065*cloud+.046*scratch+.022*fleck)[...,None]),
                   .413+.043*scratch+.033*cloud,.009*(.52*scratch+.19*fleck),90.)
    metal.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.79
    wood=material(out,MATS[1],np.array((.267,.113,.050),dtype=np.float32)*
                  (1+(.181*cloud+.175*g-.106*pores+.024*fleck)[...,None]),
                  .452+.039*g+.046*pores,.014*(.48*g-.26*pores+.15*fleck),86.)
    wood.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.14
    dark=plain(MATS[2],(.202,.139,.089),.456)
    dark.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.75
    return metal,wood,dark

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
        uv=me.uv_layers.new(name="Long brushed metal and walnut fibre charts")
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












def sm(v):
    v=min(1.,max(0.,v));return v*v*(3.-2*v)

def width(y):
    for (a,r),(b,s) in zip(STATIONS,STATIONS[1:]):
        if a<=y<=b:
            f=(y-a)/(b-a)
            return r+(s-r)*sm(f)
    return STATIONS[0 if y<STATIONS[0][0] else -1][1]

def xym(x,y,z=0.):
    # Symmetric plan taper over the broad shovel, nose made compliant by a
    # genuine thickness taper below, not by altering the face texture.
    return (round(x*width(y),8),round(y,8),z)

def underside(y):
    return .19+.105*(1.-sm((y-Y[0])/15.1))

def profile(y):
    return underside(y)+.55+1.55*sm((y-Y[0])/20.4)

def samples(a,b,c,d,n=14):
    return ([(a+(b-a)*i/n,c) for i in range(n)]+[(b,c+(d-c)*i/n) for i in range(n)]
           +[(b-(b-a)*i/n,d) for i in range(n)]+[(a,d-(d-c)*i/n) for i in range(n)])

def perimeter(n=14):
    P=[(a+(b-a)*i/n,Y[0]) for a,b in zip(X,X[1:]) for i in range(n)]
    P.extend((X[-1],a+(b-a)*i/n) for a,b in zip(Y,Y[1:]) for i in range(n))
    P.extend((b-(b-a)*i/n,Y[-1]) for a,b in reversed(tuple(zip(X,X[1:]))) for i in range(n))
    P.extend((X[0],b-(b-a)*i/n) for a,b in reversed(tuple(zip(Y,Y[1:]))) for i in range(n))
    return [xym(x,y)[:2] for x,y in P]

def slot_profile(j,k):
    x=(X[j]+X[j+1])*.5+.44*math.sin(k*.8+j*.59)
    y=(Y[k]+Y[k+1])*.5+.91*math.sin(j*.68+k*.55)
    return x,y,4.16+.09*math.sin(j*.65+k*.72),12.56+.75*math.sin(j*.66-k*.73)

def pattern():
    return [(j,k,*slot_profile(j,k)) for k in range(1,8) for j in range(1,9)]

def capdist(t,r,h):
    u,v=abs(math.cos(t)),abs(math.sin(t))
    l=h-r
    if r*v<l*u:return r/u
    return l*v+math.sqrt(max(0.,r*r-l*l*u*u))

def head(metal):
    m=Mesh();cache={}
    def select(P,side):
        Q=[]
        for x,y in P:
            x,y=round(x,8),round(y,8)
            q=(side,x,y)
            if q not in cache:
                cache[q]=len(m.v);m.v.append((x,y,(profile if side else underside)(y)))
            Q.append(cache[q])
        return Q
    for k,(c,d) in enumerate(zip(Y,Y[1:])):
        for j,(a,b) in enumerate(zip(X,X[1:])):
            P=samples(a,b,c,d)
            Q=[xym(x,y)[:2] for x,y in P]
            L=select(Q,True);U=select(Q,False)
            if 1<=k<=7 and 1<=j<=8:
                x,y,r,h=slot_profile(j,k)
                T=[math.atan2(v-y,u-x) for u,v in P]
                R=[]
                for sh,zf in ((.14,profile),(0.,lambda y:profile(y)-.23),
                               (0.,lambda y:underside(y)+.20),(.11,underside)):
                    K=[]
                    for t in T:
                        S=capdist(t,r+sh,h+sh)
                        v=y+S*math.sin(t)
                        K.append((width(y)*(x+S*math.cos(t)),v,zf(v)))
                    R.append(m.loop(K))
                A=[L]+R+[U]
                for p,q in zip(A,A[1:]):m.join(p,q)
            else:
                x0,y0=xym((a+b)*.5,(c+d)*.5)[:2]
                p=m.loop([(x0,y0,profile(y0))]);q=m.loop([(x0,y0,underside(y0))])
                m.join(L,p);m.join(q,U)
    P=perimeter()
    Q=[select(P,True)]
    for a,b in ((.25,.16),(.36,.49),(.21,.81)):
        U=[]
        for j,(x,y) in enumerate(P):
            c,d=P[j-1],P[(j+1)%len(P)]
            ux,uy=d[0]-c[0],d[1]-c[1];D=math.hypot(ux,uy)
            U.append((x+a*uy/D,y-a*ux/D,profile(y)-b*(profile(y)-underside(y))))
        Q.append(m.loop(U))
    Q.append(select(P,False))
    for a,b in zip(Q,Q[1:]):m.join(b,a)
    m.put("Head | 56 actual flour shedding slots and rounded tapered front",metal,
          lambda _,x,y,z,p,me:(.48+x*4.72+z*.11,.50+y*3.88+z*.52))

def roundy(y,x,z,rx,rz,n=108,p=1.):
    return [(x+rx*math.copysign(abs(math.cos(t))**p,math.cos(t)),y,
             z+rz*math.copysign(abs(math.sin(t))**p,math.sin(t))) for t in
            (i*math.tau/n for i in range(n))] if rx else [(x,y,z)]

def joinery(brass,metal):
    m=Mesh()
    m.add([roundy(y,0.,z,u,v,108,p) for y,z,u,v,p in
           ((146.1,1.78,19.61,1.50,.44),(152.9,2.33,19.83,1.45,.43),(165.6,3.62,19.11,2.11,.48),
            (173.69,5.54,16.58,1.91,.60),(181.31,7.80,11.54,2.62,.67),(193.5,10.64,7.18,3.07,.65),
            (209.2,12.56,5.17,3.36,.72),(214.2,13.29,4.48,2.59,.88),
            (232.87,13.35,4.48,2.60,.88),(246.51,13.43,4.28,2.44,.91),
            (248.13,13.43,3.86,2.19,.93))])
    m.put("Shank | visibly fixed angled shoulder and fitted rounded tang",metal)
    m=Mesh()
    m.add([roundy(y,0.,z,u,v,112,p) for y,z,u,v,p in
           ((198.73,11.83,7.5,4.45,.71),(200.12,12.01,8.83,5.16,.71),(208.20,12.16,10.83,7.17,.69),
            (212.79,12.36,11.41,7.54,.70),(213.70,12.63,10.03,7.00,.72),
            (213.64,13.31,5.26,3.57,.89),(212.40,13.31,5.29,3.59,.89),
            (209.56,12.81,5.85,3.78,.82),(201.18,12.06,6.68,3.93,.78),
            (198.73,11.83,6.61,3.73,.75))],close=True)
    m.put("Ferrule | stepped brushed dark bronze ring over grip joint",brass)
    m=Mesh()
    for y,z in ((152.23,3.79),(162.31,5.36)):
        m.add([[(r*math.cos(t),y+r*math.sin(t),z+d) for t in (i*math.tau/80 for i in range(80))]
              if r else [(0.,y,z+d)] for d,r in ((-.38,0.),(-.38,2.34),(-.24,2.66),
                                       (.36,2.63),(.61,2.14),(.66,0.))])
    m.put("Rivets | pair of pressed fastening heads",brass)


PEG_Y=501.45
PEG_R=5.36
TIMBER=((213.82,9.78,20.54,5.63),(216.2,10.34,21.37,5.40),(230.18,11.24,22.18,5.26),
        (257.7,12.34,24.96,5.48),(283.47,11.97,25.27,5.89),(313.28,10.79,23.24,6.05),
        (362.7,10.79,24.10,6.28),(408.71,11.89,24.70,6.09),(450.31,13.34,25.15,5.74),
        (479.3,14.64,26.11,5.23),(502.60,14.89,26.85,5.57),(518.3,13.55,26.0,6.38),
        (524.6,10.2,24.71,7.56),(526.73,6.61,22.88,9.14))

def timber(y,index):
    for a,b in zip(TIMBER,TIMBER[1:]):
        if a[0]<=y<=b[0]:
            f=sm((y-a[0])/(b[0]-a[0]))
            return a[index]+f*(b[index]-a[index])
    return TIMBER[0 if y<TIMBER[0][0] else -1][index]

def wood_width(y):
    return timber(y,1)

def grip_top(x,y):
    f=abs(x)/wood_width(y)
    return timber(y,2)-3.16*f**4.5+(.21*math.cos(.30*y)-.12)*sm((y-254.)/23.)*(1.-sm((y-289.)/21.))

def grip_bottom(x,y):
    return timber(y,3)+2.57*(abs(x)/wood_width(y))**3.5

def wood_rows():
    h=PEG_R+.43
    points={q[0] for q in TIMBER}
    points.update(PEG_Y+h*math.cos(math.pi*j/42) for j in range(43))
    points.update(TIMBER[0][0]+i*2.77 for i in range(113) if abs(TIMBER[0][0]+i*2.77-PEG_Y)>h+.19)
    return sorted({round(min(TIMBER[-1][0],j),8) for j in points})
def handle(wood):
    m=Mesh()
    ys=wood_rows()
    r=PEG_R+.43
    frac=tuple(i/20 for i in range(21))
    T=[];B=[];I=[]
    for i,y in enumerate(ys):
        w=wood_width(y);dy=y-PEG_Y
        h=math.sqrt(max(0.,r*r-dy*dy)) if abs(dy)<r-1.e-7 else 0.
        if abs(dy)<=r+1.e-7:I.append(i)
        pp=[];qq=[]
        shared=None
        for s in (-1,1):
            a=[];b=[]
            for j,f in enumerate(frac):
                if shared and j==0 and h==0.:
                    a.append(shared[0]);b.append(shared[1])
                    continue
                x=s*(h+(w-h)*f)
                a.append(len(m.v));m.v.append((x,y,grip_top(x,y)))
                b.append(len(m.v));m.v.append((x,y,grip_bottom(x,y)))
                if j==0 and h==0.:shared=(a[-1],b[-1])
            pp.append(a);qq.append(b)
        T.append(pp);B.append(qq)
    for k in range(len(ys)-1):
        for s in (0,1):
            for j in range(len(frac)-1):
                a,b,c,d=T[k][s][j],T[k][s][j+1],T[k+1][s][j+1],T[k+1][s][j]
                e,f,g,h=B[k][s][j],B[k][s][j+1],B[k+1][s][j+1],B[k+1][s][j]
                if s:
                    m.f.append((a,b,c,d));m.f.append((h,g,f,e))
                else:
                    m.f.append((d,c,b,a));m.f.append((e,f,g,h))
    def perimeter(K):
        return list(reversed(K[0][0]))+K[0][1][1:]+[a[1][-1] for a in K[1:]]+list(reversed(K[-1][1][:-1]))+K[-1][0][1:]+[q[0][-1] for q in K[-2:0:-1]]
    def bore(K):
        return [K[i][0][0] for i in I]+[K[i][1][0] for i in I[-2:0:-1]]
    bottom_loop=perimeter(B);top_loop=perimeter(T)
    P=[];Q=[]
    for v,w in zip(bottom_loop,top_loop):
        x,y,z=m.v[v];h=m.v[w][2]
        # Tiny proud skirt rounds the panel outside, not the work surface.
        scale=math.sqrt((x/15.7)**2+((y-368.)/157.)**2)
        ex=.63*x/max(8.,15.7*scale)
        ey=.47*(y-368.)/max(20.,157.*scale)
        P.append((x+ex,y+ey,z+.73));Q.append((x+ex,y+ey,h-.80))
    fr=2*len(frac)-2
    L=[bottom_loop[i] if 0<i<fr else m.loop([p])[0] for i,p in enumerate(P)]
    R=[top_loop[i] if 0<i<fr else m.loop([p])[0] for i,p in enumerate(Q)]
    omit=tuple(range(fr))
    m.join(bottom_loop,L,omit);m.join(L,R,omit);m.join(R,top_loop,omit)
    boundary=top_loop[:fr+1]+[R[fr],L[fr]]+bottom_loop[:fr+1][::-1]+[L[0],R[0]]
    T1=[math.atan2(m.v[i][2]-13.37,m.v[i][0]) for i in boundary]
    I1=[]
    for y,a,b in ((213.84,5.24,3.48),(214.34,5.09,3.32),(241.16,5.04,3.30),(250.78,4.98,3.22),(252.9,4.68,3.09)):
        I1.append(m.loop([(a*math.cos(t),y,13.37+b*math.sin(t)) for t in T1]))
    m.join(I1[0],boundary)
    for a,b in zip(I1,I1[1:]):
        m.join(b,a)
    m.flat.add(len(m.f));m.f.append(tuple(I1[-1][::-1]))
    A=bore(B);C=bore(T)
    P=[];Q=[]
    for a,c in zip(A,C):
        x,y,z=m.v[a];t=m.v[c][2]
        f=PEG_R/(PEG_R+.43)
        P.append((f*x,PEG_Y+f*(y-PEG_Y),z+.49))
        Q.append((f*x,PEG_Y+f*(y-PEG_Y),t-.63))
    U=m.loop(P);V=m.loop(Q)
    m.join(A,U);m.join(U,V);m.join(V,C)
    return m.put("Grip | sculpted walnut with actual hanging bore and deep fitted blind socket",wood,
                 lambda _,x,y,z,p,me:(.49+x*19.31+z*4.18,.51+y*2.91))

def product(root,out):
    metal,wood,bronze=pbr(root,out)
    head(metal);joinery(bronze,metal);handle(wood)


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
          export_extras=True,export_image_format="AUTO")=={"FINISHED"},"GLB export error")
    print("H167 built; audit both formats and render",flush=True)

def load(out,mode):
    f=out/(ASSET+"."+mode)
    check(f.is_file() and f.stat().st_size>12000,str(f))
    if mode=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
        images={n.image for m in bpy.data.materials if m.use_nodes for n in m.node_tree.nodes
                if n.type=="TEX_IMAGE" and n.image is not None}
        check(len(images)==6 and all(i.packed_file and tuple(i.size)==(2048,2048) for i in images),
              "Six packed 2K satin steel and walnut maps")
    else:
        with f.open("rb") as inp:
            mg,v,total,n,t=struct.unpack("<4s4I",inp.read(20))
            check((mg,v,total,t)==(b"glTF",2,f.stat().st_size,0x4e4f534a),"GLB header")
            doc=json.loads(inp.read(n))
        check(len(doc["nodes"])==len(ROLES) and len(doc["materials"])==len(MATS) and
              all("mesh" in o and o["name"].startswith(ASSET+" ") for o in doc["nodes"]) and
              all("bufferView" in im and "uri" not in im for im in doc["images"]),"Only product nodes and embedded PBR")
        tex=[m for m in doc["materials"] if m["name"] in MATS[:2]]
        check(len(tex)==2 and all("normalTexture" in m and all(k in m["pbrMetallicRoughness"]
             for k in ("baseColorTexture","metallicRoughnessTexture")) for m in tex),"Actual brushed metal and walnut microtexture inputs")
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
def largest_gaps(v):
    T=sorted(math.atan2(y,x)%math.tau for x,y,z in v)
    return max(b-a for a,b in zip(T,T[1:]+[T[0]+math.tau]))
def fit(sc):
    D={k:surface(part(sc,k)) for k in ROLES}
    for k,(_,s) in D.items():
        expected={"Head":2-2*len(pattern()),"Grip":0,"Ferrule":0,"Rivets":4}.get(k,2)
        check(s["euler"]==expected and s["bodies"]==(2 if k=="Rivets" else 1),
              "Actual separate closed geometry "+k)
    H=D["Head"][0];G=D["Grip"][0]
    up=(0,0,1);down=(0,0,-1)
    slots=[]
    for j,k,x,y,r,h in pattern():
        xp,yp,_=xym(x,y)
        check(clear(H,(xp,yp,-1.),up,6.),"Every flour slot actually traverses the plate")
        dx=hit(H,xp,yp,1.26,(1,0,0))
        dy=hit(H,xp,yp,1.26,(0,1,0))
        check(abs(dx-r*width(y))<.031 and dy>11.6,"Actual rounded slot width and axial length")
        slots.append(dx)
    d=profile(-169.87)-underside(-169.87)
    top=10.-hit(H,0,-169.87,10.,down);low=-2.+hit(H,0,-169.87,-2.,up)
    tl=10.-hit(H,0,-149.5,10.,down);bl=-2.+hit(H,0,-149.5,-2.,up)
    check(abs(top-low-d)<.026 and .51<top-low<.61 and abs(tl-bl-2.10)<.011,
          "Actual thin leading wedge slopes gently into the full metal working face")
    check(clear(G,(0.,PEG_Y,1.),up,29.),"Real peg hole through whole walnut grip")
    half=hit(G,0.,PEG_Y,13.75,(1,0,0))
    check(abs(half-PEG_R)<.015,"Hanging hole actual tube throat")
    end=206.6+hit(G,0.,206.6,13.37,(0,1,0))
    tenon=259.0-hit(D["Shank"][0],0.,259.0,13.43,(0,-1,0))
    check(abs(end-252.9)<.04 and abs(tenon-248.13)<.03 and end-tenon>4.7,
          "True blind handle socket receives the visible metal tang")
    fitted=[]
    for y in (217.5,229.,241.,247.):
        for j in range(16):
            th=j*math.tau/16
            c,s=math.cos(th),math.sin(th)
            g=hit(G,0.,y,13.37,(c,0,s))
            q=8.-hit(D["Shank"][0],8.*c,y,13.37+8.*s,(-c,0,-s))
            check(g-q>.16,"Real tang/socket clearance along all section angles")
            fitted.append(g-q)
    check(clear(D["Ferrule"][0],(0.,196.,13.37),(0,1,0),18.5),"Actual hollow metal bolster")
    return dict(flour_slots=len(slots),slot_full_actual_width_mm=[round(2*min(slots),4),round(2*max(slots),4)],
                leading_edge_thickness_mm=round(top-low,5),full_plate_thickness_mm=round(tl-bl,5),
                head_total_width_mm=round(D["Head"][1]["hi_mm"][0]-D["Head"][1]["lo_mm"][0],4),
                peg_true_diameter_mm=round(2*half,4),socket_running_length_mm=round(end-213.84,3),
                positive_tang_end_clearance_mm=round(end-tenon,4),minimum_working_joint_radial_play_mm=round(min(fitted),4),parts={k:v for k,(_,v) in D.items()})


def cap(cx,cy,P,w=0.,n=192,phase=0.):
    m=Mesh();Q=[]
    for z,r in P:
        A=[]
        for a in (i*math.tau/(n if r else 1) for i in range(n if r else 1)):
            d=r+w*(.50*math.sin(5*a+.3*phase)+.29*math.sin(11*a+phase)) if r else 0.
            f=w*(.61*math.sin(6*a+.3*phase)+.23*math.sin(13*a+phase)) if r else 0.
            A.append((cx+d*math.cos(a),cy+d*math.sin(a),z+f))
        Q.append(A)
    m.add(Q);return m

def toppings(cheese,tomato,basil):
    m=Mesh()
    for j,(x,y) in enumerate(((-61.,-58.3),(15.2,-68.),(58.1,-27.2),(-24.7,-12.0),
                              (-61.1,29.4),(35.33,40.23),(7.45,80.7),(89.9,11.33),(-3.5,-23.8))):
        R=10.3+1.73*math.sin(j*1.09)
        p=cap(x,y,((7.95,0.),(7.95,R*.81),(8.58,R*.93),(9.13,R),(11.83,R*.85),(13.97,R*.60),
                   (14.35,R*.32),(14.52,0.)),1.21,80,j)
        # Each cheese pool remains its own coherent body.
        b=len(m.v);m.v.extend(p.v);m.f.extend(tuple(b+i for i in f) for f in p.f)
    m.put("TMP melted farmhouse mozzarella clumps",cheese)
    m=Mesh()
    for j,(x,y) in enumerate(((-45.4,-36.5),(28.6,-86.4),(76.1,-31.6),(-43.4,18.8),(51.4,18.3),(-18.5,64.0))):
        rr=7.03+.69*math.sin(j*1.4)
        p=cap(x,y,((8.14,0.),(8.14,rr*.8),(9.26,rr),(10.34,rr*.89),(11.25,rr*.68),(11.81,0.)),.83,74,j)
        b=len(m.v);m.v.extend(p.v);m.f.extend(tuple(b+i for i in f) for f in p.f)
    m.put("TMP small rich tomato pockets",tomato)
    m=Mesh()
    for j,(x,y) in enumerate(((-61.8,-58.4),(15.3,-68.4),(58.,-27.5),(-60.5,28.8),(35.1,39.7),(7.3,80.2))):
        a=.63*j-.28
        c,s=math.cos(a),math.sin(a)
        Q=[]
        z0=14.40
        for z,r in ((z0,0.),(z0+.32,.73),(z0+.56,1.),(z0+.98,.88),(z0+1.45,.46),(z0+1.88,0.)):
            Q.append([(x+c*(r*9.5*math.cos(t))-s*(r*4.31*math.sin(t)),
                       y+s*(r*9.5*math.cos(t))+c*(r*4.31*math.sin(t)),
                       z+.60*math.cos(t)*r) for t in (k*math.tau/76 for k in range(76))] if r else [(x,y,z)])
        m.add(Q)
    m.put("TMP sacrificial soft green basil leaves",basil)

def stage_pose(sc,view):
    if view=="use":
        dough=plain("TMP toasted flour-dusted pizza crust",(.502,.241,.097),.738)
        sauce=plain("TMP rust tomato red foundation",(.516,.134,.066),.622)
        cheese=plain("TMP soft warm-white mozzarella",(.679,.522,.293),.586)
        basil=plain("TMP matte rich leafy green",(.164,.217,.059),.675)
        for mat in (dough,sauce):
            n=mat.node_tree.nodes;l=mat.node_tree.links
            src=n.new("ShaderNodeTexNoise");src.inputs["Scale"].default_value=99.
            b=n.new("ShaderNodeBump");b.inputs["Strength"].default_value=.42;b.inputs["Distance"].default_value=.00026
            l.new(src.outputs["Fac"],b.inputs["Height"])
            l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
        cap(0.,-17.3,((2.43,0.),(2.43,126.2),(3.14,130.8),(5.59,133.3),(9.34,134.02),
                     (15.08,133.47),(19.66,129.51),(21.11,125.13),(20.71,121.82),
                     (16.39,118.39),(9.44,115.21),(8.39,110.3),(8.11,83.7),(8.0,0.)),
            2.04,228,1.3).put("TMP formed pizza crust resting on peel",dough)
        cap(0.,-17.3,((8.09,0.),(8.09,109.32),(8.32,112.12),(8.97,113.10),
                     (9.07,101.1),(8.98,80.41),(8.92,0.)),1.1,204,3.1).put("TMP tomato base",sauce)
        toppings(cheese,sauce,basil)


def audit(out,mode,record=True):
    sc=load(out,mode)
    q={"asset":ASSET,"format":mode,"actual_fit":fit(sc)}
    if record:
        write_new(out/f"h167-fit-{mode}.json",json.dumps(q,indent=2)+"\n")
    print("H167 QA",json.dumps(q),flush=True)
    return sc,q

def render(out,mode,view,dev,size,samples):
    dest=out/f"{mode}-{view}-{size}.png"
    check(not dest.exists(),f"Refusing overwrite: {dest}")
    scene,_=audit(out,mode,record=False)
    stage_pose(scene,view)

    table=-.00007
    bpy.ops.mesh.primitive_plane_add(size=100,location=(0,0,table))
    bpy.context.object.data.materials.append(plain("Temporary roasted cocoa counter",(.091,.065,.056),.84))
    world=bpy.data.worlds.new("Temporary diffuse kitchen stage")
    world.use_nodes=True
    world.node_tree.nodes["Background"].inputs["Color"].default_value=(.51,.50,.472,1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value=.25
    scene.world=world
    for loc,power,sx,sy,tint in (
        ((-.233,-.272,.356),55,.319,.207,(1,.951,.892)),
        ((.257,.199,.309),39,.248,.170,(.912,.951,1)),
        ((.188,-.174,.159),9.4,.169,.129,(1,.948,.883))):
        bpy.ops.object.light_add(type="AREA",location=loc)
        ob=bpy.context.object
        ob.data.shape="RECTANGLE"
        ob.data.energy=power
        ob.data.size=sx;ob.data.size_y=sy;ob.data.color=tint
        ob.rotation_euler=(Vector((0.,.087,.029))-ob.location).to_track_quat("-Z","Y").to_euler()
    shot_specs={
        "hero": ((.000,.174,.018),(.369,-.139,.278),.789),
        "detail": ((.000,-.052,.010),(.176,-.218,.220),.457),
        "use": ((.002,.105,.011),(.369,-.131,.293),.782),
    }
    focus,delta,scale=shot_specs[view]
    aim,pos=Vector(focus),Vector(delta)
    bpy.ops.object.camera_add(location=pos+aim)
    camera=bpy.context.object
    camera.data.type="ORTHO"
    camera.data.ortho_scale=scale
    camera.data.clip_start=.002
    orient=(aim-camera.location).to_track_quat("-Z","Y")
    if view=="hero":
        orient=orient @ Quaternion((0,0,1),math.radians(1.9))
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
    scene.cycles.max_bounces=7
    scene.render.resolution_x=size
    scene.render.resolution_y=round(size*.75)
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform="AgX"
    scene.view_settings.look="AgX - Medium Low Contrast"
    scene.view_settings.exposure=-1.18
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    with tempfile.TemporaryDirectory(prefix=".h167-render-",dir=out) as tmpdir:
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
    print("H167 PNG SAVED",dest,flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"))
    p.add_argument("revision")
    p.add_argument("mode",choices=("blend","glb"),nargs="?",default="blend")
    p.add_argument("view",choices=("hero","detail","use"),nargs="?",default="hero")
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


# END H167 RECIPE
