"""H422 / Lissi: A4 edge-lit drawing and tracing pad with fold-away tilt feet.
Class/working format reference only: https://www.huion.com.au/product-page/huion-a4-led-light-pad
Original mist olive shell, fossil bronze edge, layered work surface and fixed
scale. Original botanical proof shown in a separate staging view. Geometric/
material representation; no electrical, luminous performance or power claims.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|use|tilt|hero-dusk|use-dusk [px] [spp]
"""
import math,sys,re,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION,save_image
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ASSET="H422"
BASE="01 Olive drawn rear tray"
FRAME="02 Sand bezel surrounding active window"
GLASS="03 Matte tracing platen acrylic"
EMIT="04 Opal emitting diffuser"
GUIDE="05 Clear internal light guide"
BACK="06 Light tray reflector insert"
MARKS="07 Metric registration ruler marks"
PORT="08 Recessed rear USB power liner"
PORTIN="09 Floating power connector tongue"
CTRL="10 Low warm bronze touch dimmer"
PEN="11 Front resting rail"
PADS=("12 Front left seating foot","13 Front right seating foot","14 Rear left seating foot","15 Rear right seating foot")
STAND=("16 Left fold-out foot","17 Right fold-out foot")
TIPS=("18 Left leaf foot resting tip","19 Right leaf foot resting tip")
COVER=("20 Bronze left heel journal","21 Bronze right heel journal")
VARY="Open the two tilting support feet"
GREEN="Moss gray drawn base"
SAND="Soft sandstone bezel"
ACRYL="Satin clear contact acrylic"
LIT="Relaxed neutral opal diffuser"
EDGE="Frosted light guide"
REFLECT="Warm white reflector"
INK="Dark gray rule markings"
BRASS="Champagne anodized bronze"
REAR="Moss gray connector well"
GUM="Dry graphite seating polymer"
WIDTH=312.40
DEPTH=221.40
CY=0.
TOP=8.05
AY=101.32
AZ=1.51
ANGLE=math.radians(67.0)
XX=(-111.,111.)

def expected():
    M={BASE:GREEN,FRAME:SAND,GLASS:ACRYL,EMIT:LIT,GUIDE:EDGE,BACK:REFLECT,MARKS:INK,
       PORT:REAR,PORTIN:BRASS,CTRL:BRASS,PEN:GUM}
    M.update({n:GUM for n in (*PADS,*TIPS)})
    M.update({n:GREEN for n in STAND});M.update({n:BRASS for n in COVER})
    return M

def flat(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);a.use_nodes=True
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def fine_shell(out):
    r=np.random.default_rng(422183);a=lattice(r,37);b=lattice(r,251);g=lattice(r,579)
    C=(1+.033*a+.022*b-.014*np.maximum(g-1.6,0))[...,None]*np.array([.627,.549,.420],np.float32)
    return material(out,SAND,C,.49+.035*b+.021*a,.0061*b+.0028*g,346.)

def rr(w,d,r,n=19):
    q=[]
    for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
        z=np.linspace(i*math.pi/2,(i+1)*math.pi/2,n)
        q.extend(np.c_[u*(w/2-r)+r*np.cos(z),v*(d/2-r)+r*np.sin(z)])
    return np.asarray(q)

def loft(p,xy=(0.,0.)):
    Q=[]
    for w,d,r,z in p:
        a=rr(w,d,r)+np.array(xy);Q.append(np.c_[a,np.full(len(a),z)])
    return np.asarray(Q)

def plate(w,d,r,xy,z,t,b):
    return loft([(w-2*k,d-2*k,r-k,z+a) for k,a in ((b,0),(.37*b,.18*b),(0.,b),(0.,t-b),(.37*b,t-.19*b),(b,t))],xy)

