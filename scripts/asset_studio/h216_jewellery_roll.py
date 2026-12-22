"""H216 / Sienna, open travel jewellery roll; original unbranded assembly.
References, for functional layout only:
https://www.wolf1834.com/us/palermo-jewelry-roll/pewter
https://stackers.com/sage-green-jewellery-roll-353
The compacting action is suggested by the lifted tail; this is an editable
open-pose product, not a simulated latch, softbody animation or closed packing envelope.
"""
from collections import Counter
from pathlib import Path
import argparse
import json
import math
import re
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

ASSET = "H216"
STEM = "h216-sienna-jewellery-roll"
M = .001
I = {
    "skin": ("01 Cinnamon pebbled leather exterior", (.278,.105,.063), .60, 0., .13),
    "liner": ("02 Ochre velvet main lining", (.475,.305,.176), .83, 0., .19),
    "pocket": ("03 Warm pale mushroom velvet pocket", (.476,.373,.284), .84, 0., .17),
    "strap": ("04 Tobacco leather bridges and strap", (.177,.071,.050), .63, 0., .14),
    "edge": ("05 Burnished sienna edge", (.111,.037,.024), .65, 0., .04),
    "thread": ("06 Soft barley thread", (.541,.361,.214), .75, 0., .0),
    "metal": ("07 Satin champagne brass", (.504,.328,.162), .27, .82, .0),
}
HOLES = (-50.,-30.,-10.,10.,30.,50.)
EY = -26.
RY = 36.
RZ = 21.1

def norm(v):
    return v/np.linalg.norm(v)

def face_volume(v, faces):
    return float(sum(np.dot(v[f[0]], np.cross(v[f[j]],v[f[j+1]]))
                    for f in faces for j in range(1,len(f)-1))/6.)

def mesh_data(v,f):
    v=np.asarray(v,dtype=float); f=[tuple(k for k in a) for a in f]
    if face_volume(v,f)<0: f=[a[::-1] for a in f]
    return v,f

def layers(top,bot):
    ny,nx,_=top.shape; n=nx*ny
    f=[]
    for row in range(ny-1):
        for col in range(nx-1):
            i=row*nx+col
            a=(i,i+1,i+nx+1,i+nx)
            f.extend((a,tuple(q+n for q in a[::-1])))
    outer=list(range(nx))+[j*nx+nx-1 for j in range(1,ny)]+list(range(n-2,n-nx-1,-1))+[j*nx for j in range(ny-2,0,-1)]
    for i,j in zip(outer,outer[1:]+outer[:1]):f.append((j,i,i+n,j+n))
    return mesh_data(np.concatenate((top.reshape(-1,3),bot.reshape(-1,3))),f)

def fold(x,y,z):
    # Neutral surface stays horizontal through the functional storage areas,
    # curving gradually into the open tail. Thickness follows its local normal.
    qq=np.asarray(x,dtype=float); yy=np.asarray(y,dtype=float); zz=np.asarray(z,dtype=float)
    d=np.maximum(0.,yy-70.); t=d/48.
    cy=yy-d+48.*np.sin(t); cz=48.*(1.-np.cos(t))
    saddle=np.maximum(0.,(yy-83.)/57.)**2*(qq/88.)**2*.75
    return np.stack((qq,cy-zz*np.sin(t),cz+zz*np.cos(t)+saddle),axis=-1)

def slab(hx,hy,cy,low,high,art,shape=None,nx=45,ny=78):
    u,v=np.meshgrid(np.linspace(-1.,1.,nx),np.linspace(-1.,1.,ny))
    x=hx*u*(1.-.048*np.abs(u)**8*np.abs(v)**10)
    y=hy*v*(1.-.028*np.abs(u)**10*np.abs(v)**8)+cy
    rim=(np.abs(u)**17+np.abs(v)**17)*.5
    o=np.ones_like(x)
    if shape is None:
        za=high-.26*rim; zb=low+.23*rim
    else:
        za,zb=shape(u,v)
    return layers(art(x,y,o*za),art(x,y,o*zb))

def plane(x,y,z):
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)

def barrel(xp,cy,cz,axis="x",segs=64):
    t=np.linspace(0,math.tau,segs,endpoint=False);x=[];f=[]
    for a,r in xp:
        if axis=="x": q=plane(np.full(segs,a),cy+r*np.cos(t),cz+r*np.sin(t))
        else: q=plane(cy+r*np.cos(t),cz+r*np.sin(t),np.full(segs,a))
        x.extend(q)
    for k in range(len(xp)-1):
        for j in range(segs):
            a=k*segs+j;b=k*segs+(j+1)%segs
            f.append((a,b,b+segs,a+segs))
    f.extend((tuple(range(segs-1,-1,-1)),tuple(range((len(xp)-1)*segs,len(xp)*segs))))
    return mesh_data(x,f)

