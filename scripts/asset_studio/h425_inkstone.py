"""H425 / Luyan: carved desk inkstone with a real integrated ink pool.
Function and traditional scale cues only:
https://projects.mcah.columbia.edu/jaanus/record/suzuri
https://kougeihin.jp/en/craft/1009/
Original asymmetric warm slate, continuous grinding land and descending channel,
low ink meniscus, carved ash nest. Geometry only, no fluid/rubbing-rate claim.
CLI -- r01 build | r01 audit blend|glb | r01 render blend|glb hero|detail|dry|use|hero-ink|use-ink [px] [spp]
"""
import math,re,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
import bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from texture_a019_study import RESOLUTION
from camera_finish import material
from hide import lattice
from lookdev import load,orient,studio

ID="H425"
STONE="01 Continuous carved slate grinding face"
NEST="02 Hand oiled ash lower nest"
FOOT="03 Graphite fitted tabletop cushion"
INK="04 Low liquid ink with edge meniscus"
ROCK="Tea gray warm slate"
WOOD="Warm cork toned ash"
SOFT="Smoked charcoal desk cushion"
DARK="Warm soot ink"
N=192
Y0=46.1
X0=4.80
RX=29.87
RY=18.95
LEVEL=14.36

def flat(n,c,r,m=0.):
    a=bpy.data.materials.new(n);a.diffuse_color=(*c,1);a.use_nodes=True
    q=a.node_tree.nodes["Principled BSDF"].inputs
    q["Base Color"].default_value=(*c,1);q["Roughness"].default_value=r;q["Metallic"].default_value=m
    return a

def smooth(a):
    u=np.clip(a,0.,1.)
    return u*u*(3.-2.*u)

def rock_material(out):
    rng=np.random.default_rng(425143)
    T=RESOLUTION;axis=(np.arange(T,dtype=np.float32)+.5)/T-.5
    x=axis[None,:];y=axis[:,None]
    m=lattice(rng,23);k=lattice(rng,67);n=lattice(rng,293);f=lattice(rng,678)
    dr=.033*np.sin(5.3*x+2.1*y)+.022*np.cos(3.1*x+7.2*y)
    seam=np.exp(-10.7*np.abs(np.sin(2*math.pi*(19*(y*.82+x*.28+dr)+.12*m+.064*k))))
    grey=np.clip((n+.27*k-1.37)*.45,0,1)
    land=1.-.58*smooth((np.sqrt((x/.397)**2+((y+.14)/.382)**2)-.70)/.39)
    tone=1.+.087*m+.051*k+.033*n-.08*seam+.056*grey
    C=tone[...,None]*np.array([.345,.300,.278],np.float32)
    rough=.525+.051*land+.029*k+.022*n-.060*seam
    h=.0091*m+.0074*k+.0058*n+.0017*f-.0048*seam
    W=material(out,ROCK,C,rough,h,143.)
    W.node_tree.nodes["Principled BSDF"].inputs["Coat Weight"].default_value=.10
    return W

def wood_material(out):
    rng=np.random.default_rng(425920)
    n=RESOLUTION;t=(np.arange(n,dtype=np.float32)+.5)/n
    u,v=t[None,:],t[:,None]
    a=lattice(rng,25);b=lattice(rng,163);g=lattice(rng,579)
    drift=.019*np.sin(math.tau*(1.14*u+.16))+.008*np.sin(math.tau*(2.83*u+.85*v))
    main=np.sin(math.tau*(31*(v+drift)+.143*a))
    pit=np.exp(-9*np.abs(np.sin(math.tau*(66*(v+drift)+.191*a))))*(.6+.4*b)
    tint=1+.066*main+.040*a+.019*b-.048*pit
    return material(out,WOOD,tint[...,None]*np.array([.642,.464,.303],np.float32),
                    .538+.036*b+.019*pit,.0079*main-.0070*pit+.0017*g,143.)

def shape(a):
    s,c=np.sin(a),np.cos(a)
    x=54.8*c*(1.-.137*s+.036*np.cos(3*a+.40))+1.68*s
    y=79.55*s*(1.+.033*np.cos(2*a-.45))+1.79*c*c-.83*c
    return x,y

def rim_h(x,y):
    return 23.42+.54*np.sin((x+10.)/39.)+.40*np.cos((y-28)/58.)

def well_uv(x,y):
    oy=y-Y0
    u=x-X0+.132*oy+.0041*oy*oy
    return np.hypot(u/RX,oy/RY)

def work_z(x,y):
    return 19.38-.0187*(np.asarray(y)+55.)+.00015*(x-.045*y)**2