def lower():
    return loft(((345.30,247.49,13.92,1.57),(348.21,250.38,14.66,1.73),
     (350.20,252.18,15.22,2.28),(350.78,252.72,15.71,3.19),(350.63,252.58,15.71,5.35),
     (350.13,252.16,15.65,6.17),(348.65,250.67,15.01,6.43),(345.98,248.0,13.89,6.42),
     (344.82,246.76,13.22,6.11),(343.97,245.9,12.94,5.75),(343.02,244.96,12.31,3.19),
     (341.61,243.54,11.84,2.81),(340.15,242.01,11.07,2.75)))

def bezel():
    return loft(((349.08,251.07,15.05,5.83),(350.29,252.25,15.62,6.03),
     (350.52,252.43,15.76,6.48),(350.49,252.38,15.74,7.49),(349.83,251.72,15.43,8.12),
     (348.20,250.05,14.67,8.37),(315.2,224.61,10.62,8.35),
     (313.53,222.93,9.86,8.17),(313.14,222.23,9.48,7.93),(313.07,222.11,9.44,6.15),
     (313.35,222.39,9.56,5.94),(341.73,241.82,12.93,5.86)),(0.,CY*.12))

def spinx(x,w,y,z,r):
    t=np.arange(80)*math.tau/80
    return np.asarray([np.c_[np.full(len(t),X),y+R*np.cos(t),z+R*np.sin(t)] for X,R in
        ((x-w/2,r*.75),(x-w/2+.12,r*.91),(x-w/2+.34,r),(x+w/2-.34,r),
          (x+w/2-.12,r*.91),(x+w/2,r*.75))])

def fold(Q):
    P=np.asarray(Q).copy();c,s=math.cos(ANGLE),math.sin(ANGLE)
    y=P[...,1].copy()-AY;z=P[...,2].copy()-AZ
    P[...,1]=AY+c*y-s*z
    P[...,2]=AZ+s*y+c*z
    return P

def byg(P):return np.asarray(P)[...,[0,2,1]]

def data(A,ring=False):
    j,n=A.shape[:2];P=A.reshape(-1,3);F=[];U=[]
    uv=lambda i:(.5+P[i,0]/358.,.5+P[i,1]/256.)
    if not ring:
        F.append(tuple(reversed(range(n))));U.extend(uv(i) for i in F[-1])
    for i in range(j if ring else j-1):
        k=(i+1)%j
        for l in range(n):
            q=(l+1)%n;f=(i*n+l,i*n+q,k*n+q,k*n+l);F.append(f)
            U.extend((uv(t) for t in f))
    if not ring:
        F.append(tuple((j-1)*n+i for i in range(n)));U.extend(uv(i) for i in F[-1])
    return P,F,U

def recal(m):
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()

