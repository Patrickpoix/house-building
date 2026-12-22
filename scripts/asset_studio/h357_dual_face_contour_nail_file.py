"""H357 original cushioned double-sided contour file.

Tweezerman Professional Nail Files (dual face, normal size) and OPI Edge
(cushion construction) provide typology only. Neither the older A239/A315
clipper jaws nor their thumb grip provide a dedicated abrasion surface.
Real editable board, bonded carrier films and two full abrasive faces,
original warm iron-oxide and smoke-sage palettes, and baked grain fields.
No certified grit, abrasive performance, body demonstration, logos or packaging.
"""
from pathlib import Path
from math import sin,cos,pi,copysign
import argparse,json,re,struct,sys
import bpy,bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H357"
N=512
CORE="natural cushion spine"
A="upper ironstone abrasion skin"
B="lower dry moss abrasion skin"
P="upper honey paper carrier"
Q="lower warm grey paper carrier"
W,H=4608,800
SX,SY=.182,.031
M={}

def E(t):
    k=max(0.,min(1.,t));return k*k*(3.-2.*k)

def spine(x):
    q=x/.086
    return -.00325*(1.-q*q)+.00140*q+.00124*sin(pi*(.52+.54*q))

def contour(a):
    q=cos(a);u=sin(a)
    x=.0852*copysign(abs(q)**.68,q)
    w=.0109*(1.-.202*(x/.0852)+.034*cos(26.*x))
    v=w*copysign(abs(u)**.737,u)
    return x,v

def lift(x,y):
    u=x/.086
    return .00064*u**4+.000221*u+.000112*((y-spine(x))/.0125)**2

def uv(v):
    return .5+v[0]/SX,.5+v[1]/SY

def lamina(profile,sign=1.):
    V=[]
    for r,z in profile:
        for k in range(N):
            a=k*2*pi/N
            x,y=contour(a);x*=r;y=y*r+spine(x)
            V.append((x,y,lift(x,y)+sign*z))
    F=[]
    for j in range(len(profile)-1):
        for k in range(N):
            l=(k+1)%N
            F.append((j*N+k,j*N+l,(j+1)*N+l,(j+1)*N+k))
    for j in (0,len(profile)-1):
        c=len(V);V.append((0.,spine(0.),lift(0.,spine(0.))+sign*profile[j][1]))
        for k in range(N):
            F.append((j*N+k,j*N+(k+1)%N,c))
    U=[tuple(uv(V[k]) for k in f) for f in F]
    for j in range(len(profile)-1):
        if profile[j][0]!=profile[j+1][0]:continue
        for k in range(N):
            U[j*N+k]=((k/N,.009),((k+1)/N,.009),((k+1)/N,.018),(k/N,.018))
    return V,F,U

def core():
    return lamina(((.073,-.00128),(.255,-.00128),(.63,-.00128),(.872,-.00128),(.970,-.00129),
      (.984,-.00128),(.992,-.001185),(.999,-.000990),(1.,-.00071),(1.,.00063),
      (.998,.000975),(.995,.001130),(.987,.001251),(.970,.001280),(.830,.001270),
      (.625,.00127),(.302,.00127),(.073,.00127)))

def carrier(s):
    return lamina(((.075,.00122),(.50,.00122),(.85,.00123),(.970,.00123),(.981,.00127),
      (.990,.001365),(.9915,.001495),(.9892,.001557),(.980,.001603),(.947,.001602),
      (.840,.00159),(.632,.00159),(.408,.00159),(.215,.00159),(.072,.00159)),s)

def skin(s):
    return lamina(((.074,.001559),(.343,.001559),(.650,.001559),(.869,.001559),(.945,.001560),
      (.972,.00158),(.9828,.001652),(.9830,.001743),(.9805,.001842),(.976,.001931),
      (.968,.001966),(.938,.001960),(.811,.001962),(.664,.001966),
      (.493,.001967),(.283,.001966),(.138,.001965),(.071,.001966)),s)