def lim(t):return max(-1.,min(1.,t))

def cord(points,r=.55,cyclic=False,n=8):
    p=np.asarray(points,float);v=[];f=[];L=len(p)
    for k,q in enumerate(p):
        prev=p[(k-1)%L] if cyclic else p[max(0,k-1)]
        nex=p[(k+1)%L] if cyclic else p[min(L-1,k+1)]
        axis=norm(nex-prev)
        h=np.array((0.,0.,1.)) if abs(axis[2])<.91 else np.array((0.,1.,0.))
        w=norm(np.cross(axis,h)); b=np.cross(w,axis)
        for t in np.arange(n)*math.tau/n:v.append(q+r*(math.cos(t)*w+math.sin(t)*b))
    for k in range(L if cyclic else L-1):
        l=(k+1)%L
        for j in range(n):
            a=k*n+j;b=k*n+(j+1)%n
            f.append((a,b,l*n+(j+1)%n,l*n+j))
    if not cyclic:f.extend((tuple(range(n-1,-1,-1)),tuple(range((L-1)*n,L*n))))
    return mesh_data(v,f)

def merge(parts):
    v=[];f=[]
    for a,b in parts:
        n=len(v);v.extend(a)
        f.extend(tuple(n+i for i in q) for q in b)
    return mesh_data(v,f)

def hole_strip():
    # Six separately defined radial sleeves with a shared, welded tile perimeter;
    # walls are real mesh, not dark painted circles or transparency.
    segs=64
    ang=(np.arange(segs)*math.tau/segs)+math.pi/4.
    co=np.cos(ang);sn=np.sin(ang);d=np.maximum(np.abs(co),np.abs(sn));meshes=[]
    for x in HOLES:
        outlines=[]
        for z,ratio,r in ((8.65,1.00,1.79),(8.91,0.,1.51),(10.43,0.,1.51),(10.69,1.00,1.79)):
            outlines.append(plane(x+ratio*10.*co/d+(1.-ratio)*r*co,EY+ratio*10.*sn/d+(1.-ratio)*r*sn,np.full(segs,z)))
        # Separate inner rim from outer perimeter; bottom/upper laid flat on the machining witnesses.
        a=np.concatenate((outlines[0],plane(x+1.79*co,EY+1.79*sn,np.full(segs,8.65)),outlines[1],outlines[2],
                          plane(x+1.79*co,EY+1.79*sn,np.full(segs,10.69)),outlines[3]))
        f=[]
        for k in range(5):
            for j in range(segs):
                f.append((k*segs+j,k*segs+(j+1)%segs,(k+1)*segs+(j+1)%segs,(k+1)*segs+j))
        for j in range(segs):
            m=.5*(outlines[0][j]+outlines[0][(j+1)%segs])
            # Remove two shared interior side walls before welding adjacent tiles.
            if (abs(m[0]-(x-10.))<1e-5 and x!=HOLES[0]) or (abs(m[0]-(x+10.))<1e-5 and x!=HOLES[-1]):
                continue
            f.append((5*segs+j,5*segs+(j+1)%segs,(j+1)%segs,j))
        meshes.append((a,f))
    coords={};v=[];f=[]
    for ar,faces in meshes:
        ids=[]
        for q in ar:
            key=tuple(np.round(q,7))
            if key not in coords:
                coords[key]=len(v);v.append(q)
            ids.append(coords[key])
        f.extend(tuple(ids[i] for i in a) for a in faces)
    return mesh_data(v,f)

def pocket_z(u,v):
    q=(v+1.)*.5
    opening=(1.-np.abs(u)**6)
    top=3.35+(10.46*q**1.62 + .42*np.sin(7.*u+2.3*q)*q)*opening
    return top,top-1.06

def outline(hx,hy,cy,z):
    a=[]
    for t in np.arange(256)*math.tau/256:
        c,s=math.cos(t),math.sin(t); d=max(abs(c),abs(s));u=c/d;v=s/d
        x=hx*u*(1.-.048*abs(u)**8*abs(v)**10)
        y=hy*v*(1.-.028*abs(u)**10*abs(v)**8)+cy
        a.append(fold(x,y,z))
    return np.array(a)

def dash_seam(p,stride=4,r=.29):
    return merge([cord((p[i],.42*p[i]+.58*p[i+1],p[i+1]),r,False,6)
                  for i in range(0,len(p)-2,stride)])

