"""H224 Terrace: compact six-pan eyeshadow palette with a true slide-on clear cover.
Layout references, not brand assets or copies: Natasha Denona Mini Dream / Viseart singles.
https://natashadenona.com/products/my-mini-dream-eyeshadow-palette
https://viseartparis.com/collections/all-products/products/single-shadows-mattes
A removable multi-colour eye palette with no mirror, distinct from a single-powder compact.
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
ASSET="H224";STEM="h224-terrace-six-pan-eyeshadow";M=.001
SLIDE=40.0
XE=(-58.2,-18.75,18.75,58.2)
YE=(-31.6,0.,31.6)
SHADE=("Biscuit","Chai shimmer","Clay","Rose taupe","Warm bronze","Cacao")
N=96

def vol(v,f):
    ans=0.
    for n in sorted(set(map(len,f))):
        a=np.array([i for i in f if len(i)==n])
        for j in range(1,n-1):
            ans+=np.einsum("ij,ij->",v[a[:,0]],np.cross(v[a[:,j]],v[a[:,j+1]]))
    return float(ans/6.)

def data(v,f):
    a=np.asarray(v,float);b=list(map(tuple,f))
    if vol(a,b)<0:b=[p[::-1] for p in b]
    return a,b

def join(parts):
    v=[];f=[];ids={}
    for a,b in parts:
        t=[]
        for x in a:
            k=tuple(np.round(x,7))
            if k not in ids:ids[k]=len(v);v.append(x)
            t.append(ids[k])
        f.extend(tuple(t[j] for j in p) for p in b)
    return data(v,f)

def xyz(*a):return np.stack(np.broadcast_arrays(*a),axis=-1)

def center(i):
    return ((XE[i%3]+XE[i%3+1])*.5,(YE[i//3]+YE[i//3+1])*.5)

def rr(t,hx,hy,r):
    x=np.abs(np.cos(t));y=np.abs(np.sin(t))
    e=np.minimum(hx/np.maximum(x,1e-10),hy/np.maximum(y,1e-10))
    g=(e*x>hx-r+1.e-9)&(e*y>hy-r+1.e-9)
    b=x*(hx-r)+y*(hy-r)
    h=b+np.sqrt(np.maximum(0.,r*r-(hx-r)**2-(hy-r)**2+b*b))
    return np.where(g,h,e)

def contour(t,c,hx,hy,r,z):
    R=rr(t,hx,hy,r)
    return xyz(c[0]+R*np.cos(t),c[1]+R*np.sin(t),z+np.zeros_like(t))

def ringed(V,ring=False):
    v=np.concatenate(V);n=len(V[0]);f=[]
    for i in range(len(V) if ring else len(V)-1):
        k=(i+1)%len(V)
        for j in range(n):
            l=(j+1)%n
            f.append((i*n+j,i*n+l,k*n+l,k*n+j))
    if not ring:
        f.extend((tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))))
    return data(v,f)

def tray():
    t=np.arange(N)*math.tau/N+math.pi/4.
    d=np.maximum(np.abs(np.cos(t)),np.abs(np.sin(t)))
    u=np.cos(t)/d;v=np.sin(t)/d
    parts=[]
    for i in range(6):
        X,Y=center(i);x=X+(XE[i%3+1]-XE[i%3])*.5*u;y=Y+(YE[i//3+1]-YE[i//3])*.5*v
        def outer(z,taper):
            q=np.clip((abs(x)-53.4)/4.80,0.,1.)**4*np.clip((abs(y)-27.3)/4.30,0.,1.)**4
            xx=x-(q*2.61+taper*np.clip((abs(x)-57.28)/.92,0.,1.))*np.sign(x)
            yy=y-(q*2.29+taper*np.clip((abs(y)-30.54)/1.06,0.,1.))*np.sign(y)
            return xyz(xx,yy,z+np.zeros_like(xx))
        # The well floor is real; only the front perimeter gets a thumb relief.
        slot=[(15.67,12.16,3.18,10.24),(15.43,11.88,3.,10.05),(15.18,11.63,2.80,9.69),
              (15.16,11.61,2.77,4.22),(15.00,11.45,2.75,3.81),(14.81,11.24,2.64,3.55)]
        L=[outer(10.24,.72)]
        for j,(a,b,r,z) in enumerate(slot):
            con=contour(t,(X,Y),a,b,r,z)
            if j<3:con[:,2]-=(.54 if j==0 else .35 if j==1 else .085)*np.maximum(0.,-np.sin(t))**14
            L.append(con)
        L.append(np.array([[X,Y,3.55]]))
        B=outer(1.44,.63)
        V=np.concatenate(L+[B,np.array([[X,Y,1.44]])]);f=[]
        for j in range(len(L)-2):
            for a in range(N):
                b=(a+1)%N;f.append((j*N+a,j*N+b,(j+1)*N+b,(j+1)*N+a))
        n=(len(L)-1)*N
        f.extend(((n-N+k,n-N+(k+1)%N,n) for k in range(N)))
        f.extend(((n+1+k,n+1+N,n+1+(k+1)%N) for k in range(N)))
        parts.append((V,f))
        for j in range(N):
            k=(j+1)%N
            if not any(abs(p[j]-side)<1e-6 and abs(p[k]-side)<1e-6
                       for p,side in ((x,-58.2),(x,58.2),(y,-31.6),(y,31.6))):
                continue
            w=[outer(z,tap)[[j,k]] for z,tap in ((10.24,.72),(10.11,.27),(9.85,0),(2.12,0),(1.71,.20),(1.44,.63))]
            parts.append((np.concatenate(w),[(2*n+1,2*n,2*n+2,2*n+3) for n in range(len(w)-1)]))
    return join(parts)

def pans(i):
    c=center(i);t=np.arange(N)*math.tau/N
    P=((14.30,10.74,2.15,3.61),(14.58,11.03,2.32,3.68),(14.77,11.20,2.48,3.88),
       (14.83,11.25,2.51,4.42),(14.83,11.25,2.51,8.45),(14.71,11.14,2.49,8.73),
       (14.43,10.84,2.39,8.80),(14.18,10.60,2.27,8.60),(14.17,10.58,2.23,4.72),
       (13.94,10.37,2.17,4.49),(13.72,10.14,2.06,4.43))
    return ringed([contour(t,c,*v) for v in P])

def powders(i):
    c=center(i);t=np.arange(120)*math.tau/120
    P=((13.71,10.13,2.03,4.409),(13.84,10.27,2.08,4.51),(14.11,10.49,2.17,4.86),
       (14.11,10.52,2.19,7.65),(13.99,10.39,2.14,8.13),(13.79,10.12,2.13,8.29))
    L=[contour(t,c,*z) for z in P]
    for r in np.linspace(.989,.019,59):
        Q=contour(t,c,13.79*r,10.12*r,2.12*r,8.32+.106*(1.-r**2))
        a=(Q[:,0]-c[0]);b=(Q[:,1]-c[1])
        # Quiet powder-stamp emboss, coherent across shades but subtly varied.
        P0=.118*(.5+.5*np.sin(1.64*(.63*a+.86*b)+.16*i))**8
        P1=.054*(.5+.5*np.cos(2.12*(-.51*a+.87*b)+.11*i))**10
        Q[:,2]-=(P0+P1)*np.minimum(1.,6.*(1.-r))
        L.append(Q)
    return ringed(L)

def rail(s):
    yz=np.array(((30.80,7.43),(34.64,7.43),(35.01,7.56),(35.25,7.89),(35.35,8.20),
                 (35.35,13.23),(35.26,13.55),(34.91,13.89),(34.51,14.06),
                 (31.21,14.06),(30.89,13.92),(30.89,13.35),(33.47,13.35),
                 (33.66,13.23),(33.75,13.12),(33.75,11.29),(33.63,11.13),
                 (33.46,11.12),(30.89,11.12),(30.84,10.90),(30.80,10.65)))
    w=[]
    for x,b in ((-57.99,.90),(-57.51,.98),(-56.92,1.),(57.70,1.),(58.25,.98),(58.64,.86)):
        y=33.55+(yz[:,0]-33.55)*b
        z=10.97+(yz[:,1]-10.97)*(.95+.05*b)
        w.append(xyz(np.full(len(z),x),s*y,z))
    return ringed(w)

def block(cx,cy,p):
    a=np.arange(64)*math.tau/64
    return ringed([contour(a,(cx,cy),*q) for q in p])

def stop():
    return block(-60.05,0.,((2.65,29.78,1.32,2.08),(2.90,30.22,1.4,2.21),(3.00,30.73,1.56,2.65),
                            (3.00,30.81,1.56,9.90),(2.20,30.81,1.51,10.57),(1.80,30.81,1.48,11.22),
                            (1.80,30.80,1.47,12.71),(1.75,30.76,1.46,13.16),(1.52,30.50,1.36,13.38)))

def frame():
    t=np.arange(144)*math.tau/144;c=(SLIDE,0)
    p=((57.36,32.48,4.10,11.53),(57.63,32.86,4.19,11.61),(57.76,33.08,4.30,11.83),
       (57.76,33.08,4.30,12.81),(57.64,32.98,4.22,13.02),(57.40,32.74,4.08,13.08),
       (54.76,30.17,3.31,13.08),(54.42,29.89,3.21,13.01),(54.34,29.84,3.16,12.76),
       (54.34,29.84,3.16,11.78),(54.60,30.08,3.33,11.54))
    return ringed([contour(t,c,*j) for j in p],True)

def glass():
    return block(SLIDE,0.,((54.31,29.81,3.14,11.79),(54.51,30.03,3.28,11.86),
                          (54.55,30.08,3.34,12.04),(54.55,30.08,3.34,12.67),
                          (54.48,29.99,3.25,12.88),(54.32,29.82,3.18,12.97)))

def design():
    a=[("01 / Toasted-clay tray with six real wells","clay",tray()),
       ("02 / Captive C-guide left","rail",rail(-1)),
       ("02 / Captive C-guide right","rail",rail(1)),
       ("03 / Closed-position end stop","clay",stop()),
       ("04 / Rounded bronze sliding window frame","trim",frame()),
       ("05 / Clear non-mirrored lid glazing","glass",glass())]
    for i in range(6):
        a.append((f"06 / Refillable pressed-shadow pan {i+1:02d}","pan",pans(i)))
        a.append((f"07 / {i+1:02d} {SHADE[i]} pressed colour",f"shade{i}",powders(i)))
    return a

MATS={
    "clay":("01 Toasted-clay satin body",(.277,.126,.080),.57,.0),
    "rail":("02 Satin umber-bronze guides",(.221,.114,.065),.40,.55),
    "trim":("03 Walnut-bronze travel frame",(.267,.146,.091),.34,.54),
    "glass":("04 Clear protective window",(.913,.957,.930),.068,.0),
    "pan":("05 Pale tin pan",(.418,.375,.299),.36,.72),
    "shade0":("06 Biscuit matte",(.657,.477,.349),.88,.0),
    "shade1":("07 Chai satin",(.589,.335,.160),.35,.43),
    "shade2":("08 Baked clay matte",(.401,.126,.084),.83,.0),
    "shade3":("09 Rose taupe matte",(.348,.185,.171),.78,.0),
    "shade4":("10 Warm bronze shimmer",(.427,.205,.086),.33,.52),
    "shade5":("11 Cacao deep matte",(.131,.058,.047),.84,.0),
}

def material(name,base,r,metal):
    m=bpy.data.materials.new(name);m.diffuse_color=(*base,1.);m.use_nodes=True
    n=m.node_tree.nodes;l=m.node_tree.links;p=n["Principled BSDF"]
    p.inputs["Base Color"].default_value=(*base,1.);p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=metal
    if name.startswith("04 "):
        p.inputs["IOR"].default_value=1.456
        p.inputs["Transmission Weight"].default_value=.968
    if name[:2] in {"01","06","07","08","09","10","11"}:
        glasslike=name[:2] in {"07","10"}
        b=n.new("ShaderNodeBump");f=n.new("ShaderNodeTexNoise");c=n.new("ShaderNodeTexCoord")
        f.inputs["Scale"].default_value=3950. if glasslike else 3370.
        f.inputs["Detail"].default_value=2.4
        b.inputs["Strength"].default_value=.35 if glasslike else .16
        b.inputs["Distance"].default_value=.000091
        l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
        l.new(b.outputs["Normal"],p.inputs["Normal"])
    return m

def obj(n,g,m):
    v,f=g
    a=bpy.data.meshes.new(n);a.from_pydata((v*M).tolist(),[],f);a.update();a.materials.append(m)
    uv=a.uv_layers.new(name="Portable UV")
    x=v[:,0]-(SLIDE if n.startswith(("04","05")) else 0.)
    for p in a.polygons:
        p.use_smooth=True
        for i in p.loop_indices:
            j=a.loops[i].vertex_index
            uv.data[i].uv=(float((x[j]+64.)/128.),float((v[j,1]+36.)/72.))
    o=bpy.data.objects.new(n,a);bpy.context.scene.collection.objects.link(o)
    return o

def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    s.unit_settings.system="METRIC";return s

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True)
    if not (out.parent/".gitignore").exists():
        try:
            with (out.parent/".gitignore").open("x",encoding="ascii") as f:f.write("*\n")
        except FileExistsError:pass
    out.mkdir(exist_ok=False);s=empty()
    s["asset_id"]=ASSET;s["pose"]="Guide-constrained partial opening of 40 mm. Lid may slide fully off from its travel end."
    mats={k:material(*v) for k,v in MATS.items()}
    for n,k,g in design():obj(n,g,mats[k])
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(STEM+".blend")),check_existing=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(STEM+".glb")),export_format="GLB",
                             export_apply=True,export_yup=True,export_cameras=False,export_lights=False)
    print("H224 BUILD COMPLETE",out,flush=True)

def load(out,mode):
    if mode=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(STEM+".blend")),load_ui=False)
    else:
        empty();bpy.ops.import_scene.gltf(filepath=str(out/(STEM+".glb")))
    return bpy.context.scene

def boundaries(v,f):
    ix=[];lut={}
    for p in v:
        k=tuple(np.round(p,4))
        if k not in lut:lut[k]=len(lut)
        ix.append(lut[k])
    e=Counter()
    for row in f:
        a=[ix[j] for j in row]
        for i,j in zip(a,a[1:]+a[:1]):e[tuple(sorted((i,j)))]+=1
    return sum(t!=2 for t in e.values())

def audit(out,mode):
    s=load(out,mode);a=[o for o in s.objects if o.type=="MESH"]
    assert len(s.objects)==len(a)==18
    q={}
    for o in a:
        v=np.array([tuple(o.matrix_world@e.co) for e in o.data.vertices])/M
        f=[tuple(p.vertices) for p in o.data.polygons]
        assert np.isfinite(v).all() and len(o.data.uv_layers) and len(o.data.materials)
        b=boundaries(v,f);w=vol(v,f)
        assert b==0 and w>0,(o.name,b,w)
        q[o.name]=(v,BVHTree.FromPolygons(v.tolist(),f,all_triangles=False))
    def get(prefix):
        v=[v for k,v in q.items() if k.startswith(prefix)]
        assert len(v)==1,(prefix,len(v))
        return v[0]
    def ray(o,p,d):
        v,_,_,dist=o[1].ray_cast(p,d,200.)
        return None if v is None else (tuple(float(t) for t in v),float(dist))
    case=get("01 /");frame=get("04 /");glass=get("05 /");stop=get("03 /")
    rails=[get("02 / Captive C-guide left"),get("02 / Captive C-guide right")]
    cap=np.concatenate((frame[0],glass[0]))
    lo_z=float(cap[:,2].min());hi_z=float(cap[:,2].max());max_y=float(np.abs(cap[:,1]).max())
    wear=[]
    for x in (-55,-46,-28,-13,0,15,32,49,55,57):
        for side,o in zip((-1,1),rails):
            at=(x,side*32.5,12.14)
            bottom=ray(o,at,(0,0,-1));top=ray(o,at,(0,0,1));wall=ray(o,at,(0,side,0))
            assert bottom and top and wall
            wear.append((lo_z-bottom[0][2],top[0][2]-hi_z,abs(wall[0][1])-max_y))
    gap=np.array(wear).min(axis=0)
    assert gap[0]>.36 and gap[1]>.235 and gap[2]>.60,gap
    stop_at=ray(stop,(-55.,0.,12.04),(-1,0,0))
    assert stop_at
    closedx=float(cap[:,0].min()-SLIDE)
    assert .37<closedx-stop_at[0][0]<.70,(closedx,stop_at)
    travel=[]
    for x in np.linspace(0.,SLIDE,81):
        v=cap.copy();v[:,0]+=x-SLIDE
        low,high=float(v[:,0].min()),float(v[:,0].max())
        assert low-stop_at[0][0]>.37
        travel.append(min(high,57.70)-max(low,-56.92))
    assert min(travel)>74.
    depths=[];fit=[];min_cover=500.
    for i in range(6):
        x,y=center(i);pan=get(f"06 / Refillable pressed-shadow pan {i+1:02d}")
        shadow=get(f"07 / {i+1:02d}")
        floor=ray(case,(x,y,12.),(0,0,-1));pig=ray(shadow,(x,y,14),(0,0,-1))
        assert floor and pig and abs(floor[0][2]-3.55)<.025 and 8.30<pig[0][2]<8.47
        assert .04<float(pan[0][:,2].min())-floor[0][2]<.075
        depths.append(float(pig[0][2]-floor[0][2]))
        min_cover=min(min_cover,float(lo_z-pig[0][2]))
        for t in np.arange(53)*math.tau/53:
            c,h=math.cos(t),math.sin(t);r=float(rr(t,14.83,11.25,2.51))+.17
            hole=ray(case,(x,y,6.3),(c,h,0.))
            shell=ray(pan,(x+r*c,y+r*h,6.3),(-c,-h,0.))
            assert hole and shell,(i,t)
            clearance=hole[1]-math.hypot(shell[0][0]-x,shell[0][1]-y)
            assert .30<clearance<.63,(i,t,clearance)
            fit.append(clearance)
    assert min_cover>3.06
    dims=np.ptp(np.concatenate([v[0] for v in q.values()]),axis=0)
    assert 159.5<dims[0]<161.0 and 70.6<dims[1]<70.8 and 12.55<dims[2]<12.85,dims
    r=dict(asset=ASSET,mode=mode,app=bpy.app.version_string,open_display_mm=dims.tolist(),meshes=len(a),
           real_wells=6,slide_check_poses=len(travel),travel_mm=SLIDE,minimum_engagement_mm=min(travel),
           guide_radial_and_vertical_mm=gap.tolist(),measured_shadow_pan_clearance_mm=[min(fit),max(fit)],
           measured_shadow_fill_depth_mm=depths,minimum_cover_clearance_above_pigment_mm=min_cover,
           note="One six-colour eye palette, removable cover and six individual pans; no mirror, powder puff or cosmetic efficacy claim.")
    val=json.dumps(r,indent=2,allow_nan=False);f=out/f"audit-{mode}.json"
    if not f.exists():
        with f.open("x",encoding="utf8") as p:p.write(val+"\n")
    print("H224 AUDIT PASS",val,flush=True)

def aim(o,t):
    o.rotation_euler=(Vector(t)-o.location).to_track_quat("-Z","Y").to_euler()

def render(out,mode,view,size,samples):
    dst=out/f"{mode}-{view}-{size}.png"
    if dst.exists():raise FileExistsError(dst)
    s=load(out,mode)
    if view!="hero":
        parts=[o for o in s.objects if o.name[:2] in ("04","05")]
        assert len(parts)==2
        offset=(-SLIDE*M,0.,0.) if view=="closed" else (.084,.024,-.01002)
        for o in parts:o.matrix_world=Matrix.Translation(offset)@o.matrix_world
    bpy.ops.mesh.primitive_plane_add(size=2.,location=(0,0,.00138))
    bg=material("Studio only / black umber satin stone",(.022,.015,.014),.94,0.)
    n=bg.node_tree.nodes;l=bg.node_tree.links
    c=n.new("ShaderNodeTexCoord");f=n.new("ShaderNodeTexNoise");b=n.new("ShaderNodeBump")
    f.inputs["Scale"].default_value=1960.;b.inputs["Strength"].default_value=.15;b.inputs["Distance"].default_value=.00009
    l.new(c.outputs["Object"],f.inputs["Vector"]);l.new(f.outputs["Fac"],b.inputs["Height"])
    l.new(b.outputs["Normal"],n["Principled BSDF"].inputs["Normal"])
    bpy.context.object.data.materials.append(bg)
    for name,xyz,p,a,b,col in (
        ("Raking light over the warm powders",(-.128,-.140,.161),17,.079,.163,(1.,.927,.845)),
        ("Restrained amber cover rim",(.095,.134,.157),10,.149,.057,(1.,.902,.825)),
        ("Low neutral front card",(.098,-.133,.097),4.9,.101,.087,(.900,.947,1.)),
    ):
        d=bpy.data.lights.new(name,"AREA");d.shape="RECTANGLE";d.energy=p;d.size=a;d.size_y=b;d.color=col
        o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=xyz;aim(o,(.003,0.,.009))
    w=bpy.data.worlds.new("Studio only / low warm background")
    w.use_nodes=True;s.world=w;b=w.node_tree.nodes["Background"]
    b.inputs["Color"].default_value=(.450,.429,.454,1);b.inputs["Strength"].default_value=.105
    d=bpy.data.cameras.new("Satin shade record");o=bpy.data.objects.new("Satin shade record",d);s.collection.objects.link(o)
    s.camera=o;d.type="ORTHO";d.clip_start=.0004;d.clip_end=4.
    if view=="hero":
        o.location=(.092,-.134,.226);aim(o,(.016,0,.008));d.ortho_scale=.186
    elif view=="closed":
        o.location=(.081,-.126,.201);aim(o,(0,.0,.008));d.ortho_scale=.146
    else:
        o.location=(.047,-.108,.227);aim(o,(.0,.002,.008));d.ortho_scale=.140
    s.render.engine="CYCLES"
    pref=bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type="OPTIX";pref.refresh_devices()
    for x in pref.devices:x.use=x.type=="OPTIX" and "RTX" in x.name
    assert any(x.use for x in pref.devices)
    s.cycles.device="GPU";s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.denoiser="OPENIMAGEDENOISE"
    s.cycles.adaptive_threshold=.008;s.view_settings.view_transform="AgX";s.view_settings.exposure=-1.32
    s.render.resolution_x=size;s.render.resolution_y=3*size//4;s.render.resolution_percentage=100
    s.render.image_settings.file_format="PNG";s.render.image_settings.color_mode="RGB"
    s.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
    print("H224 RENDER COMPLETE",dst,flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("task",choices=("build","audit","render"))
    p.add_argument("mode",choices=("blend","glb"),nargs="?")
    p.add_argument("view",choices=("hero","detail","closed"),nargs="?")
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
