"""H331 original bath pumice stone: solid permeated by blind vesicles and one true cord bore.
Visual function: Redecker Pumice Stones and EcoTools Smoothing Pumice Stone.
Morphology: USGS pumice glossary and NPS pyroclastic rock references.
No vendor model, photos, claimed therapeutic, skin, mineral or float performance.
"""
from math import cos,pi,sin
from pathlib import Path
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H331"
M={}
BX,BY=.0045,.0247
AX,AY=.0328,.0406
AN=288
RAD=112
W=18
BORE=.00380
XUV,YUV=.090,.114

def form(x,y):
    k=(x/AX)**2+(y/AY)**2
    return np.sqrt(np.clip(1.-.777*k,.105,1.))

def relief(x,y,s):
    f=form(x,y)
    roll=.00124*np.sin(74*x-22*y)+.00071*np.sin(81*y+63*x)+.00129*(y/AY)
    jag=(.00028*np.sin(303*x+171*y)+.00025*np.cos(579*x-293*y)+.00016*np.sin(927*x+806*y))
    if s=="top":return .0132+.0131*f+roll+jag
    return .0132-.0101*f+.65*roll-.54*jag

def look_pores(seed):
    gen=np.random.default_rng(seed)
    P=[];targets=[]
    for idx in range(7600):
        x,y=gen.uniform((-.034,-.043),(.034,.043))
        r=gen.uniform(.00066,.00175)*(1.42 if gen.random()<.26 else 1.)
        q=r*gen.uniform(.54,1.02)
        if ((x+.0004)/.033)**2+((y-.0001)/.0416)**2>1.13 or (x-BX)**2+(y-BY)**2<(.0058+max(r,q))**2:continue
        if any((x-a)**2+(y-b)**2<(.68*(r+c))**2 for a,b,c,*_ in P):continue
        a=gen.uniform(0.,2*pi);e=gen.uniform(0.,2*pi)
        k=r*gen.uniform(.53,1.31)
        P.append((x,y,r,q,a,e,k))
        if min(r,q)>.00124 and form(x,y)>.57 and len(targets)<41:
            targets.append((x,y))
        if len(P)==343:break
    return P,targets

PT,TARGET_T=look_pores(331211)
PB,TARGET_B=look_pores(331522)

def pits(X,Y,P):
    X,Y=np.broadcast_arrays(X,Y)
    z=np.zeros(X.shape,dtype=np.float32)
    for rx,ry,ax,ay,t,e,d in P:
        dmax=1.28*max(ax,ay)
        take=(abs(X-rx)<dmax)&(abs(Y-ry)<dmax)
        if not take.any():continue
        x0,y0=X[take]-rx,Y[take]-ry
        xx=(cos(t)*x0+sin(t)*y0)/ax
        yy=(-sin(t)*x0+cos(t)*y0)/ay
        th=np.arctan2(yy,xx)
        r=np.sqrt(xx*xx+yy*yy)*(1.+.10*np.sin(3*th+e)+.10*np.cos(5*th+2*e)+.057*np.cos(8*th-e))
        # Rounded, slightly shouldered vesicles, irregular outlines and saddle spacing.
        de=d*(np.maximum(0.,1.-r**3.5)**1.63)
        z[take]=np.maximum(z[take],de)
    return z

def boundary(t):
    # Every annulus ray starts at the real off-center drill center rather than the pebble center.
    u=np.cos(t);v=np.sin(t)
    A=(u/AX)**2+(v/AY)**2
    B=2.*(BX*u/(AX*AX)+BY*v/(AY*AY))
    C=(BX/AX)**2+(BY/AY)**2-1.
    return (-B+np.sqrt(B*B-4*A*C))/(2*A)*(1.+
        .038*np.sin(3*t+.25)+.027*np.cos(5*t-.74)+.017*np.sin(9*t+1.3)+.010*np.cos(15*t-.6))

def top_bottom(t,s):
    n=np.linspace(0.,1.,RAD+1)[:,None]
    # Rim bevel and eroded entry lip are continuous with the surface model.
    r0=BORE+.00040+.00019*np.sin(5*t+.2)+.00022*np.cos(9*t+1.2)
    ss=r0+n*(boundary(t)-r0)
    u,v=np.cos(t),np.sin(t);x=BX+ss*u;y=BY+ss*v
    z=relief(x,y,s)
    z+=(1. if s=="bottom" else -1.)*pits(x,y,PB if s=="bottom" else PT)
    mouth=.00069*np.exp(-((ss-r0)/.00124)**2)
    z+=(mouth if s=="bottom" else -mouth)
    return np.stack((x,y,z),axis=-1)

