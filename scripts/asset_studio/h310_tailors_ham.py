"""H310 double-face tailor's ham for curved darts and seam pressing.

-- build r01 --project <local project>; -- render r01 --project <root>
--view hero|reverse|seam|use [--format blend|glb]. No manufacturing, heat,
stuffing recipe or pressing-performance claims are part of this model.
"""
import argparse
import json
from math import cos,pi,sin
from pathlib import Path
import re
import struct
import sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H310"
M={}
N=192
Z_PLANE=.0435

def pbr(key,name,color,rough):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1)
    m.use_nodes=True
    bs=m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=m.diffuse_color
    bs.inputs["Roughness"].default_value=rough
    bs.inputs["Sheen Weight"].default_value=.22
    bs.inputs["Specular IOR Level"].default_value=.27
    M[key]=m
    return bs

def maps(out):
    pbr("cotton","H310 ecru cotton twill",(.601,.486,.336),.81)
    pbr("wool","H310 fog-sage windowpane wool",(.288,.353,.275),.85)
    pbr("welt","H310 warm tan seam binding",(.409,.274,.164),.74)
    pbr("stitch","H310 fine sand blind closure thread",(.705,.548,.342),.82)
    tex=out/"textures";tex.mkdir()
    x=np.arange(2048,dtype=np.float32)[None,:]/2048
    y=np.arange(2048,dtype=np.float32)[:,None]/2048
    for face in ("cotton","wool"):
        if face=="cotton":
            u=435*x+.10*np.sin(11*y+8*x);v=591*y+.075*np.cos(15*x+5*y)
            weave=(np.floor(u)+2*np.floor(v))%5<2
            fibers=np.where(weave,.76*np.sin(pi*u)**2+.24*np.sin(pi*v)**2,
                            .28*np.sin(pi*u)**2+.72*np.sin(pi*v)**2)
            drift=.011*np.sin(2*pi*(8*x+2*y))-.010*np.cos(2*pi*(3*x-11*y))
            color=np.array([.605,.486,.326],dtype=np.float32)[None,None,:]+(drift+.068*(fibers-.5))[:,:,None]
            rough=.79+.08*(fibers-.5)+.10*drift
        else:
            u=321*x+.13*np.sin(17*y+5*x);v=426*y+.12*np.cos(18*x+7*y)
            skew=(np.floor(u)+np.floor(v))%3<1
            fibers=np.where(skew,.68*np.sin(pi*u)**2+.32*np.sin(pi*v)**2,
                            .38*np.sin(pi*u)**2+.62*np.sin(pi*v)**2)
            sx=np.maximum(0,1-abs(np.sin(2*pi*6*x+.06*np.sin(14*y)))*13)**.68
            sy=np.maximum(0,1-abs(np.sin(2*pi*8*y+.042*np.sin(18*x)))*13)**.68
            weave=.058*(fibers-.5)+.005*np.sin(2*pi*(13*x+9*y))+.005*np.cos(2*pi*(11*y-12*x))
            color=np.array([.339,.396,.300],dtype=np.float32)[None,None,:]+weave[:,:,None]
            color=color-.080*sx[:,:,None]+np.array([.023,-.021,-.031],dtype=np.float32)[None,None,:]*sy[:,:,None]
            rough=.84+.062*(fibers-.5)
        dy=.75*(np.roll(fibers,1,0)-np.roll(fibers,-1,0))
        dx=.75*(np.roll(fibers,1,1)-np.roll(fibers,-1,1))
        Nm=np.stack([dx,dy,np.ones_like(dx)],axis=2)
        Nm=.5+.5*Nm/np.linalg.norm(Nm,axis=2,keepdims=True)
        nt=M[face].node_tree;p=nt.nodes["Principled BSDF"]
        for label,arr,cs,socket in [
            ("color",np.clip(color,0,1),"sRGB","Base Color"),
            ("roughness",np.clip(rough,0,1),"Non-Color","Roughness"),
            ("normal",Nm,"Non-Color","Normal"),
        ]:
            node=nt.nodes.new("ShaderNodeTexImage")
            node.image=image_from_values(f"H310 {face} {label}",arr,tex/f"H310_{face}_{label}.png",cs)
            if socket=="Normal":
                normal=nt.nodes.new("ShaderNodeNormalMap");normal.inputs["Strength"].default_value=.51
                nt.links.new(node.outputs["Color"],normal.inputs["Color"]);nt.links.new(normal.outputs["Normal"],p.inputs["Normal"])
            else:
                nt.links.new(node.outputs["Color"],p.inputs[socket])

