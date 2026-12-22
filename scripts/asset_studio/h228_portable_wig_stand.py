"""H228 Aster / warm birch knock-down travel display stand for wigs.
Assembly references, not copied forms or copyrighted marks:
https://jonrenau.com/wig-saver-plastic-stand
https://hairartproducts.com/collections/wig-tools/products/foldable-wig-stand
Two lacy interlocking sheets, chamfered seats and a real removable shoulder hoop.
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
ASSET="H228";STEM="h228-aster-pack-flat-wig-stand";M=.001
ZA=145.42
ZB=142.82
ZHOOP=230.65
T=3.11
SLOT=3.68
CAPA=101.50;CAPB=95.50
ZS=(.56,2.84,4.42,9.,16.,32.,59.,85.,107.,128.,149.,166.,183.,200.,218.,231.,241.,252.,265.,278.,288.,295.8)
WS=(84.0,88.,89.,89.18,86.8,80.3,68.2,59.7,54.7,56.2,63.4,73.5,82.8,90.6,95.0,93.3,89.2,84.2,72.2,55.3,36.8,17.4)

def vol(v,f):
    w=0.
    for n in sorted(set(map(len,f))):
        a=np.asarray([p for p in f if len(p)==n])
        for j in range(1,n-1):w+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(w/6.)

def geo(v,f):
    v=np.asarray(v,float);f=list(map(tuple,f))
    if vol(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def stack(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def rot_b(p):
    v,f=p
    return (stack(-v[:,1],v[:,0],v[:,2]),f)

def merge(pieces):
    v=[];f=[]
    for a,b in pieces:
        n=len(v);v.extend(a);f.extend(tuple(n+i for i in p) for p in b)
    return geo(v,f)

def radius(z):
    z=np.asarray(z)
    k=np.asarray(ZS);r=np.asarray(WS)
    h=np.diff(r)/np.diff(k);s=np.r_[h[0],np.where(h[:-1]*h[1:]<0.,0.,.5*(h[:-1]+h[1:])),h[-1]]
    n=np.clip(np.searchsorted(k,z)-1,0,len(k)-2)
    d=k[n+1]-k[n];t=(z-k[n])/d
    return (2*t**3-3*t*t+1)*r[n]+(t**3-2*t*t+t)*d*s[n]+(-2*t**3+3*t*t)*r[n+1]+(t**3-t*t)*d*s[n+1]

def sheet(B=False):
    z=np.unique(np.r_[np.linspace(.56,295.8,135),ZS,31.8,36.3,42.4,47.3,
                     117.2,122.3,126.9,131.4,ZA,ZB,155.7,159.9,164.6,170.,
                     257.7,264.3,268.9,274.8])
    w=radius(z)*(.944 if B else 1.)
    b=.27*w+2.65
    far=.73*w
    # Small flat chamfer shoulders at the entry to both real ventilation cuts.
    for lower,upper in ((36.3,126.9),(159.9,268.9)):
        fac=np.clip(np.minimum((z-lower)/9.,(upper-z)/9.),0.,1.)
        sel=(z>=lower-5.)&(z<=upper+6.)
        center=.5*(b+far)
        width=(far-b)*.5*(.19+.81*np.sqrt(fac))
        b=np.where(sel,center-width,b);far=np.where(sel,center+width,far)
    x=np.stack((-w,-far,-b,-np.full_like(z,SLOT),np.full_like(z,SLOT),b,far,w),axis=-1)
    assert np.all(np.diff(x,axis=1)>.95)
    v=np.stack((x,np.broadcast_to(z[:,None],x.shape)),axis=-1).reshape(-1,2)
    e=Counter();orient={};f=[]
    for i in range(len(z)-1):
        mid=.5*(z[i]+z[i+1])
        for j in range(7):
            if j in (1,5) and (36.3<mid<126.9 or 159.9<mid<268.9):continue
            if j==3 and ((mid>ZB) if B else (mid<ZA)):continue
            a=i*8+j;p=(a,a+1,a+9,a+8);f.append(p)
            for j,k in zip(p,p[1:]+p[:1]):
                f1=tuple(sorted((j,k)));e[f1]+=1;orient[f1]=(j,k)
    ix=sorted({j for p in f for j in p})
    m={j:i for i,j in enumerate(ix)}
    v=v[ix];f=[tuple(m[j] for j in p) for p in f]
    edge=[tuple(m[j] for j in orient[k]) for k in orient if e[k]==1]
    n=len(v);dog={}
    for a,b in edge:
        d=v[b]-v[a];d=d/np.linalg.norm(d);h=np.array((d[1],-d[0]))
        for k in (a,b):dog[k]=dog.get(k,np.zeros(2))+h
    inset=v.copy()
    for k,s in dog.items():
        inset[k]-=.34*s/max(.01,np.linalg.norm(s))
    p0=stack(inset[:,0],np.full(n,-T),inset[:,1]);p1=stack(inset[:,0],np.full(n,T),inset[:,1])
    Q=np.concatenate((p0,p1))
    F=f+[tuple(n+j for j in p[::-1]) for p in f]
    bore_ids=sorted(dog)
    middle=stack(v[bore_ids,0],-np.full(len(bore_ids),T-.43),v[bore_ids,1])
    middle2=middle.copy();middle2[:,1]*=-1.
    d={k:i+2*n for i,k in enumerate(bore_ids)};d2={k:i+2*n+len(bore_ids) for i,k in enumerate(bore_ids)}
    for a,b in edge:
        F.extend(((b,a,d[a],d[b]),(d[b],d[a],d2[a],d2[b]),(d2[b],d2[a],a+n,b+n)))
    Q=np.concatenate((Q,middle,middle2))
    return geo(Q,F)

def loft(q,loop=False):
    n=len(q[0]);v=np.concatenate(q);f=[]
    for i in range(len(q) if loop else len(q)-1):
        k=(i+1)%len(q)
        for j in range(n):
            l=(j+1)%n;f.append((i*n+j,i*n+l,k*n+l,k*n+j))
    if not loop:
        f.extend((tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))))
    return geo(v,f)

def roundbox(cx,cy,hx,hy,r,z,n=56):
    out=[]
    for a,b,s in ((hx-r,hy-r,0),(-hx+r,hy-r,90),(-hx+r,-hy+r,180),(hx-r,-hy+r,270)):
        for t in np.linspace(s,s+90,n//4)*math.pi/180:
            out.append((cx+a+r*math.cos(t),cy+b+r*math.sin(t),z))
    return np.array(out)

def part(c,p):
    return loft([roundbox(*c,*q) for q in p])

def hoop():
    t=np.arange(240)*math.tau/240
    a=(t+.25*math.pi)%(math.pi*.5)-.25*math.pi
    n=.095*np.exp(-(np.abs(a)/.088)**6)
    L=[(.880,ZHOOP+.04,.78),(.955,ZHOOP+.04,.15),(.987,ZHOOP+.14,0.),
       (.999,ZHOOP+.51,0.),(1.000,ZHOOP+1.07,0.),(1.000,ZHOOP+5.90,0.),
       (.990,ZHOOP+6.49,0.),(.977,ZHOOP+6.80,0.),
       (.878,ZHOOP+6.82,.69),(.852,ZHOOP+6.57,1.),(.846,ZHOOP+6.16,1.),
       (.846,ZHOOP+.72,1.),(.855,ZHOOP+.27,1.),(.873,ZHOOP+.075,.85)]
    Q=[]
    for r,z,g in L:
        u=r+n*g
        Q.append(stack(CAPA*u*np.cos(t),CAPB*u*np.sin(t),z+np.zeros_like(t)))
    return loft(Q,True)

def seats(B):
    cx=90.12 if B else 95.03
    P=((4.05,3.44,1.46,226.06),(4.53,3.79,1.63,226.28),
       (4.62,3.96,1.73,226.73),(4.64,3.98,1.76,230.07),
       (4.43,3.68,1.64,230.55),(4.10,3.47,1.57,230.63))
    q=merge([part((s*cx,0.),P) for s in (-1,1)])
    return rot_b(q) if B else q

def feet(B):
    P=((8.82,4.98,2.33,.09),(9.25,5.40,2.62,.15),(9.52,5.57,2.82,.33),
       (9.46,5.51,2.80,.92),(9.22,5.35,2.62,1.26),(8.88,5.10,2.39,1.34))
    cx=72.69 if B else 77.32
    q=merge([part((s*cx,0.),P) for s in (-1,1)])
    return rot_b(q) if B else q

def design():
    return [
      ("01 / Birch A, underside-entry slot","wood",sheet(False)),
      ("02 / Birch B, crown-entry slot","wood",rot_b(sheet(True))),
      ("03 / Removable notched crown support hoop","cocoa",hoop()),
      ("04 / Warm landing clips on sheet A","soft",seats(False)),
      ("05 / Warm landing clips on sheet B","soft",seats(True)),
      ("06 / Nonslip low A floor pads","hems",feet(False)),
      ("07 / Nonslip low B floor pads","hems",feet(True)),
    ]

MAT={
 "wood":("01 Hand-finished honey birch plywood",(.365,.200,.104),.49,.0),
 "edge":("02 Exposed warm birch plies",(.285,.146,.074),.62,0.),
 "cocoa":("03 Warm graphite reinforced hoop",(.159,.084,.062),.58,.11),
 "soft":("04 Burnished cocoa silicone landing clips",(.189,.088,.057),.72,.0),
 "hems":("05 Warm non-marking floor pads",(.134,.074,.051),.85,.0),
}

def texture(n,rgb):
    H,W,_=rgb.shape
    a=bpy.data.images.new(n,W,H,alpha=True);a.colorspace_settings.name="sRGB"
    p=np.clip(rgb,0,1);p=np.where(p<.0031308,12.92*p,1.055*p**(1./2.4)-.055)
    q=np.c_[p.reshape(-1,3),np.ones(H*W)].astype(np.float32)
    assert q.shape==(H*W,4) and np.isfinite(q).all()
    a.pixels.foreach_set(q.ravel());a.pack()
    return a

def mat(n,c,r,m):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1.);a.use_nodes=True
    q=a.node_tree.nodes;l=a.node_tree.links;p=q["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*c,1.)
    p.inputs["Roughness"].default_value=r;p.inputs["Metallic"].default_value=m
    if n[:2] in ("01","02"):
        u,v=np.meshgrid(np.arange(640)/640,np.arange(896)/896)
        if n[:2]=="01":
            g=u+.014*np.sin(math.tau*(1.19*v+2.18*u))+.007*np.sin(math.tau*(2.92*v+2.3*u))
            t=.29*np.sin(math.tau*(18*g))+.15*np.sin(math.tau*(33*g+.078*np.sin(v*17.)))
            t+=.10*np.sin(math.tau*(108*g+.091*np.cos(v*9.)))
        else:
            g=v+.004*np.sin(math.tau*1.6*u)
            t=.17*np.sin(math.tau*7.52*g)+.105*np.sin(math.tau*15.04*g)
        im=texture(n+" / original warm grain",np.asarray(c)[None,None,:]*(1.+t[:,:,None]))
        x=q.new("ShaderNodeTexImage");x.image=im;l.new(x.outputs["Color"],p.inputs["Base Color"])
    return a

def obj(n,d,m,edge=None):
    v,f=d;p=bpy.data.meshes.new(n);p.from_pydata((v*M).tolist(),[],f);p.update();p.materials.append(m)
    if edge:p.materials.append(edge)
    u=p.uv_layers.new(name="Portable grain UV")
    B=n.startswith("02")
    xpos=v[:,1] if B else v[:,0];thin=v[:,0] if B else v[:,1]
    for a in p.polygons:
        a.use_smooth=edge is None
        if edge and abs(a.normal.x if B else a.normal.y)<.68:a.material_index=1
        for i in a.loop_indices:
            j=p.loops[i].vertex_index
            u.data[i].uv=(float((xpos[j]+101.5)/203. if a.material_index==0 else v[j,2]/298.),
                          float(v[j,2]/298. if a.material_index==0 else (thin[j]+T)/(2*T)))
    o=bpy.data.objects.new(n,p);bpy.context.scene.collection.objects.link(o)
    return o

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
    s["asset_id"]=ASSET;s["construction"]="Two orthogonally interlocking birch sheet panels, removable notched head support ring"
    materials={k:mat(*p) for k,p in MAT.items()}
    for n,m,p in design():obj(n,p,materials[m],materials["edge"] if m=="wood" else None)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H228 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topo(v,f):
    c={};ix=[]
    for p in v:
        k=tuple(np.round(p,4))
        if k not in c:c[k]=len(c)
        ix.append(c[k])
    e=Counter()
    for a in f:
        z=[ix[i] for i in a]
        for i,j in zip(z,z[1:]+z[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(a!=2 for a in e.values())

def audit(out,mode):
    s=load(out,mode);o=[x for x in s.objects if x.type=="MESH"]
    assert len(s.objects)==len(o)==7
    q={}
    for a in o:
        v=np.array([tuple(a.matrix_world@p.co) for p in a.data.vertices])/M
        p=[tuple(f.vertices) for f in a.data.polygons]
        assert np.isfinite(v).all() and len(a.data.uv_layers) and len(a.data.materials)
        b=topo(v,p);Q=vol(v,p);assert b==0 and Q>0,(a.name,b,Q)
        q[a.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),p,all_triangles=False))
    plateA=q["01"];plateB=q["02"];rim=q["03"]
    def ray(a,p,d,L=600.):
        w,_,_,dist=a[1].ray_cast(p,d,L)
        return None if w is None else (tuple(float(c) for c in w),float(dist))
    ia=ray(plateA,(.441,.137,-5.),(0,0,1.));ib=ray(plateB,(.133,.527,315.),(0,0,-1.))
    assert ia and ib and abs(ia[0][2]-ZA)<.05 and abs(ib[0][2]-ZB)<.05
    clearance=[]
    for a,b,axis,at in ((plateA,plateB,0,(18.97,40.23,67.13,95.02,128.29,140.07)),
                         (plateB,plateA,1,(149.37,161.42,184.6,200.11,228.91,260.14,283.90))):
        half=float(np.abs(b[0][:,axis]).max())
        assert 3.105<half<3.118
        for z in at:
            p=(.0,.743,z) if axis==0 else (.713,0.,z)
            for side in (-1,1):
                d=(side,0,0) if axis==0 else (0,side,0)
                h=ray(a,p,d)
                assert h
                clearance.append(h[1]-half)
    assert .545<min(clearance)<.595,min(clearance)
    assembly_upper=ia[0][2];assembly_lower=ib[0][2]
    motions=[assembly_upper+float(z)-assembly_lower for z in np.linspace(0.,306.,61)]
    assert min(motions)>2.53
    vents=[]
    for A in (plateA,plateB):
        secondary=A is plateB
        for z in (77.6,201.3):
            r=float(radius(z))*(.944 if secondary else 1)
            for side in (-1,1):
                u=side*.5*(.27*r+2.65+.73*r)
                p=(9.,u,z) if secondary else (u,-9.,z)
                d=(-1,0,0) if secondary else (0,1,0)
                assert ray(A,p,d,18.) is None,(secondary,z,u)
                vents.append((secondary,z,u))
    slots=[]
    for pl,secondary in ((plateA,False),(plateB,True)):
        a=1 if secondary else 0
        for side in (-1,1):
            for i in (-2.13,.181,2.14):
                p=(i,0.,ZHOOP+3.4) if secondary else (0.,i,ZHOOP+3.4)
                d=(0.,side,0.) if secondary else (side,0.,0.)
                h=ray(rim,p,d)
                assert h
                catch=abs(h[0][a])
                # All 16 rigorous insertion levels above actual installed seat.
                for Z in np.linspace(ZHOOP+.86,294.,16):
                    P=(i,116.*side,Z) if secondary else (116.*side,i,Z)
                    R=ray(pl,P,tuple(-c for c in d))
                    # Crown-entry slot has no material near the centre, but its
                    # side rail can still be interrogated radially.
                    assert R
                    slots.append(catch-abs(R[0][a]))
    assert min(slots)>1.25,min(slots)
    mounts=[]
    # Both probes are on the approximately .966 normalized shoulder,
    # not the underside outer bevel beyond the actual seating flat.
    for i,a,loc in (("04",0,98.05),("05",1,92.30)):
        for si in (-1,1):
            p=(loc*si,.129,249) if a==0 else (.193,loc*si,249)
            clip=ray(q[i],p,(0.,0.,-1.));lower=ray(rim,(p[0],p[1],227.5),(0.,0.,1.))
            assert clip and lower,(i,si,clip,lower)
            mounts.append(lower[0][2]-clip[0][2])
    assert .044<min(mounts)<.09 and max(mounts)<.11,mounts
    dims=np.ptp(np.concatenate([a[0] for a in q.values()]),axis=0)
    assert 202.9<dims[0]<203.2 and 190.9<dims[1]<191.2 and 295.6<dims[2]<296.0,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,meshes=len(o),assembled_mm=dims.tolist(),
           true_panel_cross_slot_gap_mm=[min(clearance),max(clearance)],axial_insert_positions=len(motions),
           vertical_slot_overlap_space_mm=min(motions),tested_real_open_air_windows=len(vents),
           hoop_lowering_wall_samples=len(slots),smallest_hoop_lowering_clearance_mm=min(slots),
           seated_hoop_to_landing_pad_mm=mounts,
           note="One pack-flat wig rest with removable hoop and two sheet sections, no wig included, no stability/load/warranty claim.")
    raw=json.dumps(r,indent=2,allow_nan=False);j=out/f"audit-{mode}.json"
    if not j.exists():
        with j.open("x",encoding="utf8") as f:f.write(raw+"\n")
    print("H228 AUDIT PASS",raw,flush=True)

def wig_witness():
    # Studio-only short anonymous wig pose; never present in exported files.
    t=np.linspace(0.,1.,69);a=np.linspace(0.,math.tau,196,endpoint=False);R=[]
    z0=(174,186,199,217,230,240,253,269,282,293,301,306)
    rad=(116,116,113,108,103.9,101.2,94.0,81.7,67.2,51.7,31.4,3.5)
    z=np.linspace(z0[0],z0[-1],len(t));w=np.interp(z,z0,rad)
    U=[]
    for i,h in enumerate(z):
        u=t[i]
        f=1.+.012*np.cos(14*a+15.*u)+.007*np.sin(37*a-16*u)*np.sin(math.pi*u)
        p=w[i]*f
        H=h+(1-u)**5*(10.*np.cos(a+math.pi*.5)+3.5*np.cos(a*3.-.11)+2.2*np.cos(a*9.-.73))
        X=p*np.cos(a)+.6*u;Y=.961*p*np.sin(a)-.65*u
        R.append(stack(X,Y,H));U.append(stack((a/math.tau+.079*u*u)%1.,np.ones(len(a))*u))
    for k in range(len(R)-1,-1,-1):
        q=R[k].copy()
        q[:,:2]*=.988
        q[:,2]-=1.17+1.03*t[k]**2
        R.append(q);U.append(U[k])
    v,f=loft(R,True)
    m=mat("STUDIO ONLY / muted chestnut cap witness",(.243,.098,.034),.49,.0)
    n=m.node_tree.nodes;l=m.node_tree.links
    u,vv=np.meshgrid(np.arange(768)/768,np.arange(768)/768)
    g=u+.20*vv*vv+.04*np.cos(math.tau*(vv-.13))
    strip=.22*np.sin(math.tau*(32*g-2.3*vv))+.14*np.cos(math.tau*70*g)+.06*np.sin(math.tau*(173*g-.8*vv))
    color=np.array([.268,.108,.035])[None,None,:]*(1.+strip[:,:,None])
    im=texture("STUDIO ONLY / directional auburn witness strands",color)
    x=n.new("ShaderNodeTexImage");x.image=im
    p=n["Principled BSDF"];l.new(x.outputs["Color"],p.inputs["Base Color"])
    p.inputs["Sheen Weight"].default_value=.335
    d=bpy.data.meshes.new("STUDIO ONLY / loose crown witness")
    d.from_pydata((v*M).tolist(),[],f);d.update();d.materials.append(m)
    uv=d.uv_layers.new(name="Staging directional hair UV")
    coords=np.concatenate(U);ids=np.empty(len(d.loops),dtype=np.int32);d.loops.foreach_get("vertex_index",ids)
    uv.data.foreach_set("uv",np.ascontiguousarray(coords[ids],dtype=np.float32).ravel())
    d.polygons.foreach_set("use_smooth",np.ones(len(d.polygons),dtype=np.bool_))
    ob=bpy.data.objects.new("STUDIO ONLY / hair drape scale witness",d);bpy.context.scene.collection.objects.link(ob)
    return ob

def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat("-Z","Y").to_euler()

def frame_object(camera,parts,size):
    # Fit to actual photographed object extents and leave 9% of canvas all round.
    X=np.concatenate([np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices]) for o in parts])
    q=camera.rotation_euler.to_quaternion()
    R=np.array(tuple(q@Vector((1.,0.,0.))));U=np.array(tuple(q@Vector((0.,1.,0.))))
    P=X@np.column_stack((R,U));lo=P.min(axis=0);hi=P.max(axis=0);q=(lo+hi)*.5
    W=hi-lo;ratio=(3*size//4)/size
    c=np.array(tuple(camera.location),dtype=float)
    c+=R*(q[0]-c@R)+U*(q[1]-c@U);camera.location=Vector(tuple(c))
    camera.data.ortho_scale=max(float(W[0])/.82,float(W[1])/(.82*ratio))

def render(out,mode,view,size,samples):
    png=out/f"{mode}-{view}-{size}.png"
    if png.exists():raise FileExistsError(png)
    s=load(out,mode);model=[o for o in s.objects if o.type=="MESH"]
    if view=="use":model.append(wig_witness())
    if view=="pack":
        for group,C,de in ((("01","04","06"),(-.110,.138),0.),
                            (("02","05","07"),(.095,.135),-math.pi/2)):
            R=Matrix.Rotation(math.pi/2,4,"X")@Matrix.Rotation(de,4,"Z")
            p=[o for o in model if o.name[:2] in group]
            low=min((R@o.matrix_world@v.co).z for o in p for v in o.data.vertices)
            for o in p:o.matrix_world=Matrix.Translation((C[0],C[1],-low+.00016))@R@o.matrix_world
        hoop=next(o for o in model if o.name.startswith("03"))
        hoop.matrix_world=Matrix.Translation((.293,.022,(-ZHOOP+.20)*M))@hoop.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=3.,location=(0,0,-.00008))
    bg=mat("STUDIO ONLY / quiet roast-grey studio surface",(.029,.023,.025),.93,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    x=n.new("ShaderNodeTexCoord");a=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    a.inputs["Scale"].default_value=1210.;b.inputs["Strength"].default_value=.13;b.inputs["Distance"].default_value=.00011
    l.new(x.outputs["Object"],a.inputs["Vector"]);l.new(a.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for n,p,e,w,h,c in (
        ("Raking warm grain window",(-.343,-.287,.402),37,.203,.391,(1.,.928,.854)),
        ("Soft warm halo on top rest",(.249,.223,.332),20,.172,.221,(1.,.886,.823)),
        ("Low neutral fill",(.215,-.285,.288),9,.151,.236,(.887,.945,1.)),
    ):
        d=bpy.data.lights.new(n,"AREA");d.shape="RECTANGLE";d.energy=e;d.size=w;d.size_y=h;d.color=c
        o=bpy.data.objects.new(n,d);s.collection.objects.link(o);o.location=p;aim(o,(.005,.0,.142))
    w=bpy.data.worlds.new("STUDIO ONLY / quiet warm ambient");w.use_nodes=True;s.world=w
    b=w.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.462,.429,.457,1.)
    b.inputs["Strength"].default_value=.133
    d=bpy.data.cameras.new("Head support record");o=bpy.data.objects.new("Head support record",d)
    s.collection.objects.link(o);s.camera=o;d.type="ORTHO";d.clip_start=.0008;d.clip_end=9.
    if view in ("hero","use"):
        o.location=(.240,-.393,.335);aim(o,(0,0,.151));frame_object(o,model,size)
    elif view=="pack":
        o.location=(.289,-.311,.715);aim(o,(.091,.001,.006));frame_object(o,model,size)
    else:
        o.location=(.190,-.319,.321);aim(o,(0,0,.208));d.ortho_scale=.275
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for z in pref.devices:z.use=z.type=="OPTIX" and "RTX" in z.name
    assert any(z.use for z in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.20
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(png);bpy.ops.render.render(write_still=True)
    print("H228 RENDER COMPLETE",png,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","pack","use"),nargs="?")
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
