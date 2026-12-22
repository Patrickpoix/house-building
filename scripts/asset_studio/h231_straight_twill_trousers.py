"""H231 Cinder: original umber cotton-twill straight trousers.
Functional references only, no vendor pattern, mesh, texture or label:
https://www.everlane.com/products/mens-everyday-straight-fit-chino-trench-coat-khaki
https://www.alexmill.com/collections/the-flat-front-chino/products/straight-leg-pant-in-vintage-washed-chino-in-black
Continuous tailored shell with one open waist, two open hems, two slant pockets
and two rear welt pockets with recessed linings. Fly is finished in the closed pose.
"""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import re
import sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ASSET="H231";STEM="h231-cinder-straight-twill-trousers";M=.001
PTS=((.677,.786,864.,983.),(-.786,-.677,864.,983.),(2.085,2.670,930.,941.),(-2.670,-2.085,930.,941.))
BELTS=(-2.831,-1.728,-.488,.488,1.728,2.831)
NOMZ=np.array((811.,840.,868.,902.,934.,966.,987.,1001.,1007.,1029.,1039.,1042.))
RX=(219.,224.,228.5,223.,218.,210.5,203.,199.,199.6,198.,196.5,195.7)
RY=(132.,139.5,140.,136.,130.,121.,114.,110.,110.5,108.,106.5,105.7)
TAU=math.tau

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1.e-10)
def S(t):t=np.clip(t,0.,1.);return t*t*(3.-2.*t)

def cubic(x,k,p):
    k=np.asarray(k);p=np.asarray(p);d=np.diff(p)/np.diff(k)
    slopes=np.r_[d[0],np.where(d[:-1]*d[1:]<=0,0.,.5*(d[:-1]+d[1:])),d[-1]]
    i=np.clip(np.searchsorted(k,x)-1,0,len(k)-2);h=k[i+1]-k[i];t=np.clip((x-k[i])/h,0.,1.)
    return ((2*t**3-3*t*t+1)*p[i]+(t**3-2*t*t+t)*h*slopes[i]+
            (-2*t**3+3*t*t)*p[i+1]+(t**3-t*t)*h*slopes[i+1])

def vol(v,f):
    s=0.
    for n in set(map(len,f)):
        a=np.asarray([x for x in f if len(x)==n])
        for j in range(1,n-1):s+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(s/6.)

