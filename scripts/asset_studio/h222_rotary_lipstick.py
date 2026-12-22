"""H222 Vesper / unbranded twist-up lipstick case, satin plum with a rosewood bullet.
Use references only: Westman Atelier Lip Suede / Byredo matte refill.
https://www.westman-atelier.com/en-jp/products/lip-suede-matte-lipstick-je-reve
https://www.byredo.com/us_en/p/lipstick-link-refill
Two real helical windows and two vertical guide slots, separate captive cup/pins.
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
ASSET="H222";STEM="h222-vesper-rotary-lipstick"
M=.001
TURN=2.74
LOW=19.
TRAVEL=18.0
HIGH=LOW+TRAVEL
CAPX=31.4
CAPY=1.8
SEAT=19.26
ARC_MARGIN=.133

def vol(v,f):
    out=0.
    for n in sorted(set(map(len,f))):
        t=np.array([p for p in f if len(p)==n])
        for k in range(1,n-1):out+=np.einsum("ij,ij->",v[t[:,0]],np.cross(v[t[:,k]],v[t[:,k+1]]))
    return float(out/6.)

def data(v,f):
    v=np.asarray(v,dtype=float);f=list(map(tuple,f))
    if vol(v,f)<0:f=[p[::-1] for p in f]
    return v,f

def merge(pieces):
    v=[];f=[]
    for a,b in pieces:
        n=len(v);v.extend(a);f.extend(tuple(n+i for i in t) for t in b)
    return data(v,f)

def circles(angle,r,z):
    return np.stack(np.broadcast_arrays(r*np.cos(angle),r*np.sin(angle),z),axis=-1)

def lathe(p,center=(0.,0.),closed=True,n=112,soft=False):
    a=np.arange(n)*math.tau/n
    V=[]
    for z,r in p:
        shade=.105*math.exp(-((z-8.1)/6.58)**4)*(.52+.48*math.cos(math.tau*z/35.)) if soft else 0.
        V.append(circles(a,r+shade*np.cos(24*a),z))
    f=[]
    for i in range(len(p) if closed else len(p)-1):
        k=(i+1)%len(p)
        for j in range(n):
            q=(j+1)%n;f.append((n*i+j,n*i+q,n*k+q,n*k+j))
    if not closed:
        f.append(tuple(range(n-1,-1,-1)));f.append(tuple(range((len(p)-1)*n,len(p)*n)))
    v=np.concatenate(V);v[:,:2]+=np.array(center)
    return data(v,f)

def grid_shell(angle,zcols,ri,ro,active,rot=0.):
    # Grid with closed annulus ends and actual walls bordering the open windows.
    # The top and bottom bands remain continuous on the part.
    ns=len(angle);nz=zcols.shape[1];K=ns*nz
    o=circles(angle[:,None]-rot,ro,zcols).reshape(K,3)
    b=circles(angle[:,None]-rot,ri,zcols).reshape(K,3)
    V=np.concatenate((o,b));f=[]
    def states(i,k):return 0<=k<nz-1 and active[i%ns,k]
    for i in range(ns):
        j=(i+1)%ns
        for k in range(nz-1):
            if not active[i,k]:continue
            u=i*nz+k;v=j*nz+k
            face=(u,v,v+1,u+1)
            f.extend((face,tuple(x+K for x in face[::-1])))
            nbr=((i,k-1),(j,k),(i,k+1),(i-1,k))
            for (a,b),(a1,k1) in zip(zip(face,face[1:]+face[:1]),nbr):
                if not states(a1,k1):f.append((b,a,a+K,b+K))
    # Drop unreferenced interior lattice vertices in the windows before UV/export.
    Q=sorted({i for a in f for i in a});ids={j:i for i,j in enumerate(Q)}
    return data(V[Q],[[ids[j] for j in a] for a in f])

def grid_angles(keys,start,span):
    parts=[]
    for a,b in zip(keys,keys[1:]):
        count=max(1,math.ceil((b-a)/.035))
        parts.extend(np.linspace(a,b,count,endpoint=False))
    q=np.asarray(parts)
    assert abs(q[0]-start)<1e-10 and abs((keys[-1]-start)-span)<1e-10
    return np.concatenate((q,q+math.pi))

def stator():
    k=(-.5,-.116,.0,.116,math.pi-.5)
    aa=grid_angles(k,-.5,math.pi)
    mid=(aa+np.r_[aa[1:],aa[0]+math.tau])*.5
    z=np.array([13.40,16.,17.68,38.32,41.,43.45,44.34])
    window=np.abs((mid+math.pi*.5)%math.pi-math.pi*.5)<.116-1e-6
    ok=np.ones((len(aa),len(z)-1),dtype=bool);ok[window,2]=False
    return grid_shell(aa,np.broadcast_to(z,(len(aa),len(z))),6.57,7.80,ok)

def spiral():
    b0=-ARC_MARGIN
    b1=TURN+ARC_MARGIN
    keys=(b0,0.,TURN,b1,b0+math.pi)
    aa=grid_angles(keys,b0,math.pi)
    t=(aa-b0)%math.pi+b0
    # Maintain the axial index in the uncut wedge as it wraps to the start.
    ends=(LOW+(TRAVEL/TURN)*b1,LOW+(TRAVEL/TURN)*b0)
    active_z=LOW+TRAVEL/TURN*t
    reset=ends[0]+(ends[1]-ends[0])*np.clip((t-b1)/(math.pi+b0-b1),0.,1.)
    c=np.where(t<=b1+1e-7,active_z,reset)
    # The phase wraps twice on the exact boundary; near the alternate half
    # avoid floating point folding the seam to the opposite side.
    c[np.isclose(aa,(b0+math.pi))]=ends[1]
    zs=np.stack((np.full_like(c,11.40),np.full_like(c,14.45),c-1.08,c+1.08,
                 np.full_like(c,40.63),np.full_like(c,41.60)),axis=-1)
    mid=(aa+np.r_[aa[1:],aa[0]+math.tau])*.5
    phase=(mid-b0)%math.pi+b0
    ok=np.ones((len(aa),zs.shape[1]-1),dtype=bool);ok[phase<b1-1e-6,2]=False
    return grid_shell(aa,zs,8.04,8.53,ok,TURN)

def foot():
    return lathe(((.06,.75),(.06,9.18),(.12,9.76),(.35,10.25),(.79,10.51),
                 (1.43,10.60),(3.10,10.64),(5.7,10.64),(8.1,10.64),(10.2,10.64),(13.,10.62),
                 (16.4,10.54),(17.91,10.47),(18.62,10.36),(18.70,9.41),
                 (18.58,8.43),(17.77,8.41),(12.28,8.41),(11.22,8.46),
                 (2.70,8.55),(2.03,8.37),(1.71,.75)),closed=False,n=192,soft=True)

def sleeve():
    return lathe(((19.06,8.81),(19.06,8.97),(19.15,9.075),(19.50,9.08),(32.7,9.08),
                 (42.07,8.99),(46.44,8.82),(48.40,8.71),(48.68,8.59),(48.71,7.48),
                 (48.55,7.24),(48.23,7.15),(44.65,7.15),(44.30,7.64),
                 (42.75,8.74),(41.40,8.78),(19.25,8.78)))

def collet():
    return lathe(((43.70,7.02),(43.69,7.77),(43.29,7.85),(43.19,8.15),(43.36,8.78),
                 (43.65,8.82),(44.28,8.60),(44.47,8.16),(44.49,7.45),(44.56,7.25),(44.61,7.05)))

def cup():
    h=HIGH
    return lathe(((h-2.55,.70),(h-2.55,5.45),(h-2.45,5.96),(h-2.20,6.24),
                  (h-1.78,6.31),(h+4.80,6.31),(h+5.65,6.20),(h+5.74,5.93),
                  (h+5.60,5.78),(h-.11,5.78),(h-.40,5.58),(h-.43,.70)),closed=False)

def pins():
    a=np.arange(64)*math.tau/64
    g=[]
    for s in (-1,1):
        p=((5.89,.46),(6.02,.52),(8.29,.52),(8.40,.47),(8.44,.39))
        v=np.concatenate([np.stack(np.broadcast_arrays(s*x,r*np.cos(a),HIGH+r*np.sin(a)),axis=-1) for x,r in p])
        n=len(a);f=[]
        for i in range(len(p)-1):
            for j in range(n):
                q=(j+1)%n;f.append((i*n+j,i*n+q,(i+1)*n+q,(i+1)*n+j))
        f.extend((tuple(range(n-1,-1,-1)),tuple(range((len(p)-1)*n,len(p)*n))))
        g.append(data(v,f))
    return merge(g)

def bullet():
    h=HIGH;a=np.arange(144)*math.tau/144
    # Classic bias-cut nose with a softened break and shallow real crown.
    R=((-.45,4.97,0.),(-.28,5.46,0.),(0.,5.65,0.),(5.72,5.65,0.),
       (6.88,5.63,0.),(11.80,5.61,.02),(17.90,5.49,.11),(20.13,5.37,.42),
       (21.83,5.14,.72),(23.06,4.78,.95),(23.36,4.46,1.),(23.60,4.05,1.),
       (23.74,2.66,1.),(23.79,.35,1.))
    a0=a-.48
    vv=np.concatenate([circles(a,r,h+z+w*.533*r*np.cos(a0)) for z,r,w in R])
    n=len(a);f=[]
    for k in range(len(R)-1):
        for j in range(n):
            q=(j+1)%n;f.append((k*n+j,k*n+q,(k+1)*n+q,(k+1)*n+j))
    f.extend((tuple(range(n-1,-1,-1)),tuple(range((len(R)-1)*n,len(R)*n))))
    return data(vv,f)

def cap():
    # Open hollow cap with a real blind crown; cap stands off to the side.
    p=((.08,9.27),(.08,9.64),(.09,10.15),(.17,10.45),(.45,10.57),(1.12,10.63),
                 (4.77,10.65),(26.8,10.60),(39.34,10.54),(44.43,10.52),
                 (46.40,10.40),(47.11,10.14),(47.58,9.63),(47.77,9.07),(47.82,.62),
                 (44.95,.62),(44.95,8.97),(44.72,9.22),(44.38,9.32),
                 (2.65,9.32),(.56,9.25))
    return lathe(p[14::-1]+p[:14:-1],(CAPX,CAPY),closed=False)

def stripe():
    return lathe(((2.67,10.612),(2.68,10.669),(2.79,10.699),(3.26,10.699),
                 (3.45,10.652),(3.47,10.609)),(CAPX,CAPY))

def design():
    return [("01 / Fluted plum grip and rotor socket","plum",foot()),
            ("02 / Fixed champagne metal ferrule","metal",sleeve()),
            ("03 / Stationary double-slot inner rails","liner",stator()),
            ("04 / Captive rotor with two open helical slots","cam",spiral()),
            ("05 / Fixed upper retention guide ring","metal",collet()),
            ("06 / Sliding bullet cup","liner",cup()),
            ("07 / Two cylindrical rotary follower pins","pin",pins()),
            ("08 / Bias-cut rosewood lipstick bullet","wax",bullet()),
            ("09 / Hollow detachable plum cap","plum",cap()),
            ("10 / Cap champagne trim band","metal",stripe())]

C={
  "plum":("01 Bruised-plum satin lacquer",(.178,.031,.053),.39,.13),
  "metal":("02 Brushed champagne ferrule",(.601,.375,.217),.29,.85),
  "liner":("03 Warm graphite precision polymer",(.104,.083,.072),.54,0.),
  "cam":("04 Soft satin bronze cartridge rotor",(.378,.256,.126),.34,.61),
  "pin":("05 Bronze steel followers",(.634,.435,.233),.28,.86),
  "wax":("06 Satin rosewood pigment",(.409,.080,.089),.54,.0),
}

def mat(n,col,r,m):
    a=bpy.data.materials.new(n);a.diffuse_color=(*col,1.);a.use_nodes=True
    b=a.node_tree.nodes["Principled BSDF"];b.inputs["Base Color"].default_value=(*col,1.)
    b.inputs["Roughness"].default_value=r;b.inputs["Metallic"].default_value=m
    b.inputs["Specular IOR Level"].default_value=.33
    return a

def object_(n,data,m):
    v,f=data;a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update()
    a.materials.append(m)
    U=a.uv_layers.new(name="Portable split cylinder UV")
    x=v[:,0]-(CAPX if n.startswith(("09","10")) else 0.)
    y=v[:,1]-(CAPY if n.startswith(("09","10")) else 0.)
    az=(np.arctan2(y,x)+math.pi)/math.tau
    for p in a.polygons:
        p.use_smooth=True
        for j in p.loop_indices:
            k=a.loops[j].vertex_index
            U.data[j].uv=(float(az[k]),float(v[k,2]/68.))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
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
    s["asset_id"]=ASSET
    s["pose"]="Cap detached, lip bullet extended at the upper limit of 18 mm rigid travel."
    mats={h:mat(*p) for h,p in C.items()}
    for n,k,p in design():object_(n,p,mats[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H222 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def topo(v,f):
    keys={};idx=[]
    for x in v:
        k=tuple(np.round(x,4))
        if k not in keys:keys[k]=len(keys)
        idx.append(keys[k])
    e=Counter()
    for p in f:
        q=[idx[i] for i in p]
        for i,j in zip(q,q[1:]+q[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(c!=2 for c in e.values())

def spin(p,t):
    x,y,z=p;c,h=math.cos(t),math.sin(t)
    return x*c-y*h,x*h+y*c,z

def audit(out,mode):
    s=load(out,mode);objects=[o for o in s.objects if o.type=="MESH"]
    assert len(objects)==len(s.objects)==10
    q={}
    for o in objects:
        v=np.array([tuple(o.matrix_world@e.co) for e in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.uv_layers) and len(o.data.materials)
        a=topo(v,f);b=vol(v,f);assert a==0 and b>0,(o.name,a,b)
        q[o.name[:2]]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    base=q["01"];sleeve=q["02"];guide=q["03"];rotor=q["04"];sealed=q["09"]
    def ray(obj,p,d,limit=100.):
        h,_,_,t=obj[1].ray_cast(p,d,limit)
        return None if h is None else (tuple(float(a) for a in h),float(t))
    # Independently interrogate both channels at each linked digital angle.
    # In the r01 asset the moving sleeve is already turned to the open limit.
    clear=[]
    for t in np.linspace(0.,TURN,73):
        z=LOW+TRAVEL*t/TURN;a=t-TURN
        for sign in (-1,1):
            for w in np.arange(20)*math.tau/20:
                y=.56*math.cos(w);zz=z+.56*math.sin(w)
                g=(sign*6.39,y,zz);d=(float(sign),0.,0.)
                assert ray(guide,g,d,1.62) is None,(t,sign,w,"guide")
                p=spin((sign*7.91,y,zz),a);dr=spin(d,a)
                assert ray(rotor,p,dr,1.02) is None,(t,sign,w,"helix")
                clear.append(zz)
    # The metal exists away from each guide path and under/above the cam cut.
    closed_rays=0
    for t in (.03,.78,1.42,2.35,2.71):
        z=LOW+TRAVEL*t/TURN
        for sign in (-1,1):
            assert ray(guide,(sign*6.11,1.40,z),(float(sign),0.,0.),2.25)
            for s in (-1,1):
                h=ray(rotor,spin((sign*7.91,0.,z+s*1.48),t-TURN),
                                  spin((float(sign),0.,0.),t-TURN),1.03)
                assert h,(t,sign,s)
                closed_rays+=1
    seat=[]
    headroom=[]
    for a in np.arange(53)*math.tau/53:
        c,s=math.cos(a),math.sin(a)
        for z in (1.,8.,18.,25.):
            ca=ray(sealed,(CAPX,CAPY,z),(c,s,0.))
            assert ca is not None
            radius=ca[1]
            if z+SEAT<48.4:
                r=ray(sleeve,(12*c,12*s,z+SEAT),(-c,-s,0.))
                assert r
                seat.append(radius-math.hypot(r[0][0],r[0][1]))
            assert 9.21<radius<9.37
        r=ray(guide,(0,0,39.4),(c,s,0))
        assert r
        headroom.append(r[1]-float(np.hypot(q["06"][0][:,0],q["06"][0][:,1]).max()))
    assert min(seat)>.145 and max(seat)<.58 and min(headroom)>.245
    ceiling=ray(sealed,(CAPX,CAPY,12.),(0,0,1))
    assert ceiling and 44.85<ceiling[0][2]<45.02
    assert ray(sealed,(CAPX,CAPY,8.),(0,0,-1)) is None
    vbase=ray(base,(0.,0.,4.),(0,0,-1))
    assert vbase and 1.65<vbase[0][2]<1.77,vbase
    zopen=float(q["08"][0][:,2].max());zlow=zopen-TRAVEL
    assert 62.2<zopen<64.2 and 2.7<48.71-zlow<5.0,(zopen,zlow)
    dims=np.ptp(np.concatenate([v[0] for v in q.values()]),axis=0)
    assert 52.0<dims[0]<53.0 and 22.9<dims[1]<23.5 and 62.1<dims[2]<64.25,dims
    h=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,parts=len(objects),open_display_mm=dims.tolist(),
           virtual_rotary_poses=73,measured_follower_paths=len(clear),rotary_sweep_degrees=math.degrees(TURN),
           retained_solid_flank_samples=closed_rays,carrier_static_clearance_mm=min(headroom),
           cap_radial_clearance_mm=[min(seat),max(seat)],cap_internal_crown_z_mm=ceiling[0][2],
           travel_mm=TRAVEL,retracted_wax_slant_height_mm=zlow,
           note="Rigid geometry, no force/friction or formula claims; native and interchange files use extended pose with cap beside it.")
    raw=json.dumps(h,indent=2,allow_nan=False);j=out/f"audit-{mode}.json"
    if not j.exists():
        with j.open("x",encoding="utf8") as f:f.write(raw+"\n")
    print("H222 AUDIT PASS",raw,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view=="closed":
        for o in s.objects:
            k=o.name[:2]
            if k in ("01","04"):o.matrix_world=Matrix.Rotation(TURN,4,"Z")@o.matrix_world
            elif k in ("06","07","08"):o.matrix_world=Matrix.Translation((0,0,-TRAVEL*M))@o.matrix_world
            elif k in ("09","10"):o.matrix_world=Matrix.Translation((-CAPX*M,-CAPY*M,SEAT*M))@o.matrix_world
    elif view=="mechanism":
        for o in s.objects:
            if o.name[:2] in ("02","05"):
                o.matrix_world=Matrix.Translation((-.0236,.0014,-.01902))@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.25,location=(0.,0.,-.00007))
    bg=mat("STUDIO ONLY / very deep dusty green slate",(.023,.024,.020),.94,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links;f=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord")
    b=n.new("ShaderNodeBump");f.inputs["Scale"].default_value=2080.;b.inputs["Strength"].default_value=.14
    b.inputs["Distance"].default_value=.000090
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,pos,w,a,b,col in (
        ("Warm satin strip key",(-.106,-.104,.126),10.9,.062,.131,(1.,.935,.851)),
        ("Focused edge through the cap",(.074,.099,.112),8.8,.054,.113,(1.,.862,.828)),
        ("Restrained neutral front card",(.075,-.107,.075),5.1,.061,.104,(.894,.948,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=w
        d.size=a;d.size_y=b;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=pos
        aim(o,(.012,0,.032))
    wr=bpy.data.worlds.new("STUDIO ONLY / dark warm ambient")
    wr.use_nodes=True;s.world=wr
    b=wr.node_tree.nodes["Background"];b.inputs["Color"].default_value=(.467,.446,.441,1)
    b.inputs["Strength"].default_value=.12
    d=bpy.data.cameras.new("Asset record");o=bpy.data.objects.new("Asset record",d);s.collection.objects.link(o)
    d.type="ORTHO";d.clip_start=.0004;d.clip_end=5;s.camera=o
    if view=="hero":
        o.location=(.076,-.144,.103);aim(o,(.015,0,.029));d.ortho_scale=.097
    elif view=="closed":
        o.location=(.077,-.132,.115);aim(o,(0,0,.033));d.ortho_scale=.103
    elif view=="mechanism":
        o.location=(.055,-.161,.103);aim(o,(.004,0,.028));d.ortho_scale=.116
    else:
        o.location=(.086,-.138,.096);aim(o,(.005,0.,.040));d.ortho_scale=.074
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True
    s.cycles.denoiser="OPENIMAGEDENOISE";s.cycles.adaptive_threshold=.008
    s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.36
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H222 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","closed","mechanism"),nargs="?")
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
