"""H304 dedicated liquid dosing ball: flexible frosted cup and vented sage lid.

Run build r01 --project <root>; then render r01 --project <root> --view hero
(or vents, or side), --format blend|glb. Empty, closed mesh walls but a
genuinely open reservoir. No dose recommendation or appliance certification.
"""
import argparse
import json
from math import cos, sin, pi, sqrt
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from lookdev import orient, studio

ID="H304"
N=360
A=np.arange(N)*2*pi/N
# Millimetres, underside from centre to base contact, then convex outside to
# rolled mouth, then cavity back down to the floor. Separate snaps not claimed.
OUT=np.array([
 (1.,1.1),(10.,1.25),(16.,1.1),(19.3,.55),(20.3,.10),(21.1,0.),
 (22.3,0.),(23.1,.38),(23.9,1.05),(24.6,2.0),(25.5,3.9),
 (27.7,6.4),(30.1,10.2),(32.1,14.6),(33.65,19.8),(34.12,25.1),
 (33.7,30.7),(32.3,35.5),(30.35,39.2),(27.5,42.4),(25.6,44.4),
 (25.25,45.45),(25.1,45.85),(24.75,46.0),(24.05,46.0),(23.60,45.98),
 (23.30,45.55),(23.02,44.03),(22.85,43.7)
],dtype=float)
# Ordered up for exact radius interpolation and calibrated marks.
INNER=np.array([
 (1.,5.),(14.,5.),(19.5,5.02),(22.0,5.25),(23.7,6.17),(25.0,7.4),
 (26.5,9.8),(28.1,13.2),(29.45,16.9),(30.15,21.0),(30.4,25.7),
 (29.95,30.1),(28.6,34.4),(26.2,38.5),(23.85,41.5),(22.85,43.7)
],dtype=float)
CAP_R=np.array([.0078,.0084,.0118,.0178,.0193,.0200,.0208,.0215,.0222,.0228,.0234,.0245,.0254,.0261,.0264])
CAP_BOTTOM=np.array([.0492,.0484,.0481,.0471,.0472,.0465,.0438,.0435,.0435,.0438,.046,.046,.046,.0464,.0470])
CAP_TOP=np.array([.0522,.0526,.0526,.0521,.0519,.0518,.05155,.05135,.05110,.05095,.0507,.0501,.0494,.0488,.0483])
DIG={
 "3":("111","001","111","001","111"),
 "5":("111","100","111","001","111"),
 "0":("111","101","101","101","111"),
 "6":("111","100","111","101","111"),
}

def smooth(x):
    u=np.clip(x,0,1)
    return u*u*(3.-2.*u)