def sense(n):
    return np.sign(n)*abs(n)

def form(lat,a):
    low=sin(lat)
    c=cos(lat)**.88
    sx,sy=cos(a),sin(a)
    x=.0668*sense(sx)*c*(1.+.185*sy*c+.034*cos(2*a)*c)
    y=.1009*sy*c*(1.+.028*sy*c)-.0038*(.5+.5*low)*low
    # Sawdust-packed pear curvature with modest end asymmetry. Side seam
    # rises toward the broad heel. Gentle seam gathers remain localized.
    seam=Z_PLANE+.0032*sy*c+.00064*sin(23*a+.45)*cos(3*a)*c**19
    dome=.0602*low**.90 if low>=0 else -.0446*(-low)**.78
    z=seam+dome
    z=max(0.,z)
    return (x,y,z)

def shell_data():
    rows=np.r_[np.linspace(-pi/2,0,65)[1:],np.linspace(0,pi/2,71)[1:-1]]
    v=[(0.,.0038,0.)];f=[];labels=[]
    for lat in rows:
        v.extend(form(lat,a) for a in np.arange(N)*2*pi/N)
    v.append(form(pi/2,0.))
    k=len(v)-1
    for j in range(N):
        q=(j+1)%N
        f.extend([(0,1+q,1+j),(k,k-N+j,k-N+q)]);labels.extend((1,0))
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        for j in range(N):
            q=(j+1)%N
            f.append((1+i*N+j,1+i*N+q,1+(i+1)*N+q,1+(i+1)*N+j))
            labels.append(int((a+b)<0.))
    return v,f,labels

def mesh(name,v,f,mats_a,assign=None,smooth=True):
    V=np.array(v)
    a,b,c=np.swapaxes(V[np.array([(q[0],i,j) for q in f for i,j in zip(q[1:-1],q[2:])])],0,1)
    if np.einsum("ij,ij->",a,np.cross(b,c))<0:f=[tuple(reversed(q)) for q in f]
    mm=bpy.data.meshes.new(name);mm.from_pydata(v,[],f);mm.update()
    for m in mats_a:mm.materials.append(M[m])
    uv=mm.uv_layers.new(name="Continuous fitted warp coordinates")
    for p in mm.polygons:
        if assign is not None:p.material_index=assign[p.index]
        p.use_smooth=smooth
        for i in p.loop_indices:
            x,y,z=mm.vertices[mm.loops[i].vertex_index].co
            X=.5+x/.150;Y=.5+y/.212
            if abs(p.normal.z)<.74:
                X+=p.normal.x*(z-Z_PLANE)*3.0
                Y+=p.normal.y*(z-Z_PLANE)*2.6
            uv.data[i].uv=(X,Y)
    ob=bpy.data.objects.new(name,mm);bpy.context.scene.collection.objects.link(ob)
    return ob

def tube(p,r,n,closed):
    f=[];v=[]
    for i,q in enumerate(p):
        d=(p[(i+1)%len(p)]-p[i-1]) if closed else (p[min(i+1,len(p)-1)]-p[max(0,i-1)])
        d/=np.linalg.norm(d)
        u=np.cross(d,[0,0,1])
        u/=np.linalg.norm(u);w=np.cross(d,u)
        v.extend(tuple(q+r*(cos(a)*u+sin(a)*w)) for a in np.arange(n)*2*pi/n)
    for i in range(len(p)-(0 if closed else 1)):
        for j in range(n):
            k=(j+1)%n;f.append((i*n+j,i*n+k,((i+1)%len(p))*n+k,((i+1)%len(p))*n+j))
    if not closed:
        f.extend([tuple(range(n-1,-1,-1)),tuple(range(len(v)-n,len(v)))])
    return v,f

def seam(a):
    x,y,z=form(0.,a)
    return np.array([x+.00042*cos(a),y+.00042*sin(a),z])

