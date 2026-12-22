"""H075 • Cinder Jacquard original adjustable two-button guitar strap.
Functional references only: Taylor mounting points and length adjustment,
Levy's catalog woven strap construction. The route and pattern are original.
https://blog.taylorguitars.com/how-to-put-on-a-guitar-strap
https://gatorco.com/wp-content/uploads/2022/07/Gator-Levys-Education-Guide-2022.pdf
Two real slit/button eyelets, uninterrupted webbing through a two-slot slider
and around the returning anchor, sewn reinforcement. No strength claim.
"""
import argparse,json,math,re,struct,sys,tempfile
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h009_city_stroller import pipe
from h038_loam_room_thermostat import skin

ID="H075"
REFS=("https://blog.taylorguitars.com/how-to-put-on-a-guitar-strap",
      "https://gatorco.com/wp-content/uploads/2022/07/Gator-Levys-Education-Guide-2022.pdf")
BX=203.7;RX=340.5;AX=363.3;LOCK=BX+19.4;BAR_Z=6.82
F=25.4;T=1.045
EA=(-409.75,-51.39);EB=(404.90,0.0)
A="A_Stitched_leather_end_with_real_punched_pin_eye"
B="B_Stitched_leather_end_with_real_punched_pin_eye"
WEB="One_uninterrupted_woven_live_pass_and_return_thread"
SLIDER="Continuous_actual_two_slot_rolled_bronze_triglide"
ANCHOR="Genuine_oval_single_opening_end_anchor_frame"
EXPECTED=17
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","weave","thread","eye_a","eye_b","fitted","reverse","route"),default="hero")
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




def xz(x,z,y):return x,y,z
def rev(x,z,y):return -x,y,z
def geom(c,n,v,f,uv,m,fn=None):
    return solid(n,v if fn is None else [fn(*p) for p in v],f,uv,m,c,(0.,0.))
def rr(c,n,x,z,w,h,r,a,b,m,fn=None):
    return geom(c,n,*blank(rounded(x-w,x+w,z-h,z+h,r),flat(a),flat(b)),m,fn)
def disc(c,n,x,z,a,b,ra,ri,m,fn=xz):
    d=annulus(x,z,ra,ri,a,b,n=88) if ri else blank(circle(x,z,ra,88),flat(a),flat(b))
    return geom(c,n,*d,m,fn)
def glyph(word,x,z,d):
    for i,ch in enumerate(word):
        for j,row in enumerate(FONT[ch].split("/")):
            for k,v in enumerate(row):
                yield x+(6*i+k)*d,z-j*d,v=="1"
def combine(c,n,polys,a,b,m,fn=xz):
    v=[];f=[];u=[]
    for q in polys:
        w,g,h=blank(q,flat(a),flat(b));s=len(v)
        v.extend(w);f.extend(tuple(s+i for i in Q) for Q in g);u.extend(h)
    return geom(c,n,v,f,u,m,fn)
def write(c,n,items,a,b,m,fn=xz):
    tiles=[]
    for word,x,z,d in items:
        for u,v,bits in glyph(word,x,z,d):
            if bits:
                e=d*.454;tiles.append([(u-e,v-e),(u+e,v-e),(u+e,v+e),(u-e,v+e)])
    return combine(c,n,tiles,a,b,m,fn)









def smooth(P):
    def dist(a,b):return math.dist(a,b)
    Q=[]
    for i,(a,b) in enumerate(zip(P,P[1:])):
        u=P[max(0,i-1)];v=P[min(len(P)-1,i+2)];d=dist(a,b)
        m=[(b[j]-u[j])*(d/max(.01,dist(u,b)))*.86 for j in range(3)]
        n=[(v[j]-a[j])*(d/max(.01,dist(a,v)))*.86 for j in range(3)]
        N=max(3,math.ceil(d/(.55 if abs(a[0]-BX)<32 or abs(a[0]-RX)<19 else 4.1)))
        for j in range(N):
            t=j/N;t2=t*t;t3=t2*t
            Q.append(tuple((2*t3-3*t2+1)*a[k]+(t3-2*t2+t)*m[k]+(-2*t3+3*t2)*b[k]+(t3-t2)*n[k] for k in range(3)))
    return Q+[P[-1]]