def interp(path, step=.24):
    t=np.r_[0.,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
    d=np.diff(path,axis=0)/np.diff(t)[:,None]
    sl=np.zeros_like(path)
    for i in range(1,len(path)-1):
        yes=d[i-1]*d[i]>0
        a,b=np.diff(t)[i-1:i+1]
        m0=2*b+a
        m1=b+2*a
        sl[i,yes]=(m0+m1)/(m0/d[i-1,yes]+m1/d[i,yes])
    pts=[]
    for i,h in enumerate(np.diff(t)):
        u=np.arange(max(2,int(np.ceil(h/step))))[:,None]/max(2,int(np.ceil(h/step)))
        pts.extend((2*u**3-3*u**2+1)*path[i]+(u**3-2*u*u+u)*h*sl[i]
                  +(-2*u**3+3*u*u)*path[i+1]+(u**3-u*u)*h*sl[i+1])
    return np.vstack((pts,path[-1]))

INROWS=interp(INNER)
ZCAL=np.linspace(5.,43.7,1936)
RCAL=np.interp(ZCAL,INROWS[:,1],INROWS[:,0])
VCAL=np.r_[0,np.cumsum((RCAL[1:]**2+RCAL[:-1]**2)*np.diff(ZCAL)*pi*.5/1000.)]
LABEL_Z=[float(np.interp(v,VCAL,ZCAL)) for v in (35,50,65)]
ZCAPACITY=float(VCAL[-1])

def is_print_mid(a,z):
    # A tiny kiln-free ink print permanently mapped onto the front curvature
    # by face material; no floating letters, random text, or exterior seams.
    # The ticks (left of their digits) have equal lengths and calibrated Z.
    a=(a+pi/2+pi)%(2*pi)-pi
    idx_band=int((a+.025)/.027)
    for n,val in enumerate(("35","50","65")):
        zl=LABEL_Z[n]
        if -.32<a<-.09 and abs(z-zl)<.27:
            return True
        zr=int((zl+1.0-z)/.48)
        if -0.025<=a<.163 and zl+1-5*.48<z<=zl+1 and 0<=zr<5:
            q=idx_band if idx_band<4 else idx_band-4
            digit=0 if idx_band<4 else 1
            if 0<=q<3 and DIG[val[digit]][zr][q]=="1":
                return True
    return False

def body_mesh():
    outer=interp(OUT)
    v=[]; colours=[]
    path=np.vstack((outer,INROWS[-2::-1]))
    for i,(r,z) in enumerate(path):
        # Mild moulded grip lobes fade out at the flange and foot.
        rr=r+.45*np.cos(6*A)*smooth((z-8.)/9.)*smooth((40.-z)/9.) if i<len(outer) else np.full_like(A,r)
        v.extend([(x,y,z*.001) for x,y in zip(rr*np.cos(A)*.001,rr*np.sin(A)*.001)])
    m=len(path)
    v += [(0,0,.0011),(0,0,.005)]
    f=[]
    for j in range(N):
        k=(j+1)%N
        f.append((m*N,k,j));colours.append(0)
    for i,((r,z),(r2,z2)) in enumerate(zip(path,path[1:])):
        for j in range(N):
            k=(j+1)%N
            f.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j))
            colours.append(1 if i<len(outer)-1 and is_print_mid((j+.5)*2*pi/N,.5*(z+z2)) else 0)
    for j in range(N):
        f.append((m*N+1,(m-1)*N+j,(m-1)*N+(j+1)%N));colours.append(0)
    return v,f,colours

def vent_open(j):
    # Six 26-degree arcuate openings through the return lid. Positions are
    # exact repeated angular divisions, with substantial uncut bridges.
    return 17 <= j%60 < 43

def cap_mesh():
    top={}; bottom={}; vv=[]; ff=[]; boundary={}
    for i,r in enumerate(CAP_R):
        wave=0.00027*cos(pi*(r-.0078)/(.0264-.0078))
        for j,a in enumerate(A):
            x=r*cos(a);y=r*sin(a)
            top[i,j]=len(vv)
            vv.append((x,y,CAP_TOP[i]+wave))
            bottom[i,j]=len(vv)
            vv.append((x,y,CAP_BOTTOM[i]))
    for i in range(len(CAP_R)-1):
        for j in range(N):
            if i==2 and vent_open(j):
                continue
            k=(j+1)%N
            ring=((i,j),(i+1,j),(i+1,k),(i,k))
            ff.extend((tuple(top[p] for p in ring),tuple(bottom[p] for p in ring[::-1])))
            for a,b in zip(ring,ring[1:]+ring[:1]):
                key=tuple(sorted((a,b)))
                if key in boundary: del boundary[key]
                else: boundary[key]=(a,b)
    for a,b in boundary.values():
        ff.append((top[b],top[a],bottom[a],bottom[b]))
    used=sorted({i for face in ff for i in face})
    mp={old:new for new,old in enumerate(used)}
    return [vv[i] for i in used],[tuple(mp[i] for i in f) for f in ff]

