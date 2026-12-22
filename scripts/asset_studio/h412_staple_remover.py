"""H412 / Bruma: spring-return, nested four-jaw staple remover.
Functional morphology reference: Swingline Deluxe Staple Remover, S7038101;
https://www.swingline.com/p/staplers/stapling-accessories/deluxe-staple-remover-extra-wide-steel-jaws-black-s7038101q/
Original home-office object in lavender overmold, honey TPE seats and satin nickel.
Edit separate jaws, shoulders, cushion pads, axle and torsion spring. Geometric
proof of nested staple envelope only, not force, paper stripping or end life.
CLI: -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|closed [px] [spp]
"""
import json,math,re,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H412"
KEY="Squeeze nested jaws around staple"
AXLE="13 Through hinge pin"
SPRING="14 Torsion spring and forming legs"
MS="Mist lilac molded nylon"
MG="Pale tan microgrip"
MJ="Champagne satin jaw steel"
MA="Low gloss bronze hitch"
MSC="Bronze return spring"
YP=11.40
OPEN={1:math.radians(-10.7),-1:math.radians(7.8)}
CENTERS={1:3.67,-1:5.49}
THICK=.96
AXLE_R=1.57
BORE=1.72
Z0=0.

def components(side):
    p=(1 if side>0 else 7)
    t=("Upper" if side>0 else "Lower")
    return (f"{p:02} {t} left jaw",f"{p+1:02} {t} right jaw",
            f"{p+2:02} {t} welded cross tie",f"{p+3:02} {t} lilac shroud",
            f"{p+4:02} {t} tactile grip")

def expected():
    ans={AXLE:MA,SPRING:MSC}
    for s in (1,-1):ans.update(dict(zip(components(s),(MJ,MJ,MJ,MS,MG))))
    return ans

def plain(name,c,r,metal=0.):
    a=bpy.data.materials.new(name);a.diffuse_color=(*c,1);a.use_nodes=True
    nd=a.node_tree.nodes["Principled BSDF"].inputs
    nd["Base Color"].default_value=(*c,1);nd["Roughness"].default_value=r;nd["Metallic"].default_value=metal
    return a

def grip(out):
    rng=np.random.default_rng(412419)
    macro=lattice(rng,37);m=lattice(rng,307);fine=lattice(rng,683)
    tone=1+.042*macro+.018*m+.006*fine
    return material(out,MG,tone[...,None]*np.array([.628,.432,.301],np.float32),
                    .704+.035*m+.013*macro,.0048*m+.0009*fine,37.5)

def rounded(w,d,r,n=18):
    P=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        P.extend(np.c_[u*(w/2-r)+r*np.cos(a),v*(d/2-r)+r*np.sin(a)])
    return np.asarray(P)

def loop_on_rect(w,l,r,x,y,z):
    a=rounded(w,l,r)
    return np.c_[a[:,0]+x,a[:,1]+y,np.full(len(a),z)]

def pre_pose(P,side,t):
    V=np.asarray(P).copy()
    theta=OPEN[side]*(1.-t)
    c,s=math.cos(theta),math.sin(theta)
    y=V[...,1].copy()-YP;z=V[...,2].copy()
    V[...,1]=YP+c*y-s*z
    V[...,2]=s*y+c*z
    return V

def state(P,side,t):
    V=pre_pose(P,side,t);V[...,2]+=Z0
    return V

def around_pin_rows(rz,n=96):
    a=np.arange(n)*math.tau/n
    return np.asarray([np.c_[np.full(n,x),YP+r*np.cos(a),r*np.sin(a)] for r,x in rz])

def plate_rows(w,d,r,y,z,depth,b):
    a=[]
    for k,t in ((b,0),(.37*b,.18*b),(0.,b),(0.,depth-b),(.37*b,depth-.18*b),(b,depth)):
        a.append(loop_on_rect(w-k*2,d-k*2,r-k,0,y,z+t))
    return np.asarray(a)