def parts():
    return [("H357 "+CORE,core(),"core"),("H357 "+P,carrier(1.),"kraft"),("H357 "+Q,carrier(-1.),"grey"),
            ("H357 "+A,skin(1.),"coarse"),("H357 "+B,skin(-1.),"fine")]

def grain_fields(s,w=W,h=H):
    """Chipped, irregular faceted grains in physical planar UV units.
    The coarse and fine maps are authored separately, not a scaled copy;
    raised clusters have independent shape, size, rotation, and shade.
    """
    rng=np.random.default_rng(2257 if s==1 else 7841)
    X=np.linspace(-.5*SX,.5*SX,w,dtype=np.float32)[None,:]
    Y=np.linspace(-.5*SY,.5*SY,h,dtype=np.float32)[:,None]
    pitch=.000153 if s==1 else .000105
    x0=(X+.094)/pitch;y0=(Y+.021)/pitch
    ix=x0.astype(np.int32);iy=y0.astype(np.int32)
    dim=(int(iy.max())+3,int(ix.max())+3)
    F=rng.uniform(0.,1.,(*dim,8)).astype(np.float32)
    def micro(ix,iy):
        g=F[iy,ix]
        dx=x0-ix.astype(np.float32)-.5-.73*(g[...,0]-.5)
        dy=y0-iy.astype(np.float32)-.5-.73*(g[...,1]-.5)
        a=dx*g[...,2]+dy*(1.-g[...,2])
        b=dy*g[...,2]-dx*(1.-g[...,2])
        p=abs(a)/(0.26+.37*g[...,3])
        q=abs(b)/(0.24+.33*g[...,4])
        r=(abs(a+.36*b)+.68*abs(b-.18*a))/(.34+.40*g[...,5])
        m=np.maximum(np.maximum(p,q),r)
        nz=np.maximum(0.,1.-m)**.81*(.22+.78*g[...,6])*(.000031 if s==1 else .000021)
        shade=(g[...,7]-.47)*1.40
        mask=np.clip(1.08-m,0.,1.)**.58
        return nz,shade*mask
    FZ=np.zeros((h,w),np.float32);C=FZ.copy()
    for i,j in ((0,0),(-1,0),(1,0),(0,-1),(0,1),(-1,-1),(1,-1),(-1,1),(1,1)):
        f,c=micro(ix+i,iy+j)
        top=f>FZ
        C=np.where(top,c,C)
        FZ=np.maximum(FZ,f)
    amp=(.000014 if s==1 else .000008)
    FZ+=amp*(.6*rng.random(FZ.shape,dtype=np.float32)+.4*np.sin(2*pi*(X/.000228+Y/.000417)))
    dy,dx=np.gradient(FZ,SY/(h-1),SX/(w-1))
    dx=np.clip(dx,-.68,.68);dy=np.clip(dy,-.68,.68)
    z=1./np.sqrt(1.+dx*dx+dy*dy)
    normal=np.stack((.5-.5*dx*z,.5-.5*dy*z,.5+.5*z),axis=-1).astype(np.float32)
    body=np.asarray((.260,.124,.085) if s==1 else (.169,.218,.178),dtype=np.float32)
    u=X/SX;v=Y/SY
    scale=.94+.251*C+.050*np.sin(2*pi*(91*u+32*v))+.036*np.cos(2*pi*(47*u-16*v))
    scale+=.086*rng.random(FZ.shape,dtype=np.float32)+.027*np.sin(2*pi*(6.4*u+12.1*v))
    rgb=scale[...,None]*body[None,None,:]
    # Soft graphite pigment on the intact grit, not an inlaid plaque.
    mask=np.zeros((h,w),dtype=np.float32)
    zint=(X-.0517)*(1. if s==1 else -1.)
    t=(-Y+spine(.052))*(1. if s==1 else -1.)
    # Rounded, low contrast nominal 180 / 240 printing, with discrete strokes.
    D={"1":(2,5),"8":(0,1,2,3,4,5,6),"0":(0,1,2,3,4,5),
       "2":(0,2,6,4,3),"4":(1,2,6,5)}
    seg=((-.00063,0.,.00063,0.),(-.00068,.00010,-.00068,.00110),(.00068,.00010,.00068,.00110),
         (-.00063,.0024,.00063,.0024),(-.00068,.00128,-.00068,.00231),(.00068,.00128,.00068,.00231),
         (-.00059,.00119,.00059,.00119))
    def smooth(x):
        x=np.clip(x,0.,1.);return x*x*(3.-2.*x)
    for m,k in enumerate("180" if s==1 else "240"):
        for j in D[k]:
            x0,y0,x1,y1=seg[j]
            xx=zint-(m-1)*.00212-x0
            yy=t+.0012-y0
            vx=x1-x0;vy=y1-y0
            f=np.clip((xx*vx+yy*vy)/(vx*vx+vy*vy),0.,1.)
            d=np.sqrt((xx-f*vx)**2+(yy-f*vy)**2)
            mask=np.maximum(mask,smooth((.000113-d)/.000053))
    tint=np.asarray((.515,.341,.210) if s==1 else (.435,.467,.314),dtype=np.float32)
    mask=(.53+.23*rng.random(FZ.shape,dtype=np.float32))*mask
    rgb=rgb*(1.-mask[...,None])+tint[None,None,:]*mask[...,None]
    rough=np.clip((.686 if s==1 else .634)+.153*C+.056*rng.random(FZ.shape,dtype=np.float32),.41,.93)
    return rgb.astype(np.float32),rough.astype(np.float32),normal,FZ

