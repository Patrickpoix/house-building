"""H346 weighted woven shower curtain; first digital cloth pose with 12 eyes.

Public typology references: IKEA LOEJTNANT weighted sewn hem and Quiet
Town Orient grommet/canvas photography. Original wave field, oat/russet
graphic, partitioned weights and mesh. Curtain plus rings only. No rod,
walls, splash, wet grip, real loading or collision-dynamics claims.
"""
from pathlib import Path
from math import cos,sin,pi,atan2,hypot
import argparse,json,re,struct,sys

import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from h301_washboard import image_from_values
from lookdev import orient,studio

ID="H346"
W=.918
TOP=1.874
BOT=.095
EYE=1.822
HEM=.079
EYEX=[(i-5.5)*.150 for i in range(12)]
WEIGHTS=[(j-3)*.249 for j in range(7)]
RA=.0157
RD=.0235
HOOKS=(.0257,.0517)
ROD_CENTER=(.0195,1.8885)
ROD_RADIUS=.0116
M={}

def seq(n,wrap=True):
    return [(j,(j+1)%n) for j in range(n if wrap else n-1)]

def smooth(t):
    u=max(0.,min(1.,float(t)));return u*u*(3-2*u)

def sin2(x):return sin(x)**2

def fold(x,v):
    t=(TOP-v)/(TOP-BOT)
    h=smooth((TOP-v)/.405)
    dip=smooth((.433-v)/.341)
    s=(x+.825)/.150
    p=2*pi*(s+h*(.102*sin(4.46*x+5.5*t)+.054*sin(7.6*t-2.0*x)))
    y=(.021+(.043-.016*dip)*h)*cos(p)+.0065*h*sin(2*pi*x/.206+7.1*t)+.009*h*sin(3.6*x-3.2*t)
    X=x*(.912+.010*h-.017*dip)+.009*h*sin(4.4*x+5.1*t)
    top=.00455*sin2(pi*s)+.0021*x*x
    hem=(.0042*sin(11.5*x+.65)+.0032*cos(19.1*x-1.04))*(.75+.25*(x/W)**2)
    Z=v-top*(1.-h)+hem*dip
    return float(X),float(y),float(Z)

def P(u,v,d):
    x,y,z=fold(u,v)
    return x,y+d,z

def range_axis(lo,hi,n,extras):
    o=sorted(float(x) for x in list(np.linspace(lo,hi,n))+list(extras))
    p=[]
    for z in o:
        if not p or z-p[-1]>.00019:p.append(z)
    for z in extras:
        j=min(range(len(p)),key=lambda i:abs(p[i]-z))
        if abs(z-p[j])<.00020:p[j]=z
    return sorted(set(p))

def FT(u,v):
    return .00062+.00075*smooth((v-1.753)/.053)+.00053*smooth((.127-v)/.030)+.00031*smooth((abs(u)-.890)/.025)

def stuv(u,v):
    return .5+u/(2*W),(v-.049)/(TOP-.049)

def eye_block(u,z):
    y=atan2((z-EYE)/RD,u/RD)
    return cos(y),sin(y)