def catmull(P,n=7):
    R=[]
    for i in range(len(P)):
        a,b,c,d=[P[(i+k)%len(P)] for k in (-1,0,1,2)]
        for t in np.arange(n)/n:
            R.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t*t*t))
    return np.asarray(R)

def jaw_rows(x,side):
    outline=np.asarray(((17.5,0.),(17.11,2.71),(15.61,4.38),(13.3,5.28),(7.4,5.64),
       (.0,5.59),(-8.,4.93),(-14.4,4.03),(-20.1,2.64),(-22.72,1.31),
       (-23.90,.19),(-24.31,-.59),(-24.09,-.94),(-23.52,-.91),(-22.63,-.60),
       (-21.15,-.18),(-19.12,.21),(-16.62,.64),(-12.61,1.12),(-8.30,1.34),
       (-4.00,1.26),(2.,.90),(5.88,.49),(7.55,-1.01),(8.68,-2.72),(10.23,-3.82),
       (12.15,-4.21),(14.57,-4.01),(16.41,-3.10)))
    a=catmull(outline,6)
    tangent=np.roll(a,-1,axis=0)-np.roll(a,1,axis=0)
    L=np.linalg.norm(tangent,axis=1)
    n=np.c_[tangent[:,1]/L,-tangent[:,0]/L]
    R=[]
    for dx,lip in ((-.48,.112),(-.442,.044),(-.374,0.),(.374,0.),(.442,.044),(.48,.112)):
        c=a-lip*n
        R.append(np.c_[np.full(len(c),x+dx),c[:,0],side*c[:,1]])
    return np.asarray(R)

def tie_rows(side):
    return plate_rows((2*CENTERS[side]+.76),15.6,1.8,1.85,3.13,2.68,.51)*np.array([1.,1.,side])

def shroud_rows(side):
    R=[]
    w,h,r=(19.35,34.8,8.65) if side>0 else (17.3,32.2,7.9)
    for k,z in ((1.05,4.58),(.48,4.70),(.11,5.14),(0.,5.81),(.21,7.56),(.61,8.24),(1.37,8.85)):
        P=loop_on_rect(w-2*k,h-2*k,r-k,0,.88,z)
        x,y=P[:,:2].T
        P[:,2]+=.55*np.clip((.5+y/34.),0.,1.)-.46*(x/(w/2))**2
        P[:,2]*=side
        R.append(P)
    return np.asarray(R)

def pad_rows(side):
    R=[]
    w,h,r= (15.5,23.0,6.7) if side>0 else (13.85,22.0,5.9)
    for k,z in ((.60,8.52),(.19,8.68),(.00,9.01),(.13,9.53),(.56,9.92),(1.05,10.13)):
        P=loop_on_rect(w-2*k,h-2*k,r-k,0,-1.41,z)
        x,y=P[:,:2].T
        delta=.25*np.clip((y+11)/20.,0,1)-.62*(x/(w/2))**2
        P[:,2]=side*(P[:,2]+delta)
        R.append(P)
    return np.asarray(R)

def grip_pins(side):
    # The tiny ribs are physical, blended into the soft pad, and terminate short of its edge.
    for i in range(6):
        y=-9.10+i*2.10
        width=8.2+.72*min(i,5-i)
        R=plate_rows(width,.48,.235,y,9.7,.43,.088)
        R[:,:,2]+=.25*np.clip((y+11)/20,0,1)
        R[:,:,2]-=.62*(R[:,:,0]/((15.5 if side>0 else 13.85)/2.))**2
        R[:,:,2]*=side
        yield R