def path():
    q=[(-381.65,-51.39,2.02),(-365.2,-51.39,2.04),(-344.17,-50.63,2.21),(-313.98,-40.81,2.89),
       (-279.46,-10.77,3.35),(-240.5,42.71,3.66),(-189.04,116.37,4.9),(-109.03,178.81,5.83),
       (-35.99,195.61,5.49),(40.04,177.81,4.94),(94.88,132.85,4.57),(128.5,77.6,4.12),
       (151.24,32.11,3.54),(171.8,6.22,2.93),(183.3,.51,2.78),(BX-16.,0.,2.78),(BX-13.4,0.,3.30),
       (BX-11.8,0.,4.55),(BX-10.,0.,7.55),(BX-8.4,0.,10.93),(BX-5.81,0.,13.33),(BX-2.5,0.,13.88),
       (BX,0.,13.94),(BX+2.5,0.,13.88),(BX+5.81,0.,13.33),(BX+8.4,0.,10.93),(BX+10.,0.,7.55),
       (BX+11.8,0.,4.55),(BX+13.4,0.,3.30),(BX+16.,0.,2.78),(BX+24.,0.,2.75),(BX+45.,0.,2.71),(RX-8.,0.,2.57)]
    q+=[(RX+4.25*math.cos(a),0.,BAR_Z+4.25*math.sin(a)) for a in (math.radians(-90.+7.5*i) for i in range(25))]
    q += [(RX-7.,0.,11.07),(RX-34.,0.,11.14),(BX+54.,0.,11.22),(LOCK+7.,0.,11.4)]
    q+=[(LOCK+4.1*math.cos(a),0.,15.5+4.1*math.sin(a)) for a in (math.radians(-90.-7.5*i) for i in range(25))]
    q += [(LOCK+6.4,0.,19.26),(LOCK+13.1,0.,16.25),(LOCK+20.,0.,13.71),(LOCK+26.,0.,13.40)]
    return smooth(q)

def ribbon(c,n,Q,m,w=F,t=T,tex=81.55):
    v=[];f=[];u=[];dist=[0.]
    # Real selvage plus sample points across the two broad woven surfaces.
    cross=((-1.,0.),(-.989,-.59),(-.963,-1.),(0.,-1.015),(.963,-1.),(.989,-.59),
           (1.,0.),(.963,1.),(0.,1.015),(-.963,1.))
    N=len(cross)
    for j,p in enumerate(Q):
        a=Q[max(0,j-1)];b=Q[min(j+1,len(Q)-1)]
        d=Vector(b)-Vector(a);d.normalize()
        h=math.hypot(d.x,d.y)
        g=Vector((-d.y/h,d.x/h,0.)) if h>1.e-7 else Vector((0.,1.,0.))
        if g.y<-.07:g=-g
        U=d.cross(g)
        for x,z in cross:
            v.append(tuple(Vector(p)+w*x*g+t*z*U))
        if j!=0:dist.append(dist[-1]+math.dist(Q[j-1],p))
    for k in range(len(Q)-1):
        a=k*N;b=a+N
        for j in range(N):
            r=(j+1)%N;f.append((a+j,a+r,b+r,b+j))
            u.append((((cross[j][0]+1)*.5,dist[k]/tex),((cross[r][0]+1)*.5,dist[k]/tex),
                      ((cross[r][0]+1)*.5,dist[k+1]/tex),((cross[j][0]+1)*.5,dist[k+1]/tex)))
    for k in (0,len(Q)-1):
        a=k*N;q=tuple(range(a,a+N));q=q[::-1] if k==0 else q
        f.append(q);u.append(tuple(((cross[i%N][0]+1)*.5,(cross[i%N][1]+1)*.5) for i in q))
    return geom(c,n,v,f,u,m)