def design():
    g=[]
    def add(n,m,p,s=True,axis="xy"):g.append((n,m,p,s,axis))
    add("01 / Flexible leather backing","skin",slab(86.,128.,0.,.22,1.76,fold))
    add("02 / Velvet inner lining","liner",slab(84.8,126.7,0.,1.46,2.63,fold))
    add("03 / Hand-burnished edge binding","edge",cord(outline(85.05,127.17,0.,1.60),.79,True,10))
    add("04 / Saddle stitches along outer perimeter","thread",dash_seam(outline(81.9,123.0,0.,2.77),3,.25))
    add("05 / Open envelope pocket skin","pocket",slab(74.,31.9,-81.8,0.,0.,plane,pocket_z,51,42))
    u=np.linspace(-1.,1.,92);v=np.ones_like(u)
    add("06 / Bound envelope pocket lip","edge",cord(plane(74*u*(1-.048*np.abs(u)**8),-81.8+31.9*(1-.028*np.abs(u)**10),pocket_z(u,v)[0]-.50),.69,False,12))
    # Stitch only the closed sides and bottom, leaving the mouth open.
    s=[]
    for xx in (-71.5,71.5):
        vv=np.linspace(-.95,.87,46);uu=np.full_like(vv,xx/74.)
        s.append(dash_seam(plane(np.full_like(vv,xx),-81.8+31.9*vv,pocket_z(uu,vv)[0]+.10),2,.26))
    uu=np.linspace(-.962,.962,74);vv=np.full_like(uu,-.944)
    s.append(dash_seam(plane(74.*uu,-81.8+31.9*vv,pocket_z(uu,vv)[0]+.12),2,.26))
    add("07 / Envelope pocket edge stitching","thread",merge(s))
    add("08 / Earring bridge, six real pierced bores","strap",hole_strip(),False)
    for x,desc in ((-56,"L"),(56,"R")):
        add("09 / Earring bridge lift pad "+desc,"strap",barrel(((2.34,3.0),(2.49,3.32),(8.61,3.32),(8.89,3.0)),x,EY,"z"))
    add("10 / Stiffened detachable ring rail","strap",barrel(((-59.,1.46),(-59.,3.50),(-57.5,3.80),(55.,3.80),(57.6,3.50),(57.6,1.50)),RY,RZ),True,"cylx")
    for x,desc in ((-51,"L"),(51,"R")):
        add("11 / Ring rail stand "+desc,"strap",barrel(((2.4,5.),(2.6,5.54),(10.6,4.9),(17.80,3.05),(18.06,2.9)),x,RY,"z"))
    for x,s,desc in ((-1,-1,"L"),(1,1,"R")):
        prof=sorted(((s*55.0,3.40),(s*55.55,4.05),(s*57.30,4.16),(s*58.10,3.95),(s*58.33,3.24),(s*58.4,1.53)))
        add("12 / Satin press cap "+desc,"metal",barrel(prof,RY,RZ),True,"cylx")
    add("13 / Offset flexible closure tongue","strap",slab(10.1,31.5,110.0,.63,2.69,fold,nx=25,ny=55))
    u=np.linspace(-.89,.89,28)
    add("14 / Closure anchoring stitch","thread",dash_seam(fold(10.1*u,np.full_like(u,88.8),np.full_like(u,2.84)),2,.244))
    prof=((2.34,3.15),(2.49,4.45),(3.28,4.58),(3.52,3.67),(3.54,1.2))
    for where,desc in ((-119., "keeper"),(133.5,"press stud")):
        q,f=barrel(prof,0,where,"z")
        add("15 / Champagne closure "+desc,"metal",(fold(q[:,0],q[:,1],q[:,2]),f))
    return g

def material(label,c,r,metal,grain):
    m=bpy.data.materials.new(label);m.diffuse_color=(*c,1.);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;q=n.get("Principled BSDF")
    q.inputs["Base Color"].default_value=(*c,1.);q.inputs["Roughness"].default_value=r
    q.inputs["Metallic"].default_value=metal
    if grain:
        N=512;u,v=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
        rng=np.random.default_rng(216+int(1000*grain))
        phase=.23*np.sin(math.tau*(13*u-4*v))+.13*np.cos(math.tau*(23*v+4*u))
        linen=.26*np.sin(math.tau*94*u+phase)*np.sin(math.tau*91*v-phase)
        stipple=.2*np.sin(math.tau*(41*u-31*v)+2.*np.sin(math.tau*(7*u+3*v)))
        noise=linen+stipple+.29*rng.standard_normal((N,N))+.2*np.sin(math.tau*(6*u+4*v))
        rgb=np.clip(np.asarray(c)[None,None,:]*(1.+grain*noise[:,:,None]),0.,1.)
        # The generated map is a colour image; encode sRGB for portable PNG.
        rgb=np.where(rgb<.0031308,12.92*rgb,1.055*rgb**(1./2.4)-.055)
        im=bpy.data.images.new(label+" / woven albedo",N,N,alpha=True)
        im.colorspace_settings.name="sRGB"
        im.pixels.foreach_set(np.c_[rgb.reshape(-1,3),np.ones(N*N)].astype(np.float32).ravel())
        im.pack()
        tex=n.new("ShaderNodeTexImage");tex.image=im
        l.new(tex.outputs["Color"],q.inputs["Base Color"])
    return m