def data(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    return v,f if vol(v,f)>0. else [p[::-1] for p in f]

def concat(parts):
    v=[];f=[]
    for a,b in parts:
        n=len(v);v.extend(a.tolist());f.extend(tuple(n+j for j in q) for q in b)
    return data(v,f)

def upper(u,z,off=0.):
    u,z=np.broadcast_arrays(u,z);t=np.abs(u)
    # Cloth above each true slant cut sweeps toward the side seam instead of
    # stair-stepping pixel-size holes.
    shape=np.exp(-((t-.732)/.57)**2)*S(t/.43)*S((1.57-t)/.43)
    a=u+np.sign(u)*.424*np.clip((983.-z)/119.,0.,1.)*shape
    k=(1.-S((z-811.)/170.))
    fade=1.-S((z-983.)/18.)
    w=fade*((2.5*np.sin(9*a+.039*z)+1.24*np.cos(14*a-.034*z))*(.37+.63*k))
    wx=fade*2.8*np.sin(3.*a+.027*z)*np.sin(a)**2
    x=np.sin(a)*(cubic(z,NOMZ,RX)+w+off)+wx
    y=-np.cos(a)*(cubic(z,NOMZ,RY)+.76*w+off)+4.-4.3*k
    y+=k*(2.1*np.sin(2*a+.49)-2.1*np.sin(.49))
    h=z+(1.-S((z-811.)/72.))*(-26.*np.cos(a)**2+5.*(1.-np.cos(a)))
    h+=S((z-979.)/63.)*(3.4*np.cos(2.*a+.37)-3.8*np.cos(a))
    return stack(x,y,h)

def trg_norm(u,z):
    a=upper(u+.0001,z)-upper(u-.0001,z);b=upper(u,z+.015)-upper(u,z-.015)
    return unit(np.cross(a,b))

def rows(a,b,n):return [((a+i),(b+i),(b+(i+1)%n),(a+(i+1)%n)) for i in range(n)]

def thick(v,f,wall):
    v=np.asarray(v,float)
    ids=sorted(set(j for q in f for j in q));lookup={j:i for i,j in enumerate(ids)}
    v=v[ids];f=[tuple(lookup[j] for j in q) for q in f]
    n=len(v);d=np.zeros_like(v);seen={}
    # Angle/area weighted normals are continuous through the saddle; keep only
    # the three physical apertures as uncapped fabric boundaries.
    for length in (3,4):
        a=np.asarray([p for p in f if len(p)==length])
        if not len(a):continue
        q=v[a];N=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
        if length==4:N+=np.cross(q[:,2]-q[:,0],q[:,3]-q[:,0])
        np.add.at(d,a.ravel(),np.repeat(unit(N),length,axis=0))
    for q in f:
        for a,b in zip(q,q[1:]+q[:1]):
            k=tuple(sorted((a,b)))
            if k in seen:
                assert seen[k]==(b,a),(a,b,"surface winding")
                del seen[k]
            else:seen[k]=(a,b)
    push=v-wall*unit(d)
    q=f+[tuple(n+i for i in p[::-1]) for p in f]
    q.extend((b,a,a+n,b+n) for a,b in seen.values())
    return data(np.concatenate((v,push)),q)

def pattern():
    plus=np.unique(np.r_[np.linspace(0.,math.pi,71),[.677,.786,2.085,2.670]])
    U=np.r_[-plus[:0:-1],plus[:-1]];n=len(U);mid=len(plus)-1
    Z=np.unique(np.r_[np.linspace(1042.,811.,61),NOMZ,np.asarray(PTS)[:,2:].ravel()])[::-1]
    u,z=np.meshgrid(U,Z);top=upper(u,z)
    v=top.reshape(-1,3).tolist();f=[]
    inter=[]
    for l,r,d,t in PTS:
        p=int(np.argmin(abs(U-l)));q=int(np.argmin(abs(U-r)))
        j=int(np.argmin(abs(Z-t)));k=int(np.argmin(abs(Z-d)))
        inter.append((p,q,j,k))
    for j in range(len(Z)-1):
        a=j*n;b=(j+1)*n
        for i,p in enumerate(rows(a,b,n)):
            if not any(l<=i<r and d<=j<t for l,r,d,t in inter):f.append(p)
    rimrecords=[]
    for idx,(l,r,j,k) in enumerate(inter):
        # Rectangle order follows the omitted part of the continuous shell.
        indices=([j*n+i for i in range(r,l-1,-1)]+[p*n+l for p in range(j+1,k+1)]+
                 [k*n+i for i in range(l+1,r+1)]+[p*n+r for p in range(k-1,j,-1)])
        boundary=np.asarray([v[i] for i in indices]);C=boundary.mean(axis=0)
        # Sign-safe center of the cut, independent of asymmetric tessellation.
        ll,rr,dd,tt=PTS[idx]
        C=upper(.5*(ll+rr),.5*(dd+tt));N=trg_norm(.5*(ll+rr),.5*(dd+tt))
        R=unit(np.cross(np.array((0.,0.,1.)),N));D=np.array((0.,0.,1.))
        rib=boundary-C;h=rib@R;z=rib[:,2]
        if idx<2:
            inward,outward,deep,Nt=58.,-13.*np.sign(ll),-46.,(2.63,.79)
        else:
            inward,outward,deep,Nt=49.,0.,-85.,(1.11,5.20)
        anchor=C-inward*N+outward*R+deep*D
        for a in (.070,.155,.298,.478,.664,.839,1.):
            hscale=1.+(Nt[0]-1.)*S(a);zscale=1.+(Nt[1]-1.)*S(a)
            # Stay mostly inward before curving down, so the liner never
            # covers its own opening or pushes through neighbouring panels.
            r0=C+(hscale*h)[:,None]*R+(zscale*z)[:,None]*D
            target=r0+a*(-inward*N)+S(a)*(outward*R+deep*D)
            t=(1.-a)**2
            P=target+t*((rib@N)[:,None]*N)
            n0=len(v);v.extend(P.tolist());q=len(P)
            for i in range(q):
                f.append((indices[i],indices[(i+1)%q],n0+(i+1)%q,n0+i))
            indices=list(range(n0,n0+q))
        c=len(v);v.append(anchor.tolist());q=len(indices)
        f.extend((indices[i],indices[(i+1)%q],c) for i in range(q))
        rimrecords.append((boundary,C,N))
    # Saddle: the legs share the complete sagittal bridge. The left/right
    # gusset is a single uninterrupted manifold, not intersecting tubes.
    start=(len(Z)-1)*n;A=np.asarray(v)
    L=A[start+mid];B=A[start]
    t=np.linspace(0.,1.,41)[1:-1];base=len(v)
    D=(1.-t[:,None])*L+t[:,None]*B
    D[:,0]=0.;D[:,2]-=25.25*np.sin(math.pi*t)**1.75
    v.extend(D.tolist());bridge=list(range(base,base+len(D)))
    right=list(range(start+mid,start+n))+[start]+bridge[::-1]
    left=[start+mid]+bridge+list(range(start,start+mid))
    legs=[]
    for s,first in ((1,right),(-1,left)):
        edge=np.asarray([v[j] for j in first])
        coord=edge[:,0]-s*100.;depth=edge[:,1]-.68
        a=np.unwrap(np.arctan2(depth/122.,coord/110.))
        assert np.all(np.diff(a)>0.) and a[-1]<a[0]+TAU
        q=len(a);i0=first;R=[]
        zz=np.unique(np.r_[np.linspace(0.,691.,102),[3.,7.,12.,16.,24.,77.,148.,224.,309.,401.,497.,590.,691.]])[::-1]
        def lo(z):
            t=z/691.
            k=np.array([0.,17.,92.,194.,314.,437.,559.,691.])
            x=cubic(z,k,(101.,100.,99.,99.,103.,108.,110.,108.))
            y=cubic(z,k,(76.,76.,76.5,79.,85.,91.,99.,107.))
            cx=s*(137.-15.*S(t))
            cy=(1.-t)*(-10. if s>0 else 12.)+11.*np.sin(t*2.8+.37)
            mfl=2.7*np.sin(5*a-.021*z+.24*s)+1.5*np.cos(9*a+.032*z+.79*s)
            mfl*=.58+.42*np.exp(-((z-40.)/91.)**2)
            knee=(4.9 if s>0 else 3.4)*np.exp(-((z-346.)/119.)**2)*np.cos(6*a+.055*z+.24*s)
            ankle=3.1*np.exp(-((z-97.)/69.)**2)*np.cos(7*a+.064*z)
            h=np.ones(q)*(z+(4. if s<0 else 0.)*(1.-t))
            h+=(1.-S(z/122.))*(3.6*np.cos(2*a+.36)+1.8*np.sin(3*a+s))
            return stack(cx+(x+mfl+knee+ankle)*np.cos(a),cy+(y+.86*mfl+.6*knee+ankle)*np.sin(a),h)
        collar=lo(691.)
        for t1 in np.linspace(0.,1.,27)[1:-1]:
            b=(1.-t1)*edge+t1*collar
            # Spread the near-saddle transition promptly, with less than
            # 3 mm natural side motion; the two leg shells never cross.
            b[:,0]+=s*4.4*np.sin(math.pi*t1)
            n0=len(v);v.extend(b.tolist());f.extend((i0[i],n0+i,n0+(i+1)%q,i0[(i+1)%q]) for i in range(q))
            i0=list(range(n0,n0+q));R.append(b)
        for z in zz:
            b=lo(z);n0=len(v);v.extend(b.tolist())
            f.extend((i0[i],n0+i,n0+(i+1)%q,i0[(i+1)%q]) for i in range(q))
            i0=list(range(n0,n0+q));R.append(b)
        legs.append((s,a,np.asarray(R),len(zz)))
    return thick(v,f,1.64),rimrecords,legs

def cord(path,r,closed=False,N=9):
    p=np.asarray(path);n=len(p)
    d=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0))
    if not closed:d[0]=unit(p[1]-p[0]);d[-1]=unit(p[-1]-p[-2])
    cross=unit(np.cross(d,(0.,1.,0.)))
    fallback=np.linalg.norm(cross,axis=-1)<.20
    cross[fallback]=unit(np.cross(d[fallback],(0.,0.,1.)))
    C=unit(np.cross(d,cross))
    a=np.arange(N)*TAU/N
    Q=p[:,None,:]+r*(cross[:,None,:]*np.cos(a)[None,:,None]+C[:,None,:]*np.sin(a)[None,:,None])
    v=Q.reshape(-1,3);f=[]
    for j in range(n if closed else n-1):f.extend(rows(j*N,((j+1)%n)*N,N))
    if not closed:f.extend((tuple(range(N)),tuple(range(n*N-1,(n-1)*N-1,-1))))
    return data(v,f)