def mesh(n,rows,mat=None,ring=False,other=None):
    P=[];F=[];U=[]
    for A in rows:
        q,f,u=data(A,ring)
        F.extend(tuple(len(P)+i for i in z) for z in f);P.extend(q.tolist());U.extend(u)
    m=bpy.data.meshes.new(n);m.from_pydata((np.asarray(P)*.001).tolist(),[],F)
    if m.validate():raise ValueError("Bad source mesh "+n)
    if mat:
        m.materials.append(mat);m.uv_layers.new(name="Lissi XY calibration UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
        for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4
    recal(m)
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    if other is not None:
        o.shape_key_add(name="Basis")
        k=o.shape_key_add(name=VARY)
        k.data.foreach_set("co",(np.asarray(other)*.001).astype(np.float32).ravel());k.value=0.
    return o

def cut(o,P,mat):
    c=mesh("Temporary power port clearance",[P])
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    m=o.modifiers.new("Visible machine pocket","BOOLEAN");m.solver="EXACT";m.object=c
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(c,do_unlink=True)
    o.data.materials.clear();o.data.materials.append(mat)
    for f in o.data.polygons:f.material_index=0
    recal(o.data)

def holes():
    return byg(plate(11.13,3.82,1.41,(-101.8,4.42),118.85,11.31,.29))

def assemble(out):
    S=fine_shell(out)
    W=flat(GREEN,(.229,.279,.235),.49,.11);G=flat(ACRYL,(.878,.908,.846),.37)
    D=flat(LIT,(.832,.833,.674),.52);E=flat(EDGE,(.700,.814,.775),.31);R=flat(REFLECT,(.883,.846,.754),.61)
    I=flat(INK,(.282,.282,.225),.758);M=flat(BRASS,(.513,.414,.280),.36,.70)
    B=flat(REAR,(.146,.166,.146),.61);P=flat(GUM,(.085,.084,.074),.76)
    for v,trans in ((G,.91),(E,.82)):
        q=v.node_tree.nodes["Principled BSDF"].inputs;q["Transmission Weight"].default_value=trans
        q["IOR"].default_value=1.46
    q=D.node_tree.nodes["Principled BSDF"].inputs
    q["Emission Color"].default_value=(.949,.925,.739,1.);q["Emission Strength"].default_value=.65
    a=mesh(BASE,[lower()],W);cut(a,holes(),W)
    mesh(FRAME,[bezel()],S,True)
    mesh(BACK,[plate(313.0,221.7,8.9,(0.,CY),2.69,.55,.15)],R)
    mesh(GUIDE,[plate(312.52,221.69,8.94,(0.,CY),3.23,1.78,.18)],E)
    mesh(EMIT,[plate(312.40,221.46,8.91,(0.,CY),4.99,.88,.21)],D)
    mesh(GLASS,[plate(WIDTH,DEPTH,9.05,(0.,CY),5.86,TOP-5.86,.38)],G)
    u=mesh(PORT,[byg(plate(10.66,3.51,1.27,(-101.8,4.42),120.07,5.97,.26))],B)
    cut(u,byg(plate(7.94,2.22,.974,(-101.8,4.42),122.28,4.68,.18)),B)
    mesh(PORTIN,[byg(plate(6.58,.72,.33,(-101.8,4.42),121.94,3.27,.11))],M)
    mesh(CTRL,[plate(12.02,8.47,3.83,(139.59,-118.06),8.16,.56,.18)],M)
    mesh(PEN,[plate(102.14,4.73,2.14,(0.,-119.61),8.15,.96,.33)],P)
    rule=[]
    for k in range(61):
        x=(k-30)*5.;h=5.18 if k%10==0 else 3.87 if k%2==0 else 2.40
        rule.append(plate(.33,h,.157,(x,117.61+h*.18),8.32,.119,.012))
    for k in range(41):
        y=(k-20)*5.;h=5.03 if k%10==0 else 3.81 if k%2==0 else 2.40
        rule.append(plate(h,.34,.155,(-162.7-h*.21,y),8.32,.119,.012))
    mesh(MARKS,rule,I)
    for n,(x,y) in zip(PADS,((-143.,-111.),(143.,-111.),(-143.,110.),(143.,110.))):
        mesh(n,[plate(12.8,8.7,3.91,(x,y),0.,1.85,.36)],P)
    for j,x in enumerate(XX):
        R=plate(16.89,38.20,3.75,(x,82.0),.30,1.16,.19)
        mesh(STAND[j],[R],W,other=fold(R))
        tag=plate(16.72,3.66,1.71,(x,63.90),.19,.58,.18)
        mesh(TIPS[j],[tag],P,other=fold(tag))
        mesh(COVER[j],[spinx(x,18.68,AY,AZ,1.03)],M)

def get_out(r):
    if not re.fullmatch(r"r[0-9]{2}",r) or not (Path.cwd()/"DOT_TASK.md").is_file():raise ValueError("Use rNN from house-building main")
    return Path.cwd()/ "assets"/"Studio"/ASSET/r

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_texcoords=True,export_normals=True,export_apply=False,export_morph=True)