def hardware(c,m):
    cloth,leather,edge,bronze,deep,thread,swatch=m
    # Real two-piece centre bar slider formed as a single edged connected piece.
    geom(c,SLIDER,*skin((BX-18.83,BX,BX+18.83),[(BX-9.08,0.,5.54,26.6,3.03),(BX+9.08,0.,5.54,26.6,3.03)],
         5.46,10.08,(-31.38,31.38),30),bronze)
    for s,n in ((-1.,"L"),(1.,"R")):
        rr(c,n+"_Visible_eased_slider_rail",BX+s*16.34,0.,2.15,30.33,1.74,9.77,10.77,bronze)
        rr(c,n+"_Separate_rising_anchored_return_cheek",LOCK,s*28.95,4.37,2.03,1.76,8.99,18.5,bronze)
    disc(c,"Raised_centered_actual_return_lock_rod",LOCK,15.5,-28.35,28.35,2.05,0.,bronze,
         lambda x,z,y:(x,y,z))
    geom(c,ANCHOR,*skin((RX-2.42,AX+2.42),[((RX+AX)*.5,0.,(AX-RX)*.5-2.42,26.71,3.79)],
         BAR_Z-2.42,BAR_Z+2.42,(-30.23,30.23),30),bronze)
    Q=[(AX+20.0,0.,BAR_Z-4.06),(AX+8.,0.,BAR_Z-4.06)]
    Q.extend((AX+4.06*math.cos(a),0.,BAR_Z+4.06*math.sin(a)) for a in (math.radians(-90.-7.5*i) for i in range(25)))
    Q.extend([(AX+6.97,0.,10.8),(AX+13.23,0.,10.25),(AX+23.,0.,8.6)])
    ribbon(c,"Short_saddle_leather_fold_around_second_end_anchor",smooth(Q),leather,23.72,1.04)
    rr(c,"Return_anchor_nonstructural_stitched_top_keeper",LOCK+20.51,0.,7.28,24.64,3.69,13.24,14.08,edge)


def polar_hit(q,dx,dy):
    r=1.e6
    for a,b in zip(q,q[1:]+q[:1]):
        x,y=a;u,v=b[0]-x,b[1]-y;d=dx*v-dy*u
        if abs(d)<1.e-10:continue
        t=(x*v-y*u)/d;s=(x*dy-y*dx)/d
        if t>0 and -1.e-9<=s<=1.+1.e-9:r=min(r,t)
    if r>1.e5:raise ValueError("closed polar rim missed")
    return r
def cover(k):
    scale=.80 if k else 1.
    p=[(-18.1,0.),(-17.23,-5.46),(-14.25,-10.89),(-8.25,-14.39),(-.015,-17.04),(17.,-22.6),
       (33.4,-24.7),(39.65,-22.1),(41.10,-16.95),(41.10,16.95),(39.65,22.1),(33.4,24.7),
       (17.,22.6),(-.015,17.04),(-8.25,14.39),(-14.25,10.89),(-17.23,5.46)]
    return [(x*scale if x>0 else x,y) for x,y in p]
def aperture():
    r=3.42;w=.72
    # One joined contour: circle with outward retaining insertion slit.
    a=math.asin(w/r);p=[(r*math.cos(t),r*math.sin(t))
                          for t in [math.pi+a+(math.tau-2*a)*i/106 for i in range(107)]]
    p.extend(((-8.55,w),(-9.19,.40),(-9.24,-.16),(-8.77,-.70)))
    return p
def tabframe(k):
    x,y=(EB if k else EA)
    return lambda u,v,z:(x-u if k else x+u,y-v if k else y+v,z+(6.11 if k else .31))