def ribbon(u,z,offset,wall):
    U,Z=np.meshgrid(u,z)
    off=offset(U,Z)
    P=upper(U,Z,off)
    n=len(u);f=[]
    for j in range(len(z)-1):
        f.extend((j*n+i,j*n+i+1,(j+1)*n+i+1,(j+1)*n+i) for i in range(n-1))
    return thick(P.reshape(-1,3),f,wall)

def button():
    # Lathed two-hole horn disc; two adjacent half-discs share a welded seam.
    n=56;a=np.arange(n)*TAU/n+math.pi/4
    co=np.cos(a);si=np.sin(a);den=np.maximum(abs(co),abs(si));pieces=[]
    for side in (-1,1):
        x=side*4.82+(co/den)*4.82
        z=(si/den)*9.64
        d=np.minimum(1.,9.64/np.maximum(np.hypot(x,z),1.e-6))
        x*=d;z*=d;cx=side*2.57
        loops=[stack(.934*x,np.full(n,-2.77),.934*z),stack(cx+1.57*co,np.full(n,-2.77),1.57*si),
               stack(cx+1.35*co,np.full(n,-2.31),1.35*si),stack(cx+1.35*co,np.full(n,.81),1.35*si),
               stack(cx+1.58*co,np.full(n,1.27),1.58*si),stack(.925*x,np.full(n,1.27),.925*z)]
        pieces.append((np.concatenate(loops),[p for i in range(len(loops)-1) for p in rows(i*n,(i+1)*n,n)]))
        for i in range(n):
            j=(i+1)%n
            if abs(x[i])<1.e-8 and abs(x[j])<1.e-8:continue
            P=[stack(k*x[[i,j]],np.full(2,y),k*z[[i,j]]) for k,y in ((.934,-2.77),(.984,-2.30),(1.,-1.55),(.987,.47),(.925,1.27))]
            pieces.append((np.concatenate(P),[(2*k+3,2*k+2,2*k,2*k+1)for k in range(len(P)-1)]))
    v=[];f=[];lookup={}
    for a,b in pieces:
        q=[]
        for p in a:
            k=tuple(np.round(p,7))
            if k not in lookup:lookup[k]=len(v);v.append(p)
            q.append(lookup[k])
        f.extend(tuple(q[i] for i in r) for r in b)
    return data(v,f)