def geom(o,m,mode):
    slots=[s.material for s in o.material_slots]
    if len(slots)!=1 or slots[0] is None or slots[0].name!=m or not o.data.uv_layers or \
       {p.material_index for p in o.data.polygons}!={0}:raise ValueError("Material or UV lost "+o.name)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    q=e.to_mesh();b=bmesh.new();b.from_mesh(q);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not f.is_manifold for f in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not e.is_manifold or not e.is_contiguous for e in b.edges)
    t=sum(f.calc_area()<1e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if f or t or v<=0:raise ValueError("Bad actual part "+str((o.name,f,t,v)))
    P=np.asarray([tuple(x.co) for x in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,p,d,lim):
    a,_,_,g=T.ray_cast(Vector(p)*.001,Vector(d).normalized(),lim*.001)
    return None if a is None else g*1000.

def verify(out,mode):
    sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"};E=expected()
    if set(O)!=set(E):raise ValueError("Actual part set changed")
    G={n:geom(o,E[n],mode) for n,o in O.items()}
    a,b=G[GLASS];C=G[FRAME][1];D=G[BASE][1]
    if not 312.37<np.ptp(a[:,0])<312.43 or not 221.37<np.ptp(a[:,1])<221.43 or \
       max(abs(G[n][0][:,2].min()) for n in PADS)>.013:raise ValueError("Active field scale or feet fail")
    if C.overlap(b) or not C.overlap(D):raise ValueError("Work surface or real seat conflict")
    top=[]
    for x in (-148.5,-110.,-48.,0.,48.,110.,148.5):
        for y0 in (-105.,-60.,0.,60.,105.):
            y=y0+CY
            hit=[ray(G[n][1],(x,y,12.),(0,0,-1),12.) for n in (GLASS,EMIT,GUIDE,BACK)]
            if None in hit or any(abs(q-z)>.025 for q,z in zip(hit,(12.-TOP,6.13,6.99,8.76))):
                raise ValueError("Actual A4 working stack obstructed "+str((x,y,hit)))
            if ray(C,(x,y,12.),(0,0,-1),8.) is not None:raise ValueError("Bezel curls into actual sheet zone")
            top.append(hit[0])
    if ray(D,(-101.8,132.,4.42),(0,-1,0),15.) is not None or \
       ray(G[PORT][1],(-101.8,130.,4.42),(0,-1,0),14.) is None:
        raise ValueError("Rear connector lacks a physical recessed mouth")
    l=O[EMIT].data.materials[0].node_tree.nodes
    t=next((n for n in l if n.type=="BSDF_PRINCIPLED"),None)
    if t is None or t.inputs["Emission Strength"].default_value<.40:raise ValueError("Illuminating material lost on reopen")
    for n in (*STAND,*TIPS):
        k=O[n].data.shape_keys
        if k is None or k.key_blocks.get(VARY) is None or abs(k.key_blocks[VARY].value)>1e-5:raise ValueError("Missing folding supports")
        k.key_blocks[VARY].value=1.
    bpy.context.view_layer.update()
    record=[]
    for j in range(2):
        z,T=geom(O[TIPS[j]],E[TIPS[j]],mode);X,L=geom(O[STAND[j]],E[STAND[j]],mode)
        if not T.overlap(L) or not L.overlap(G[COVER[j]][1]) or L.overlap(D) or not -35.22<z[:,2].min()<-32.0:
            raise ValueError("Folded tilt foot cannot remain attached or clear")
        record.append(float(z[:,2].min()))
    report=dict(status="passed",format=mode,edit_parts=len(G),work_plane_mm=[312.4,221.4],
        a4_layer_probes=len(top),actual_work_surface_height_mm=12.-min(top),
        fold_out_low_pts_mm=record,scope="Dimensional sheet fit and shader emission only, not illuminance or electrical.")
    with (out/("h422-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def foliage(out,dusk=False):
    N=RESOLUTION
    a=(np.arange(N,dtype=np.float32)+.5)/N-.5
    u=a[None,:]*358.;v=a[:,None]*256.
    mask=np.zeros((N,N),np.float32)
    def line(A,B,w=1.38):
        low=[max(0,int((min(e,f)-w)/r*N+N/2)-1) for e,f,r in zip(A,B,(358.,256.))]
        high=[min(N,int((max(e,f)+w)/r*N+N/2)+2) for e,f,r in zip(A,B,(358.,256.))]
        x=u[:,low[0]:high[0]]-A[0];y=v[low[1]:high[1],:]-A[1]
        d=np.asarray(B)-A
        if np.linalg.norm(d)<1e-7:return
        t=np.clip((x*d[0]+y*d[1])/np.dot(d,d),0,1)
        q=np.clip(.5+(w/2-np.hypot(x-d[0]*t,y-d[1]*t))*7,0,1)
        m=mask[low[1]:high[1],low[0]:high[0]]
        np.maximum(m,q,out=m)
    stem=lambda t:np.array([44*(t-.5)+16*np.sin(4.40*t),-76.+158*t])
    sts=[stem(t) for t in np.linspace(0.,1.,52)]
    for p,q in zip(sts,sts[1:]):line(p,q,1.26)
    for i in range(13):
        a=(i+2.)/16.5;side=(-1)**i;base=stem(a)
        x=72.*math.sin(math.pi*a)*side;y=29.+22.*math.sin(math.pi*a)
        v0=np.array([x,y]);N0=np.array([-y,x]);N0/=np.linalg.norm(N0)
        bend=12.*math.sin(math.pi*a)
        first=[base+v0*t+N0*(bend*(math.sin(math.pi*t))**.84) for t in np.linspace(0,1,31)]
        second=[base+v0*t-N0*(bend*.51*(math.sin(math.pi*t))**.97) for t in np.linspace(0,1,31)]
        for P in (first,second):
            for p,q in zip(P,P[1:]):line(p,q,1.24)
        line(base,base+v0,.61)
    paper=(.725,.669,.537) if dusk else (.899,.884,.766)
    ink=(.164,.197,.133) if dusk else (.242,.347,.248)
    C=np.array(paper,np.float32)[None,None,:]*(1-mask[...,None])+mask[...,None]*np.array(ink,np.float32)
    M=flat("Photo only botanical drawing paper",paper,.84)
    L=M.node_tree.nodes.new("ShaderNodeTexImage")
    L.image=save_image("Photo only dusk botanical reference" if dusk else "Photo only botanical tracing lines",C,
                      False,output=out,pack=True)
    M.node_tree.links.new(L.outputs["Color"],M.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    mesh("Photo only unbranded botanical study",[plate(290.,200.0,3.5,(0.,CY),8.105,.19,.043)],M)
    T=flat("Photo only vellum tracing sheet",(.638,.697,.620) if dusk else (.877,.898,.811),.44)
    nd=T.node_tree.nodes["Principled BSDF"].inputs;nd["Transmission Weight"].default_value=.27 if dusk else .82
    p=plate(270.,185.,5.6,(4.7,5.38),8.327,.133,.04)
    ax=math.radians(2.3);X=p[:,:,0].copy();Y=p[:,:,1].copy()
    p[:,:,0]=X*math.cos(ax)-Y*math.sin(ax);p[:,:,1]=X*math.sin(ax)+Y*math.cos(ax)
    mesh("Photo only clear tracing vellum",[p],T)
    if dusk:
        trace=flat("Photo only rich graphite tracing",(.047,.061,.046),.85)
        P=[np.asarray(sts)]
        for i in (0,2,4,6,8,10,11):
            a=(i+2.)/16.5;side=(-1)**i;base=stem(a)
            x=72.*math.sin(math.pi*a)*side;y=29.+22.*math.sin(math.pi*a)
            v0=np.array([x,y]);n0=np.array([-y,x])/np.linalg.norm((x,y))
            t=np.linspace(0.,1.,36)
            bend=12.*math.sin(math.pi*a)
            first=base+v0*t[:,None]+n0*(bend*np.sin(math.pi*t)**.84)[:,None]
            second=base+v0*t[:,None]-n0*(bend*.51*np.sin(math.pi*t)**.97)[:,None]
            outline=np.r_[first,second[-2:0:-1]]
            P.append(outline)
            if i%3==0:P.append(np.linspace(base,base+v0,9))
        ink_rows=[]
        for i,Q in enumerate(P):
            tang=np.gradient(Q,axis=0)
            tang/=np.linalg.norm(tang,axis=1)[:,None]
            perp=np.c_[-tang[:,1],tang[:,0]]
            h=1.03 if i==0 else .74
            lo=Q-perp*h;hi=Q+perp*h
            z=8.487+i*.0011
            R=np.asarray([((l[0],l[1],z),(r[0],r[1],z),(r[0],r[1],z+.027),(l[0],l[1],z+.027))
                          for l,r in zip(lo,hi)])
            ink_rows.append(R)
        mesh("Photo only graphite on TOP of tracing sheet",ink_rows,trace)

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((-.229,-.284,.361),(0.,0.,.008),.568),
       "detail":((.175,-.219,.139),(.104,-.068,.014),.265),
       "use":((-.234,-.286,.374),(0.,.002,.008),.552),
       "hero-dusk":((-.229,-.284,.361),(0.,0.,.008),.568),
       "use-dusk":((-.192,-.253,.435),(0.,.002,.008),.534),
       "tilt":((.234,.270,.164),(0.,.018,.021),.555)}
    p,t,s=V[view];file=out/(mode+"-"+view+"-"+w+".png")
    if file.exists():raise FileExistsError(file)
    sc=load(out,ASSET,mode);obs=[o for o in sc.objects if o.type=="MESH"]
    if view in ("use","use-dusk"):foliage(out,view=="use-dusk")
    if view=="tilt":
        for o in obs:
            if o.data.shape_keys and o.data.shape_keys.key_blocks.get(VARY):o.data.shape_keys.key_blocks[VARY].value=1.
        bpy.context.view_layer.update()
        dep=bpy.context.evaluated_depsgraph_get()
        def pts(o):
            e=o.evaluated_get(dep);m=e.to_mesh()
            p=np.array([tuple(e.matrix_world@v.co) for v in m.vertices]);e.to_mesh_clear();return p
        A=np.vstack([pts(o) for o in obs if o.name in PADS[:2]])
        B=np.vstack([pts(o) for o in obs if o.name in TIPS])
        lo,hi=0.,.34
        for i in range(30):
            u=.5*(lo+hi);s0,c0=math.sin(u),math.cos(u)
            diff=np.min(B[:,1]*s0+B[:,2]*c0)-np.min(A[:,1]*s0+A[:,2]*c0)
            if diff>0:hi=u
            else:lo=u
        R=Matrix.Rotation(.5*(hi+lo),4,"X")
        z=min((R@Vector(v)).z for o in obs for v in pts(o))
        M=Matrix.Translation((0.,0.,.00012-z))@R
        for o in obs:o.matrix_world=M@o.matrix_world
    cam=studio(sc);cam.location=p;orient(cam,t);cam.data.type="ORTHO";cam.data.ortho_scale=s;cam.data.clip_start=.001
    G=bpy.data.materials.get("Temporary - matte gray")
    dusk=view in ("hero-dusk","use-dusk")
    if G:
        G.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(.180,.206,.174,1.) if dusk else (.295,.314,.281,1.)
    if dusk:
        eb=bpy.data.materials.get(LIT).node_tree.nodes["Principled BSDF"].inputs
        eb["Emission Strength"].default_value=.135 if view=="hero-dusk" else .105
        eb["Emission Color"].default_value=(.908,.875,.733,1.)
        eb["Base Color"].default_value=(.653,.687,.597,1.)
        gl=bpy.data.materials.get(ACRYL).node_tree.nodes["Principled BSDF"].inputs
        gl["Base Color"].default_value=(.781,.836,.751,1.)
        gl["Transmission Weight"].default_value=.82
        sc.view_settings.exposure=-.37
        lamps=[o for o in sc.objects if o.type=="LIGHT" and o.data.type=="AREA"]
        for lamp in lamps:lamp.data.energy*=.87
        warm=min(lamps,key=lambda lamp:lamp.location.x)
        warm.data.color=(1.,.918,.835)
        warm.data.size*=1.10
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(file);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    v=get_out(r)
    if a=="build" and not args:return build(v)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return verify(v,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(v,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|use|tilt|hero-dusk|use-dusk [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