def spring_curve(pose):
    u=np.linspace(0,1,281)
    lo=OPEN[-1]*(1.-pose);hi=OPEN[1]*(1.-pose)
    phi=-math.pi/2+u*math.tau*4.5+lo*(1-u)+hi*u
    X=-2.27+4.54*u
    rr=2.54
    mid=np.c_[X,YP+rr*np.cos(phi),rr*np.sin(phi)]
    def cubic(A,B,C,D):
        t=np.linspace(0,1,31)[:,None];k=1-t
        return k**3*A+3*k*k*t*B+3*k*t*t*C+t**3*D
    ends=[]
    for i,(s,idx,sgn) in enumerate(((-1,0,1),(1,-1,-1))):
        T=mid[idx+sgn]-mid[idx]
        T/=np.linalg.norm(T)
        end=pre_pose(np.array([mid[idx,0]+(.19 if i==0 else -.19),.75,s*4.30]),s,pose)
        inner=pre_pose(np.array([mid[idx,0]+(.19 if i==0 else -.19),3.23,s*3.94]),s,pose)
        z=cubic(mid[idx],mid[idx]-1.48*T,inner,end)
        ends.append(z)
    return np.r_[ends[0][:0:-1],mid,ends[1][1:]]

def wire_rows(C,r,n=18):
    delta=np.gradient(C,axis=0);T=delta/np.linalg.norm(delta,axis=1)[:,None]
    basis=np.tile((1.,0.,0.),(len(C),1))
    N=basis-(basis*T).sum(axis=1)[:,None]*T;N/=np.linalg.norm(N,axis=1)[:,None]
    B=np.cross(T,N)
    a=np.arange(n)*math.tau/n
    return C[:,None,:]+r*(np.cos(a)[None,:,None]*N[:,None,:]+np.sin(a)[None,:,None]*B[:,None,:])

def mesh_data(rows):
    J,n=rows.shape[:2]
    P=rows.reshape(-1,3);f=[tuple(reversed(range(n)))];UV=[]
    planar=lambda i:(P[i,0]/44.+.5,P[i,1]/44.+.5)
    UV.extend(planar(i) for i in f[0])
    W=np.r_[0,np.cumsum(np.linalg.norm(np.diff(rows,axis=0),axis=2).mean(axis=1))]
    W/=W[-1]
    for i in range(J-1):
        for j in range(n):
            m=(j+1)%n;f.append((i*n+j,i*n+m,(i+1)*n+m,(i+1)*n+j))
            UV.extend(((W[i],j/n),(W[i],(j+1)/n),(W[i+1],(j+1)/n),(W[i+1],j/n)))
    f.append(tuple((J-1)*n+j for j in range(n)));UV.extend(planar(i) for i in f[-1])
    return P,f,UV