def design():
    fabric,rims,legs=pattern()
    parts=[("01 / Continuous tailored shell with four sewn-in blind pockets","body",fabric)]
    helpers=[]
    for k,(boundary,C,N) in enumerate(rims):
        if k<2:
            # Individual edges of the exact opening: the darker bag stays
            # visible between the two rolled cotton lips.
            helpers.append(cord(boundary+.86*N,1.26,True))
        else:helpers.append(cord(boundary+.69*N,1.16,True))
    parts.append(("02 / Rolled slant and rear welt edges","binding",concat(helpers)))
    straps=[]
    for a in BELTS:
        u=np.linspace(a-.032,a+.032,11);z=np.linspace(992.,1036.,23)
        straps.append(ribbon(u,z,lambda U,Z:.78+11.8*S((Z-992.)/10.)*S((1036.-Z)/10.),1.87))
    parts.append(("03 / Six sewn tunnel belt loops","binding",concat(straps)))
    z=np.linspace(872.,1003.,47);t=(z-z[0])/(z[-1]-z[0])
    # J-shaped fly overlap and matching curved double topstitch.
    U=.036+.158*S(t/.52)
    fly=[cord(upper(U,z,.75),1.15),cord(upper(U-.031,z,.63),.74),
         cord(upper(np.zeros(66),np.linspace(880.,1038.,66),.91),1.18)]
    parts.append(("04 / Closed J-fly seam and double topstitch","seam",concat(fly)))
    place=upper(-.024,1024.,1.12)
    b,f=button()
    parts.append(("05 / Rounded smoke-horn twin-drilled tack button","horn",(b+place,f)))
    stitch=np.array(((-2.57,.92,0.),(-2.45,-2.5,.0),(-1.40,-3.18,.12),(0.,-3.32,.08),
                     (1.45,-3.19,0.),(2.43,-2.43,-.09),(2.57,.84,0.)))
    parts.append(("06 / Sewn cotton fastening thread","thread",cord(stitch+place,.50,N=8)))
    a=np.linspace(-math.pi,math.pi,249,endpoint=False)
    lines=[cord(upper(a,np.full_like(a,z),.45),r,True) for z,r in ((1001.2,1.09),(1036.8,.80))]
    for s,b,R,n in legs:
        ca=R[-n+int(n*.972)];cb=R[-n+int(n*.980)]
        lines.extend((cord(ca+stack(.47*np.cos(b),.47*np.sin(b),0.),.85,True),
                      cord(cb+stack(.37*np.cos(b),.37*np.sin(b),0.),.55,True)))
        idx=np.argmax(s*np.cos(b))
        side=R[::2,idx,:].copy();side[:,0]+=s*.65
        sp=s*math.pi/2.;z=np.linspace(811.,989.,35)
        upper_side=upper(np.full_like(z,sp),z,.61)
        lines.append(cord(np.concatenate((upper_side[::-1],side)),.96))
    parts.append(("07 / Waistband overlocking, wide hems and raised outseams","seam",concat(lines)))
    return parts