def object_from(spec,mats):
    name,mid,(v,f),smooth,axis=spec
    m=bpy.data.meshes.new(name)
    m.from_pydata((v*M).tolist(),[],f);m.update()
    m.materials.append(mats[mid])
    if axis=="cylx":
        u=(v[:,0]+65.)/130.; w=(np.arctan2(v[:,2]-RZ,v[:,1]-RY)+math.pi)/math.tau
    else: u=(v[:,0]+88.)/176.;w=(v[:,1]+133.)/266.
    uv=m.uv_layers.new(name="Portable UV")
    for poly in m.polygons:
        poly.use_smooth=smooth
        for i in poly.loop_indices:
            vtx=m.loops[i].vertex_index
            uv.data[i].uv=(float(u[vtx]),float(w[vtx]))
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene
    s.unit_settings.system="METRIC"
    return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").is_file():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False)
    s=empty();s["asset_id"]=ASSET
    s["pose"]="Open pose with partially curled tail; flexible travel roll for small jewellery"
    mats={key:material(*spec) for key,spec in I.items()}
    for item in design():object_from(item,mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H216 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topology(v,f):
    uid={};ev=[]
    for q in v:
        key=tuple(np.round(q,4))
        if key not in uid:uid[key]=len(uid)
        ev.append(uid[key])
    e=Counter()
    for a in f:
        w=[ev[i] for i in a]
        for i,j in zip(w,w[1:]+w[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(n!=2 for n in e.values()),face_volume(v,f)

def audit(out,mode):
    scene=load(out,mode)
    objects=[o for o in scene.objects if o.type=="MESH"]
    assert len(objects)==len(design()),len(objects)
    assert all(o.type=="MESH" for o in scene.objects)
    q={}
    for o in objects:
        v=np.array([tuple(o.matrix_world@i.co) for i in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert len(v) and len(f) and np.isfinite(v).all()
        assert o.data.uv_layers and o.data.materials
        e,vol=topology(v,f)
        assert e==0 and vol>1e-6,(o.name,e,vol)
        q[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def get(prefix):
        a=[v for k,v in q.items() if k.startswith(prefix)]
        assert len(a)==1,(prefix,len(a))
        return a[0]
    def rd(item,x,y,z,d=(0,0,-1),distance=500.):
        item=item[1];loc,_,_,dst=item.ray_cast((x,y,z),d,distance)
        return None if loc is None else tuple(float(t) for t in loc)
    back=get("01 /"); liner=get("02 /");pocket=get("05 /");bridge=get("08 /");rod=get("10 /")
    studs=[]
    for x in HOLES:
        for a in np.arange(40)*math.tau/40:
            xx=float(x+1.40*math.cos(a));yy=float(EY+1.40*math.sin(a))
            assert rd(bridge,xx,yy,30) is None,(x,a)
            assert rd(bridge,x+2.4*math.cos(a),EY+2.4*math.sin(a),30) is not None,(x,a)
            ln=rd(liner,xx,yy,30)
            assert ln is not None and 2.3<ln[2]<2.68
            studs.append(8.65-ln[2])
    apertures=[]
    for x in (-48,-28,0,28,48):
        at=rd(pocket,x,-52.55,40.);assert at is not None
        under=rd(pocket,x,-52.55,3.5,(0,0,1));assert under is not None
        floor=rd(liner,x,-52.55,30);assert floor is not None
        apertures.append(under[2]-floor[2])
        assert .91<at[2]-under[2]<1.16
    assert min(apertures)>6.5,apertures
    depth_check=rd(pocket,0,-44.,6.4,(0,-1,0))
    assert depth_check is not None and 25<(-50.-depth_check[1])<53,depth_check
    rodR=float(np.hypot(rod[0][:,1]-RY,rod[0][:,2]-RZ).max())
    caps=np.concatenate([get("12 / Satin press cap "+c)[0] for c in ("L","R")])
    capR=float(np.hypot(caps[:,1]-RY,caps[:,2]-RZ).max())
    ring=[]
    # Diameter witnesses on the central straight rail. End cap fit is separate;
    # the flexible rail is detachable, never claimed to pass through both stands.
    for x,iris,outer in ((-31.,7.50,10.8),(0.,8.40,11.0),(31.,9.60,12.25)):
        contact=rd(rod,x,RY,36.);assert contact is not None
        floor=rd(liner,x,RY,35.);assert floor is not None
        floor_gap=contact[2]-iris-outer-floor[2]
        assert iris-capR>3.30 and floor_gap>.24,(x,floor_gap,capR)
        ring.append({"bore_diameter_mm":2*iris,"cap_radial_gap_mm":iris-capR,"liner_clearance_mm":floor_gap})
    limits=np.ptp(np.concatenate([a[0] for a in q.values()]),axis=0)
    assert 170<limits[0]<173 and 219<limits[1]<246 and 38<limits[2]<48,limits
    # Check the 48 mm-radius skin independently from the longer closure tongue.
    # The center of the body at intrinsic y=128 rises 31.56 mm by design;
    # the separate tongue extends farther along the bend to roughly 44.32 mm.
    backing_vertices=back[0]
    body_peak=float(backing_vertices[:,2].max())
    tongue_peak=float(get("13 /")[0][:,2].max())
    curve_errors=[]
    for t in np.linspace(-1.,1.,78)[[61,66,71,77]]:
        y=128.*t
        z=1.76-.13*t**17
        witness=fold(0.,y,z)
        curve_errors.append(float(np.linalg.norm(backing_vertices-witness,axis=1).min()))
    assert max(curve_errors)<.035 and 31.55<body_peak<31.90 and 44.10<tongue_peak<44.50, (curve_errors,body_peak,tongue_peak)
    report=dict(mode=mode,app=bpy.app.version_string,asset=ASSET,mesh_parts=len(objects),open_pose_mm=limits.tolist(),
                backing_curl_peak_mm=body_peak,closure_tongue_peak_mm=tongue_peak,
                backing_center_curve_witness_errors_mm=curve_errors,measured_earring_bores=6,samples_per_bore=40,
                post_underside_gap_min_mm=min(studs),
                pocket_openings_mm=apertures,usable_center_pocket_depth_mm=-50-depth_check[1],
                ring_rail_radius_mm=rodR,ring_cap_max_radius_mm=capR,ring_fit=ring,
                notes="Open editable soft goods pose; no fitted jewelry or animated closing hardware in deliveries.")
    raw=json.dumps(report,indent=2,allow_nan=False)
    path=out/f"audit-{mode}.json"
    if not path.exists():
        with path.open("x",encoding="utf-8") as f:f.write(raw+"\n")
    print("H216 AUDIT PASS",raw,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    bpy.ops.mesh.primitive_plane_add(size=3.,location=(0,0,0))
    bg=material("STUDIO ONLY / espresso suede",(.037,.028,.032),.92,0.,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    x=n.new("ShaderNodeTexNoise");t=n.new("ShaderNodeTexCoord");b=n.new("ShaderNodeBump")
    x.inputs["Scale"].default_value=1320.;x.inputs["Detail"].default_value=2.
    b.inputs["Strength"].default_value=.18;b.inputs["Distance"].default_value=.000095
    l.new(t.outputs["Object"],x.inputs["Vector"]);l.new(x.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"]);bpy.context.object.data.materials.append(bg)
    for name,position,power,a,b,col in (
        ("Raking linen window",(-.27,-.14,.26),30,.20,.104,(1.,.928,.829)),
        ("Soft gold rim",(.13,.25,.17),13,.223,.108,(1.,.915,.861)),
        ("Cool quiet return",(.19,-.10,.19),7,.105,.235,(.850,.935,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=power;d.size=a;d.size_y=b;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=position;aim(o,(0,-.014,.014))
    world=bpy.data.worlds.new("STUDIO ONLY / subdued skylight");world.use_nodes=True;s.world=world
    b=world.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.46,.43,.45,1);b.inputs["Strength"].default_value=.115
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.001;d.clip_end=6
    if view=="hero":
        o.location=(.200,-.278,.363);aim(o,(.0,-.013,.017));d.ortho_scale=.322
    else:
        o.location=(.100,-.168,.204);aim(o,(.004,-.010,.010));d.ortho_scale=.197
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.009
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-.29
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H216 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail"),nargs="?")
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
