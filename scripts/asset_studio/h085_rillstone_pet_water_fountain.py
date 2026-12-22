"""H085 • Rillstone original recirculating domestic pet drinking fountain.
Real separate wetted basin, non-exported water visualization, open centered
feed duct to inclined water lip and a removable returning cartridge chamber.
Primary retail/maker references are functional precedents, not copies.
This is visual geometry, not tested electronics, flow or drinking-water treatment.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h004_house_number import circle,annulus

ID="H085"
REFS=("https://www.catit.com/products/drinking-fountains/pixi-drinking-fountain-with-stainless-steel-top/",
      "https://www.catit.com/products/drinking-fountains/pixi-drinking-fountain/",
      "https://www.youtube.com/watch?v=2SeA37tyNhA")
VIEWS=("hero","flow","return","filter","service","pump","rear","profile")
CISTERN="Base_deep_continuous_oatstone_ceramic_reservoir"
DECK="Deck_real_drinking_basin_and_twelve_open_overflow_slots"
CAGE="Filter_removable_open_drilled_cage_floor"
MEDIA="Filter_replaceable_coarse_woven_cartridge_media"
SCREEN="Filter_removable_upper_diffusing_screen_plate"
FEED="Spout_continuous_hollow_duct_with_true_wide_mouth"
CHAMBER="Filter_joined_hollow_annular_cartridge_channel_side_wall"
PTOP="Pump_real_hollow_centered_outlet_cap"
INTAKE="Pump_front_true_open_intake_aperture_housing"
CABLE="Base_rear_covered_dry_connector_socket"
RETURN_R=81.67
SHEET_Y0=-39.18;SHEET_Z0=154.867
POOL_Z=104.47
RING_N=36
HOLES=tuple(range(0,RING_N,3))
VALVE_SEAT=46.48
CISTERN_TOP=116.63
TUBE_IN=5.87
PUMP_SOCKET=6.11

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","flow","return","filter","service","pump","rear","profile"),default="hero")
    p.add_argument("--size",type=int,default=1560);p.add_argument("--samples",type=int,default=48)
    p.add_argument("--device",choices=("OPTIX","CPU"),default="OPTIX")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not re.fullmatch(r"r[0-9]{2,3}",a.revision) or not 320<=a.size<=3000 or not 4<=a.samples<=256:
        raise ValueError("revision rNN/rNNN, size 320–3000, samples 4–256")
    r=a.project_root.resolve(strict=True)
    if not (r/"DOT_TASK.md").is_file() or not (r/"assets").is_dir():raise ValueError("actual project checkout required")
    a.asset=r/"assets"/"Studio"/ID;a.out=a.asset/a.revision
    if a.asset.resolve().parent!=r/"assets"/"Studio" or a.out.resolve().parent!=a.asset.resolve():
        raise ValueError("keep asset in local Studio")
    return a

def geom(c,n,v,f,uv,m,fn=None):
    return solid(n,v if fn is None else [fn(*p) for p in v],f,uv,m,c,(0.,0.))
def fit(x):
    q=max(0.,min(1.,x));return q*q*(3.-2.*q)
def pcoord(r,a,z):return r*math.cos(a),r*math.sin(a),z
def box(c,n,x0,x1,y0,y1,z0,z1,r,m,fn=None):
    return geom(c,n,*blank(rounded(x0,x1,y0,y1,r),flat(z0),flat(z1)),m,fn)
def tube(c,n,x,y,a,b,ro,ri,m,fn=None,N=64):
    p=annulus(x,y,ro,ri,a,b,n=N) if ri else blank(circle(x,y,ro,N),flat(a),flat(b))
    return geom(c,n,*p,m,fn)
def lathe(c,n,P,m,N=136,center=0.,gap=0.,offset=(0.,0.)):
    V=[];F=[];UV=[];IDX={};K=len(P);S=N+1 if gap else N
    def vertex(r,a,z):
        x,y,Z=pcoord(r,a,z);p=tuple(round(float(q),8) for q in (x+offset[0],y+offset[1],Z))
        if p not in IDX:IDX[p]=len(V);V.append(p)
        return IDX[p]
    def face(q,w):
        a=[];u=[]
        for i,j in zip(q,w):
            if i not in a:a.append(i);u.append(j)
        if len(a)>=3:F.append(tuple(a));UV.append(tuple(u))
    L=[[vertex(r,center+gap*.5+(math.tau-gap)*i/N,z) for r,z in P] for i in range(S)]
    for i in range(N):
        j=(i+1)%S
        for k in range(K):
            h=(k+1)%K
            face((L[i][k],L[j][k],L[j][h],L[i][h]),((i/N,k/K),((i+1)/N,k/K),((i+1)/N,(k+1)/K),(i/N,(k+1)/K)))
    if gap:
        for i in (0,S-1):
            Q=list(range(K)) if i==0 else list(range(K-1,-1,-1))
            face([L[i][j] for j in Q],[(P[j][0]/126.,P[j][1]/183.) for j in Q])
    o=geom(c,n,V,F,UV,m)
    for p in o.data.polygons:
        v=[V[k] for k in p.vertices];p.use_smooth=bool(max(w[2] for w in v)-min(w[2] for w in v)>.21)
    return o
DR=(9.83,13.64,20.17,31.25,47.23,62.19,72.55,76.22,87.12,91.75,98.13,105.67,111.93,114.74)
DZ=(110.52,107.12,103.26,100.72,99.72,100.37,101.15,102.22,104.34,105.52,109.48,113.52,117.74,118.66)
def deckz(r):
    for (a,b),(s,t) in zip(zip(DR,DR[1:]),zip(DZ,DZ[1:])):
        if a<=r<=b:return s+(t-s)*(r-a)/(b-a)
    raise ValueError("radial deck coordinate support")
def polar_plate(c,n,R,func,m,holes=HOLES,width=2.98,spread=.066):
    B=tuple(math.tau*k/RING_N for k in range(RING_N+1))
    C=tuple(k for k,(r,t) in enumerate(zip(R,R[1:])) if r<RETURN_R<t)
    if len(C)!=1:raise ValueError("radial return slot center requires exactly one body sector band")
    V=[];F=[];U=[];W={}
    def node(a,r,t):
        p=tuple(round(q,8) for q in pcoord(r,a,func(r,t)))
        if p not in W:W[p]=len(V);V.append(p)
        return W[p]
    def face(q,uv):
        F.append(tuple(q));U.append(tuple(uv))
    def poly(q,r,t):
        return (q/math.tau,r/max(R))
    for i,(a,b) in enumerate(zip(B,B[1:])):
        for j,(u,v) in enumerate(zip(R,R[1:])):
            P=((a,u),(b,u),(b,v),(a,v))
            if j!=C[0] or i not in holes:
                for t in (0.,1.):
                    Q=P if t==1 else P[::-1]
                    face([node(x,r,t) for x,r in Q],[poly(x,r,t) for x,r in Q])
                continue
            S=[]
            for t in (0.,.22,.78,1.):
                Q=[]
                for k in range(24):
                    T=k*math.tau/24.-3.*math.pi/4.;cs=math.cos(T);sn=math.sin(T)
                    x=(a+b)*.5+spread*math.copysign(abs(cs)**.71,cs)*(1.+.09*abs(t-.48))
                    r=RETURN_R+(width+.28*abs(t-.52))*math.copysign(abs(sn)**.86,sn)
                    Q.append((x,r))
                S.append(Q)
            for t,Q in ((0.,S[0]),(1.,S[-1])):
                for k in range(4):
                    A=(P[k],P[(k+1)%4],*(Q[t0%24] for t0 in range((k+1)*6,k*6-1,-1)))
                    if t==0.:A=A[::-1]
                    face([node(x,r,t) for x,r in A],[poly(x,r,t) for x,r in A])
            for k,(A,C0) in enumerate(zip(S,S[1:])):
                for i0 in range(24):
                    j0=(i0+1)%24
                    q=(node(*A[i0],(0.,.22,.78)[k]),node(*A[j0],(0.,.22,.78)[k]),
                       node(*C0[j0],(.22,.78,1.)[k]),node(*C0[i0],(.22,.78,1.)[k]))
                    W0=(A[i0],A[j0],C0[j0],C0[i0]);face(q,[poly(x,r,0.) for x,r in W0])
    for r in (R[0],R[-1]):
        for a,b in zip(B,B[1:]):
            Q=(node(a,r,0.),node(b,r,0.),node(b,r,1.),node(a,r,1.))
            face(Q,((a/math.tau,0.),(b/math.tau,0.),(b/math.tau,1.),(a/math.tau,1.)))
    return geom(c,n,V,F,U,m)

def body(c,M):
    glaze,steel,bronze,shade,foam,soft,ivory,gray=M
    lathe(c,CISTERN,((0.,8.61),(90.24,8.61),(98.22,9.61),(105.34,13.84),(113.45,24.6),
         (119.16,47.43),(119.89,68.97),(119.75,99.72),(118.91,112.68),(117.53,CISTERN_TOP),
         (114.38,CISTERN_TOP),(112.38,115.14),(110.91,111.27),(110.76,99.56),(110.12,49.76),
         (106.67,35.88),(99.8,24.17),(90.31,19.68),(0.,19.68)),glaze,168)
    lathe(c,"Base_recessed_glaze_pottery_foot_ring_dark",((91.17,11.74),(101.35,11.74),(102.02,8.69),
         (101.34,4.03),(92.18,4.03),(90.67,6.09)),shade,140)
    lathe(c,"Base_independent_matte_silicone_rim_seating_gasket",((109.77,116.62),(114.06,116.62),
         (114.52,115.12),(113.63,113.41),(110.68,113.41),(109.08,114.68)),soft,140)
    for i,a in enumerate((-math.pi*.25,math.pi*.25,math.pi*.75,math.pi*1.25)):
        x,y,_=pcoord(95.87,a,0.)
        lathe(c,"Base_rocker_nonscratch_separate_soft_foot_"+str(i),((0.,0.),(9.91,0.),(11.42,.72),(11.42,3.82),
             (10.16,4.29),(0.,4.29)),soft,68,offset=(x,y))
    lathe(c,"Base_subtle_satin_warm_foot_molding_accent",((104.54,15.41),(106.94,15.41),(107.16,14.97),
         (106.37,14.19),(104.48,14.19)),bronze,140)
    box(c,"Base_rear_dry_supply_dock_outer_body",-14.71,14.71,98.54,122.33,5.91,18.72,1.97,shade)
    frame(c,CABLE,(-10.92,10.92,7.17,15.21),(-4.64,4.64,9.17,13.57),121.17,124.31,1.62,.88,bronze)
    box(c,"Base_recessed_oxide_connector_inner_isolated_tongue",-3.21,3.21,121.9,123.27,11.12,11.71,.29,ivory)
def frame(c,n,outer,inner,a,b,r,R,m):
    O=rounded(*outer,r);I=rounded(*inner,R);N=len(O)
    V=[(x,y,z) for y in (a,b) for Q in (O,I) for x,z in Q];F=[];U=[]
    def face(*q):
        F.append(q);U.append(tuple((V[k][0]/38.+.5,V[k][2]/29.) for k in q))
    for i in range(N):
        j=(i+1)%N
        face(i,j,N+j,N+i);face(2*N+j,2*N+i,3*N+i,3*N+j)
        face(j,i,2*N+i,2*N+j);face(N+i,N+j,3*N+j,3*N+i)
    return geom(c,n,V,F,U,m)
def DECK_Z(r,t):
    return deckz(r)-(1.-t)*(1.35+.3*fit((r-105.)/10.))
def deck(c,M):
    glaze,steel,bronze,shade,foam,soft,ivory,gray=M
    polar_plate(c,DECK,DR,DECK_Z,steel,HOLES,3.08,.0708)
    lathe(c,"Deck_independent_soft_spout_center_grommet",((9.57,110.62),(13.55,110.62),(14.38,109.18),
         (13.96,107.32),(9.57,107.32)),soft,128)
    lathe(c,"Deck_brushed_gently_rolled_separate_outer_ring",((112.87,118.922),(114.4,118.922),
         (115.25,118.03),(115.25,117.18),(114.8,116.97),(113.82,117.32)),bronze,168)
    # A closed thin fossil-colored raised line at the polished insert edge.
    lathe(c,"Deck_warm_low_rolled_return_rim_inset_border",((98.75,110.096),(99.21,110.241),(99.43,110.14),
         (99.52,109.77),(98.86,109.59)),steel,148)
def cage(c,M):
    glaze,steel,bronze,shade,foam,soft,ivory,gray=M
    R=(25.18,37.7,51.53,67.1,76.17,87.13,90.92,93.32)
    R0=(31.95,44.17,57.75,68.21,76.17,87.13,91.57)
    polar_plate(c,CAGE,R,lambda r,t:76.87+t*2.39,shade,HOLES,3.32,.074)
    polar_plate(c,MEDIA,R0,lambda r,t:81.36+t*7.14,foam,HOLES,2.42,.053)
    polar_plate(c,SCREEN,R[:-1],lambda r,t:92.19+t*1.42,ivory,HOLES,2.77,.062)
    lathe(c,CHAMBER,((92.55,97.64),(94.16,97.64),(96.17,95.17),(96.44,79.92),
         (95.16,77.7),(92.55,77.7)),shade,140)
    lathe(c,"Filter_inner_isolated_wall_keeps_feed_from_return_channels",((23.58,96.5),(27.09,96.5),
         (27.09,77.1),(24.81,77.1)),shade,120)
    lathe(c,"Filter_coarse_media_woven_perimeter_binder",((90.83,88.68),(91.73,88.68),(92.03,87.9),
         (92.03,82.08),(91.74,81.23),(90.83,81.23)),gray,144)
    for i,a in enumerate((-1.19,1.52,3.61)):
        x,y,_=pcoord(63.71,a,0.)
        lathe(c,"Filter_independent_soft_bottom_pad_seat_"+str(i),((0.,79.24),(8.4,79.24),(8.98,79.81),
             (8.98,81.36),(0.,81.36)),soft,48,offset=(x,y))
        x,y,_=pcoord(29.31,a,0.)
        lathe(c,"Filter_screen_low_independent_support_stud_"+str(i),((0.,80.27),(2.24,80.27),(2.24,92.24),
             (0.,92.24)),shade,36,offset=(x,y))
    for i,s in enumerate((-1.,1.)):
        x=s*55.49
        box(c,"Filter_cartridge_independent_flexible_lift_end_"+str(i),x-8.12,x+8.12,-4.2,4.2,87.17,91.84,1.39,ivory)
        x=s*93.9
        box(c,"Filter_cartridge_wall_support_tab_"+str(i),x-7.5,x+7.5,-5.37,5.37,95.41,100.18,1.8,shade)
def spine_path():
    Q=[]
    for z in (VALVE_SEAT,52.28,64.6,83.1,101.37,115.1,128.4):
        Q.append((0.,z,(0.,1.),0.))
    for j in range(37):
        a=(j/36.)*math.pi*.5
        y=-14.51*(1.-math.cos(a));z=142.+14.51*math.sin(a)
        Q.append((y,z,(-math.sin(a),math.cos(a)),.25*(j/36.)))
    for j in range(1,22):
        t=j/21.;y=-14.51-(39.18-14.51)*t;z=156.51-1.643*t*t
        dy=-(39.18-14.51);dz=-3.286*t;L=math.hypot(dy,dz)
        Q.append((y,z,(dy/L,dz/L),.25+.75*t))
    return Q
def duct(c,M):
    glaze,steel,bronze,shade,foam,soft,ivory,gray=M
    Q=spine_path();V=[];F=[];U=[];N=72;K=len(Q)
    for side in (0,1):
        for y,z,T,f in Q:
            for j in range(N):
                a=j*math.tau/N;cs=math.cos(a);sn=math.sin(a)
                if side:
                    A=TUBE_IN+(9.71-TUBE_IN)*fit(f);B=TUBE_IN+(3.45-TUBE_IN)*fit(f)
                else:
                    A=9.52+(13.77-9.52)*fit(f);B=9.52+(7.21-9.52)*fit(f)
                U0=T[1];V0=-T[0];V.append((A*cs,y+B*sn*U0,z+B*sn*V0))
    def face(q,i,j):
        F.append(tuple(q));U.append(((i/K,j/N),((i+1)/K,j/N),((i+1)/K,(j+1)/N),(i/K,(j+1)/N)))
    for s in (0,1):
        q=s*K*N
        for i in range(K-1):
            for j in range(N):
                k=(j+1)%N;A=q+i*N;B=A+N
                face((A+j,B+j,B+k,A+k) if s==0 else (A+k,B+k,B+j,A+j),i,j)
    for i in (0,K-1):
        A=i*N;B=(K+i)*N
        for j in range(N):
            k=(j+1)%N;face((A+k,A+j,B+j,B+k) if i==0 else (A+j,A+k,B+k,B+j),i,j)
    o=geom(c,FEED,V,F,U,bronze)
    for p in o.data.polygons:p.use_smooth=True
    lathe(c,"Spout_lower_evergreen_attachment_ring",((9.59,115.38),(15.1,115.38),(16.73,113.54),
          (16.73,111.76),(15.21,110.94),(10.38,110.94),(9.59,112.12)),glaze,144)

def pump(c,M):
    glaze,steel,bronze,shade,foam,soft,ivory,gray=M
    lathe(c,INTAKE,((27.93,45.06),(33.7,45.06),(34.74,43.84),(34.73,24.27),(33.72,22.69),
         (27.93,22.69)),shade,140,center=-math.pi/2.,gap=.981)
    lathe(c,PTOP,((PUMP_SOCKET,VALVE_SEAT),(11.74,VALVE_SEAT),(11.94,44.94),(33.89,44.94),
         (34.19,44.11),(33.16,42.12),(PUMP_SOCKET,42.12)),bronze,100)
    lathe(c,"Pump_closed_low_submersible_body_base",((0.,23.71),(32.69,23.71),(33.25,22.48),(33.25,20.17),
         (31.1,19.59),(0.,19.59)),soft,128)
    for j in range(6):
        z=23.53+4.18*j
        box(c,"Pump_independent_true_front_grille_bar_"+str(j),-16.11,16.11,-34.21,-31.78,z-.67,z+.67,.38,ivory)
    lathe(c,"Pump_internal_blunt_impeller_wheel_foundation",((2.47,29.92),(19.32,29.92),(20.17,29.17),(20.17,27.93),
         (19.11,27.03),(2.47,27.03)),bronze,124)
    lathe(c,"Pump_center_inert_impeller_axis",((0.,28.22),(3.57,28.22),(3.57,40.9),(2.36,41.64),(0.,41.64)),steel,64)
    for j in range(7):
        theta=j*math.tau/7.;Q=[]
        for k in range(8):
            t=k/7.;a=theta+.86*t*t;Q.append(pcoord(5.8+13.01*t,a,0.)[:2])
        for k in range(7,-1,-1):
            t=k/7.;a=theta+.86*t*t+.17*(1.-.36*t);Q.append(pcoord(5.8+13.01*t,a,0.)[:2])
        geom(c,"Pump_separate_curved_visual_impeller_vane_"+str(j),*blank(Q,flat(29.39),flat(37.02)),ivory)
    for j,a in enumerate((-1.82,.26,2.36)):
        x,y,_=pcoord(20.24,a,0.)
        lathe(c,"Pump_independent_low_soft_mount_foot_"+str(j),((0.,19.68),(4.05,19.68),(4.62,20.04),
             (4.0,22.06),(0.,22.06)),soft,48,offset=(x,y))
def pbr(N,k):
    a=np.random.default_rng(851207+k*927)
    X,Y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    l=lattice(a,9,N);m=lattice(a,28,N);s=lattice(a,87,N);t=lattice(a,197,N)
    if k==0:
        d=.036*l+.029*m+.055*s+.025*t;C=np.asarray((.356,.444,.375))
    elif k==1:
        A=112.*Y+.086*l+.111*m;d=.09*np.sin(2*np.pi*A)+.036*np.cos(4*np.pi*A)+.031*s+.02*t
        C=np.asarray((.542,.489,.398))
    else:
        d=.055*l+.066*m+.057*s+.037*t+.047*(np.cos(2*np.pi*(89*X+.076*l))+np.cos(2*np.pi*(103.*Y+.113*m)))
        C=np.asarray((.285,.269,.232))
    y,x=np.gradient(d*.257);z=np.sqrt(1.+(x*4.71)**2+(y*4.71)**2)
    n=np.stack((.5-2.355*x/z,.5+2.355*y/z,.5+.5/z),axis=-1)
    b=C[None,None,:]*(.982+d[:,:,None])
    return [np.clip(q,0.,1.).astype(np.float32) for q in (b,n)]
def mapped(out,n,p,c,k,metal=0.):
    m,b=mat(n,p,c,metal);T=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for a,b0 in zip(("BaseColor","Normal"),pbr(1024,k)):
            f=Path(t)/("H085_"+str(k)+"_"+a+".png");png(f,b0)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H085 Rillstone "+str(k)+" "+a
            if a=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            nd.append(T.nodes.new("ShaderNodeTexImage"));nd[-1].image=im
    T.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.63
    T.links.new(nd[1].outputs["Color"],q.inputs["Color"])
    T.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    glaze=mapped(out,"H085 heat-soft riverstone green semimatte ceramic",.415,(.356,.444,.375),0)
    steel=mapped(out,"H085 fine warm brushed shallow stainless insert",.432,(.542,.489,.398),1,.63)
    bronze=mat("H085 warm low-reflection toasted moss bronzed outlet",.414,(.307,.229,.151),.53)[0]
    shade=mat("H085 shadowed pump body polymer cool warm slate",.603,(.122,.143,.126),.07)[0]
    foam=mapped(out,"H085 actual coarse foam carpet porous witness",.793,(.285,.269,.232),2)
    soft=mat("H085 non-slip muted clay gasket and feet",.733,(.12,.086,.059),.02)[0]
    ivory=mat("H085 warm oatmeal dull removable cartridge framing",.606,(.536,.468,.328),.02)[0]
    gray=mat("H085 charcoal woven cartridge border binding",.718,(.198,.189,.156),.04)[0]
    return glaze,steel,bronze,shade,foam,soft,ivory,gray
def product(c,M):
    body(collection("01 • Reservoir and low guarded dry exterior connector",c),M)
    deck(collection("02 • Real drinking surface with twelve open returns",c),M)
    cage(collection("03 • Removable circulating return cartridge and screen",c),M)
    duct(collection("04 • Real hollow riser and wide open water lip",c),M)
    pump(collection("05 • Removable submerged impeller pump housing and cover",c),M)

EXPECTED=54
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H085 Rillstone • recirculating pet water fountain",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original visual product with recirculating supply and returns, removable filter and pump. Photo water only; not tested electronics, water filtration or pump performance."
    product(c,materials(a.out));bpy.context.view_layer.update();verify("preflight")
    bpy.ops.wm.save_as_mainfile(filepath=str(a.out/(ID+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(a.out/(ID+".glb")),export_format="GLB",export_extras=True,export_materials="EXPORT")

def load(a):
    p=a.out/(ID+"."+a.format)
    if a.format=="blend":bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
    else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(p))
    bpy.context.view_layer.update()

def cast(o,p,d,lim=65.):
    inv=o.matrix_world.inverted()
    ok,q,*_=o.ray_cast(inv@Vector(tuple(x/1000. for x in p)),inv.to_3x3()@Vector(d),distance=lim/1000.)
    return tuple(1000.*x for x in o.matrix_world@q) if ok else None









def inspection(ray):
    up=(0.,0.,1.);dn=(0.,0.,-1.)
    def hit(n,p,d,L=72.):
        q=ray(n,p,d,L)
        if q is None:raise ValueError(n+" expected actual mesh surface missing")
        return q
    names=(DECK,SCREEN,MEDIA,CAGE)
    tests=[]
    for i in HOLES:
        a=math.tau*(i+.5)/RING_N
        for n in names:
            for da,r in ((0.,RETURN_R),(.014,RETURN_R+.43),(-.016,RETURN_R-.47)):
                if ray(n,pcoord(r,a+da,128.85),dn,65.7) is not None:
                    raise ValueError(n+" actual slot chain to reservoir blocked")
                tests.append(n)
            if n==DECK:
                rr=RETURN_R+4.72
                h=hit(DECK,pcoord(rr,a,128.66),dn,42.5)
                close(h[2],deckz(rr),.087,"physical solid return slot lip beside actual opening")
        h=hit(CISTERN,pcoord(RETURN_R,a,128.85),dn,130.)
        close(h[2],19.68,.014,"actual geometric return path ends inside ceramic reservoir")
    for r in (35.88,72.61):
        X=(r,1.87,124.62)
        h=hit(DECK,X,dn,48.3)
        close(h[2],deckz(math.hypot(*X[:2])),.095,"unperforated retained pool away from drains")
    # Axial bore inside the supply at the wet base, and wide rectangular-ish discharge along path tangent.
    if ray(FEED,(.07,.06,44.17),up,90.6) is not None:
        raise ValueError("real supply riser is blocked")
    if ray(PTOP,(.11,.07,40.06),up,12.15) is not None:
        raise ValueError("real pump outlet bore blocked")
    q=hit(PTOP,(8.11,.08,54.02),dn,10.12);close(q[2],VALVE_SEAT,.014,"actual centered pump supply shoulder")
    q=hit(FEED,(9.00,.08,44.18),up,10.51);close(q[2],VALVE_SEAT,.016,"true radially open supply meets pump cap")
    if ray(FEED,(.03,-50.0,SHEET_Z0+.18),(0.,1.,0.),31.5) is not None:
        raise ValueError("wide real duct mouth blocked")
    for x in (-12.37,12.37):
        q=hit(FEED,(x,-50.,SHEET_Z0+.15),(0.,1.,0.),32.8)
        close(q[1],SHEET_Y0,.187,"true wide lip wall beside genuine discharge")
    for z in (25.82,30.06,34.31,38.43):
        if ray(INTAKE,(.13,-43.51,z),(0.,1.,0.),48.8) is not None:
            raise ValueError("real pump housing intake sector obstructed")
    for j in range(6):
        z=23.53+j*4.18
        r=hit("Pump_independent_true_front_grille_bar_"+str(j),(.08,-45.2,z+.09),(0.,1.,0.),21.7)
        close(r[1],-34.21,.022,"actual intake guard grille bar")
    if ray(CABLE,(1.79,132.41,12.62),(0.,-1.,0.),19.61) is not None:
        raise ValueError("dry exterior connector not physically recessed")
    for i,a in enumerate((-math.pi*.25,math.pi*.25,math.pi*.75,math.pi*1.25)):
        x,y,_=pcoord(95.87,a,0.)
        q=hit("Base_rocker_nonscratch_separate_soft_foot_"+str(i),(x+.41,y+.22,-3.73),up,13.38)
        close(q[2],0.,.016,"separate anti-slip low foot seated")
    return {"four_stage_open_return_rays":len(tests),"return_ports":len(HOLES),"true_return_to_reservoir":True,
            "true_drinking_pool_and_open_inclined_wide_supply":True,"true_pump_grille_bars":6,
            "reservoir_floor_mm":19.68,"motor_filter_hydraulic_efficiency_claimed":False}
def verify(label):
    sc=bpy.context.scene;O={o.name:o for o in sc.objects if o.type=="MESH"}
    if len(O)!=EXPECTED or any(o.type not in ("MESH","EMPTY") or o.name.startswith("Photo only") for o in sc.objects):
        raise ValueError("actual authored product-only editable components: "+str(len(O)))
    R=[]
    for n,o in O.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-7)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, min_face={area}, UV={len(o.data.uv_layers)}")
            E=len(b.verts)-len(b.edges)+len(b.faces)
            if n in (CAGE,MEDIA,SCREEN,DECK) and E!=-2*len(HOLES):
                raise ValueError(n+" real through returning tunnels or center passage lost")
            if n in (FEED,PTOP,CABLE) and E!=0:raise ValueError(n+" actual real independent cavity lost")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    return {"format":label,"parts":R,"return_supply_geometry":inspection(lambda n,p,d,L:cast(O[n],p,d,L)),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="blend":
        I=[im for im in bpy.data.images if im.name.startswith("H085 Rillstone")]
        if len(I)!=6 or any(not q.packed_file for q in I):raise ValueError("six internally packed original pbr maps")
    else:
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("valid GLB v2 binary expected")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=6 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("GLB actual parts, six packed images and no camera")
    print("H085 QA "+json.dumps(R),flush=True)




def water_material(n,r,c):
    m,b=mat(n,r,c)
    b.inputs["Transmission Weight"].default_value=.986
    b.inputs["IOR"].default_value=1.333
    return m
def sheetwater(c,n,m):
    V=[];F=[];U=[];K=37;N=20
    for d in (0,1):
        for i in range(K):
            t=i/(K-1);y=SHEET_Y0+.57-31.13*t
            z=SHEET_Z0-.09-.271*t-50.59*t*t
            w=8.15-2.02*t+.58*math.sin(t*math.pi)
            for j in range(N):
                u=-1.+2*j/(N-1)
                W=.343*math.sin(19.8*t-1.83*u)+.272*math.sin(10.2*u+7.2*t)
                wave=(.46+1.0*t)*W
                V.append((w*u+.515*math.sin(t*math.pi),y+(.7+.24*t)*u*u+wave,z+.26*u*u+(d-.5)*(1.28+.49*t)+.19*wave))
    A=K*N
    def face(q):
        F.append(tuple(q));U.append(tuple(((V[j][0]+12.)/24.,(V[j][2]-POOL_Z)/55.) for j in q))
    for d in (0,1):
        for i in range(K-1):
            p=i*N+d*A
            for j in range(N-1):
                q=p+j
                face((q,q+1,q+N+1,q+N) if d else (q+N,q+N+1,q+1,q))
    E=list(range(N))+[i*N+N-1 for i in range(1,K)]+[A-1-i for i in range(1,N)]+list(range((K-2)*N,0,-N))
    for i,a in enumerate(E):
        b=E[(i+1)%len(E)];face((a,b,b+A,a+A))
    o=geom(c,n,V,F,U,m)
    for p in o.data.polygons:p.use_smooth=True
def water(c,view):
    if view not in ("hero","flow","return"):return
    m=water_material("Photo only clear gently reflecting illustrative water",.078,(.884,.957,.956))
    P=[(18.91,POOL_Z-.12),(20.25,POOL_Z),(37.19,POOL_Z),(59.77,POOL_Z),(78.35,POOL_Z),(86.77,POOL_Z-.07)]
    P.extend((r,deckz(r)+.123) for r in (86.75,84.17,80.8,75.5,68.5,57.5,48.1,40.,33.,27.5,22.25,19.07))
    lathe(c,"Photo only actual shallow wet film with dry raised outer lip",tuple(P),m,176)
    sheetwater(c,"Photo only continuous still-frame wide rill falling from physical outlet",m)
    for i,r in enumerate((9.71,16.9,23.17)):
        h=POOL_Z+.23-.034*i;r0=r-.39
        lathe(c,"Photo only low quiet impact reflection ripple "+str(i),((r0,POOL_Z-.04),(r0,h-.06),
                 (r,h+.024),(r+.37,h-.105),(r+.50,POOL_Z-.04)),m,96,offset=(.48,-69.31))
    for j,(x,y,z,r) in enumerate(((6.62,-65.01,110.12,1.18),(-4.16,-69.12,110.38,.93),
                                   (3.55,-74.37,106.88,.85),(-7.11,-70.85,107.99,.68))):
        lathe(c,"Photo only small transparent splash bead "+str(j),((0.,z-r),(.71*r,z-.76*r),(r,z),(.71*r,z+.71*r),(0.,z+r)),m,48,offset=(x,y))
    if view=="return":
        for i in (21,24,27,30):
            a=math.tau*(i+.5)/RING_N;x,y,z=pcoord(RETURN_R,a,0.)
            lathe(c,"Photo only minute return flow through modeled slot "+str(i),((0.,92.4),(.88,92.4),
                 (.96,97.0),(1.28,104.17),(1.3,104.27),(0.,104.27)),m,52,offset=(x,y))
def pose(sc,view):
    for o in sc.objects:
        n=o.name
        if view=="return" and n.startswith("Base_"):o.hide_render=True
        if view=="filter":
            if n.startswith(("Deck_","Spout_")):o.location=(-.053,.073,.089)
            if n.startswith("Filter_"):o.location=(.161,-.064,.037)
            if n.startswith(("Filter_removable_upper_diffusing_screen","Filter_screen_low_independent_support_stud")):
                o.location=(.197,-.041,.071)
        if view=="service":
            if n.startswith(("Deck_","Spout_")):o.location=(.242,.012,.052)
            if n.startswith("Filter_"):o.location=(.145,-.066,.028)
            if n.startswith("Pump_"):o.location=(-.117,-.020,.074)
        if view=="pump":
            if n.startswith(("Base_","Deck_","Spout_","Filter_")):o.hide_render=True
            else:
                o.location=(0.,0.,-.01918)
                if n==PTOP:o.location=(.081,.024,-.0071)
                elif n==INTAKE:o.location=(-.051,.027,-.0188)
                elif n.startswith("Pump_independent_true_front_grille_bar"):o.location=(-.051,.027,-.0188)
CAM={
 "hero":((.259,-.429,.303),(.0,-.006,.076),.331,.89),
 "flow":((.163,-.219,.228),(.0,-.041,.124),.168,.90),
 "return":((.265,-.339,.191),(.010,-.034,.100),.291,.90),
 "filter":((.468,-.612,.529),(.074,-.001,.134),.479,.84),
 "service":((.459,-.629,.461),(.059,-.011,.091),.621,.83),
 "pump":((.170,-.205,.150),(.013,.004,.022),.230,.89),
 "rear":((.198,.349,.225),(.0,.044,.064),.343,.79),
 "profile":((.327,-.116,.194),(.0,-.008,.077),.323,.85)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • water and warm indoor studio",sc.collection);water(c,a.view)
    floor=mat("Photo only smoky warm basalt pine floor",.812,(.105,.129,.119))[0]
    box(c,"Photo only unbroken studio table",-3200.,3270.,-3100.,3160.,-44.,-.21,12.4,floor)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=14;sc.cycles.transmission_bounces=8
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,ratio=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.20
    sc.world=bpy.data.worlds.new("Photo only low ambient natural room light");sc.world.use_nodes=True
    q=sc.world.node_tree.nodes["Background"];q.inputs["Color"].default_value=(.494,.529,.491,1.);q.inputs["Strength"].default_value=.277
    for n,q,w,ws,hs,col,look in (
        ("Warm broad raking daylight around formed ceramic",(-.274,-.198,.326),43.8,.169,.247,(1.,.861,.715),(.004,-.025,.084)),
        ("Thin bright cool visible reflected ribbon on falling water",(.264,-.064,.196),22.8,.044,.194,(.78,.91,1.),(.018,-.048,.117)),
        ("Broad warm light catches the physics of the shallow pool",(-.167,.231,.234),23.7,.143,.114,(1.,.901,.758),(.001,-.021,.109)),
        ("Quiet neutral front fill for actual pump and foam",(.151,-.169,.376),12.6,.211,.188,(.92,.93,.887),(.057,-.021,.064))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