def recalc(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(name,rows,mat,close=None):
    P,F,U=mesh_data(rows)
    if "shroud" in name or "tactile grip" in name:
        J,n=rows.shape[:2];extra=rows[[0,-1]].mean(axis=1)
        extra[:,2]+=(.0,.42 if extra[1,2]>extra[0,2] else -.42)
        if close is not None:
            Q=close.reshape(-1,3);ect=close[[0,-1]].mean(axis=1);ect[:,2]+=(0.,.42 if ect[1,2]>ect[0,2] else -.42)
            close=np.r_[Q,ect]
        P=np.r_[P,extra]
        F=F[1:-1];U=U[n:-n]
        for k in range(n):
            j=(k+1)%n
            for e,ofs,(b,c) in ((0,0,(j,k)),(1,(J-1)*n,(k,j))):
                ids=(J*n+e,ofs+b,ofs+c)
                F.append(ids);U.extend((P[i,0]/44.+.5,P[i,1]/44.+.5) for i in ids)
    m=bpy.data.meshes.new(name);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid sourced geometry "+name)
    if mat:
        m.materials.append(mat)
        m.uv_layers.new(name="Bruma measured UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:
            f.material_index=0;f.use_smooth=len(f.vertices)==4 or "shroud" in name or "tactile grip" in name
    recalc(m)
    o=bpy.data.objects.new(name,m);bpy.context.scene.collection.objects.link(o)
    if close is not None:set_morph(o,close.reshape(-1,3))
    return o

def set_morph(o,points):
    o.shape_key_add(name="Basis");k=o.shape_key_add(name=KEY)
    if len(k.data)!=len(points):raise ValueError("Incorrect morph point count")
    k.data.foreach_set("co",(points*.001).astype(np.float32).ravel());k.value=0.

def drill_jaw(o,x,mat):
    C=around_pin_rows(((BORE,x-1.4),(BORE,x+1.4)),100)
    C[...,2]+=Z0
    k=mesh("Temporary blank bore",C,None)
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    mod=o.modifiers.new("Real through-bored pivot hole","BOOLEAN");mod.solver="EXACT";mod.object=k
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(k,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    # Bronze axle holes stay coaxial at all poses; base map is created from the same edit mesh.
    recalc(o.data)
    raw=np.array([tuple(v.co) for v in o.data.vertices])*1000.;raw[:,2]-=Z0
    for v,co in zip(o.data.vertices,state(raw,np.sign(o["half"]),0.)*.001):v.co=co
    raw[:,2]+=Z0
    set_morph(o,raw)

def ridgename(s,i):return f"{'2' if s>0 else '3'}{i} {'Upper' if s>0 else 'Lower'} microgrip rib"

def assemble(out):
    global Z0
    Z0=-float(pre_pose(pad_rows(-1),-1,0.)[:,:,2].min())+.007
    m=plain(MS,(.288,.230,.358),.455)
    g=grip(out);steel=plain(MJ,(.409,.392,.370),.305,.80)
    axle=plain(MA,(.390,.290,.183),.313,.74)
    bronze=plain(MSC,(.356,.234,.138),.345,.76)
    for s in (1,-1):
        ln,rn,t,shell,pad=components(s)
        for name,sgn in ((ln,-1),(rn,1)):
            x=sgn*CENTERS[s]
            a=jaw_rows(x,s);a[...,2]+=Z0
            ob=mesh(name,a,steel);ob["half"]=s
            drill_jaw(ob,x,steel)
        for name,R,M in ((t,tie_rows(s),steel),(shell,shroud_rows(s),m),(pad,pad_rows(s),g)):
            mesh(name,state(R,s,0),M,state(R,s,1))
        for i,R in enumerate(grip_pins(s)):
            mesh(ridgename(s,i),state(R,s,0),g,state(R,s,1))
    Q=around_pin_rows(((1.02,-6.52),(1.63,-6.43),(1.82,-6.25),(1.79,-6.06),
        (AXLE_R,-5.99),(AXLE_R,5.99),(1.79,6.06),(1.82,6.25),(1.63,6.43),(1.02,6.52)))
    Q[...,2]+=Z0;mesh(AXLE,Q,axle)
    Q=wire_rows(spring_curve(0),.228);Q1=wire_rows(spring_curve(1),.228)
    Q[...,2]+=Z0;Q1[...,2]+=Z0;mesh(SPRING,Q,bronze,Q1)
    bpy.context.scene["H412 rest hinge height mm"]=Z0

def outdir(tag):
    if not re.fullmatch(r"r[0-9]{2}",tag) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN from main house-building project")
    return Path.cwd()/"assets"/"Studio"/ASSET/tag

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True,
                             export_extras=True)

def readmesh(o,mode,want):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=want or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Bad material or UV "+o.name)
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me=ev.to_mesh();b=bmesh.new();b.from_mesh(me);b.transform(o.matrix_world);ev.to_mesh_clear()
    if mode=="glb" and any(not e.is_manifold for e in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    F=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    T=sum(f.calc_area()<1.e-14 for f in b.faces)
    V=b.calc_volume(signed=True)
    if F or T or V<=0:raise ValueError("Open/invalid reopened part "+str((o.name,F,T,V)))
    P=np.asarray([tuple(v.co) for v in b.verts])*1000.
    R=BVHTree.FromBMesh(b);b.free()
    return P,R

def cast(tree,O,F,maxdist=100.):
    p,_,_,r=tree.ray_cast(Vector(O)*.001,Vector(F),maxdist*.001)
    return None if p is None else r*1000.

def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    names=expected();names.update({ridgename(s,i):MG for i in range(6) for s in (1,-1)})
    if set(names)!=set(O):raise ValueError("Part names changed "+str(set(names)^set(O)))
    K={}
    for n in names:
        if n==AXLE:continue
        kb=O[n].data.shape_keys
        if kb is None or kb.key_blocks.get(KEY) is None:raise ValueError("Missing squeeze pose "+n)
        K[n]=kb.key_blocks[KEY]
        if abs(K[n].value)>1e-6:raise ValueError("Default must be open")
    ax,axT=readmesh(O[AXLE],mode,MA)
    zg=(ax[:,2].min()+ax[:,2].max())/2.
    result=[]
    for pose in (0.,.5,1.):
        for k in K.values():k.value=pose
        bpy.context.view_layer.update()
        allg={n:readmesh(O[n],mode,names[n]) for n in O if n!=AXLE}
        lower=components(-1);upper=components(1)
        sep=[];axgap=[]
        for i,s in enumerate((-1,1)):
            pair=components(s);other=components(-s)
            for j,side in enumerate((-1,1)):
                P,T=allg[pair[j]];Q,S=allg[other[j]]
                if T.overlap(S) or T.overlap(axT):
                    raise ValueError("Opposing jaw or through pin interference "+str((pose,s,j)))
                if not T.overlap(allg[pair[2]][1]):raise ValueError("Jaw is not seated in its spot-welded tie")
                if s==1:
                    sep.append(float(np.min(P[:,0])-np.max(Q[:,0]) if side<0 else np.min(Q[:,0])-np.max(P[:,0])))
                for f in np.linspace(.012,math.tau+.012,24,endpoint=False):
                    D=(0.,math.cos(f),math.sin(f))
                    r=cast(T,(side*CENTERS[s],YP,zg),D,3.)
                    q=cast(axT,(side*CENTERS[s],YP,zg),D,3.)
                    if not r or not q or not .11<r-q<.20:raise ValueError("Hinge bore fitted poorly "+str((pose,s,r,q)))
                    axgap.append(r-q)
        sw,st=allg[SPRING];r=np.linalg.norm(sw[:,1:]-np.array([YP,zg]),axis=1)
        if st.overlap(axT) or not 2.25<float(r.min())<2.42:
            raise ValueError("Return spring interferes with pivot")
        spring_anchor=[bool(st.overlap(allg[p[2]][1])) for p in (upper,lower)]
        if not all(spring_anchor):raise ValueError("Torsion spring ends fail to seat "+str(spring_anchor))
        # At fixed world y near the jaw tips, check actual closing ELEVATION and staple crown width.
        # Open tips are yawed out of this slice, so acquire their projected envelope from real vertices.
        tips=lambda name: allg[name][0][allg[name][0][:,1] < -21.5]
        lower_pts=[tips(k) for k in lower[:2]];upper_pts=[tips(k) for k in upper[:2]]
        low=max(float(p[:,2].max()) for p in lower_pts)
        high=min(float(p[:,2].min()) for p in upper_pts)
        span=float(max(p[:,0].max() for p in lower_pts)-min(p[:,0].min() for p in lower_pts))
        gap=high-low
        if not .73<min(sep)<=max(sep)<1.00 or not 11.78<span<12.13:
            raise ValueError("Staple lane outside 12.7 mm crown "+str((pose,sep,span)))
        if pose==0 and not 6.0<gap<10.:raise ValueError("Mouth did not open")
        if pose==1 and not -2.2<gap<-1.5:raise ValueError("Claws do not interleave")
        if pose==0:
            rest=min(np.min(allg[n][0][:,2]) for n in allg)
            if not -.18<rest<.05:raise ValueError("Wrong tabletop footing "+str(rest))
        result.append(dict(squeezed=pose,vertical_projected_tip_gap_mm=gap,outer_tip_span_mm=span,
                           staple_envelope_side_clearance_mm=(12.7-span)/2,
                           nested_side_slip_mm=sep,axle_radial_clearance_mm=min(axgap),
                           coil_min_axis_radius_mm=float(r.min()),spring_seats_joined=spring_anchor))
    report=dict(status="passed",format=mode,separate_parts=len(O),shape_channels=len(K),
                states=result,scope="No extraction force, paper wear, or life measured.")
    with (out/("h412-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def scene_use(sc,obs):
    # Pivot tool nose down toward the staged paper, independently of export asset.
    phi=math.radians(43.)
    R=Matrix.Rotation(phi,4,"X")
    for o in obs:o.matrix_world=R@o.matrix_world
    bpy.context.view_layer.update()
    a=[]
    for o in obs:
        ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m=ev.to_mesh()
        a.extend((ev.matrix_world@v.co) for v in m.vertices);ev.to_mesh_clear()
    lo=min(v.z for v in a)
    for o in obs:o.location.z+=.00135-lo
    bpy.context.view_layer.update()
    jaw=next(o for o in obs if o.name==components(-1)[0])
    e=jaw.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    j=np.asarray([tuple(e.matrix_world@v.co) for v in m.vertices])*1000.;e.to_mesh_clear()
    tip=j[np.argmin(j[:,1])]
    py=float(tip[1])-.20
    height=min(float(tip[2])-.18,1.60)
    height=max(height,.42)
    paper=plain("Photo only ivory paper stack",(.726,.675,.593),.87)
    ink=plain("Photo only light slate ruling",(.385,.405,.426),.85)
    staple=plain("Photo only nickel paper staple",(.647,.582,.480),.33,.72)
    for i in range(4):
        rr=plate_rows(52.,39.,2.0,py-15.,.09+i*height/4.,.13,.035)
        mesh("Photo only writing sheet "+str(i),rr,paper)
    zz=.09+3*height/4.+.13
    for k in range(5):
        rr=plate_rows(28.+k%2*5,.27,.128,py-6-k*4.,zz,.058,.018)
        mesh("Photo only sheet ruling "+str(k),rr,ink)
    for k in (-1,1):
        rr=plate_rows(.39,.47,.158,py,zz-.37,.77,.085);rr[...,0]+=k*6.15
        mesh("Photo only staple hidden leg "+str(k),rr,staple)
    mesh("Photo only staple crown",plate_rows(12.70,.52,.239,py,zz+.185,.31,.067),staple)

def render(out,mode,view,w="1920",spp="64"):
    shots={"hero":((-.081,-.093,.079),(0.,-.003,.014),.062),
           "detail":((-.048,-.116,.031),(0.,-.009,.012),.046),
           "closed":((.053,-.106,.025),(0.,-.010,.012),.049),
           "use":((-.105,-.108,.080),(0.,-.011,.017),.086)}
    p,t,sz=shots[view];file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ASSET,mode);objects=[o for o in sc.objects if o.type=="MESH"]
    if view in ("closed","use"):
        for o in objects:
            if o.data.shape_keys and o.data.shape_keys.key_blocks.get(KEY):
                o.data.shape_keys.key_blocks[KEY].value=1. if view=="closed" else .64
        bpy.context.view_layer.update()
    if view=="closed":
        z=min((o.matrix_world@v.co).z for o in objects
              for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices)
        for o in objects:o.location.z-=z
    if view=="use":scene_use(sc,objects)
    cam=studio(sc);cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=sz;cam.data.clip_start=.001
    gray=bpy.data.materials.get("Temporary - matte gray")
    if gray:gray.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.302,.324,.253,1.)
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def main(tag,action,*args):
    out=outdir(tag)
    if action=="build" and not args:return build(out)
    if action=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(out,args[0])
    if action=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(out,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|closed [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