def details():
    rc=np.array([seam(a) for a in np.arange(N*2)*2*pi/(N*2)])
    v,f=tube(rc,.00151,10,True)
    mesh("Continuous bias-bound pieced seam",v,f,("welt",))
    vs=[];fs=[]
    # Exterior hints of short blind closure stitches on one local arm only,
    # not rows of decorative stitches on the working face.
    for a in np.linspace(2.70,3.67,34):
        row=[]
        for t in np.linspace(0.,1.,9):
            angle=a+(t-.5)*.013
            p=seam(angle);high=.00033*sin(t*pi)
            p+=np.array([(0.00140+high)*cos(angle),(0.00140+high)*sin(angle),.00118*(t-.38)])
            row.append(p)
        v,f=tube(np.array(row),.00014,6,False)
        b=len(vs);vs.extend(v);fs.extend(tuple(i+b for i in q) for q in f)
    mesh("Visible local blind-stitch closure",vs,fs,("stitch",))

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1
    maps(out)
    v,f,labels=shell_data()
    ob=mesh("Firm pear-shaped double-sided pressing form",v,f,("cotton","wool"),labels)
    ob["reference"]="Prym tailor's ham 20 × 14 × 10 cm, cotton wool opposing surfaces; Dritz curved darts, sleeve caps and seams. Original sage micro check, cream twill and pieced closure."
    ob["scope"]="Independent curved pressing mould. Not a flat sleeve board, ordinary sofa cushion, or real heat/pressure performance model."
    details()
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=ob
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",
                              use_selection=True,export_image_format="AUTO",export_extras=True)
    for fmt in ("blend","glb"):
        report=audit(out,fmt)
        (out/("audit-"+fmt+".json")).write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
        print("H310 "+fmt+" "+json.dumps(report),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":
        bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:
        bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene
    return sc,[o for o in sc.objects if o.type=="MESH"]

def bv(o):
    return BVHTree.FromPolygons([o.matrix_world @ p.co for p in o.data.vertices],
                               [tuple(f.vertices) for f in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);bpy.context.view_layer.update()
    if len(obs)!=3:raise ValueError("incomplete pressing assembly")
    by={o.name:o for o in obs}
    for o in obs:
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-7)
        if not o.data.uv_layers.active or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1e-14 for p in bm.faces) or bm.calc_volume(signed=True)<=0.:
            raise ValueError(f"invalid {o.name}")
        bm.free()
    body=by["Firm pear-shaped double-sided pressing form"]
    shell=bv(body)
    welt=bv(by["Continuous bias-bound pieced seam"])
    all_v=np.array([tuple(o.matrix_world @ v.co) for o in obs for v in o.data.vertices])
    dim=np.ptp(all_v,axis=0)*1000
    if abs(all_v[:,2].min())>3e-5 or not (135<dim[0]<148 and 196<dim[1]<216 and 99<dim[2]<109):
        raise ValueError(f"resting dimensions fail {dim}")
    def z(x,y):
        return shell.ray_cast((x,y,.135),(0,0,-1))[0].z
    centre=z(0,0)
    xdrop=[centre-z(x,0) for x in (-.047,.047)]
    ydrop=[centre-z(0,y) for y in (-.074,.074)]
    if min(xdrop+ydrop)<.011 or max(xdrop+ydrop)>.044:
        raise ValueError("not a genuinely curved pressing crown")
    max_bridge=0.0
    for a in np.arange(48)*2*pi/48:
        x,y,h=seam(a);d=(-cos(a),-sin(a),0)
        p=(x+.013*cos(a),y+.013*sin(a),h)
        r0=welt.ray_cast(p,d)[0];r1=shell.ray_cast(p,d)[0]
        if r0 is None or r1 is None:raise ValueError("unseated perimeter welt")
        max_bridge=max(max_bridge,(r0-r1).length)
    if max_bridge>.0034:raise ValueError("floating welt perimeter")
    if fmt=="glb":
        with (out/(ID+".glb")).open("rb") as fp:
            magic,ver,total,n,kind=struct.unpack("<4sIIII",fp.read(20))
            if magic!=b"glTF" or total!=(out/(ID+".glb")).stat().st_size:raise ValueError("bad GLB")
            d=json.loads(fp.read(n))
        m={x["name"]:x for x in d["materials"]}
        for name in ("H310 ecru cotton twill","H310 fog-sage windowpane wool"):
            row=m[name];pbr=row["pbrMetallicRoughness"]
            if "normalTexture" not in row or not {"metallicRoughnessTexture","baseColorTexture"}<=pbr.keys():
                raise ValueError("lost a portable textile map")
        if any("bufferView" not in i for i in d["images"]):raise ValueError("unpacked images")
    return dict(format=fmt,dimensions_mm=dim.round(2).tolist(),crown_drop_transverse_mm=[round(x*1000,3) for x in xdrop],
                crown_drop_longitudinal_mm=[round(y*1000,3) for y in ydrop],seam_seating_probes=48,
                largest_outer_welt_seat_step_mm=round(max_bridge*1000,4),material_classes=["ecru cotton twill","sage check wool"])