def rim_pores():
    gen=np.random.default_rng(331371);result=[]
    for i in range(231):
        u,v=gen.uniform((0.,0.),(1.,1.))
        rx=gen.uniform(.0021,.0095);ry=gen.uniform(.042,.135)
        a=gen.uniform(0.,2*pi);d=gen.uniform(.0003,.00175);e=gen.uniform(0.,2*pi)
        result.extend((u+k,v,rx,ry,a,e,d) for k in (-1.,0.,1.))
    return result

# Rim coordinates are measured in a physically normalized aspect ratio; angle
# has 24 times the surface length of wall height, so convert to common units.
def rim_depression(u,v):
    P=[(a,b*.058,r,s*.058,t,e,d) for a,b,r,s,t,e,d in rim_pores()]
    w=pits(u,v*.058,P)
    return w*np.maximum(0.,np.sin(pi*v))**.73 if isinstance(v,np.ndarray) else w*max(0.,sin(pi*v))**.73

def stone():
    t=np.arange(AN)*2*pi/AN;fr=np.arange(AN)/AN
    A=top_bottom(t,"top");B=top_bottom(t,"bottom")
    rim=[]
    for k in range(1,W):
        s=k/W
        x=A[-1,:,0].copy();y=A[-1,:,1].copy()
        wick=.00218*sin(pi*s)*(1.+.15*np.sin(7*t+.6)+.09*np.cos(13*t-.7))
        u=fr;v=np.full(AN,s)
        d=wick-rim_depression(u,v)
        rim.append(np.column_stack((x+d*np.cos(t),y+d*np.sin(t),
            A[-1,:,2]*(1.-s)+B[-1,:,2]*s+.00027*sin(pi*s)*np.sin(12*t))))
    bore=[]
    for k in range(1,13):
        s=k/13
        r=BORE+.00038*(np.exp(-7*s)+np.exp(-7*(1-s)))+.00011*np.sin(5*t+.2)+.000074*np.cos(9*t+.5*s)
        bore.append(np.column_stack((BX+r*np.cos(t),BY+r*np.sin(t),
                 B[0,:,2]*(1.-s)+A[0,:,2]*s+.00012*sin(pi*s)*np.sin(15*t))))
    allr=list(A)+rim+list(B[::-1])+bore
    kinds=[];V=[];F=[]
    for p in allr:V.extend(tuple(q) for q in p)
    kB=RAD+W ;kI=kB+RAD
    for i in range(len(allr)):
        j=(i+1)%len(allr)
        group="top" if i<RAD else ("rim" if i<kB else ("bottom" if i<kI else "bore"))
        for k in range(AN):
            l=(k+1)%AN
            F.append((i*AN+l,i*AN+k,j*AN+k,j*AN+l))
            kinds.append((group,i,k))
    return V,F,kinds

def curves(Q,n=13):
    q=np.asarray(Q)
    ret=[]
    for i in range(len(q)):
        a,b,c,d=q[(i-1)%len(q)],q[i],q[(i+1)%len(q)],q[(i+2)%len(q)]
        for t in np.arange(n)/n:
            ret.append((2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3)/2)
    return np.array(ret)