def mat(n,key,color,rough,spec):
    m=bpy.data.materials.new(ID+" "+n);m.use_nodes=True;m.diffuse_color=(*color,1.)
    f=m.node_tree;p=f.nodes["Principled BSDF"];p.inputs["Base Color"].default_value=m.diffuse_color
    p.inputs["Roughness"].default_value=rough;p.inputs["Specular IOR Level"].default_value=spec
    M[key]=m;return f,p

def tex(f,im,i):
    q=f.nodes.new("ShaderNodeTexImage");q.image=im;q.interpolation="Linear"
    f.links.new(q.outputs["Color"],i);return q

def materials(out):
    t=out/"textures";t.mkdir()
    f,p=mat("warm natural fine-cell cushion","core",(.165,.094,.052),.748,.204)
    u=np.linspace(0.,1.,1024,dtype=np.float32)[None,:];v=np.linspace(0.,1.,256,dtype=np.float32)[:,None]
    co=.580+.146*np.cos(2*pi*(213*u-86*v))*np.sin(2*pi*(141*u+41*v))+.08*np.sin(2*pi*(181*u-19*v))
    im=image_from_values(ID+" open dry cells",co,t/"fine-cell-rough.png","Non-Color");tex(f,im,p.inputs["Roughness"])
    mat("honey paper adhesive witness","kraft",(.393,.242,.132),.702,.23)
    mat("stone sage paper adhesive witness","grey",(.277,.283,.216),.702,.23)
    for s,key in ((1,"coarse"),(-1,"fine")):
        f,p=mat("rust ironstone" if s==1 else "silken moss mineral",key,
                (.260,.124,.085) if s==1 else (.169,.218,.178),.68,.28)
        C,R,N,G=grain_fields(s)
        nm=f.nodes.new("ShaderNodeNormalMap");nm.uv_map="H357 Planar real-size grit UV"
        nm.inputs["Strength"].default_value=.71 if s==1 else .61
        for A,k,cs,I in ((C,"color","sRGB",p.inputs["Base Color"]),(R,"rough","Non-Color",p.inputs["Roughness"]),
                         (N,"normal","Non-Color",nm.inputs["Color"])):
            im=image_from_values(ID+" "+key+" "+k,A,t/(key+"-"+k+".png"),cs)
            tex(f,im,I)
        f.links.new(nm.outputs["Normal"],p.inputs["Normal"])
        del C,R,N,G