def swatch(body):
    pbr("swatch","Temporary blue charcoal curved pressing swatch",(.146,.206,.225),.75)
    b=bv(body);nx=54;ny=28;vs=[];fs=[]
    for i,t in enumerate(np.linspace(0,1,nx)):
        x=-.056+.109*t
        for j,u in enumerate(np.linspace(-1,1,ny)):
            y=.007+.023*u+.026*(t-.45)**2
            h=b.ray_cast((x,y,.135),(0,0,-1))[0]
            if h is None:raise ValueError("swatch outside curved support")
            z=h.z+.0007+.0024*np.exp(-(u/.13)**2)+.00038*cos(i*.34+j*.35)*u*u
            vs.append((x,y,z))
    for i in range(nx-1):
        for j in range(ny-1):
            a=i*ny+j;b0=(i+1)*ny+j
            fs.append((a,b0,b0+1,a+1))
    ob=mesh("Temporary curved dart proof swatch",vs,fs,("swatch",))
    s=ob.modifiers.new("Fine cloth thickness","SOLIDIFY");s.thickness=.00065

def render(out,fmt,view,size,spp):
    dest=out/f"{fmt}-{view}-{size}.png"
    if dest.exists():raise FileExistsError(dest)
    sc,obs=load(out,fmt)
    if view=="reverse":
        h=max((o.matrix_world@v.co).z for o in obs for v in o.data.vertices)
        tr=Matrix.Translation((0,0,h))@Matrix.Rotation(pi,4,"Y")
        for o in obs:o.matrix_world=tr@o.matrix_world
    cam=studio(sc)
    sc.view_settings.view_transform="AgX";sc.view_settings.look="None";sc.view_settings.exposure=-1.2
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.241,.221,.197,1.)
    bg.inputs["Strength"].default_value=.18
    for o in list(sc.objects):
        if o.type=="LIGHT":
            if o.location.x<0:
                o.location=(-.164,-.199,.233);o.data.energy=12.4;o.data.size=.117;o.data.size_y=.081
            elif o.location.y>0:
                o.location=(.145,.151,.176);o.data.energy=8.2;o.data.size=.121;o.data.size_y=.041
            else:
                o.location=(.091,-.173,.166);o.data.energy=1.3;o.data.size=.111;o.data.size_y=.113
            orient(o,(0,0,.059))
        elif o.type=="MESH" and o not in obs:
            o.data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.144,.113,.091,1.)
    if view=="use":
        swatch(next(o for o in obs if o.name.startswith("Firm pear")))
    opts=dict(hero=((.262,-.285,.232),(0,0,.045),.274),
              reverse=((.251,-.203,.227),(0,0,.049),.275),
              seam=((- .192,-.023,.118),(-.055,0,.048),.122),
              use=((.239,-.217,.26),(0,0,.056),.266))
    loc,focus,scale=opts[view]
    cam.location=loc;orient(cam,focus);cam.data.type="ORTHO";cam.data.ortho_scale=scale
    sc.render.resolution_x=size;sc.render.resolution_y=int(size*.84)
    sc.cycles.samples=spp;sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("action",choices=("build","audit","render"));ap.add_argument("revision")
    ap.add_argument("--project",type=Path,default=Path.cwd())
    ap.add_argument("--format",choices=("blend","glb"),default="blend")
    ap.add_argument("--view",choices=("hero","reverse","seam","use"),default="hero")
    ap.add_argument("--size",type=int,default=1280);ap.add_argument("--samples",type=int,default=72)
    a=ap.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision):raise ValueError("expected exclusive rNN")
    p=a.project.resolve();out=p/"assets"/"Studio"/ID/a.revision
    if not (p/"DOT_TASK.md").is_file() or not out.parent.parent.is_dir():raise ValueError("pass actual project")
    if a.action=="build":build(out)
    elif a.action=="audit":print(json.dumps(audit(out,a.format),indent=2))
    else:
        if not 320<=a.size<=4096 or not 1<=a.samples<=256:raise ValueError("invalid render quality")
        render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":
    main()