def frame(p):
    tangent=np.roll(p,-1,axis=0)-np.roll(p,1,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    axis=np.empty_like(tangent)
    e=np.array((1.,0.,0.))-tangent[0]*tangent[0,0]
    axis[0]=e/np.linalg.norm(e)
    for i in range(1,len(axis)):
        v=axis[i-1]-tangent[i]*np.dot(axis[i-1],tangent[i])
        axis[i]=v/np.linalg.norm(v)
    e=axis[-1]-tangent[0]*np.dot(axis[-1],tangent[0]);e/=np.linalg.norm(e)
    twist=np.arctan2(np.dot(np.cross(e,axis[0]),tangent[0]),np.dot(e,axis[0]))
    co=np.linspace(0,twist,len(axis))[:,None]
    axis=axis*np.cos(co)+np.cross(tangent,axis)*np.sin(co)
    return axis,np.cross(tangent,axis)

def cord_axis():
    return curves(((BX+.0002,BY,.002),(BX+.00035,BY+.0002,.012),(BX+.00019,BY-.00005,.023),
        (BX+.0005,BY+.00030,.032),(BX+.0021,.0379,.0371),(.0159,.0521,.0306),
        (.0218,.0683,.0227),(.0161,.0852,.0158),(.0055,.0910,.0112),
        (-.0099,.0851,.0073),(-.0166,.0657,.0020),(-.0119,.0507,-.0018),
        (-.0043,.0403,-.0036),(BX-.0019,.0315,-.0043),(BX+.0001,BY,-.0036)),15)

def plies():
    P=cord_axis()
    d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    tot=d[-1]+np.linalg.norm(P[0]-P[-1])
    a,b=frame(P);phase=d/tot*2*pi*int(tot/.0072)
    K=[]
    for n in range(3):
        u=phase+2*pi*n/3
        C=P+.00068*(a*np.cos(u)[:,None]+b*np.sin(u)[:,None])
        a0,b0=frame(C)
        R=.000589*(1.+.046*np.sin(4*u+.4*n))
        rings=np.stack([C+R[:,None]*(a0*cos(t)+b0*sin(t)) for k in range(10) for t in (k*2*pi/10,)],axis=1)
        v=[tuple(x) for r in rings for x in r];N=len(rings)
        f=[(i*10+k,i*10+(k+1)%10,((i+1)%N)*10+(k+1)%10,((i+1)%N)*10+k) for i in range(N) for k in range(10)]
        K.append((ID+f" twisted cotton loop strand {n+1}",v,f,None,"cord"+str(n)))
    return K

def parts():
    a,b,g=stone()
    return [(ID+" asymmetric solid pumice body with eroded open vesicles",a,b,g,"rock")]+plies()

def uv_for(x,y,z,group,i,k):
    if group=="top":return (.25+.5*x/XUV,.25+.5*y/YUV)
    if group=="bottom":return (.75+.5*x/XUV,.25+.5*y/YUV)
    if group=="rim":
        a=(np.arctan2(y-BY,x-BX)/(2*pi))%1.
        if (k>AN-4 and a<.05):a+=1.
        a=np.clip(a,0.,1.)
        t=round(a*AN)%AN
        upper,lower=A_CORNER
        p=(upper[t]-z)/(upper[t]-lower[t])
        return (.012+.476*a,.522+.453*np.clip(p,0.,1.))
    a=(np.arctan2(y-BY,x-BX)/(2*pi))%1.
    if k>AN-4 and a<.05:a=1.
    return (.67+.24*a,.62+.26*(z/.027))

def make_texture(out,N=1024):
    d=out/"textures";d.mkdir()
    color=np.empty((2*N,2*N,3),dtype=np.float32)
    rough=np.full((2*N,2*N),.87,dtype=np.float32)
    normal=np.empty_like(color);normal[:,:,:2]=.5;normal[:,:,2]=1.
    U=np.linspace(0,1,N,dtype=np.float32)[None,:];V=U.T
    for name in ("top","bottom","rim","bore"):
        if name in ("top","bottom"):
            X,Y=np.broadcast_arrays((U-.5)*XUV,(V-.5)*YUV)
            depth=pits(X,Y,PT if name=="top" else PB)
            dx,dy=XUV/(N-1),YUV/(N-1)
        else:
            u,v=np.broadcast_arrays(U,V)
            X,Y=u*.215,v*.012
            depth=rim_depression(u,v) if name=="rim" else np.zeros_like(X)
            dx,dy=.215/(N-1),.012/(N-1)
        ripples=.45*np.sin(1661*X+381*Y)*np.sin(1512*Y-507*X)+.23*np.cos(2533*X+1983*Y)
        fleck=np.cos(9481*X+3209*Y)*np.sin(10581*Y-2629*X)
        sm=.40*np.sin(645*X+202*Y)+.29*np.cos(1374*Y-77*X)+.12*np.sin(1653*(.17*X+Y))
        body=.85+.053*sm+.034*ripples+.032*fleck-.205*np.sqrt(np.clip(depth/.0028,0.,1.))
        C=np.stack((.598*body+.009*sm,.529*body-.005*sm,.455*body-.013*sm),axis=2)
        # Detail below geometry scale; carried in standardized tangent normal map.
        h=1.9e-5*ripples+1.4e-5*fleck+1.02e-5*np.sin(9157*X-6357*Y)*np.sin(12358*Y+1699*X)
        gy,gx=np.gradient(h,dy,dx)
        n=np.stack((-gx,-gy,np.ones_like(h)),axis=2)
        n/=np.linalg.norm(n,axis=2)[:,:,None]
        I=slice(0,N) if name in ("top","bottom") else slice(N,2*N)
        J=slice(0,N) if name in ("top","rim") else slice(N,2*N)
        color[I,J]=C
        rough[I,J]=np.clip(.875+.053*ripples+.049*sm+.038*depth/.0028,.65,.98)
        normal[I,J]=.5+.5*n
    return (image_from_values(ID+" banded warm pumice packed albedo",color,d/"ash-vesicles-color.png","sRGB"),
         image_from_values(ID+" dry tuff packed microsurface",rough,d/"ash-vesicles-rough.png","Non-Color"),
         image_from_values(ID+" geometric grain packed tangent normals",normal,d/"ash-vesicles-normal.png","Non-Color"))

def materials(out):
    for k,n,c,r in (
       ("rock","smoky biscuit rhyolitic ash style",(.345,.249,.174),.86),
       ("cord0","mulled olive natural cotton",(.250,.304,.202),.77),
       ("cord1","oat dust natural cotton filament",(.487,.367,.229),.79),
       ("cord2","quiet moss natural cotton",(.189,.243,.154),.83)):
        m=bpy.data.materials.new(ID+" "+n);m.use_nodes=True;m.diffuse_color=(*c,1.)
        p=m.node_tree.nodes["Principled BSDF"]
        p.inputs["Base Color"].default_value=m.diffuse_color;p.inputs["Roughness"].default_value=r
        p.inputs["Specular IOR Level"].default_value=.24
        if k!="rock":p.inputs["Sheen Weight"].default_value=.19
        M[k]=m
    t=M["rock"].node_tree;P=t.nodes["Principled BSDF"]
    for i,(q,input0) in enumerate(zip(make_texture(out),("Base Color","Roughness","Normal"))):
        n=t.nodes.new("ShaderNodeTexImage");n.image=q
        if i==2:
            m=t.nodes.new("ShaderNodeNormalMap");m.inputs["Strength"].default_value=.69
            t.links.new(n.outputs["Color"],m.inputs["Color"]);t.links.new(m.outputs["Normal"],P.inputs["Normal"])
        else:t.links.new(n.outputs["Color"],P.inputs[input0])

def mesh(n,v,f,g,k):
    data=bpy.data.meshes.new(n);data.from_pydata(v,[],f);data.update()
    if g is None:
        bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(data);bm.free();data.update()
    data.materials.append(M[k]);uv=data.uv_layers.new(name="Stone planar and rim texture atlas with portable tangent detail")
    for p in data.polygons:
        p.use_smooth=True
        for j in p.loop_indices:
            x,y,z=data.vertices[data.loops[j].vertex_index].co
            uv.data[j].uv=(.46+7*x,.04+5*(y+.044)+.83*z) if g is None else uv_for(x,y,z,*g[p.index])
    o=bpy.data.objects.new(n,data);bpy.context.scene.collection.objects.link(o);return o

def build(out):
    global A_CORNER
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    t=np.arange(AN)*2*pi/AN
    A_CORNER=(top_bottom(t,"top")[-1,:,2],top_bottom(t,"bottom")[-1,:,2])
    materials(out);O=[mesh(*a) for a in parts()]
    O[0]["asset_scope"]="Original ash-look tactile bath pumice and one independent three-ply cotton cord. Fully modeled solid vesicles and functional open cord bore. No use, material chemistry, health or buoyancy claims."
    O[0]["reference"]="Official Redecker and EcoTools product images (form and cotton eyelet) and USGS / NPS volcanic vesicle morphology. No vendor texture, modeling or scans used."
    bpy.context.view_layer.objects.active=O[0];bpy.ops.object.select_all(action="SELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        r=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(r,indent=2)+"\n",encoding="utf-8")
        print(ID+" "+fmt+" "+json.dumps(r),flush=True)

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    sc=bpy.context.scene;bpy.context.view_layer.update()
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(obs)!=4:raise ValueError(f"unexpected product objects {len(obs)}")
    return sc,obs

def tree(o):
    return BVHTree.FromPolygons([o.matrix_world@v.co for v in o.data.vertices],
                                [tuple(p.vertices) for p in o.data.polygons])

def audit(out,fmt):
    sc,obs=load(out,fmt);nv=0
    for n,o in obs.items():
        bm=bmesh.new();bm.from_mesh(o.data)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-8)
        if not o.data.uv_layers.active or bm.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in bm.edges) or any(p.calc_area()<1.e-14 for p in bm.faces):
            raise ValueError("reopened mesh lost independent manifold closure or UV "+n)
        nv+=len(bm.verts);bm.free()
    S0=next(o for n,o in obs.items() if "pumice body" in n);S=tree(S0)
    cords=[o for n,o in obs.items() if "cotton loop" in n]
    dm=np.ptp(np.array([tuple(o.matrix_world @ v.co) for o in obs.values() for v in o.data.vertices]),axis=0)*1e3
    ds=np.ptp(np.array([tuple(S0.matrix_world @ v.co) for v in S0.data.vertices]),axis=0)*1e3
    if not (64.<ds[0]<77. and 79.<ds[1]<91. and 21.<ds[2]<29. and 127.<dm[1]<142.):
        raise ValueError(f"body or cord world envelope changed {ds,dm}")
    if any(S.overlap(tree(o)) for o in cords):
        raise ValueError("cotton crosses solid stone outside actual bore")
    pore_groups=[]
    for typ,D in (("top",TARGET_T),("bottom",TARGET_B)):
        v=0;depths=[]
        for x,y in D:
            if typ=="top":
                z=S.ray_cast((x,y,.044),(0,0,-1),.055)[0]
                d=relief(x,y,typ)-z.z if z is not None else 0.
            else:
                z=S.ray_cast((x,y,-.017),(0,0,1),.060)[0]
                d=z.z-relief(x,y,typ) if z is not None else 0.
            if d>.00052:
                v+=1;depths.append(d)
        if v<33 or max(depths)<.0015:raise ValueError(f"real {typ} open shallow vesicles too few {v}")
        pore_groups.append((v,round(min(depths)*1e3,4),round(max(depths)*1e3,4)))
    through=0;rad=[]
    for x in (-.0019,0.,.0019):
        for y in (-.0017,0.,.0017):
            if S.ray_cast((BX+x,BY+y,-.011),(0.,0.,1.),.049)[0] is not None:
                raise ValueError("continuous modeled cord hole is occluded")
            through+=1
    for t in np.arange(12)*2*pi/12:
        o=(BX,BY,.013);d=(cos(t),sin(t),0.)
        p=S.ray_cast(o,d,.007)[0]
        if p is None or not .00344<np.hypot(p.x-BX,p.y-BY)<.00430:raise ValueError("actual bore radius not present")
        rad.append(np.hypot(p.x-BX,p.y-BY)*1e3)
    threaded=0
    for o in cords:
        C=np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
        local=C[(C[:,2]>.006)&(C[:,2]<.021)]
        if not ((np.hypot(local[:,0]-BX,local[:,1]-BY)<.002).sum()>=27):
            raise ValueError("ply does not pass through the original bore")
        threaded+=1
    eye=0
    hulls=[tree(o) for o in cords]
    for x,y in ((0.,.062),(.003,.073),(.007,.069),(.007,.078)):
        if any(h.ray_cast((x,y,-.014),(0.,0.,1.),.061)[0] is not None for h in hulls):
            raise ValueError("cotton hanging loop pinched")
        eye+=1
    if fmt=="glb":
        q=out/(ID+".glb")
        with q.open("rb") as f:
            magic,ver,n,l,t=struct.unpack("<4sIIII",f.read(20))
            if magic!=b"glTF" or ver!=2 or q.stat().st_size!=n:raise ValueError("bad GLB")
            D=json.loads(f.read(l))
        m=next(k for k in D["materials"] if "rhyolitic" in k["name"])
        if len(D.get("images",[]))<3 or any("bufferView" not in i for i in D["images"]) or "normalTexture" not in m:
            raise ValueError("portable albedo/roughness/tangent grain textures missing")
    return dict(format=fmt,world_dimensions_mm=dm.round(4).tolist(),stone_dimensions_mm=ds.round(4).tolist(),
        actual_parts=len(obs),welded_vertices=nv,true_bore_clear_rays=through,
        measured_minimum_drill_radius_mm=round(min(rad),4),measured_maximum_drill_radius_mm=round(max(rad),4),
        real_top_pore_count_minmax_mm=pore_groups[0],real_bottom_pore_count_minmax_mm=pore_groups[1],
        cord_plies_actually_through_hole=threaded,open_hanging_loop_eye_rays=eye,
        cord_solid_stone_surface_crossings=0)