def carved(x,y,q):
    t=well_uv(x,y)
    cut=8.25*(1-smooth((t-.014)/.985))
    along=smooth((y-8.5)/10.)*(1-smooth((y-35.3)/22.9))
    center=-4.31+.234*(y-12)
    drain=1.53*along*np.exp(-((x-center)/(6.9+.039*np.maximum(y-12,0)))**2)
    land=work_z(x,y)-cut-drain
    edge=smooth((q-.791)/.207)
    return land*(1-edge)+rim_h(x,y)*edge

def stone():
    a=np.arange(N)*math.tau/N;x,y=shape(a)
    R=[]
    for w,z in ((.911,5.89),(.947,6.18),(.970,7.04),(.985,8.88),(.995,11.18),(1.,13.42),(1.,16.55),
               (.998,19.64),(.993,21.54),(.985,22.59)):
        R.append(np.c_[w*x,w*y,np.full(N,z)+(.00 if z<10 else .18*np.cos(a+.52))])
    for q in np.r_[.981,np.linspace(.974,.007,102)]:
        X=x*q;Y=y*q
        R.append(np.c_[X,Y,carved(X,Y,np.full(N,q))])
    return np.asarray(R)

def shell(profile):
    a=np.arange(N)*math.tau/N;x,y=shape(a)
    return np.asarray([np.c_[k*x,k*y,np.full(N,z)] for k,z in profile])

def ink_rows():
    a=np.arange(N)*math.tau/N;c=np.cos(a);s=np.sin(a)
    def point(r):
        y=Y0+RY*r*s;u=y-Y0
        x=X0+RX*r*c-.132*u-.0041*u*u
        return x,y
    # Normalized q of the surface is solved using the exact source radial contour
    # instead of an independent ellipse approximation near the outer half.
    u=np.arange(N)*math.tau/N;xa,ya=shape(u)
    aa=np.unwrap(np.arctan2(ya,xa));outline_r=np.hypot(xa,ya)
    def h(x,y):
        ph=aa[0]+np.mod(np.arctan2(y,x)-aa[0],math.tau)
        Q=np.hypot(x,y)/np.interp(ph,np.r_[aa,aa[0]+math.tau],np.r_[outline_r,outline_r[0]])
        return carved(x,y,Q)
    lo=np.zeros(len(a));hi=np.full(len(a),1.02)
    for i in range(37):
        m=(lo+hi)/2.;x,y=point(m)
        q=h(x,y)<LEVEL-.18
        lo=np.where(q,m,lo);hi=np.where(q,hi,m)
    water_r=(lo+hi)/2
    R=[]
    for f in np.linspace(.021,.982,44):
        x,y=point(water_r*f);R.append(np.c_[x,y,h(x,y)-.082])
    for f,dz in ((.988,-.05),(.990,.041),(.988,.108),(.965,.157),(.942,.10),(.913,.040),(.872,.008),(.801,.00),
        (.638,.000),(.444,.000),(.211,.000),(.018,.00)):
        x,y=point(water_r*f);R.append(np.c_[x,y,np.full(len(a),LEVEL+dz)])
    return np.asarray(R)

def arrays(A,rim=False,planar=True,fan=False):
    j,n=A.shape[:2];P=A.reshape(-1,3);F=[];U=[]
    uv=lambda i:(.5+P[i,0]/134.,.5+P[i,1]/173.)
    if not rim:
        F.append(tuple(reversed(range(n))));U.extend(uv(i) for i in F[-1])
    for i in range(j if rim else j-1):
        v=(i+1)%j
        for k in range(n):
            q=(k+1)%n;f=(i*n+k,i*n+q,v*n+q,v*n+k)
            F.append(f)
            if planar and i>8:U.extend(uv(t) for t in f)
            elif planar and j<9:U.extend(uv(t) for t in f)
            else:U.extend(((i/j,k/n),(i/j,(k+1)/n),((i+1)/j,(k+1)/n),((i+1)/j,k/n)))
    if not rim:
        F.append(tuple((j-1)*n+k for k in range(n)));U.extend(uv(i) for i in F[-1])
    if fan:
        r=np.r_[P,A[[0,-1]].mean(axis=1)]
        FF=F[1:-1];UU=U[n:-n]
        for k in range(n):
            i=(k+1)%n
            for f in ((j*n,i,k),(j*n+1,(j-1)*n+k,(j-1)*n+i)):
                FF.append(f);UU.extend((.5+r[t,0]/134.,.5+r[t,1]/173.) for t in f)
        P,F,U=r,FF,UU
    return P,F,U

def mesh(n,R,M,ring=False,planar=True,fan=False):
    P,F,U=arrays(R,ring,planar,fan)
    m=bpy.data.meshes.new(n);m.from_pydata((P*.001).tolist(),[],F)
    if m.validate():raise ValueError("Invalid carved mesh "+n)
    m.materials.append(M);m.uv_layers.new(name="Luyan dimensioned UV").data.foreach_set("uv",np.asarray(U,np.float32).ravel())
    for f in m.polygons:f.material_index=0;f.use_smooth=len(f.vertices)==4 or fan
    b=bmesh.new();b.from_mesh(m);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(m);b.free();m.update()
    o=bpy.data.objects.new(n,m);bpy.context.scene.collection.objects.link(o)
    return o