def sheet():
    A=range_axis(-W,W,180,[float(a+t) for a in EYEX for t in np.linspace(-RD,RD,15)]+[-W,-W+.002,W-.002,W])
    B=range_axis(BOT,TOP,128,list(np.linspace(EYE-RD,EYE+RD,19))+[BOT,.097,.102,.111,TOP-.007,TOP-.003,TOP])
    n,m=len(A),len(B)
    B0,B1=[min(range(m),key=lambda i:abs(B[i]-a)) for a in (EYE-RD,EYE+RD)]
    ext=[]
    for a in EYEX:
        q,j=[min(range(n),key=lambda i:abs(A[i]-x)) for x in (a-RD,a+RD)]
        assert abs(A[q]-(a-RD))<1.e-9 and abs(A[j]-(a+RD))<1.e-9
        ext.append((q,j,a))
    F=[];V=[];UV=[];tmp=[]
    for side in (1.,-1.):
        for i,u in enumerate(A):
            for j,v in enumerate(B):
                p=next((q for q in ext if q[0]<=i<=q[1]),None) if B0<=j<=B1 else None
                if p is not None:
                    a,b,c=p
                    if a<i<b and B0<j<B1:V.append(None);tmp.append(None);continue
                    ux,vx=eye_block(u-c,v);u1,v1=c+RA*ux,EYE+RA*vx
                else:u1,v1=u,v
                V.append(P(u1,v1,FT(u1,v1)*side));tmp.append(stuv(u1,v1))
    def face(p):
        F.append(tuple(p));UV.append(tuple(tmp[i] for i in p))
    def idx(i,j):return i*m+j
    off=n*m
    for side in (0,off):
        for i in range(n-1):
            for j in range(m-1):
                if B0<=j<B1 and any(a<=i<b for a,b,c in ext):continue
                f=[idx(u,v)+side for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
                face(f)
    out=[(i,0) for i in range(n-1)]+[(n-1,j) for j in range(m-1)]+[(i,m-1) for i in range(n-1,0,-1)]+[(0,j) for j in range(m-1,0,-1)]
    G=[out]
    for a,b,c in ext:
        G.append([(i,B0) for i in range(a,b)]+[(b,j) for j in range(B0,B1)]+[(i,B1) for i in range(b,a,-1)]+[(a,j) for j in range(B1,B0,-1)])
    for L in G:
        for i,j in seq(len(L)):
            a,b=idx(*L[i]),idx(*L[j]);face((a,b,b+off,a+off))
    mp={i:j for j,i in enumerate(a for a,q in enumerate(V) if q is not None)}
    V=[p for p in V if p is not None];F=[tuple(mp[i] for i in q) for q in F]
    mt=[]
    for u in UV:
        # The matte header has its own reinforcement layer in the same mesh and a subtle dyed binding.
        v=sum(q[1] for q in u)/len(u)
        a=sum(q[0] for q in u)/len(u)
        mt.append(1 if (v>.974 or a<.012 or a>.988) else 0)
    return V,F,UV,mt

def eyelet(u):
    pf=((.0116,-.00196),(.0119,-.00240),(.01465,-.0036),(.0186,-.00353),
        (.02059,-.00284),(.0210,-.00210),(.0208,-.00105),(.0161,-.00036),(.0160,.00046),
        (.0208,.00105),(.0210,.00203),(.02059,.00287),(.0186,.00361),(.01465,.00366),
        (.01191,.00264),(.0116,.00190))
    n=92;v=[];f=[];UV=[]
    for r,d in pf:
        for j in range(n):
            a=j*2*pi/n
            v.append(P(u+r*cos(a),EYE+r*sin(a),d))
    for i,k in seq(len(pf)):
        for j,q in seq(n):
            f.append((i*n+j,i*n+q,k*n+q,k*n+j))
            UV.append(((i/len(pf),j/n),(i/len(pf),(j+1)/n),((i+1)/len(pf),(j+1)/n),((i+1)/len(pf),j/n)))
    return v,f,UV,[0]*len(f)

def cylinder_samples(samples,caps=True):
    """Tube around authored centerline, frames supplied for strict validation."""
    nc=len(samples[0][1]);v=[];f=[];UV=[]
    for p,W in samples:v.extend(tuple(q) for q in W)
    N=len(samples)
    for i,k in seq(N,False):
        for j,q in seq(nc):
            f.append((i*nc+j,i*nc+q,k*nc+q,k*nc+j))
            UV.append(((j/nc,i/(N-1)),((j+1)/nc,i/(N-1)),((j+1)/nc,k/(N-1)),(j/nc,k/(N-1))))
    if caps:
        for i in (0,N-1):
            b=len(v);v.append(tuple(samples[i][0]))
            for j,q in seq(nc):
                f.append((i*nc+j,i*nc+q,b));UV.append(((.5+.48*cos(2*pi*j/nc),.5+.48*sin(2*pi*j/nc)),(.5+.48*cos(2*pi*q/nc),.5+.48*sin(2*pi*q/nc)),(.5,.5)))
    return v,f,UV,[0]*len(f)

def location(u):
    x,y,z=fold(u,EYE)
    return x,y-.0021,z+.04385

def hook(u):
    cx,cy,cz=location(u);wy,wz=HOOKS;Q=[]
    for a in np.linspace(.488,2*pi+.413,134):
        y,z=cy+wy*cos(a),cz+wz*sin(a)
        vv=np.array((cos(a)/wy,sin(a)/wz))
        vv/=np.linalg.norm(vv)
        x=cx+.00105*cos(a)
        p=(x,y,z);V=[]
        for j in range(24):
            b=j*2*pi/24
            rd=.00187
            V.append((x+rd*cos(b),y+rd*vv[0]*sin(b),z+rd*vv[1]*sin(b)))
        Q.append((p,V))
    return cylinder_samples(Q)

def hem():
    v=[];f=[];uv=[];n=90
    u=np.linspace(-W,W,356)
    for inner in (0,1):
        for x in u:
            g=smooth((W-abs(x))/.052)
            ry=(.00525 if inner else .00715)*(.70+.30*g)
            rz=(.01745 if inner else .02005)*(.77+.23*g)
            for j in range(n):
                a=j*2*pi/n
                zz=HEM+rz*sin(a)
                v.append(P(float(x),zz,ry*cos(a)+.0012))
    n0=len(u)*n
    for o in (0,n0):
        for i,k in seq(len(u),False):
            for j,q in seq(n):
                c=(o+i*n+j,o+i*n+q,o+k*n+q,o+k*n+j)
                f.append(c)
                d,e=stuv(u[i],.067)[0],stuv(u[k],.067)[0]
                a,b=.036+.027*j/n,.036+.027*(j+1)/n
                uv.append(((d,a),(d,b),(e,b),(e,a)))
    for t in (0,len(u)-1):
        for j,q in seq(n):
            a,b=t*n+j,t*n+q
            f.append((a,b,b+n0,a+n0))
            uv.append(((.05,.043),(.059,.047),(.067,.048),(.071,.049)))
    return v,f,uv,[0]*len(f)

def weight(u):
    L=.100;Q=[];n=36
    for x in u+np.linspace(-L,L,47):
        d=max(0.,abs(x-u)-(L-.017))/.017
        pr=max(.14,(1.-.979*d*d)**.5);row=[]
        for j in range(n):
            a=j*2*pi/n
            z=HEM-.0076+.00776*sin(a)*pr
            row.append(P(x,z,.0012+.00295*cos(a)*pr))
        Q.append((P(x,HEM-.0076,.0012),row))
    return cylinder_samples(Q)

def sew(v,n):
    P0=[];F=[];UV=[]
    for j in range(n):
        c=-.898+(j+.5)*1.796/n
        span=.00185 if v>1.7 else .00210
        Q=[]
        for t in np.linspace(-1.,1.,7):
            u=c+span*t
            dd=FT(u,v)+.00010+.00040*(1.-t*t)
            if v<.11:dd+=.0023
            p=P(u,v+.00045*sin(t*2.4+j*.11),dd)
            A=[]
            for h in range(9):
                a=h*2*pi/9
                A.append((p[0],p[1]+.00027*cos(a),p[2]+.00027*sin(a)))
            Q.append((p,A))
        q,f,uv,_=cylinder_samples(Q)
        a=len(P0);P0+=q;F.extend(tuple(a+i for i in f0) for f0 in f);UV+=uv
    return P0,F,UV,[0]*len(F)

def parts():
    A=[(ID+" woven panel twelve punched eyes",sheet(),("canvas","edge")),
       (ID+" true hollow folded weight hem",hem(),("lower",)),
       (ID+" upper doubled saddle stitch",sew(1.849,226),("thread",)),
       (ID+" lower whipping stitched line",sew(.0968,224),("thread",))]
    for i,c in enumerate(WEIGHTS):
        A.append((ID+f" hidden hem cartridge {i+1:02d}",weight(c),("weights",)))
    for i,c in enumerate(EYEX):
        A.extend((
           (ID+f" spun eyelet {i+1:02d}",eyelet(c),("rustmetal",)),
           (ID+f" hanging split ring {i+1:02d}",hook(c),("darkmetal",))))
    return A

def shade(k,n,c,r,m):
    t=bpy.data.materials.new(ID+" "+n);t.use_nodes=True;t.diffuse_color=(*c,1.)
    p=t.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=t.diffuse_color;p.inputs["Roughness"].default_value=r
    p.inputs["Metallic"].default_value=m;p.inputs["Specular IOR Level"].default_value=.29
    p.inputs["Sheen Weight"].default_value=.17 if k in ("canvas","edge","lower","thread") else .0
    M[k]=t;return t

def materials(out):
    shade("canvas","soft oat tumbled textile with russet bands",(.35,.235,.158),.69,0.)
    shade("edge","cocoa barley fold binding",(.167,.105,.077),.69,0.)
    shade("lower","chestnut thickness at closed weight pocket",(.261,.126,.089),.693,0.)
    shade("thread","raised brushed ochre double saddle yarn",(.449,.298,.169),.81,0.)
    shade("weights","matte enclosed oblong weights",(.090,.102,.101),.59,.49)
    shade("rustmetal","brushed ginger bronze flared eyelets",(.327,.175,.083),.397,.72)
    shade("darkmetal","aged bronze clasp rings",(.164,.113,.073),.44,.78)
    T=out/"textures";T.mkdir()
    u=np.linspace(0.,1.,2048,dtype=np.float32)[None,:];v=u.T
    tw=2*pi
    noise=.008*np.cos(tw*(179*u+222*v))*np.cos(tw*(143*u-197*v))+.017*np.sin(tw*(11*u-8*v))*np.sin(tw*(9*u+5*v))
    broad=.627+.015*np.sin(tw*(31*u))+.009*np.sin(tw*(37*u+12*v))
    c=np.dstack(np.broadcast_arrays(broad+noise+.010,broad+noise-.056,broad+noise-.127))
    base=np.zeros_like(v)+np.zeros_like(u)
    for a,b,w in ((.107,.161,.994),(.172,.178,.84),(.200,.211,.78),(.250,.253,.74),(.923,.927,.80)):
        r=(np.tanh((v-a)*600)-np.tanh((v-b)*600))*.5*w
        base=np.maximum(base,r)
    col=np.array([.539,.337,.260],dtype=np.float32).reshape(1,1,3)
    c=c*(1-base[:,:,None])+col*base[:,:,None]
    rgb=image_from_values(ID+" designed woven stripe dyed yarn",c,T/"oat-and-russet-stripes.png","sRGB")
    u=np.linspace(0.,1.,640,dtype=np.float32)[None,:];v=u.T
    e=(.5+.5*np.cos(tw*(36*u)))**6;f=(.5+.5*np.sin(tw*(35*v)))**6
    w=.5+.5*np.cos(tw*(18*u+17.5*v))
    t=w*e+(1-w)*f
    n=.65+.134*t+.027*np.cos(tw*(39*u-29*v))*np.sin(tw*(113*u+119*v))
    rough=image_from_values(ID+" repeating visible warp weft roughness",n,T/"textile-looped-roughness.png","Non-Color")
    dx=(np.roll(t,-1,axis=1)-np.roll(t,1,axis=1))*.80
    dy=(np.roll(t,-1,axis=0)-np.roll(t,1,axis=0))*.80
    z0=np.ones_like(dx);L=np.sqrt(dx*dx+dy*dy+z0*z0)
    normal=image_from_values(ID+" tiny textile warp weft tangent height",.5+.5*np.dstack((-dx/L,-dy/L,z0/L)),T/"thread-grain-tangent.png","Non-Color")
    for k in ("canvas","edge","lower","thread"):
        a=M[k].node_tree;surface=a.nodes["Principled BSDF"]
        q=a.nodes.new("ShaderNodeUVMap");q.uv_map="Repeat textile grain"
        r=a.nodes.new("ShaderNodeTexImage");r.image=rough;a.links.new(q.outputs["UV"],r.inputs["Vector"])
        a.links.new(r.outputs["Color"],surface.inputs["Roughness"])
        g=a.nodes.new("ShaderNodeTexImage");g.image=normal;a.links.new(q.outputs["UV"],g.inputs["Vector"])
        k0=a.nodes.new("ShaderNodeNormalMap");k0.uv_map=q.uv_map;k0.inputs["Strength"].default_value=.37
        a.links.new(g.outputs["Color"],k0.inputs["Color"]);a.links.new(k0.outputs["Normal"],surface.inputs["Normal"])
        if k=="canvas":
            z=a.nodes.new("ShaderNodeTexImage");z.image=rgb
            a.links.new(z.outputs["Color"],surface.inputs["Base Color"])

def mesh(n,g,keys):
    V,F,U,K=g;d=bpy.data.meshes.new(n);d.from_pydata(V,[],F);d.update()
    L=d.uv_layers.new(name="Original dyed stripe and hardware")
    G=d.uv_layers.new(name="Repeat textile grain")
    d.uv_layers.active_index=0
    for k in keys:d.materials.append(M[k])
    for j,p in enumerate(d.polygons):
        p.use_smooth=len(p.vertices)==4;p.material_index=K[j]
        for i,(u,v) in zip(p.loop_indices,U[j]):
            L.data[i].uv=(u,v);G.data[i].uv=(u*9.,v*10.2)
    b=bmesh.new();b.from_mesh(d);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(d);b.free()
    d.update();o=bpy.data.objects.new(n,d);bpy.context.scene.collection.objects.link(o);return o

def tree(o,W=None):
    t=o.matrix_world if W is None else W
    return BVHTree.FromPolygons([t@q.co for q in o.data.vertices],[tuple(p.vertices) for p in o.data.polygons])

def load(out,fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt=="blend":bpy.ops.wm.open_mainfile(filepath=str(out/(ID+".blend")),load_ui=False,use_scripts=False)
    else:bpy.ops.import_scene.gltf(filepath=str(out/(ID+".glb")),merge_vertices=True)
    bpy.context.view_layer.update()
    sc=bpy.context.scene;return sc,{o.name:o for o in sc.objects if o.type=="MESH"}

def audit(out,fmt):
    sc,O=load(out,fmt)
    if len(O)!=35:raise ValueError(f"missing true hardware, cloth/hems or false stage in export {len(O)}")
    nv=0
    for n,o in O.items():
        b=bmesh.new();b.from_mesh(o.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8)
        if b.calc_volume(signed=True)<=0 or any(not e.is_manifold for e in b.edges) or any(f.calc_area()<1.e-15 for f in b.faces):
            raise ValueError("non-volume fold, seam or hardware component "+n)
        if len(o.data.uv_layers)<1:raise ValueError("missing editable textile coordinates "+n)
        chi=len(b.verts)-len(b.edges)+len(b.faces)
        target=(-22 if "woven panel" in n else 0 if ("eyelet" in n or "hollow" in n) else
                452 if "upper doubled" in n else 448 if "lower whipping" in n else 2)
        if chi!=target:raise ValueError(f"real through-eyes, connected weight pocket or stitches lost {n,chi,target}")
        nv+=len(b.verts);b.free()
    v=np.array([tuple(o.matrix_world@c.co) for o in O.values() for c in o.data.vertices])
    dm=np.ptp(v,axis=0)*1e3
    if not (1641.<dm[0]<1715. and 88.<dm[1]<163. and 1853.<dm[2]<1875.):
        raise ValueError(f"unexpected clear hanging curtain size {dm}")
    get=lambda t:next(o for n,o in O.items() if t in n)
    S=tree(get("woven panel"));B=tree(get("hollow folded"))
    if not S.overlap(B):raise ValueError("folded sleeve is not stitched to the base sheet")
    flange=0;inside=0;clear=0;rim=[];hems=[];gap=[];contact=0;weights=0
    for i,u in enumerate(EYEX):
        Q=tree(get(f"spun eyelet {i+1:02d}"));R=tree(get(f"split ring {i+1:02d}"))
        if not Q.overlap(S) or Q.overlap(R) or R.overlap(S):raise ValueError(f"eyelet overlap/clear hanging ring issue {i}")
        contact+=1
        for m in (0.,.0042,.0081):
            for a in np.linspace(0,2*pi,8,endpoint=False):
                x,_,z=P(u+m*cos(a),EYE+m*sin(a),0.)
                if any(A.ray_cast((x,-.090,z),(0,1,0),.185)[0] is not None for A in (Q,S)):
                    raise ValueError(f"fabric or eyelet has blocked inlet {i,m,a}")
                clear+=1
        for a in np.linspace(0,2*pi,8,endpoint=False):
            x,_,z=P(u+.0180*cos(a),EYE+.0180*sin(a),0.)
            p=Q.ray_cast((x,-.094,z),(0.,1.,0.),.192)[0];q=Q.ray_cast((x,.104,z),(0.,-1.,0.),.205)[0]
            if p is None or q is None or not .0055<q[1]-p[1]<.0096:raise ValueError("rolled eyelet lacks both edge beads")
            flange+=1;rim.append((q[1]-p[1])*1e3)
        cx,cy,cz=location(u)
        for a in np.linspace(0.,2*pi,12,endpoint=False):
            y=ROD_CENTER[0]+ROD_RADIUS*cos(a)
            z=ROD_CENTER[1]+ROD_RADIUS*sin(a)
            p=(cx-.012,y,z)
            if R.ray_cast(p,(1,0,0),.024)[0] is not None or S.ray_cast(p,(1,0,0),.024)[0] is not None:
                raise ValueError("straight temporary rod circumference crosses a ring or fabric header")
            inside+=1
    for i,c in enumerate(WEIGHTS):
        T=tree(get(f"hem cartridge {i+1:02d}"))
        if B.overlap(T) or S.overlap(T):raise ValueError("weight punctures its sewn shadow pocket")
        for a in (-.064,-.030,0.,.032,.067):
            p=P(c+a,HEM-.006,.0012)
            ro=(p[0],p[1]-.020,p[2])
            rf=(p[0],p[1]+.020,p[2])
            a0=B.ray_cast(ro,(0,1,0),.040)[0];b0=B.ray_cast(rf,(0,-1,0),.04)[0]
            a1=T.ray_cast(ro,(0,1,0),.040)[0];b1=T.ray_cast(rf,(0,-1,0),.04)[0]
            if any(p is None for p in (a0,b0,a1,b1)) or not (a0[1]+.0011<a1[1]<b1[1]<b0[1]-.0011):
                raise ValueError("weight no longer lies inside both sides of sleeve")
            weights+=1;hems.append((b0[1]-a0[1])*1e3);gap.append(min(a1[1]-a0[1],b0[1]-b1[1])*1e3)
    if fmt=="glb":
        p=out/(ID+".glb")
        with p.open("rb") as f:
            a,b,n,l,k=struct.unpack("<4sIIII",f.read(20))
            if a!=b"glTF" or b!=2 or n!=p.stat().st_size:raise ValueError("invalid GLB binary")
            d=json.loads(f.read(l))
        ims=d.get("images",[])
        if len(ims)!=3 or any("bufferView" not in k for k in ims):raise ValueError("base, roughness and normal texture not portable")
        mat=next(m for m in d["materials"] if "oat tumbled" in m.get("name",""))
        if mat.get("normalTexture",{}).get("texCoord",0)!=1:
            raise ValueError("expected distinct stain/stripe UV and micro-textile UV in actual GLB")
    return dict(format=fmt,world_dimensions_mm=dm.round(3).tolist(),welded_mesh_vertices=nv,editable_components=len(O),
        real_eyelets_engaged_to_fabric=contact,unoccluded_dual_aperture_rays=clear,front_and_back_flared_seat_rays=flange,
        ring_axial_hang_clear_rays=inside,eyelet_cuff_width_mm=[round(min(rim),3),round(max(rim),3)],
        hidden_weight_pairs_total=len(WEIGHTS),core_side_shell_witnesses=weights,
        local_pocket_outside_depth_mm=[round(min(hems),3),round(max(hems),3)],
        hidden_weight_to_pocket_external_edge_min_mm=round(min(gap),3),no_water_or_tensile_validation=True)

def build(out):
    out.mkdir(parents=True,exist_ok=False);(out/".gitignore").write_text("*\n!.gitignore\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.scale_length=1.
    materials(out);O=[mesh(*p) for p in parts()]
    O[0]["scope"]="Original digital standalone tub/shower curtain. True grommets and editable hooks/sewn weight pocket. One authored hanging pose. No rod, liquid seal, material safety or actual weight performance."
    O[0]["references"]="IKEA LOEJTNANT sewn hem and Quiet Town Orient header photos; all fabric colors, stripe pattern, hem weights and source geometry are original."
    bpy.ops.object.select_all(action="SELECT");bpy.context.view_layer.objects.active=O[0]
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")))
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",use_selection=True,export_extras=True)
    for fmt in ("blend","glb"):
        p=audit(out,fmt);(out/("audit-"+fmt+".json")).write_text(json.dumps(p,indent=2)+"\n",encoding="utf8")
        print(ID+" "+fmt+" "+json.dumps(p),flush=True)

def box(n,p,d,c,b=0.):
    bpy.ops.mesh.primitive_cube_add(size=1.,location=p);o=bpy.context.object;o.name="Temporary stage "+n;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(c);o.hide_select=True
    if b:
        q=o.modifiers.new("glaze edge","BEVEL");q.width=b;q.segments=3
    return o

def rod(length,c):
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=ROD_RADIUS,depth=length,
        location=(0.,*ROD_CENTER),rotation=(0.,pi/2,0.))
    o=bpy.context.object;o.name="Temporary stage neutral rod not exported";o.data.materials.append(c)
    for q in o.data.polygons:q.use_smooth=len(q.vertices)==4
    return o

def setting(view):
    q=shade("rod","set dressing quiet powder bronze",(.103,.081,.069),.63,.54)
    rod(2.023 if view!="header" else 1.280,q)
    if view!="bath":return
    c=shade("wall","bath tile gap warm grey",(.152,.126,.101),.83,0.)
    box("back wall",(0.,.331,1.12),(3.5,.050,2.45),c,0.)
    tiles=[shade("tile"+str(i),"stage only almond earthenware",p,.70,.0)
           for i,p in enumerate(((.221,.172,.137),(.235,.192,.154),(.223,.190,.165),(.190,.171,.141),(.247,.202,.166)))]
    for j in range(9):
        for i in range(-6,7):
            x=i*.252+.126*(j%2);z=.142+j*.263
            box("tile field",(x,.294,z),(.2477,.026,.2587),tiles[(3*i+2*j+i*j)%len(tiles)],.0017)
    d=shade("sill","quiet warm limestone rim at opening",(.213,.160,.119),.62,0.)
    box("lower wall sill",(0.,-.135,.031),(2.36,.113,.056),d,.011)
    left=shade("left","toasted limestone return",(.173,.139,.106),.74,0.)
    box("left partition margin",(-1.25,.193,1.12),(.23,.524,2.28),left,.014)

def render(out,fmt,view,px,spp):
    d=out/f"{fmt}-{view}-{px}.png"
    if d.exists():raise FileExistsError(d)
    sc,O=load(out,fmt);cam=studio(sc)
    f=next(o for o in sc.objects if o.type=="MESH" and o not in O.values())
    m=f.data.materials[0].node_tree.nodes["Principled BSDF"]
    m.inputs["Base Color"].default_value=(.101,.078,.061,1.);m.inputs["Roughness"].default_value=.93
    m.inputs["Specular IOR Level"].default_value=.21
    f.location.z=-.009
    if view in ("hero","header","bath"):setting(view)
    if view=="hem":
        # Solid curtain remains as backdrop; only the channel cover drifts away
        # in this optional exploded illustration, no geometry edits are saved.
        for k,o in O.items():
            if "hollow folded" in k:o.location+=Vector((0.,-.056,-.031))
    V={"hero":((.935,-3.544,1.679),(0.,.005,.976),2.485,.88),
       "header":((.106,-.583,2.085),(.002,.010,1.823),.603,.73),
       "bath":((1.130,-3.349,1.672),(-.049,.005,.985),2.60,.89),
       "hem":((.464,-1.016,.428),(.114,-.0008,.103),.786,.58)}
    P,A,S,R=V[view]
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure={"hero":-1.58,"header":-1.83,"bath":-1.55,"hem":-1.49}[view]
    w=sc.world.node_tree.nodes["Background"];w.inputs["Strength"].default_value=.18
    w.inputs["Color"].default_value=(.266,.228,.198,1.)
    za=1.49 if view in ("hero","bath") else 1.91 if view=="header" else .338
    for o in sc.objects:
        if o.type!="LIGHT":continue
        if o.location.x<0:
            o.location=(-1.13,-1.24,za+.79) if view in ("hero","bath") else (-.355,-.442,za+.283)
            o.data.energy=381. if view in ("hero","bath") else 44.5
            o.data.size=.781 if view in ("hero","bath") else .308
            o.data.size_y=.619 if view in ("hero","bath") else .171
            o.data.color=(1.,.902,.793)
        elif o.location.y>0:
            o.location=(1.23,.02,za+.71) if view in ("hero","bath") else (.305,.033,za+.228)
            o.data.energy=229. if view in ("hero","bath") else 26.
            o.data.size=.934 if view in ("hero","bath") else .247
            o.data.size_y=.409 if view in ("hero","bath") else .101
            o.data.color=(.876,.938,1.)
        else:
            o.location=(1.03,-1.57,za-.55) if view in ("hero","bath") else (.330,-.499,za+.054)
            o.data.energy=113. if view in ("hero","bath") else 8.4
            o.data.size=.815 if view in ("hero","bath") else .235
            o.data.size_y=.429 if view in ("hero","bath") else .151
        orient(o,A)
    cam.location=P;orient(cam,A);cam.data.type="ORTHO";cam.data.ortho_scale=S
    sc.render.resolution_x=px;sc.render.resolution_y=round(px*R);sc.cycles.samples=spp
    sc.render.filepath=str(d);bpy.ops.render.render(write_still=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","header","bath","hem"),default="hero")
    p.add_argument("--size",type=int,default=1280);p.add_argument("--samples",type=int,default=64)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 400<=a.size<=4096 or not 1<=a.samples<=256:
        p.error("invalid revision or render quality")
    project=a.project.resolve()
    if not (project/"DOT_TASK.md").is_file():p.error("use the actual local project")
    out=project/"assets"/"Studio"/ID/a.revision
    if a.operation=="build":build(out)
    elif a.operation=="audit":print(ID+" "+json.dumps(audit(out,a.format),indent=2))
    else:render(out,a.format,a.view,a.size,a.samples)

if __name__=="__main__":main()