def tab(c,k,m):
    cloth,leather,edge,bronze,deep,thread,swatch=m
    Q=cover(k);I=aperture();phi=tabframe(k);v=[];f=[];u=[];S=192
    w=[(math.cos(i*math.tau/S),math.sin(i*math.tau/S)) for i in range(S)]
    for j,(outer,scale,z) in enumerate(((True,.984,0.),(True,1.,.46),(True,1.,2.79),(True,.985,3.23),
                                      (False,1.026,3.23),(False,1.,2.916),(False,1.,.304),(False,1.026,0.))):
        for x,y in w:
            r=scale*polar_hit(Q if outer else I,x,y)
            v.append(phi(x*r,y*r,z))
    for j in range(8):
        a=j*S;b=(j+1)%8*S
        for i in range(S):
            q=(i+1)%S;f.append((a+i,a+q,b+q,b+i))
            u.append(((i/S,j/8),((i+1)/S,j/8),((i+1)/S,(j+1)/8),(i/S,(j+1)/8)))
    geom(c,B if k else A,v,f,u,leather)
    n="B" if k else "A"
    # Real short stitches, their crowns sitting outside the leather plane.
    P=[]
    for i in range(74):
        a=i*math.tau/74;r=.850*polar_hit(Q,math.cos(a),math.sin(a))
        P.append((r*math.cos(a),r*math.sin(a)))
    for i in range(5):
        for j in range(9):
            x=(18.0 if k else 23.9)+2.51*i;y=-17.61+4.39*j
            if abs(i-2)==0 or j in (0,8):P.append((x,y))
    polys=[]
    for i,a in enumerate(P):
        b=P[(i+1)%74] if i<74 else (a[0],a[1]+1.)
        dx,dy=(b[0]-a[0],b[1]-a[1]);d=math.hypot(dx,dy);dx/=d;dy/=d
        x,y=a;polys.append([(x+h*dx-w*dy,y+h*dy+w*dx) for h,w in ((-.83,-.235),(.88,-.235),(.88,.235),(-.83,.235))])
    combine(c,n+"_Real_short_perimeter_and_flat_stitch_paths",polys,3.173,3.363,thread,phi)
    # A small separate authentic oval reinforcing button-eye stamp ring.
    disc(c,n+"_Offset_tiny_aged_leather_stamp_courtesy",9.86,0.,3.216,3.31,2.59,2.245,edge,phi)
def stitch(c,m):
    cloth,leather,edge,bronze,deep,thread,swatch=m
    polys=[]
    for x in (LOCK+20.8,LOCK+24.4):
        for i in range(-7,8):
            y=i*2.96;polys.append([(x-.24,y-.85),(x+.24,y-.85),(x+.24,y+.85),(x-.24,y+.85)])
    combine(c,"Visible_return_anchor_thread_at_end_of_loop",polys,14.08,14.372,thread,fn=None)

def pbr(n=1024):
    rng=np.random.default_rng(751119)
    u=np.arange(n,dtype=np.float32)[None,:]/n
    v=np.arange(n,dtype=np.float32)[:,None]/n
    # An authored cedar/plum/cream stepped repeating weave, no borrowed artwork.
    x=np.abs(u-.5)*2.;row=np.mod(2.*v,1.)
    diamond=np.abs(row-.5)*2.+x*1.34
    core=(diamond<.88).astype(np.float32)
    thin=(np.abs(diamond-1.035)<.049).astype(np.float32)
    selvedge=(x>.872).astype(np.float32)
    dash=((np.abs(np.mod(6.*v+.55*x,1.)-.5)<.072)&(x>.60)&(x<.82)).astype(np.float32)
    textile=(1.+.035*lattice(rng,95,n)+.019*np.cos(2.*math.pi*84.*u)*np.cos(2.*math.pi*112.*v))[...,None]
    col=np.broadcast_to(np.array([.396,.211,.136],dtype=np.float32),(n,n,3)).copy()
    col+=core[...,None]*np.array((-.147,-.089,-.068),dtype=np.float32)
    col+=thin[...,None]*np.array((.178,.180,.133),dtype=np.float32)
    col+=selvedge[...,None]*np.array((-.170,-.091,-.070),dtype=np.float32)
    col+=dash[...,None]*np.array((.12,.096,.072),dtype=np.float32)
    a=np.sin(2.*math.pi*84.*u);b=np.cos(2.*math.pi*112.*v)
    h=.063*a+.057*b+.023*a*b+.019*lattice(rng,146,n)
    dx=.23*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1));dy=.23*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    L=np.sqrt(1.+dx*dx+dy*dy)
    return col*textile,np.stack((.5-.5*dx/L,.5+.5*dy/L,.5+.5/L),axis=-1)

