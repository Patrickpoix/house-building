"""H229 Suola: original soft wrap morning robe with 3/4 sleeves.
Official layout references only; no marks, photos, garment patterns or vendor assets borrowed:
https://www.coyuchi.com/products/unisex-organic-waffle-robe-undyed
https://sunday-morning.com/products/sai-full-length-linen-robe
Ghost-draped editable garment, with no person, mannequin, body simulation or brand.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
import numpy as np
ASSET="H229";STEM="h229-suola-waffle-wrap-robe";M=.001
ZP=(0.,65.,186.,305.,453.,578.,674.,748.,803.,899.,980.,1028.,1089.,1137.,1177.)
XP=(250.,254.,249.,238.,231.,223.,213.,185.,185.,207.,227.,239.,234.,183.,113.)
YP=(132.,136.,139.,138.,133.,124.,116.,106.,106.,117.,132.,142.,135.,106.,68.)
ER=(3.29,3.34,3.46,3.50,3.48,3.40,3.34,3.32,3.18,2.98,2.72,2.56,2.40,2.18,2.03)
EL=(3.08,3.13,3.19,3.21,3.19,3.20,3.23,3.23,3.13,2.95,2.71,2.51,2.32,2.11,1.99)
CUT=(.443,.770,956.,1105.)
TC=750.
END_L=(-346.,-28.,676.)
END_R=(355.,-47.,654.)

def vol(v,f):
    ans=0.
    for n in sorted(set(map(len,f))):
        a=np.asarray([p for p in f if len(p)==n])
        for k in range(1,n-1):ans+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,k]],v[a[:,k+1]]))
    return float(ans/6.)

def data(v,f):
    a=np.asarray(v,float);p=list(map(tuple,f))
    if vol(a,p)<0:p=[r[::-1] for r in p]
    return a,p

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def smooth(Z,R):
    x=np.asarray(Z);r=np.asarray(R);k=np.asarray(ZP)
    d=np.diff(r)/np.diff(k);s=np.r_[d[0],np.where(d[:-1]*d[1:]<0,0,.5*(d[:-1]+d[1:])),d[-1]]
    i=np.clip(np.searchsorted(k,x)-1,0,len(k)-2);h=k[i+1]-k[i];t=(x-k[i])/h
    return (2*t**3-3*t*t+1)*r[i]+(t**3-2*t*t+t)*h*s[i]+(-2*t**3+3*t*t)*r[i+1]+(t**3-t*t)*h*s[i+1]

def outer(u,z):
    u,z=np.broadcast_arrays(u,z)
    t=z/ZP[-1]
    az=u*np.where(u>=0,smooth(z,ER),smooth(z,EL))
    left=np.sin(az);right=np.cos(az)
    skirt=4.+16.5*(1.-t)**2
    drape=skirt*(.69*np.sin(8*az+.0062*z)+.29*np.cos(13*az-.0045*z-.37))
    drape+=5.3*np.sin(3.3*az+.006*z)*(1.-t)
    drape+=6.4*np.exp(-((z-746.)/135.)**2)*np.sin(10*az-3.4*t)
    wrap=np.where(u>=0,10.8*np.clip((az-2.5)/.62,0.,1.)**1.8,0.)
    x=(smooth(z,XP)+drape+wrap)*left+6.*np.sin(.0039*z-.35)*t
    y=(smooth(z,YP)+.93*drape+wrap)*right-7.2*np.sin(3.2*t)*t
    h=16.*(1.-t)**6*(.60*np.sin(az*4+.3)+.36*np.cos(az*7-.8))+1.4*t*np.sin(6*u)
    return stack(x,y,z+h)

def tube_skin(out,inside,mask=None):
    ny,nx,_=out.shape;n=nx*ny
    v=np.concatenate((out.reshape(-1,3),inside.reshape(-1,3)))
    if mask is None:mask=np.ones((ny-1,nx-1),dtype=bool)
    f=[]
    def valid(j,i):return 0<=i<nx-1 and 0<=j<ny-1 and mask[j,i]
    for j in range(ny-1):
        for i in range(nx-1):
            if not mask[j,i]:continue
            k=j*nx+i;p=(k,k+1,k+nx+1,k+nx)
            f.extend((p,tuple(n+a for a in p[::-1])))
            for (a,b),(a1,b1) in zip(zip(p,p[1:]+p[:1]),((j-1,i),(j,i+1),(j+1,i),(j,i-1))):
                if not valid(a1,b1):f.append((b,a,a+n,b+n))
    q=np.asarray(sorted({a for face in f for a in face}));ix={b:i for i,b in enumerate(q)}
    return data(v[q],[[ix[a] for a in p] for p in f])

def torso():
    lo,hi,b,t=CUT
    U=np.unique(np.r_[np.linspace(-1.,1.,151),-lo,-hi,lo,hi]);Z=np.unique(np.r_[np.linspace(0.,1177.,143),ZP,b,t])
    u,z=np.meshgrid(U,Z)
    A=outer(u,z);az=u*np.where(u>=0,smooth(z,ER),smooth(z,EL))
    B=A-stack(3.18*np.sin(az),3.18*np.cos(az),np.zeros_like(az))
    um=.5*(U[1:]+U[:-1]);zm=.5*(Z[1:]+Z[:-1])
    mask=~((zm[:,None]>b)&(zm[:,None]<t)&(abs(um)[None,:]>lo)&(abs(um)[None,:]<hi))
    output=[]
    j=int(np.argmin(abs(Z-b)));k=int(np.argmin(abs(Z-t)))
    for s in (-1,1):
        x0,y0=sorted((s*lo,s*hi));p=int(np.argmin(abs(U-x0)));q=int(np.argmin(abs(U-y0)))
        P=[(j,a) for a in range(p,q+1)]+[(a,q) for a in range(j+1,k+1)]
        P+=[(k,a) for a in range(q-1,p-1,-1)]+[(a,p) for a in range(k-1,j,-1)]
        output.append(np.asarray([A[z,x] for z,x in P]))
    return tube_skin(A,B,mask),output

def normalize(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)

def sleeve(start,s):
    dst=np.array(END_R if s>0 else END_L)
    mid=start.mean(axis=0);W=normalize(dst-mid)
    # Transfer the exact armhole vertex order to the same sectional angle at
    # the sleeve mouth, then bend the drooped sleeve to its rolled cuff.
    E=np.array((0.,1.,0.));E=normalize(E-W*np.dot(E,W));D=normalize(np.cross(W,E))
    a=np.arctan2((start-mid)@D,(start-mid)@E)
    t=np.linspace(0.,1.,78);P=[]
    for r in t:
        splay=(1-(1-r)**1.21)
        c=mid+(dst-mid)*splay+np.array((s*33.,-14.,17.))*math.sin(math.pi*r)
        rad=1.+.081*np.cos(4*a+2*r+.76)*math.sin(math.pi*r)**2 + .033*np.sin(7*a-.26+r*4.)
        rad+=.07*math.exp(-((r-.59)/.23)**2)*np.sin(a*3.14+s)
        ry=(92.5-28.6*r+6.1*r**8)*rad
        rz=(87.4-20.5*r+5.8*r**8)*rad
        ideal=c+np.cos(a)[:,None]*ry[:,None]*E+np.sin(a)[:,None]*rz[:,None]*D
        w=(1.-min(1.,r/.21))**2
        V=ideal*(1.-w)+(start+(c-mid))*w
        P.append(V)
    P=np.asarray(P);cx=P.mean(axis=1)
    inner=P-3.05*normalize(P-cx[:,None,:])
    # Remove no sleeve airway; the surface caps join only cloth-thickness at each edge.
    n=len(start);ns=len(t);V=np.concatenate((P.reshape(-1,3),inner.reshape(-1,3)));f=[]
    lo=ns*n
    for j in range(ns-1):
        for i in range(n):
            k=(i+1)%n;p=(j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i)
            f.extend((p,tuple(lo+e for e in p[::-1])))
    for j in (0,ns-1):
        for k in range(n):
            i=(k+1)%n;a0=j*n+k;b=j*n+i
            p=(a0,b,lo+b,lo+a0)
            f.append(p[::-1] if j==0 else p)
    return data(V,f),P,W

def cord(points,r=2.2,cycle=False,N=8):
    P=np.asarray(points,float);n=len(P)
    if cycle:a=np.roll(P,1,axis=0);b=np.roll(P,-1,axis=0)
    else:a=np.vstack((P[0],P[:-1]));b=np.vstack((P[1:],P[-1]))
    ax=normalize(b-a);w=np.tile((0.,0.,1.),(n,1));w[abs(ax[:,2])>.92]=(0.,1.,0.)
    u=normalize(np.cross(ax,w));v=np.cross(u,ax)
    t=np.arange(N)*math.tau/N
    Q=P[:,None,:]+r*(np.cos(t)[None,:,None]*u[:,None,:]+np.sin(t)[None,:,None]*v[:,None,:])
    f=[]
    for i in range(n if cycle else n-1):
        h=(i+1)%n
        for j in range(N):
            k=(j+1)%N;f.append((i*N+j,i*N+k,h*N+k,h*N+j))
    if not cycle:f.extend((tuple(range(N-1,-1,-1)),tuple(range((n-1)*N,n*N))))
    return data(Q.reshape(-1,3),f)

def merge(p):
    v=[];f=[]
    for a,b in p:
        n=len(v);v.extend(a);f.extend(tuple(n+j for j in x) for x in b)
    return data(v,f)

def binding(s):
    t,k=np.meshgrid(np.linspace(0.,1.,17),np.linspace(0.,1177.,175))
    width=.059+.076*np.clip((k-670)/435.,0,1)
    u=s*(1.-t*width);p=outer(u,k)
    a=u*np.where(u>0,smooth(k,ER),smooth(k,EL))
    normal=stack(np.sin(a),np.cos(a),np.zeros_like(a))
    z=(3.02+2.1*t*(1.-t)+1.3*np.clip((k-847.)/300.,0,1))[:,:,None]
    q=p+normal*z;b=p+normal*.75
    return tube_skin(q,b)

def fronty(x,z):
    # Map the actual outer panel to the requested frontal x/z rather than
    # approximating the pocket's support with a box or an ellipse.
    out=np.empty_like(x,dtype=float)
    for k in range(x.shape[0]):
        for j in range(x.shape[1]):

            h=float(z[k,j]);xx=float(x[k,j]);u=np.linspace(.53,1.,168)*math.copysign(1.,xx)
            p=outer(u,h);sel=p[p[:,1]<-33.]
            order=np.argsort(sel[:,0])
            out[k,j]=float(np.interp(xx,sel[order,0],sel[order,1]))
    return out

def pocket(s):
    u,v=np.meshgrid(np.linspace(-1.,1.,55),np.linspace(0.,1.,51))
    X=s*133.5+71.*u*(1.-.12*np.clip((.35-v)/.35,0,1.)**2)
    Z=492.+176.*v+11.*abs(u)**3*(1.-v)*(.4+.6*np.clip((.32-v)/.32,0,1)) +4.64*u*v*v
    head=fronty(X,Z)
    # Back face is caught under the body cloth at the sewing perimeter.
    # At the mouth the local panel separates to retain a usable pocket.
    flare=-1.60+25.65*v**2.1*np.maximum(0.,1.-abs(u)**4)**1.51
    depth=flare+2.6*np.sin(3.1*u+3.58*v)*np.sin(math.pi*v)*(1.-abs(u)**3)
    top=stack(X,head-depth-3.25,Z);bot=stack(X,head-depth,Z)
    return tube_skin(top,bot),top[-1]

def path(points,steps=88):
    P=np.array(points,float);L=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    unique=np.linspace(0.,L[-1],steps);a=np.clip(np.searchsorted(L,unique)-1,0,len(L)-2)
    h=L[a+1]-L[a];t=(unique-L[a])/h
    slopes=np.gradient(P,L,axis=0)
    return ((2*t**3-3*t*t+1)[:,None]*P[a]+(t**3-2*t*t+t)[:,None]*h[:,None]*slopes[a]
            +(-2*t**3+3*t*t)[:,None]*P[a+1]+(t**3-t*t)[:,None]*h[:,None]*slopes[a+1])

def ribbon_curve(P,width,thick,direction):
    P=np.asarray(P,float);n=len(P);N=16
    ax=normalize(np.gradient(P,axis=0));q=np.array(direction,float)
    E=normalize(q-(ax@q)[:,None]*ax);D=normalize(np.cross(ax,E))
    t=np.arange(N)*math.tau/N;a=np.cos(t);b=np.sin(t)
    u=np.linspace(0.,1.,n)
    r=np.sign(a)*abs(a)**.29;h=np.sign(b)*abs(b)**.37
    W=.5*width*(.983+.017*np.sin(math.pi*u));G=.5*thick*(1.+.12*np.cos(2*math.pi*u))
    V=P[:,None,:]+W[:,None,None]*r[None,:,None]*E[:,None,:]+G[:,None,None]*h[None,:,None]*D[:,None,:]
    f=[]
    for i in range(n-1):
        for k in range(N):
            m=(k+1)%N;f.append((i*N+k,i*N+m,(i+1)*N+m,(i+1)*N+k))
    f.extend((tuple(range(N-1,-1,-1)),tuple(range((n-1)*N,n*N))))
    return data(V.reshape(-1,3),f)

def waist():
    a=np.linspace(-math.pi-.168,math.pi-.177,253)
    z=TC+5.4*np.sin(a+.2)+4.18*np.cos(2*a-.43)
    extent=np.where(a<0,smooth(z,EL),smooth(z,ER))
    p=outer(a/extent,z)
    off=6.2+9.0*np.clip((-np.cos(a)-.49)/.51,0,1)
    p+=stack(off*np.sin(a),off*np.cos(a),0*a)
    return ribbon_curve(p,48.,4.85,(0,0,1)),p

def tie(attach):
    K=np.array((42.4,float(min(attach[0,1],attach[-1,1]))-5.10,TC+3.3))
    wrap=[]
    for s in (-1,1):
        P=path([K+q for q in ((-45*s,8,6),(-27*s,-2,10),(-7*s,-13,8),
                               (10*s,-18,-1),(19*s,-8,-13),(11*s,3,-13),(-3*s,6,-4))],77)
        wrap.append(ribbon_curve(P,25.5,7.1,(0.,0.,1.)))
    T=merge(wrap)
    left=path([K+q for q in ((-9.,0.,-3.),(-17.,-15.,-25.),(-21.,-19.,-58.),
                              (-20.,-24.,-107.),(-35.,-20.,-155.),(-44.,-11.,-216.))],103)
    right=path([K+q for q in ((8.,-7.,6.),(24.,-10.,-17.),(38.,-13.,-52.),
                               (43.,-15.,-90.),(52.,-10.,-141.),(47.,-0.,-177.))],95)
    return T,ribbon_curve(left,41.,4.35,(1.,-.29,.06)),ribbon_curve(right,43.,4.25,(1.,.23,.08))

def design():
    body,entries=torso()
    a,A,w=sleeve(entries[0],-1);b,B,W=sleeve(entries[1],1)
    L,lp=pocket(-1);R,rp=pocket(1)
    wrap,anchors=waist()
    knot,l,r=tie(anchors)
    seams=[cord(A[-1],2.22,True),cord(B[-1],2.22,True)]
    z=np.full(199,0.)
    seams.append(cord(outer(np.linspace(-1,1,len(z)),z),2.43))
    seams.extend((cord(lp,1.75),cord(rp,1.75)))
    for s in (-1,1):
        p=[]
        for i in range(28):
            h=497.+5.96*i
            q=fronty(np.array([[s*198.]]),np.array([[h]]))[0,0]
            p.append((s*198.,q-3.2,h))
        seams.append(cord(p,1.05))
    out=[("01 / Long draped body with sewn armhole cutouts","waffle",body),
         ("02 / Left relaxed three-quarter sleeve","waffle",a),
         ("03 / Right relaxed three-quarter sleeve","waffle",b),
         ("04 / Left turned collar and outer placket","bias",binding(-1)),
         ("05 / Right turned collar and outer placket","bias",binding(1)),
         ("06 / Open patch pocket left","waffle",L),
         ("07 / Open patch pocket right","waffle",R),
         ("08 / Cinched waist belt","belt",wrap),
         ("09 / Soft overhand waist tie","belt",knot),
         ("10 / Left hanging belt tip","belt",l),
         ("11 / Right hanging belt tip","belt",r),
         ("12 / Hem, pocket lips and true cuff binding","thread",merge(seams))]
    return out

MAT={
 "waffle":("01 Oat and ginger waffle cloth",(.391,.245,.157),.88,.26),
 "bias":("02 Warm linen wrap binding",(.327,.184,.114),.83,.23),
 "belt":("03 Dark honey woven waist tie",(.276,.147,.091),.84,.19),
 "thread":("04 Soft barley seam piping",(.410,.241,.151),.81,.17),
}

def image(n,rgb):
    h,w,_=rgb.shape
    p=np.clip(rgb,0,1);p=np.where(p<.0031308,12.92*p,1.055*p**(1./2.4)-.055)
    x=bpy.data.images.new(n,w,h,alpha=True);x.colorspace_settings.name="sRGB"
    a=np.c_[p.reshape(-1,3),np.ones(w*h)].astype(np.float32)
    assert a.shape==(w*h,4) and np.isfinite(a).all()
    x.pixels.foreach_set(a.ravel());x.pack();return x

def mat(n,c,r,s,kind):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1.);m.use_nodes=True
    z=m.node_tree.nodes;l=m.node_tree.links;p=z["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.)
    p.inputs["Roughness"].default_value=r;p.inputs["Sheen Weight"].default_value=s
    if kind=="blank":return m
    U,V=np.meshgrid(np.arange(512)/512,np.arange(512)/512)
    q=(.5+.5*np.cos(math.tau*(42*U+.10*np.sin(math.tau*V*2.))))**1.6
    w=(.5+.5*np.cos(math.tau*(43*V+.11*np.sin(math.tau*U*3.))))**1.8
    rng=np.random.default_rng(229)
    fret=(q+w-.98)*(.124 if kind=="waffle" else .062)
    fret+=.07*np.cos(math.tau*(129*U-175*V))*.08+.028*rng.normal(size=U.shape)
    rgb=np.asarray(c)[None,None,:]*(1.+fret[:,:,None])
    tex=z.new("ShaderNodeTexImage");tex.image=image(n+" / original soft cloth albedo",rgb)
    l.new(tex.outputs["Color"],p.inputs["Base Color"])
    c=z.new("ShaderNodeTexCoord");f=z.new("ShaderNodeTexNoise");b=z.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=2620. if kind=="waffle" else 3170.
    f.inputs["Detail"].default_value=1.8
    b.inputs["Strength"].default_value=.26 if kind=="waffle" else .16
    b.inputs["Distance"].default_value=.00016
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"]);l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,m):
    v,f=g;a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    u=a.uv_layers.new(name="Portable woven cloth UV")
    if n.startswith(("01","04","05","08")):
        uv=stack(5.3*(np.arctan2(v[:,0],v[:,1])+math.pi)/math.tau,v[:,2]/235.)
    else:
        uv=stack((v[:,0]+450.)/250.+.061*v[:,1]/250.,v[:,2]/235.)
    ix=np.empty(len(a.loops),dtype=np.int32)
    a.loops.foreach_get("vertex_index",ix)
    u.data.foreach_set("uv",np.ascontiguousarray(uv[ix],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o);return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").is_file():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=empty()
    s["asset_id"]=ASSET;s["pose"]="Static ghost-draped tied long waffle morning robe; no person or body reference included."
    materials={k:mat(*p,k) for k,p in MAT.items()}
    for n,k,g in design():obj(n,g,materials[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H229 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    t={};ids=[]
    for a in v:
        p=tuple(np.round(a,4))
        if p not in t:t[p]=len(t)
        ids.append(t[p])
    e=Counter()
    for a in f:
        q=[ids[x] for x in a]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(n!=2 for n in e.values())

def audit(out,mode):
    s=load(out,mode);o=[o for o in s.objects if o.type=="MESH"]
    assert len(s.objects)==len(o)==12
    q={}
    for x in o:
        v=np.array([tuple(x.matrix_world@p.co) for p in x.data.vertices])/M
        f=[tuple(p.vertices) for p in x.data.polygons]
        assert np.isfinite(v).all() and len(x.data.uv_layers) and len(x.data.materials)
        a=topology(v,f);b=vol(v,f)
        assert a==0 and b>0,(x.name,a,b)
        k=x.name[:2]
        q[k]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False) if k in ("01","02","03","06","07") else None)
    def ray(o,p,d,l=1800.):
        v,_,_,dist=o[1].ray_cast(p,d,l)
        return None if v is None else (tuple(float(t) for t in v),float(dist))
    body=q["01"]
    for s in (-1,1):
        for z in (984.3,1024.7,1068.2):
            for y in (-16.2,3.6,19.0):
                assert ray(body,(310.0*s,y,z),(-s,0,0),172.) is None,(s,y,z)
        assert ray(body,(310.0*s,0.,867.12),(-s,0,0),173.)
    pocket=[];closing=[]
    for x,k in ((-134.3,"06"),(132.7,"07")):
        for z in (645.7,653.1,660.13):
            b=ray(body,(x,-320.,z),(0,1,0))
            a=ray(q[k],(x,-320.,z),(0,1,0))
            assert b and a,(x,z,b,a)
            gap=b[0][1]-a[0][1]
            assert 16.1<gap<30.7,(x,z,gap)
            # Enter the real top mouth without clashing with the rim. A
            # separate measured closed lower seam follows the wearer curvature;
            # straight vertical rays alone do not represent that curved cavity.
            u=ray(q[k],(x,.5*(a[0][1]+b[0][1]),707.),(0,0,-1),48.)
            assert u is None,(x,z,u)
            pocket.append(gap)
        for zz in (496.8,499.3,503.17):
            a=ray(q[k],(x,310.,zz),(0.,-1,0.))
            b=ray(body,(x,-310.,zz),(0.,1,0.))
            assert a and b
            closing.append(a[0][1]-b[0][1])
    assert min(closing)>.70 and max(closing)<2.70,closing
    cuff=[]
    # Work from the actual designed cuff openings; narrow synthetic arm
    # witnesses pass in from outside without hitting either inner sleeve.
    _,entries=torso()
    for i,s in enumerate((-1,1)):
        k="02" if s<0 else "03"
        end=np.array(END_L if s<0 else END_R);start=entries[i].mean(axis=0)
        w=normalize(end-start)
        E=normalize(np.array((0.,1.,0.))-w*w[1]);D=normalize(np.cross(w,E))
        for t in (np.arange(29)+.27)*math.tau/29.:
            d=math.cos(t)*E+math.sin(t)*D
            a=ray(q[k],end+55*w+42.3*d,-w,107.)
            assert a is None,(k,t,a)
            h=ray(q[k],end-6.52*w,d)
            assert h and 49.8<h[1]<90.5,(k,t,h)
            cuff.append(h[1])
    # The cinched belt has distinct separate tied tips, and the hem stays open.
    waist=np.ptp(q["08"][0],axis=0)
    V=body[0];measured_chest=V[(V[:,2]>929.)&(V[:,2]<949.),0]
    formed_chest=float(np.ptp(measured_chest));ratio=float(waist[0]/formed_chest)
    assert 375.<waist[0]<439. and 211.<waist[1]<283. and 43.<waist[2]<80.,waist
    assert 421.<formed_chest<500. and .76<ratio<.925,(formed_chest,ratio)
    assert ray(body,(0.21,-2.83,1210.),(0.,0.,-1.),96.) is None
    tips=[float(q[k][0][:,2].min()) for k in ("10","11")]
    assert 519.<tips[0]<552. and 548.<tips[1]<592.,tips
    for x,y in ((0,0),(67,-27),(-77,22),(85,41)):
        assert ray(body,(x,y,-35.),(0,0,1),75.) is None
    dims=np.ptp(np.concatenate([v[0] for v in q.values()]),axis=0)
    assert 790.<dims[0]<884. and 297.<dims[1]<343. and 1180.<dims[2]<1217.,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,static_ghost_robe_dims_mm=dims.tolist(),
           closed_cloth_component_meshes=len(o),actual_armhole_through_rays=18,open_cuff_samples=len(cuff),
           minimum_measured_cuff_radius_mm=min(cuff),max_measured_cuff_radius_mm=max(cuff),
           real_patch_pocket_open_gap_mm=[min(pocket),max(pocket)],pocket_lower_seam_overlap_mm=closing,
           waist_wrap_envelope_mm=waist.tolist(),waist_over_measured_chest_ratio=ratio,
           tethered_waist_tie_tip_heights_mm=tips,
           note="Static editable draped shell. Open hem, armholes, pockets, tie retained. No body, hanger or cloth simulation supplied.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H229 AUDIT PASS",raw,flush=True)

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def framed(camera,robs,size):
    v=np.concatenate([np.asarray([tuple(o.matrix_world@p.co) for p in o.data.vertices]) for o in robs])
    q=camera.rotation_euler.to_quaternion()
    a=np.array(tuple(q@Vector((1.,0.,0.))));b=np.array(tuple(q@Vector((0.,1.,0.))))
    f=v@np.column_stack((a,b));lo=f.min(axis=0);hi=f.max(axis=0)
    c=np.array(tuple(camera.location));mid=.5*(lo+hi);W=hi-lo
    c+=a*(mid[0]-c@a)+b*(mid[1]-c@b);camera.location=Vector(tuple(c))
    camera.data.ortho_scale=max(float(W[0])/.81,float(W[1])/(.81*(3*size//4)/size))

def render(out,mode,view,size,samples):
    target=out/f"{mode}-{view}-{size}.png"
    if target.exists():raise FileExistsError(target)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.matrix_world=Matrix.Translation((0,0,-z+.010))@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=12.,location=(0,0,-.00005))
    stage=mat("Studio only / dark walnut dressing area",(.018,.012,.016),.93,0.,"blank")
    n=stage.node_tree.nodes;l=stage.node_tree.links
    coord=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=980.;b.inputs["Strength"].default_value=.10;b.inputs["Distance"].default_value=.0002
    l.new(coord.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(stage)
    for name,position,w,a,b,c in (
        ("Long raking window on waffle and drops",(-1.28,-1.39,1.76),129,.78,1.83,(1.,.923,.843)),
        ("Gentle cocoa rim through sleeves",(.77,.91,1.49),74,.63,1.22,(1.,.887,.810)),
        ("Quiet front fill",(.89,-1.27,.96),30,.74,.92,(.880,.944,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=w;d.size=a;d.size_y=b;d.color=c
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=position;aim(o,(0,0,.64))
    w=bpy.data.worlds.new("Studio only / muted shadow fill")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.457,.431,.455,1.);b.inputs["Strength"].default_value=.116
    d=bpy.data.cameras.new("Robe record");o=bpy.data.objects.new("Robe record",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.012;d.clip_end=18
    if view=="hero":
        o.location=(.552,-2.610,1.175);aim(o,(0,-.025,.604));framed(o,parts,size)
    else:
        o.location=(.449,-1.892,1.063);aim(o,(.020,-.09,.730));d.ortho_scale=.860
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.65
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(target);bpy.ops.render.render(write_still=True)
    print("H229 RENDER COMPLETE",target,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?");p.add_argument("view",choices=("hero","detail"),nargs="?")
    p.add_argument("--project",type=Path,default=Path.cwd())
    p.add_argument("--rev",default="r01");p.add_argument("--size",type=int,default=1920)
    p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    assert re.fullmatch(r"r[0-9]{2,3}",a.rev) and int(a.rev[1:])>0
    assert (a.project/"DOT_TASK.md").is_file()
    out=a.project.resolve()/"assets"/"Studio"/ASSET/a.rev
    if a.task=="build":
        assert not a.mode and not a.view;build(out)
    elif a.task=="audit":
        assert a.mode and not a.view;audit(out,a.mode)
    else:
        assert a.mode and a.view and 480<=a.size<=4096 and 8<=a.samples<=256
        render(out,a.mode,a.view,a.size,a.samples)