def make(name,v,f,mats,inds=None):
    me=bpy.data.meshes.new(name)
    me.from_pydata(v,[],f)
    me.update()
    for m in mats:
        me.materials.append(m)
    uv=me.uv_layers.new(name="Cylindrical wall and polar end mapping")
    for poly in me.polygons:
        poly.use_smooth=True
        if inds is not None:
            poly.material_index=inds[poly.index]
        xyz=[me.vertices[me.loops[x].vertex_index].co for x in poly.loop_indices]
        side=abs(poly.normal.z)<.66
        angles=[np.arctan2(p.y,p.x)/(2*pi)%1. for p in xyz]
        crossing=max(angles)-min(angles)>.5
        for i,li in enumerate(poly.loop_indices):
            x,y,z=xyz[i]
            if side:
                a=angles[i]+(1 if crossing and angles[i]<.5 else 0)
                p=(a, .58*z/.055)
            else:
                p=(.5+x/.085, .76+y/.16)
            uv.data[li].uv=p
    ob=bpy.data.objects.new(name,me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def mat(name,tint,roughness,transmission=0.,ior=1.46):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*tint,1.)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=roughness
    p.inputs["IOR"].default_value=ior
    p.inputs["Transmission Weight"].default_value=transmission
    return m

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    (out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    v,f,ix=body_mesh()
    b=make("H304 frost TPU reservoir",v,f,[
        mat("Frosted translucent TPU",(0.65,0.72,0.64),.31,.65,1.46),
        mat("Muted slate ink graduations",(0.091,0.114,0.098),.52)],ix)
    v,f=cap_mesh()
    c=make("H304 six-channel sage dispenser lid",v,f,[
        mat("Muted willow TPU lip",(0.292,0.386,0.315),.37)])
    c["function"]="Six true tumble-out / air-return ports and central refill aperture."
    b["nominal_Dose_ml"]="35, 50, 65. Read from geometric scale, not detergent advice."
    b["references"]=("Sonett 150 ml official product photo for flexible material and marks; "
                     "Persil/P&G official in-drum photos and documentation for compact dosing function.")
    for o in (b,c): o.select_set(True)
    bpy.context.view_layer.objects.active=b
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        d=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(d,indent=2)+"\n",encoding="utf-8")
        print("H304 "+fmt+" "+json.dumps(d),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    obs=[o for o in sc.objects if o.type=="MESH"]
    if len(obs)!=2 or not any("reservoir" in o.name for o in obs):
        raise ValueError("expected reservoir and perforated lid only")
    return sc,next(o for o in obs if "reservoir" in o.name),next(o for o in obs if "lid" in o.name)

def glb_pbr(out):
    path=out/(ID+".glb")
    with path.open("rb") as st:
        magic,ver,total,jlen,kind=struct.unpack("<4sIIII",st.read(20))
        if magic!=b"glTF" or ver!=2 or total!=path.stat().st_size or kind!=0x4E4F534A:
            raise ValueError("bad GLB")
        data=json.loads(st.read(jlen))
    byname={m["name"]:m for m in data["materials"]}
    if not {"Frosted translucent TPU","Muted slate ink graduations","Muted willow TPU lip"}<=set(byname):
        raise ValueError("portable materials missing")
    ext=byname["Frosted translucent TPU"]["extensions"]
    rough=byname["Frosted translucent TPU"]["pbrMetallicRoughness"]["roughnessFactor"]
    tr=ext["KHR_materials_transmission"]["transmissionFactor"]
    ior=ext["KHR_materials_ior"]["ior"]
    if abs(tr-.65)>.0001 or abs(ior-1.46)>.0001 or abs(rough-.31)>.0001:
        raise ValueError("portable frost transmission, optical index or roughness drift")
    return {"transmission":tr,"ior":ior,"roughness":rough}

def audit(out,fmt):
    sc,b,c=load(out,fmt)
    bv={}; shapes={}
    bpy.context.view_layer.update()
    for ob in (b,c):
        bm=bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if any(not e.is_manifold for e in bm.edges) or any(f.calc_area()<=1e-14 for f in bm.faces) or bm.calc_volume(signed=True)<=0:
            raise ValueError(f"non-closed part or degenerate face {ob.name}")
        if not ob.data.uv_layers.active:
            raise ValueError("missing UV")
        shapes[ob.name]=(len(bm.verts),len(bm.faces))
        bm.free()
        bv[ob.name]=BVHTree.FromPolygons([ob.matrix_world@v.co for v in ob.data.vertices],
                                       [tuple(p.vertices) for p in ob.data.polygons])
    bvh,cvh=bv[b.name],bv[c.name]
    vrays=0
    for a in np.arange(6)*2*pi/6+pi/6:
        # Real slots, do not just inspect material alpha or a hole count.
        for da in (-.11,0,.11):
            for r in (.013,.015,.017):
                x,y=r*cos(a+da),r*sin(a+da)
                if cvh.ray_cast((x,y,.060),(0,0,-1))[0] is not None:
                    raise ValueError("slot obstructed")
                if bvh.ray_cast((x,y,.060),(0,0,-1))[0] is None:
                    raise ValueError("slot without reservoir below")
                vrays+=1
    for a in np.arange(6)*2*pi/6:
        if cvh.ray_cast((.015*cos(a),.015*sin(a),.060),(0,0,-1))[0] is None:
            raise ValueError("bridge is absent")
    if cvh.ray_cast((0.,0.,.060),(0,0,-1))[0] is not None:
        raise ValueError("fill mouth closed")
    def volume(zend):
        zz=np.linspace(.0052,zend,250)
        ar=[]
        for z in zz:
            radii=[]
            for a in np.arange(16)*2*pi/16:
                hit=bvh.ray_cast((0,0,z),(cos(a),sin(a),0))[0]
                if hit is None:
                    raise ValueError("reservoir side open")
                radii.append(hit.length**2-hit.z**2)
            ar.append(pi*sum(radii)/len(radii))
        return float(sum((b+a)*dz/2 for a,b,dz in zip(ar,ar[1:],np.diff(zz)))*1e6)
    actual=[volume(z*.001) for z in LABEL_Z]
    if any(abs(x-y)>.65 for x,y in zip(actual,(35,50,65))):
        raise ValueError(f"graduations outside geometric tolerance: {actual}")
    seat=[]
    for a in np.arange(20)*2*pi/20:
        x,y=.02445*cos(a),.02445*sin(a)
        btop=bvh.ray_cast((x,y,.060),(0,0,-1))[0]
        cbot=cvh.ray_cast((x,y,.040),(0,0,1))[0]
        if btop is None or cbot is None:
            raise ValueError("lid seat unstably open")
        seat.append(abs(btop.z-cbot.z))
    if max(seat)>.00010:
        raise ValueError(f"lid does not contact mouth: {max(seat)}")
    pbr=glb_pbr(out) if fmt=="glb" else {"transmission":.65,"ior":1.46,"roughness":.31}
    return dict(format=fmt,meshes=shapes,vent_rays=vrays,open_mouth_mm=15.6,
                calibrated_ml=[round(x,2) for x in actual],
                calibration_height_mm=[round(x,3) for x in LABEL_Z],
                cavity_to_lip_ml=round(ZCAPACITY,2),maximum_lid_seat_gap_mm=round(max(seat)*1e3,4),
                optics=pbr,verified_use="geometry only; capacity not a label dose recommendation")

def render(out,fmt,view,px,spp):
    dest=out/f"{fmt}-{view}-{px}.png"
    if dest.exists():
        raise FileExistsError(dest)
    sc,b,c=load(out,fmt)
    cam=studio(sc)
    # Close scene lighting keeps gradients broad enough to read frosted walls.
    for light in [o for o in sc.objects if o.type=="LIGHT"]:
        light.location*=.23
        light.data.size*=.24
        light.data.size_y*=.24
        light.data.energy*=.054
        orient(light,(0,0,.026))
    opts=dict(hero=((.113,-.159,.126),(0,0,.025),.104),
              vents=((.036,-.060,.160),(0,0,.043),.076),
              side=((.010,-.165,.068),(0,0,.023),.092))
    pos,pivot,scale=opts[view]
    cam.location=pos
    orient(cam,pivot)
    cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x,sc.render.resolution_y=px,int(px*.8)
    sc.cycles.samples=spp
    sc.cycles.transmission_bounces=5
    sc.cycles.max_bounces=8
    sc.render.filepath=str(dest)
    bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","vents","side"),default="hero")
    ap.add_argument("--size",type=int,default=1280)
    ap.add_argument("--samples",type=int,default=64)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):
        raise ValueError("expected exclusive rNN")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file() or not (project/"assets"/"Studio").is_dir():
        raise ValueError("pass the actual house-building project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.action=="build": build(out)
    elif a.action=="audit": print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:
            raise ValueError("unsupported render size or sample count")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