def materials(out):
    cloth,b=mat("H075 original woven cinder cedar jacquard with oat through-lines",.642,(.36,.178,.114))
    nt=cloth.node_tree;maps=[]
    with tempfile.TemporaryDirectory(prefix="_h075original_",dir=out) as d:
        for k,v in zip(("BaseColor","Normal"),pbr()):
            p=Path(d)/("H075_jacquard_"+k+".png");png(p,v)
            im=bpy.data.images.load(str(p),check_existing=False);im.name="H075 original jacquard "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+p.name
            f=nt.nodes.new("ShaderNodeTexImage");f.image=im;f.extension="REPEAT";maps.append(f)
    nt.links.new(maps[0].outputs["Color"],b.inputs["Base Color"])
    f=nt.nodes.new("ShaderNodeNormalMap");f.uv_map="UVMap";f.inputs["Strength"].default_value=.82
    nt.links.new(maps[1].outputs["Color"],f.inputs["Color"]);nt.links.new(f.outputs["Normal"],b.inputs["Normal"])
    leather=mat("H075 cognac oiled saddle ends",.528,(.328,.152,.087),.08)[0]
    edge=mat("H075 darker sealed burnished leather and anchor stamp",.634,(.143,.067,.042),.15)[0]
    bronze=mat("H075 desaturated satin honey bronze strap loop hardware",.405,(.451,.291,.157),.79)[0]
    deep=mat("H075 soft warm charcoal secondary material",.677,(.061,.044,.038),.08)[0]
    thread=mat("H075 quiet muted wheat saddle thread",.596,(.567,.369,.226),.02)[0]
    swatch=deep
    return cloth,leather,edge,bronze,deep,thread,swatch