MATS={
 "body":("01 Warm chestnut washed cotton twill",(.285,.146,.081),.87,.24),
 "binding":("02 Toasted cinnamon dyed folded bindings",(.317,.171,.097),.83,.16),
 "seam":("03 Low-contrast roasted linen thread",(.321,.190,.114),.87,.06),
 "horn":("04 Deep acorn smoke-horn button",(.098,.046,.025),.28,.00),
 "thread":("05 warm sandy button thread",(.302,.160,.081),.82,.05),
}
def img(n,p):
    H,W,_=p.shape;q=np.clip(p,0.,1.)
    q=np.where(q<.0031308,12.92*q,1.055*q**(1./2.4)-.055)
    x=bpy.data.images.new(n,W,H,alpha=True);x.colorspace_settings.name="sRGB"
    v=np.c_[q.reshape(-1,3),np.ones(W*H)].astype(np.float32)
    assert v.shape==(W*H,4) and np.isfinite(v).all()
    x.pixels.foreach_set(v.ravel());x.pack();return x

def mat(n,c,r,s,kind):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1.);a.use_nodes=True
    z=a.node_tree.nodes;l=a.node_tree.links;p=z["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Sheen Weight"].default_value=s
    if kind not in ("body","tone"):return a
    u,v=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    rng=np.random.default_rng(231)
    warp=np.sin(TAU*(88*u+.07*np.cos(TAU*8*v)))
    weft=np.sin(TAU*(84*v+.11*np.cos(TAU*5*u)))
    diagonal=.075*np.sin(TAU*(42*u-42*v+.071*np.sin(TAU*7*u)))
    ff=diagonal+.022*weft+.028*warp+.047*(warp*weft)+.017*rng.standard_normal(u.shape)
    ff+=.019*np.cos(TAU*(7*u+4*v))+.011*np.sin(TAU*(13*u-3*v))
    color=np.asarray(c)[None,None,:]*(1.+ff[:,:,None])
    t=z.new("ShaderNodeTexImage");t.image=img(n+" / original washed 2:1 diagonal twill albedo",color)
    l.new(t.outputs["Color"],p.inputs["Base Color"])
    uv=z.new("ShaderNodeTexCoord");f=z.new("ShaderNodeTexNoise");b=z.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=2210.;f.inputs["Detail"].default_value=2.
    b.inputs["Strength"].default_value=.22;b.inputs["Distance"].default_value=.00013
    l.new(uv.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],p.inputs["Normal"])
    return a