def presentation_hook():
    P=cord_axis();x,y,z=P[np.argmax(P[:,1])]
    m=bpy.data.materials.new("Temporary satin smoked bronze hook");m.use_nodes=True
    q=m.node_tree.nodes["Principled BSDF"];q.inputs["Base Color"].default_value=(.281,.191,.100,1.)
    q.inputs["Metallic"].default_value=.70;q.inputs["Roughness"].default_value=.47
    for i,(Y,r,ln) in enumerate(((.011,.0039,.059),(-.016,.00454,.0040),(.039,.0123,.0040))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=ln,
            location=(x,Y,.064+y-.0054),rotation=(pi/2,0.,0.))
        o=bpy.context.object;o.name="Temporary peg "+str(i);o.data.materials.append(m)
        b=o.modifiers.new("Satin softened edge","BEVEL");b.width=.00040;b.segments=3

def render(out,fmt,view,px,n):
    p=out/f"{fmt}-{view}-{px}.png"
    if p.exists():raise FileExistsError(p)
    sc,obs=load(out,fmt);cam=studio(sc)
    stage=next(o for o in sc.objects if o.type=="MESH" and o not in obs.values())
    q=stage.data.materials[0].node_tree.nodes["Principled BSDF"]
    q.inputs["Base Color"].default_value=(.078,.055,.047,1.)
    q.inputs["Roughness"].default_value=.87;q.inputs["Specular IOR Level"].default_value=.25
    stage.location.z=-.0068
    if view=="hanging":
        T=Matrix.Translation((0.,0.,.064))@Matrix.Rotation(pi/2,4,"X")
        for o in obs.values():o.matrix_world=T@o.matrix_world
        stage.rotation_euler=(pi/2,0.,0.);stage.location=(0.,.0405,0.)
        q.inputs["Base Color"].default_value=(.087,.105,.094,1.)
        presentation_hook()
    elif view=="pores":
        # Stone remains in its true shape and the whole cord stays part of the scene.
        stage.location.z=-.0135
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.62 if view!="pores" else -1.84
    bg=sc.world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value=(.236,.201,.179,1.);bg.inputs["Strength"].default_value=.106
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-.144,-.138,.193) if view!="pores" else (-.084,-.076,.055)
            o.data.energy=10.8 if view!="pores" else 2.30
            o.data.size=.155 if view!="pores" else .073;o.data.size_y=.045
        elif o.location.y>0:
            o.location=(.143,.139,.176) if view!="hanging" else (.075,-.044,.214)
            o.data.energy=5.9 if view!="pores" else 2.15
            o.data.size=.101;o.data.size_y=.039;o.data.color=(.874,.925,1.)
        else:
            o.location=(.144,-.177,.134);o.data.energy=2.3 if view!="pores" else .50
            o.data.size=.124;o.data.size_y=.096
        orient(o,(.003,0.,.070) if view=="hanging" else (0.,-.009,.015))
    D={"hero":((.166,-.143,.207),(.002,.024,.0133),.151,.91),
       "pores":((.050,-.081,.087),(-.008,-.014,.022),.055,.78),
       "hanging":((.115,-.313,.145),(.002,0.,.091),.175,1.02)}
    pos,aim,scale,aspect=D[view]
    cam.data.type="ORTHO";cam.data.ortho_scale=scale;cam.location=pos;orient(cam,aim)
    sc.render.resolution_x=px;sc.render.resolution_y=round(aspect*px);sc.cycles.samples=n
    if view=="pores":
        sc.cycles.adaptive_threshold=.0034;sc.cycles.use_denoising=False
    sc.render.filepath=str(p);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","pores","hanging"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    root=a.project.resolve()
    if not (root/"DOT_TASK.md").is_file():p.error("pass the actual project root")
    out=root/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