def product(c,m):
    t=collection("01 • Original continuous woven main routing and retained anchor",c)
    hardware(t,m);ribbon(t,WEB,path(),m[0]);stitch(t,m)
    s=collection("02 • Two real keyhole punched and stitched guitar button ends",c)
    tab(s,0,m);tab(s,1,m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H075 Cinder Jacquard • original musical instrument strap",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original guitar strap appearance with actual woven threading and slit button eyes. No strength certification."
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





def hit(ray,n,p,d,L,k,target,epsilon):
    q=ray(n,p,d,L)
    if q is None:raise ValueError(n+" surface missing")
    close(q[k],target,epsilon,n+" geometric witness")
def inspect_geometry(ray):
    down=(0.,0.,-1.)
    for k,n in enumerate((A,B)):
        F=tabframe(k)
        for x,y in ((.12,.15),(-8.5,.025),(.14,2.55),(-3.1,.11)):
            if ray(n,F(x,y,9.),down,10.9) is not None:raise ValueError(n+" actual insertion throat is blocked")
        for x,y in ((-8.4,1.51),(3.89,.23),(-5.43,2.18),(.14,4.81)):
            hit(ray,n,F(x,y,9.),down,10.9,2,F(x,y,3.23)[2],.024)
    for x in (BX-9.08,BX+9.08):
        if ray(SLIDER,(x,.3,19.61),down,17.13) is not None:raise ValueError("false adjustment slot")
        p=ray(WEB,(x,.3,19.61),down,17.13)
        if p is None or not 5.4<p[2]<13.62:raise ValueError("unthreaded open buckle slot")
    hit(ray,SLIDER,(BX+.19,.12,17.42),down,12.,2,10.08,.024)
    hit(ray,ANCHOR,(RX+.11,.22,18.6),down,18.03,2,BAR_Z+2.42,.024)
    if ray(ANCHOR,((RX+AX)*.5,.11,18.6),down,18.03) is not None:
        raise ValueError("anchor has no actual open eye for returning tape")
    r=ray(WEB,(RX+.18,.37,23.11),down,22.6)
    if r is None or not 11.99<r[2]<12.27:raise ValueError("actual woven tape does not return around the end anchor")
    q=ray(WEB,(LOCK+.12,.24,24.75),down,20.)
    if q is None or not 20.52<q[2]<20.74:raise ValueError("actual continuous return does not enclose upper fixed rod")
    return {"separate_figure8_buckle_slots_with_real_webbing_passages":2,"real_punched_leather_button_eyes":2,
            "nominal_shank_cavity_diameter_mm":6.84,"metal_anchor_true_open_slot":True}
def lengths():
    q=path();j=min(range(len(q)), key=lambda k:math.dist(q[k],(RX,0.,BAR_Z-4.25)))
    a=sum(math.dist(u,v) for u,v in zip(q,q[1:j+1]))+math.dist(q[0],(*EA,2.02))+math.dist(q[j],(*EB,q[j][2]))
    b=sum(math.dist(u,v) for u,v in zip(q,q[1:]))
    return a,b

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={A:0,B:0,SLIDER:-2,ANCHOR:0,WEB:2}
    rows=[]
    for n,o in obs.items():
        bm=bmesh.new()
        try:
            bm.from_mesh(o.data);bm.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bad=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            pmin=min((p.calc_area() for p in bm.faces),default=0.)
            if bad or vol<=0. or not o.data.uv_layers or pmin<1.e-14:
                raise ValueError(f"{n}: open={bad}, volume={vol}, min_face={pmin}, UV={len(o.data.uv_layers)}")
            e=len(bm.verts)-len(bm.edges)+len(bm.faces)
            if n in req and e!=req[n]:raise ValueError(n+" actual opening count")
            rows.append((n,raw,bad,round(vol,14)))
        finally:bm.free()
    f=inspect_geometry(lambda n,p,d,L:cast(obs[n],p,d,L))
    o=obs[WEB];v=[tuple(1000.*t for t in o.matrix_world@p.co) for p in o.data.vertices]
    outside=[(x,y,z) for x,y,z in v if abs(y)<22.5 and 5.51<z<10.04 and BX-18.67<x<BX+18.67
             and min(abs(x-(BX-9.08)),abs(x-(BX+9.08)))>5.43]
    if outside:raise ValueError("woven main pass intersects rigid slider land")
    a,b=lengths()
    if not 900.<a<1350. or not b>a+35.:raise ValueError("effective shoulder drape length")
    f.update(effective_nominal_strap_eye_distance_mm=round(a,3),continuous_web_centerline_mm=round(b,3),
        real_nominal_woven_width_mm=2.*F)
    return {"format":label,"passed":True,"parts":rows,"actual_strap_geometry":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12)); k,j=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB")
            q=json.loads(f.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("images",[]))!=2:
            raise ValueError("missing editable mesh or actual embedded jacquard maps")
        if any("TEXCOORD_0" not in t["attributes"] for m in q["meshes"] for t in m["primitives"]):
            raise ValueError("parts lost UV")
        if any("bufferView" not in I for I in q["images"]):raise ValueError("original packed map lost")
    print("H075 QA "+json.dumps(d),flush=True)