def mesh(n,g,key):
    V,F,U=g
    d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    uv=d.uv_layers.new(name="H357 Planar real-size grit UV")
    d.materials.append(M[key])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4
        for i,u in zip(p.loop_indices,U[j]):uv.data[i].uv=u
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free();d.update()
    o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def get(O,k):
    q=[o for n,o in O.items() if k in n]
    if len(q)!=1:raise ValueError(f"layer absent or duplicated: {k}")
    return q[0]

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene;return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=5:raise ValueError("unexpected laminate component count")
    obj=[get(O,k) for k in (A,P,CORE,Q,B)]
    weld=0
    for o in obj:
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-9)
        e=len(b.verts)-len(b.edges)+len(b.faces)
        if e!=2 or b.calc_volume(signed=True)<=0 or any(not k.is_manifold for k in b.edges) or any(f.calc_area()<1e-15 for f in b.faces) or not o.data.uv_layers.active:
            raise ValueError(f"invalid independent laminate surface {o.name,e}")
        weld+=len(b.verts);b.free()
    V=np.asarray([tuple(o.matrix_world@v.co) for o in obj for v in o.data.vertices])
    z=np.ptp(V,axis=0)*1e3
    if not (169.<z[0]<173. and 22.2<z[1]<25.5 and 4.4<z[2]<5.1):
        raise ValueError(f"board bounds unexpected {z}")
    T=list(map(tree,obj))
    # Adjacent glue line overlaps are intentional, but no paper crosses to the other face.
    for j in range(len(T)-1):
        if not T[j].overlap(T[j+1]):
            raise ValueError(f"laminate not bonded {j}")
    for i,j in [(0,2),(0,3),(0,4),(1,3),(1,4),(2,4)]:
        if T[i].overlap(T[j]):raise ValueError(f"unexpected bypass of the adhesive layers {i,j}")
    ds=[];dspan=[]
    for x in np.linspace(-.068,.068,17):
        for s in (-.43,-.20,0.,.20,.43):
            y=spine(x)+s*.0105
            h=[b.ray_cast((x,y,.015),(0.,0.,-1.),.030)[0] for b in T]
            l=[b.ray_cast((x,y,-.015),(0.,0.,1.),.030)[0] for b in T]
            if any(q is None for q in h+l):raise ValueError(f"incomplete two-face working swath {x,y}")
            up=[q[2] for q in h];lo=[q[2] for q in l]
            if min(up[j]-up[j+1] for j in range(4))<.000205 or min(lo[j]-lo[j+1] for j in range(4))<.000205:
                raise ValueError(f"stack order or minimum physical laminate depth lost {x,y,up,lo}")
            ds.append((up[0]-lo[-1])*1e3)
            dspan.append((up[0]-lo[0])*1e3);dspan.append((up[-1]-lo[-1])*1e3)
    # Verify that both real work faces retain each distinct sampled texture across assets.
    if fmt=="blend":
        R=[mat for o in (obj[0],obj[-1]) for mat in o.data.materials]
        nodes=[[n for n in mat.node_tree.nodes if n.type=="TEX_IMAGE"] for mat in R]
        if len(nodes)!=2 or any(len(k)!=3 or any(not n.image.packed_file or tuple(n.image.size)!=(W,H) for n in k) for k in nodes):
            raise ValueError("packed surface maps absent from local native file")
        if len({n.image.name for k in nodes for n in k})!=6:raise ValueError("both grit scales should be distinguishable")
    else:
        with (out/(ID+".glb")).open("rb") as f:
            mag,ver,size,n,kind=struct.unpack("<4sIIII",f.read(20));J=json.loads(f.read(n))
        TX=J.get("textures",[]);image=J.get("images",[])
        def img(t):
            q=TX[t["index"]]["source"]
            assert "bufferView" in image[q]
            return q
        z2=[]
        for p in J.get("materials",[]):
            if not any(n in p.get("name","") for n in ("rust ironstone","silken moss mineral")):continue
            m=p["pbrMetallicRoughness"]
            z2.append([img(m["baseColorTexture"]),img(m["metallicRoughnessTexture"]),img(p["normalTexture"])])
        if mag!=b"glTF" or ver!=2 or kind!=0x4e4f534a or len(z2)!=2 or len(set(sum(z2,[])))!=6:
            raise ValueError("the GLB lost independent rough/color/tangent normal textures")
    return {"format":fmt,"manifold_board_parts":len(O),"welded_vertices":weld,"bounds_mm":np.round(z,5).tolist(),
            "full_width_two_face_probe_locations":len(ds),"five_layer_surface_touches":len(ds)*10,
            "measured_physical_laminate_mm":[min(ds),max(ds)],"individual_abrasive_skin_mm":[min(dspan),max(dspan)],
            "distinct_packed_pbr_maps":6,"type":"non-cutting board with two separate abrasion faces; nominal graphics only"}