def obj(n,g,m):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    q=a.uv_layers.new(name="Portable twill UV aligned to garment grain")
    U=stack((np.arctan2(v[:,0],v[:,1])+math.pi)/math.tau*4.38,v[:,2]/225.) if n.startswith("01") else stack((v[:,0]+450)/214.,v[:,2]/225.)
    ids=np.empty(len(a.loops),dtype=np.int32);a.loops.foreach_get("vertex_index",ids)
    q.data.foreach_set("uv",np.ascontiguousarray(U[ids],dtype=np.float32).ravel())
    a.polygons.foreach_set("use_smooth",np.ones(len(a.polygons),dtype=np.bool_))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o);return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET;s["pose"]="Ghost-draped straight trousers with real pocket cavities; fly fixed in the closed pose."
    mats={k:mat(*p,k) for k,p in MATS.items()}
    for n,k,g in design():obj(n,g,mats[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H231 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    keys={};iv=[]
    for p in v:
        a=tuple(np.round(p,4))
        if a not in keys:keys[a]=len(keys)
        iv.append(keys[a])
    e=Counter()
    for a in f:
        q=[iv[i] for i in a]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(c!=2 for c in e.values())


def audit(out,mode):
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    assert len(parts)==len(s.objects)==7
    q={}
    for o in parts:
        v=np.array([tuple(o.matrix_world@p.co) for p in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        e=topology(v,f);V=vol(v,f)
        assert np.isfinite(v).all() and o.data.materials and o.data.uv_layers
        assert e==0 and V>0.,(o.name,e,V)
        if o.name.startswith("01"):assert 2088000.<V<2470000.,V
        q[o.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    assert len(q)==7
    def ray(k,p,d,m=500.):
        H,_,_,D=q[k][1].ray_cast(tuple(p),tuple(d),m)
        return None if H is None else float(D)
    for x in (-128.63,-45.91,2.73,68.3,137.18):
        for y in (-54.16,-.871,54.2):
            assert ray("01",(x,y,1083.2),(0.,0.,-1.),64.) is None,(x,y,"open waist")
    for s in (-1,1):
        for x in (-31.,.371,30.3):
            for y in (-24.2,-.661,23.25):
                p=(s*132+x,(-8 if s>0 else 14)+y,-20.)
                assert ray("01",p,(0.,0.,1.),531.) is None,(s,x,y,"actual open hem")
    legd=[]
    for z in (49.83,373.36,567.2):
        for s in (-1,1):
            for a in (np.arange(12)+.378)*TAU/12:
                d=(math.cos(a),math.sin(a),0.)
                h=ray("01",(s*128.7,7.16 if s<0 else -2.79,z),d,230.)
                assert h and 59.<h<143.,(z,s,a,h)
                legd.append(h)
        # From the unoccupied centre, both true inseams are separate.
        p=(.172,1.483,z)
        a=ray("01",p,(1,0,0),100.);b=ray("01",p,(-1,0,0),100.)
        assert a and b and 12.<a+b<92.,(z,a,b,"separated inseams")
    pockets=[]
    for i,(l,r,b,t) in enumerate(PTS):
        depths=[]
        for u in (.24,.5,.76):
            for z in (.18,.43):
                U=l+(r-l)*u;Z=b+(t-b)*z;P=upper(U,Z);N=trg_norm(U,Z)
                hit=ray("01",P+25.*N,-N,145.)
                assert hit,(i,u,z,"blind pocket liner")
                h=hit-25.
                assert ((14.9<h<56.) if i<2 else (6.15<h<15.8)),(i,u,z,h,"actual free opening depth")
                depths.append(h)
        # Right and left slots follow separate physical contours. Loaded
        # fabric must be present just outside each cut as a control.
        for U in (l-.047,r+.047):
            Z=b+.39*(t-b);P=upper(U,Z);N=trg_norm(U,Z)
            D=ray("01",P+8.*N,-N,12.)
            assert D and 7.10<D<8.90,(i,U,D,"uncut panel beside mouth")
        pockets.append([min(depths),max(depths)])
    loops=[]
    for a in BELTS:
        for z in (1009.5,1014.23,1020.68):
            U=a+.00071;P=upper(U,z);N=trg_norm(U,z)
            h=ray("01",P+26.*N,-N,55.);r=ray("03",P+26.*N,-N,55.)
            assert h and r and 11.8<h-r<16.8,(a,z,h,r)
            loops.append(h-r-1.87)
        for z in (993.12,1034.81):
            U=a+.00132;P=upper(U,z);N=trg_norm(U,z);N[2]=0.;N=unit(N)
            h=ray("01",P+12.*N,-N,25.);r=ray("03",P+12.*N,-N,25.)
            assert h and r and .34<h-r<1.58,(a,z,h,r,"stitched belt loop end")
    C=upper(-.024,1024.,1.12)
    for x in (-2.57,2.57):
        assert ray("05",C+np.array((x,-23.,.179)),(0.,1.,0.),50.) is None
    assert ray("05",C+np.array((.071,-23.,.179)),(0.,1.,0.),50.)
    dims=np.ptp(np.concatenate([o[0] for o in q.values()]),axis=0)
    assert 467.<dims[0]<493. and 268.<dims[1]<294. and 1049.<dims[2]<1062.,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,editable_parts=len(parts),
           draped_dims_mm=dims.tolist(),waist_open_checks=15,hem_passage_checks=18,leg_radial_checks=len(legd),
           fitted_leg_radial_mm=[min(legd),max(legd)],real_lined_pockets_front_mm=pockets[:2],
           real_welt_pockets_back_mm=pockets[2:],passable_belt_loops=len(BELTS),
           belt_loop_gap_mm=[min(loops),max(loops)],drilled_horn_button_holes=2,
           note="One pair of long straight trousers. Rear pockets are designed for thin items. Fly shown closed and not rigged.")
    raw=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as h:h.write(raw+"\n")
    print("H231 AUDIT PASS",raw,flush=True)
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def framed(c,parts,size):
    x=np.concatenate([np.asarray([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in parts])
    quat=c.rotation_euler.to_quaternion()
    R=np.array(tuple(quat@Vector((1.,0.,0.))));U=np.array(tuple(quat@Vector((0.,1.,0.))))
    P=x@np.column_stack((R,U));lo=P.min(axis=0);hi=P.max(axis=0);mid=.5*(lo+hi)
    p=np.array(tuple(c.location));p+=R*(mid[0]-p@R)+U*(mid[1]-p@U)
    c.location=Vector(tuple(p));W=hi-lo
    c.data.ortho_scale=max(float(W[0])/.805,float(W[1])/(.805*(3*size//4)/size))

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode);parts=[o for o in s.objects if o.type=="MESH"]
    z=min((o.matrix_world@v.co).z for o in parts for v in o.data.vertices)
    for o in parts:o.location.z+=.008-z
    bpy.ops.mesh.primitive_plane_add(size=8.,location=(0,0,-.00009))
    stage=mat("Studio only / smoked umber dressing area",(.028,.024,.020),.955,0.,"stage")
    n=stage.node_tree.nodes;l=stage.node_tree.links
    x=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1000.;b.inputs["Strength"].default_value=.11;b.inputs["Distance"].default_value=.00012
    l.new(c.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(stage)
    for name,pos,e,w,h,col in (
        ("Low long edge for brushed twill",(-.805,-.932,1.249),83,.443,1.334,(1.,.934,.866)),
        ("Fine rear rim",(.646,.561,1.219),51,.263,1.068,(1.,.891,.819)),
        ("Quiet neutral fill across the button",(.584,-.735,.835),16,.451,.590,(.898,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos;aim(o,(0.,-.01,.602))
    w=bpy.data.worlds.new("Studio only / dim warm window return")
    w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.446,.424,.437,1.);b.inputs["Strength"].default_value=.092
    d=bpy.data.cameras.new("Washed twill studio record")
    o=bpy.data.objects.new("Washed twill studio record",d);s.collection.objects.link(o);s.camera=o
    d.type="ORTHO";d.clip_start=.007;d.clip_end=13.
    if view=="hero":
        o.location=(.385,-1.819,.844);aim(o,(0,-.011,.407));framed(o,parts,size)
    elif view=="back":
        o.location=(.397,1.822,.824);aim(o,(0,.00,.405));framed(o,parts,size)
    else:
        o.location=(-.255,-1.462,.771);aim(o,(-.026,-.040,.603));d.ortho_scale=.612
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.70
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H231 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","back","welt"),nargs="?")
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