def pose(sc,c,v):
    if v=="reverse":
        p=[o for o in sc.objects if o.type=="MESH"]
        T=Matrix.Rotation(math.pi,4,"X")
        h=min((T@o.matrix_world@v.co).z for o in p for v in o.data.vertices)
        T=Matrix.Translation(Vector((0.,0.,.00019-h)))@T
        for o in p:o.matrix_world=T@o.matrix_world
    if v!="fitted":return
    metal=mat("Photo only geometric guitar button retaining caps",.329,(.519,.386,.248),.8)[0]
    wood=mat("Photo only cropped previously unmodeled guitar rim section",.491,(.265,.128,.067))[0]
    line=mat("Photo only guitar warm cream rim binding",.563,(.607,.451,.302))[0]
    for k,(x,y) in enumerate((EA,EB)):
        F=tabframe(k);z=F(0,0,0.)[2]
        off=-1. if k else 1.
        pts=[(x-35.5,y+10.1),(x-34.9,y-10.6),(x-29.2,y-23.7),(x+off*7.63,y-31.42),(x+35.7,y-16.8),
             (x+33.3,y+15.86),(x+13.9,y+29.2),(x-15.72,y+29.11)]
        geom(c,"Photo only pin-mount witness warm cropped guitar rim "+str(k+1),*blank(pts,flat(-18.8),flat(z)),wood)
        disc(c,"Photo only actual resting strap button inner washer "+str(k+1),x,y,z-.04,z+.32,5.77,2.59,line,fn=None)
        disc(c,"Photo only correctly clearanced 5.20mm instrument button shank "+str(k+1),x,y,z+.27,z+3.69,2.6,0.,metal,fn=None)
        disc(c,"Photo only wider retained button head "+str(k+1),x,y,z+3.52,z+4.72,5.57,0.,metal,fn=None)
        axis=cast(sc.objects[A if k==0 else B],(x+.17,y+.15,z+9.2),(0.,0.,-1.),11.3)
        if axis is not None:raise ValueError("photographed button goes through actual hole, not fabric")
        lip=cast(sc.objects[A if k==0 else B],(x+.13,y+4.9,z+9.2),(0.,0.,-1.),11.3)
        if lip is None:raise ValueError("surrounding real leather required for seated button head")

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    c=collection("Photo only • warm listening desk for jacquard strap",sc.collection);pose(sc,c,a.view)
    floor=mat("Photo only cocoa olive slate non-reflective tabletop",.819,(.122,.139,.123))[0]
    z=-18.9 if a.view=="fitted" else -.1
    coat_rect(c,"Photo only continuous studio tabletop without visible frame edge",-2700.,2700.,-2200.,2250.,z-24.,z,
              floor,r=14.6,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.72 if a.view in ("hero","reverse") else .83))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.16
    sc.world=bpy.data.worlds.new("Photo only warm ornamented studio bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.518,.491,.438,1.);bg.inputs["Strength"].default_value=.33
    focus={"hero":(0.,.071),"thread":(.211,-.004),"weave":(-.115,.159),"eye_a":(-.399,-.05),"eye_b":(.4,.007),
           "fitted":(-.41,-.054),"reverse":(0.,-.071),"route":(.276,0.)}[a.view]
    x,y=focus
    d=1. if a.view in ("hero","reverse") else .54
    for n,p,w,ws,hs,col,t in (
        ("Broad amber softbox rakes over the Jacquard",(-.549,-.614,.681),268.,.605,.428,(1.,.839,.718),(-.031,.004,.012)),
        ("Thin cooler soft side on layered return",(.529,-.092,.418),96.,.202,.368,(.804,.918,1.),(.018,.016,.014)),
        ("Back warm film lighting along brass outer bars",(-.057,.551,.47),119.,.352,.248,(1.,.876,.713),(.055,.046,.017)),
        ("Quiet desaturated upper camera fill",(.089,-.341,.706),70.,.552,.536,(.914,.944,.895),(0.,.015,.023))):
        P=(x+p[0]*d,y+p[1]*d,p[2]*d);Q=(x+t[0]*d,y+t[1]*d,t[2]*d)
        bpy.ops.object.light_add(type="AREA",location=P);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w*d*d;o.data.shape="RECTANGLE";o.data.size=ws*d;o.data.size_y=hs*d;o.data.color=col;aim(o,Q)
    modes={"hero":((.138,-.64,.946),(0.,.058,.008),.986),"reverse":((.095,-.546,.927),(0.,-.065,.01),.983),
           "eye_a":((-.396,-.173,.19),(-.392,-.052,.008),.122),"eye_b":((.426,-.15,.188),(.397,.0,.011),.132),
           "fitted":((-.379,-.175,.163),(-.396,-.051,.014),.137),"thread":((.256,-.212,.175),(.209,.0,.011),.145),
           "route":((.273,-.298,.213),(.272,.0,.009),.211),"weave":((-.054,-.029,.21),(-.114,.162,.008),.130)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.002
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