def assemble(out):
    S=rock_material(out);B=wood_material(out)
    T=flat(SOFT,(.092,.081,.075),.77)
    K=flat(DARK,(.074,.057,.051),.154)
    Q=K.node_tree.nodes["Principled BSDF"].inputs
    Q["Coat Weight"].default_value=.52;Q["Coat Roughness"].default_value=.115;Q["IOR"].default_value=1.33
    mesh(STONE,stone(),S,False,True,True)
    mesh(NEST,shell(((.943,1.25),(.984,1.49),(1.017,2.33),(1.029,3.71),(1.024,5.31),
      (1.013,6.52),(.997,6.96),(.970,6.95),(.952,6.59),(.927,6.14),(.895,5.98))),B)
    mesh(FOOT,shell(((.899,0.),(.925,.16),(.946,.57),(.947,1.03),(.924,1.60),(.909,1.64))),T)
    mesh(INK,ink_rows(),K,False,True,True)

def where(rev):
    if not re.fullmatch(r"r[0-9]{2}",rev) or not (Path.cwd()/"DOT_TASK.md").is_file():
        raise ValueError("Use rNN in main environment")
    return Path.cwd()/ "assets"/"Studio"/ID/rev

def build(out):
    out.parent.mkdir(parents=True,exist_ok=True);out.mkdir(exist_ok=False)
    (out/".gitignore").write_text("*\n",encoding="ascii")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC";assemble(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ID+".glb")),export_format="GLB",export_image_format="AUTO",
                             export_normals=True,export_texcoords=True,export_apply=False)

def mesh_info(o,mat,mode):
    q=[s.material for s in o.material_slots]
    if len(q)!=1 or q[0] is None or q[0].name!=mat or not o.data.uv_layers or \
       {f.material_index for f in o.data.polygons}!={0}:raise ValueError("Bad native material or UV")
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    b=bmesh.new();b.from_mesh(m);b.transform(o.matrix_world);e.to_mesh_clear()
    if mode=="glb" and any(not x.is_manifold for x in b.edges):
        bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=8e-9)
    f=sum(not r.is_manifold or not r.is_contiguous for r in b.edges)
    a=sum(f.calc_area()<1e-14 for f in b.faces);v=b.calc_volume(signed=True)
    if f or a or v<=0:raise ValueError("Actual invalid solid "+str((o.name,f,a,v)))
    P=np.asarray([tuple(w.co) for w in b.verts])*1000.;T=BVHTree.FromBMesh(b);b.free()
    return P,T

def ray(T,x,y):
    p,_,_,z=T.ray_cast(Vector((x,y,36.))*.001,Vector((0,0,-1)),.045)
    return None if p is None else float(p.z)*1000.

def audit(out,mode):
    sc=load(out,ID,mode);bpy.context.view_layer.update()
    O={o.name:o for o in sc.objects if o.type=="MESH"}
    E={STONE:ROCK,NEST:WOOD,FOOT:SOFT,INK:DARK}
    if set(O)!=set(E):raise ValueError("Guide props leaked into saved asset")
    M={n:mesh_info(O[n],mat,mode) for n,mat in E.items()}
    P,T=M[STONE];B=M[NEST][1];I=M[INK][1]
    if abs(np.ptp(P[:,1])-154.395)>.065 or abs(M[FOOT][0][:,2].min())>.011:
        raise ValueError("Incorrect inkstone scale or desk plane")
    if not T.overlap(B) or not B.overlap(M[FOOT][1]) or not T.overlap(I):
        raise ValueError("Slate, wood nest, or ink meniscus not physically registered")
    land=[];guides=[];pool=[]
    for x in (-25.,-13.,0.,13.,25.):
        for y in (-48.,-39.,-30.,-15.,-5.,3.):
            z=ray(T,x,y)
            if z is None or abs(z-work_z(x,y))>.09:raise ValueError("Working slate has an unexpected cavity")
            if ray(I,x,y) is not None:raise ValueError("Liquid leaks onto planar grinding face")
            land.append(z)
    for y in (-14.,0.,10.,15.,19.,23.,28.,33.,38.,43.,46.):
        x=(-4.31+.234*(y-12))
        z=ray(T,x,y)
        if z is None:raise ValueError("Open channel stopped unexpectedly")
        guides.append(z)
    if not all(d2-d1<.041 for d1,d2 in zip(guides,guides[1:])) or guides[0]-guides[-1]<7.1:
        raise ValueError("Actual stone slopes away from its well")
    for x,y in ((X0,Y0),(X0+8,Y0),(X0-8,Y0),(X0,Y0-6),(X0+8,Y0-6),(X0-8,Y0+6),(X0,Y0+6)):
        ground=ray(T,x,y);ink=ray(I,x,y)
        if ground is None or ink is None or not LEVEL-.028<ink<LEVEL+.022 or not 1.25<ink-ground<6.3:
            raise ValueError("Pool is not in the deepest actual stone area")
        pool.append(ink-ground)
    report=dict(status="passed",format=mode,separate_parts=len(M),working_land_probes=len(land),
                gravity_route_height_mm=guides,ink_surface_level_mm=LEVEL,
                sampled_well_depth_mm=[min(pool),max(pool)],scope="Geometric stone and low ink appearance only.")
    with (out/("h425-audit-"+mode+".json")).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    print(json.dumps(report),flush=True)