def build(out):
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);P=[mesh(*v) for v in parts()]
    P[0]["scope"]="Original abrasion-board digital prop; rough face pair may be visually differentiated, displayed grit numbers are nominal and not measured."
    P[0]["reference"]="https://tweezerman.com/products/professional-nail-files ; https://www.opi.com/products/nail-files/files-edge-file-180-grit"
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=P[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        A=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(A,indent=2)+"\n",encoding="utf8")
        print(ID+" "+json.dumps(A),flush=True)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    floor=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    sh=floor.data.materials[0].node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(.068,.051,.036,1.)
    sh.inputs["Roughness"].default_value=.89;sh.inputs["Specular IOR Level"].default_value=.156
    # Focus is the physical rough work faces, not a hand or a staging copy.
    W=Matrix.Rotation(pi,4,"X") if view=="reverse" else Matrix.Identity(4)
    tilt=Matrix.Rotation(-.095 if view!="grain" else .199,4,"X")
    for o in O.values():o.matrix_world=tilt@W@o.matrix_world
    floor.location.z=min((o.matrix_world@v.co).z for o in O.values() for v in o.data.vertices)-(.0028 if view=="grain" else .00019)
    bpy.context.view_layer.update()
    views={"hero":((.087,-.123,.229),(.000,-.0009,.000),.184,.66,-1.77),
           "grain":((-.021,-.046,.050),(-.029,-.006,.001),.0475,.76,-1.60),
           "reverse":((-.072,-.116,.224),(.000,.001,.000),.188,.66,-1.65)}
    P,A,S,R,E=views[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=E
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.187
    w.inputs["Color"].default_value=(.255,.215,.178,1.)
    for l in sc.objects:
        if l.type!="LIGHT":continue
        if l.location.x<0:
            off=(-.133,-.086,.089) if view!="grain" else (-.025,-.038,.017)
            l.data.energy=12.1 if view!="grain" else 1.68
            l.data.size=.098 if view!="grain" else .019
            l.data.size_y=.044 if view!="grain" else .008
            l.data.color=(1.,.900,.799)
        elif l.location.y>0:
            off=(.126,.092,.066) if view!="grain" else (.047,.039,.014)
            l.data.energy=8.9 if view!="grain" else 1.19
            l.data.size=.089 if view!="grain" else .035
            l.data.size_y=.036 if view!="grain" else .012
            l.data.color=(.86,.934,1.)
        else:
            off=(.085,-.146,.112) if view!="grain" else (.014,-.057,.037)
            l.data.energy=5.2 if view!="grain" else .57
            l.data.size=.120 if view!="grain" else .026
            l.data.size_y=.052 if view!="grain" else .012
        l.location=tuple(x+y for x,y in zip(A,off));orient(l,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","grain","reverse"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    h=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",h.revision) or not 400<=h.size<=4096 or not 1<=h.samples<=256:
        p.error("invalid revision or render quality")
    q=h.project.resolve()
    if not (q/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=q/"assets"/"Studio"/ID/h.revision
    if h.operation=="build":build(out)
    elif h.operation=="audit":print(ID+" "+json.dumps(audit(out,h.format),indent=2))
    else:render(out,h.format,h.view,h.size,h.samples)

if __name__=="__main__":main()