def props():
    M=flat("Photo only soot ink stick",(.185,.142,.125),.68)
    R=[]
    for w,d,b,z in ((14.46,56.76,.82,21.0),(15.20,57.56,1.27,21.25),(15.58,57.9,1.42,22.06),
      (15.58,57.9,1.42,31.82),(15.21,57.5,1.25,32.5),(14.29,56.59,.80,32.71)):
        T=[]
        for i,(sx,sy) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            a=np.linspace(i*math.pi/2,(i+1)*math.pi/2,14)
            T.extend(np.c_[sx*(w/2-b)+b*np.cos(a),sy*(d/2-b)+b*np.sin(a)])
        P=np.asarray(T)
        k=math.radians(-38.);x=P[:,0]*math.cos(k)-P[:,1]*math.sin(k)-12.0
        y=P[:,0]*math.sin(k)+P[:,1]*math.cos(k)-26.90
        Z=z-21.0+work_z(x,y)+.055
        R.append(np.c_[x,y,Z])
    mesh("Photo only matte ink stick on grinding land",np.asarray(R),M)

def ink_studio(sc):
    # Rake the carved surface from the side; no large luminous card is in
    # either camera's reflection footprint. This changes the set, not the archive.
    levels=(
      ((-.367,.038,.384),5.55,.144,.096,(1.,.873,.755),(.002,.016,.004)),
      ((.252,-.254,.153),1.88,.105,.158,(.869,.927,1.),(0.,.013,.003)),
      ((.290,.248,.108),1.53,.069,.101,(1.,.933,.854),(.003,.018,.006)))
    lights=[o for o in sc.objects if o.type=="LIGHT"]
    if len(lights)!=len(levels):raise ValueError("Unexpected temporary studio light count")
    for o,(pos,p,s,w,c,t) in zip(lights,levels):
        o.location=pos
        o.data.energy=p;o.data.size=s;o.data.size_y=w;o.data.color=c
        orient(o,t)
    B=sc.world.node_tree.nodes["Background"].inputs
    B["Color"].default_value=(.102,.115,.137,1.)
    B["Strength"].default_value=.23
    sc.view_settings.exposure=-.29

def render(out,mode,view,w="1920",spp="64"):
    V={"hero":((-.115,-.142,.163),(.001,.002,.012),.230),
       "detail":((.078,.103,.106),(.003,.030,.015),.138),
       "dry":((-.088,-.116,.165),(0.,.004,.014),.224),
       "use":((-.102,-.149,.164),(0.,-.004,.018),.224),
       "hero-ink":((.106,.132,.173),(0.,.006,.011),.226),
       "use-ink":((.121,-.141,.177),(0.,.004,.014),.234)}
    p,t,s=V[view];f=out/(mode+"-"+view+"-"+w+".png")
    if f.exists():raise FileExistsError(f)
    sc=load(out,ID,mode)
    if view=="dry":sc.objects.get(INK).hide_render=True
    if view in ("use","use-ink"):props()
    c=studio(sc);c.location=p;orient(c,t);c.data.type="ORTHO";c.data.ortho_scale=s;c.data.clip_start=.001
    vivid=view in ("hero-ink","use-ink")
    if vivid:ink_studio(sc)
    m=bpy.data.materials.get("Temporary - matte gray")
    if m:
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(
           (.154,.177,.162,1.) if vivid else (.281,.308,.300,1.))
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

def main(r,a,*args):
    v=where(r)
    if a=="build" and not args:return build(v)
    if a=="audit" and len(args)==1 and args[0] in ("blend","glb"):return audit(v,args[0])
    if a=="render" and len(args) in (2,3,4) and args[0] in ("blend","glb"):return render(v,*args)
    raise ValueError("Use build, audit blend|glb or render blend|glb hero|detail|dry|use|hero-ink|use-ink [px] [spp]")

if __name__=="__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
