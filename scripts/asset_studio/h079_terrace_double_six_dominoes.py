"""H079 • Terrace, original complete double-six dominoes and fitted sliding case.

Primary game precedents: Jaques of London, Duke and Alex Cramer (not reproductions).
The real two-part pip faces are hollow below the porcelain plane, including the
particular 0-0 blank; grooved center channels are recessed geometry. The game
is the 28 ways to match 0 through 6, not chess/Go and not appearance variants.
Each domino and all box components are independently editable.
"""
import argparse,json,math,re,struct,sys,tempfile
from collections import Counter
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded

ID="H079"
REFS=("https://www.jaqueslondon.co.uk/products/double-six-dominoes-in-presentation-tin-box",
      "https://www.dukegames.com.tw/en/2-2021/manufacturer/Domino-Tile-id161974.html",
      "https://alexcramer.com/products/dominoes-48-cabin-club")
PAIRS=tuple((i,j) for i in range(7) for j in range(i,7))
W=27.1;H=13.6;T=9.20;DIV=8.38;PIP=8.285;RI=2.674
LINER=6.75;PITCH=28.02;STOW_X=27.78
CASE_X=-63.;CASE_Y=-29.;LID_X=79.;LID_Y=-32.
TRACK_LO=25.61;TRACK_HI=30.25;LID_BOTTOM=26.12;LID_SIDE_TOP=29.87;LID_TOP=34.71
RAIL_X=55.42;CHAMBER_X=56.84;LID_W=56.13
MIN_Y=-99.29;MAX_Y=102.34
PIPS=((),((1,1),),((0,0),(2,2)),((0,0),(1,1),(2,2)),((0,0),(2,0),(0,2),(2,2)),
      ((0,0),(2,0),(1,1),(0,2),(2,2)),((0,0),(0,1),(0,2),(2,0),(2,1),(2,2)))
VIEWS=("hero","chain","full","macro","tray","sliding","closed","edge")
CHAIN=((6,6),(6,3),(3,1),(1,5),(5,2),(2,4),(4,0))
LID_NAMES=("Lid_flat_quartersawn_sliding_tongue","Lid_rebated_ash_cover_with_carved_thumb_notch",
           "Lid_copper_Terrace_mark_separate_inlay")
NAMES=("Case_outer_quartersawn_flat_base","Case_recessed_woven_liner_full_bed",
       "Rail_Left_lower_shoulder","Rail_Right_lower_shoulder","Rail_Left_overhang",
       "Rail_Right_overhang","Case_fixed_closed_end_stop","Case_open_end_low_wall")

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","chain","full","macro","tray","sliding","closed","edge"),default="hero")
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






def geom(c,n,v,f,uv,m):
    return solid(n,v,f,uv,m,c,(0.,0.))
def rr(c,n,x,y,w,h,r,a,b,m):
    return geom(c,n,*blank(rounded(x-w,x+w,y-h,y+h,r),flat(a),flat(b)),m)
def block(c,n,x0,x1,y0,y1,z0,z1,r,m):
    return rr(c,n,(x0+x1)*.5,(y0+y1)*.5,(x1-x0)*.5,(y1-y0)*.5,r,z0,z1,m)
def R2(p,r):
    return (p[0]*math.cos(r)-p[1]*math.sin(r),p[0]*math.sin(r)+p[1]*math.cos(r))
def projected(x,y):
    # Eight real corner chamfer rings, with a dense rounded edge contour.
    A=W-1.36;B=H-1.36
    if abs(x)>A and abs(y)>B:
        dx=abs(x)-A;dy=abs(y)-B;l=math.hypot(dx,dy)
        if l>1.36:
            x=math.copysign(A+1.36*dx/l,x);y=math.copysign(B+1.36*dy/l,y)
    return (x,y)
def crown(x):
    t=min(1.,max(0.,(abs(x)-.36)/.82))
    return DIV+(T-DIV)*t*t*(3.-2.*t)
def face_uv(vs,p):
    dx=max(vs[i][0] for i in p)-min(vs[i][0] for i in p)
    dy=max(vs[i][1] for i in p)-min(vs[i][1] for i in p)
    dz=max(vs[i][2] for i in p)-min(vs[i][2] for i in p)
    if dz>min(dx,dy)*1.05:
        return [(vs[i][0]/(2*W)+.5,vs[i][2]/T) if dx>dy else (vs[i][1]/(2*H)+.5,vs[i][2]/T) for i in p]
    return [(vs[i][0]/(2*W)+.5,vs[i][1]/(2*H)+.5) for i in p]
def pip_coords(left,right):
    return tuple((s*13.48+(-7.02,0.,7.02)[i],(-7.05,0.,7.05)[j]) for s,n in ((-1,left),(1,right)) for i,j in PIPS[n])
def tile_mesh(left,right):
    X=(-W,-26.38,-25.74,-23.73,-16.99,-9.97,-3.24,-1.18,-.96,-.77,-.58,-.36,0.,
       .36,.58,.77,.96,1.18,3.24,9.97,16.99,23.73,25.74,26.38,W)
    Y=(-H,-12.89,-12.24,-10.79,-3.525,3.525,10.79,12.24,12.89,H)
    V=[];F=[];UV=[];S=[];VI={}
    def idx(p):
        q=tuple(round(t,8) for t in p)
        if q not in VI:VI[q]=len(V);V.append(q)
        return VI[q]
    def grid(x,y):
        a,b=projected(x,y);return idx((a,b,crown(x)))
    def face(q,m):
        p=tuple(q);F.append(p);UV.append(face_uv(V,p));S.append(m)
    C=pip_coords(left,right)
    for i,(x,z) in enumerate(zip(X,X[1:])):
        for j,(y,w) in enumerate(zip(Y,Y[1:])):
            B=(grid(x,y),grid(z,y),grid(z,w),grid(x,w))
            C0=[(u,v) for u,v in C if x<u<z and y<v<w]
            if not C0:
                face(B,2 if abs((x+z)*.5)<.56 else 0);continue
            if len(C0)!=1:raise ValueError("each pip has its own physical cell")
            u,v=C0[0]
            if min(u-x,z-u,v-y,w-v)<RI+.46:raise ValueError("pip/wall or another aperture intrudes")
            rings=[[idx((u+rr*math.cos(k*math.tau/32.-3*math.pi/4.),
                         v+rr*math.sin(k*math.tau/32.-3*math.pi/4.),h)) for k in range(32)] for rr,h in
                   ((RI,T),(RI-.145,T-.105),(RI-.385,T-.588),(RI-.65,PIP+.073),(RI-.78,PIP))]
            for q in range(4):
                ring=rings[0];face((B[q],B[(q+1)%4],*(ring[t%32] for t in range((q+1)*8,q*8-1,-1))),0)
            for z0,(O,I) in enumerate(zip(rings,rings[1:])):
                for k in range(32):
                    j=(k+1)%32;face((O[k],O[j],I[j],I[k]),0 if z0<=1 else 2)
            ci=idx((u,v,PIP))
            for k in range(32):face((ci,rings[-1][k],rings[-1][(k+1)%32]),2)
    edge=([(x,Y[0]) for x in X]+[(X[-1],y) for y in Y[1:]]+
          [(x,Y[-1]) for x in X[-2::-1]]+[(X[0],y) for y in Y[-2:0:-1]])
    o=[grid(*q) for q in edge]
    for zz,r,d,m in ((7.86,.401,.36,0),(7.15,.423,.384,0),(6.91,.423,.384,3),
                     (.69,.428,.391,1),(.24,.56,.472,1),(0.,1.008,.855,1)):
        L=[idx((x*(W-r)/W,y*(H-d)/H,zz)) for x,y in (projected(*q) for q in edge)]
        for i in range(len(L)):
            j=(i+1)%len(L);face((o[j],o[i],L[i],L[j]),m)
        o=L
    cc=idx((0.,0.,0.))
    for i in range(len(o)):face((cc,o[(i+1)%len(o)],o[i]),1)
    return V,F,UV,S
def tile_name(a,b):
    return "Tile_"+str(a)+"x"+str(b)+"_Terrace_porcelain_stock"
def tile(c,a,b,m):
    V,F,uv,S=tile_mesh(a,b);o=geom(c,tile_name(a,b),V,F,uv,m[0])
    for mat0 in m[1:4]:o.data.materials.append(mat0)
    for p in o.data.polygons:p.material_index=S[p.index]
    o["left_pips"]=a;o["right_pips"]=b;o["identical_blind_back"]=True;o["material_recesses_are_mesh"]=True
    return o
def case_rel(i):
    slot=i%14
    return ((-STOW_X if slot<7 else STOW_X),PITCH*(slot%7-3),LINER+T*(i//14))
def place(o,p,angle=0.):
    o.location=tuple(x/1000. for x in p);o.rotation_euler.z=angle


def notch_shape(w,lo,hi,r):
    # CCW convex rounded shoulders; intentionally concave finger scoop through the full blade.
    p=[(-w+2.,lo),(w-2.,lo),(w-.57,lo+.59),(w,lo+2.02),(w,hi-2.02),
       (w-.57,hi-.59),(w-2.,hi)]
    p.extend((r*math.cos(-i*math.pi/20.),hi+r*math.sin(-i*math.pi/20.)) for i in range(21))
    p.extend([(-w+2.,hi),(-w+.57,hi-.59),(-w,hi-2.02),(-w,lo+2.02),(-w+.57,lo+.59)])
    return p
FONT={"T":("111","010","010","010","010"),"E":("111","100","110","100","111"),
      "R":("110","101","110","101","101"),"A":("010","101","111","101","101"),
      "C":("111","100","100","100","111")}
def wordmark(c,m):
    v=[];f=[];uv=[];d=.71
    for i,C in enumerate("TERRACE"):
        for j,row in enumerate(FONT[C]):
            for k,mask in enumerate(row):
                if mask!="1":continue
                x=(4*i+k-13)*d;y=-15.6-j*d/1.03
                p=[(x-d*.41,y-d*.414),(x+d*.41,y-d*.414),(x+d*.41,y+d*.414),(x-d*.41,y+d*.414)]
                V,F,U=blank(p,flat(LID_TOP-.041),flat(LID_TOP+.057))
                q=len(v);v+=V;f.extend(tuple(q+j for j in w) for w in F);uv+=U
    return geom(c,LID_NAMES[2],v,f,uv,m)
def lid(c,m):
    ash,fig,linen,rubber,copper=m
    x=geom(c,LID_NAMES[0],*blank(notch_shape(LID_W,MIN_Y,MAX_Y,9.65),flat(LID_BOTTOM),flat(LID_SIDE_TOP)),fig)
    y=geom(c,LID_NAMES[1],*blank(notch_shape(54.22,MIN_Y+.71,MAX_Y-.63,10.21),flat(LID_SIDE_TOP-.14),flat(LID_TOP)),ash)
    for o in (x,y,wordmark(c,copper)):place(o,(LID_X,LID_Y,-LID_BOTTOM))
def box(c,m):
    ash,fig,linen,rubber,copper=m
    boxes=[]
    def B(n,x0,x1,y0,y1,z0,z1,r,ma):
        o=block(c,n,x0,x1,y0,y1,z0,z1,r,ma);boxes.append(o);return o
    B(NAMES[0],-62.59,62.59,-104.22,104.37,1.23,5.89,3.26,ash)
    B(NAMES[1],-56.95,56.95,-99.52,99.91,5.84,LINER,2.82,linen)
    for j,(a,b,e,d,side) in enumerate(((-63.38,-CHAMBER_X,-63.38,-RAIL_X,"Left"),
                                       (CHAMBER_X,63.38,RAIL_X,63.38,"Right"))):
        B("Case_"+side+"_solid_side_with_open_track",a,b,-105.32,105.32,4.94,31.48,1.53,ash)
        B(NAMES[2+j],e,d,-100.87,103.18,24.32,TRACK_LO,.34,fig)
        B(NAMES[4+j],e,d,-100.87,103.18,TRACK_HI,31.55,.34,fig)
        q=-1 if j==0 else 1
        B("Case_"+side+"_fine_oxidized_copper_rail_inlay",
          min(q*63.37,q*63.54),max(q*63.37,q*63.54),-92.8,92.8,9.21,9.67,.05,copper)
    B(NAMES[6],-CHAMBER_X,CHAMBER_X,-105.32,-99.75,5.18,30.20,1.42,fig)
    B(NAMES[7],-CHAMBER_X,CHAMBER_X,99.94,105.32,5.18,23.74,1.39,fig)
    B("Case_fixed_delicate_two_column_liner_separator",-.395,.395,-98.64,98.74,6.66,9.35,.19,fig)
    for i,(x,y) in enumerate(((-50.24,-90.61),(50.24,-90.61),(-50.24,90.61),(50.24,90.61))):
        B("Case_low_nonslip_rubber_foot_"+str(i),x-6.15,x+6.15,y-6.15,y+6.15,0.,1.31,2.23,rubber)
    for o in boxes:place(o,(CASE_X,CASE_Y,0.))
def pbr(N,i):
    a=np.random.default_rng(7919+i*8857);x,y=np.meshgrid(np.arange(N)/N,np.arange(N)/N)
    q=lattice(a,9,N);r=lattice(a,23,N);s=lattice(a,79,N);t=lattice(a,167,N)
    if i==0:
        q0=np.sin(2*math.pi*(42*x+q.T*.087))+np.sin(2*math.pi*(71*y+r*.075))
        grain= .022*q0+.034*s+.015*t
        base=np.asarray((.748,.709,.617))
    elif i==3:
        grain=.034*q+.031*r+.033*s+.026*t
        base=np.asarray((.72,.633,.503))
    else:
        y0=x; x0=y
        warp=38*x0+.83*q+.33*r+(.079*np.sin(2*math.pi*3*y0))
        grain=.121*np.sin(2*math.pi*warp)+.074*np.sin(4*math.pi*warp)+.084*r+.028*t
        base=np.asarray((.609,.452,.310) if i==1 else (.417,.281,.187))
    h=grain*.28;dy,dx=np.gradient(h)
    z=np.sqrt(1.+(dx*4.9)**2+(dy*4.9)**2)
    rgb=base[None,None,:]*(.963+grain[:,:,None])
    norm=np.stack((.5-2.44*dx/z,.5+2.44*dy/z,.5+.5/z),axis=-1)
    return [np.clip(q0,0.,1.).astype(np.float32) for q0 in (rgb,norm)]
def mapped(out,n,p,c,i):
    m,b=mat(n,p,c);T0=m.node_tree;nd=[]
    with tempfile.TemporaryDirectory(dir=out) as t:
        for k,a in zip(("BaseColor","Normal"),pbr(1024 if i in (0,1,2) else 512,i)):
            f=Path(t)/("H079_"+str(i)+"_"+k+".png");png(f,a)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H079 Terrace "+str(i)+" "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            q=T0.nodes.new("ShaderNodeTexImage");q.image=im;nd.append(q)
    T0.links.new(nd[0].outputs["Color"],b.inputs["Base Color"])
    q=T0.nodes.new("ShaderNodeNormalMap");q.uv_map="UVMap";q.inputs["Strength"].default_value=.59
    T0.links.new(nd[1].outputs["Color"],q.inputs["Color"]);T0.links.new(q.outputs["Normal"],b.inputs["Normal"])
    return m
def materials(out):
    cream=mapped(out,"H079 oat porcelain warm honed cap",.404,(.748,.709,.617),3)
    clay=mat("H079 deep smoked plum ceramic body",.434,(.244,.141,.119),.02)[0]
    ink=mat("H079 red-umber matte recess pigment physically below face",.57,(.071,.027,.026),.06)[0]
    gold=mat("H079 warm thin copper ochre fired color",.416,(.523,.313,.141),.49)[0]
    ash=mapped(out,"H079 honeyed quartersawn ash case",.462,(.609,.452,.310),1)
    fig=mapped(out,"H079 toasted natural wood tongue and rail",.471,(.417,.281,.187),2)
    linen=mapped(out,"H079 open-weave flax liner",.718,(.653,.575,.465),0)
    rubber=mat("H079 protective muted charcoal rubber",.727,(.086,.071,.058),.02)[0]
    return (cream,clay,ink,gold),(ash,fig,linen,rubber,gold)
def product(c,m):
    t=collection("01 • Individually removable 28 genuine double-six dominoes",c)
    b=collection("02 • Quartersawn wooden box, liner, and fitted rails",c)
    l=collection("03 • Detached lid with slide-in tongue and finger notch",c)
    for i,(a,k) in enumerate(PAIRS):
        x,y,z=case_rel(i);place(tile(t,a,k,m[0]),(CASE_X+x,CASE_Y+y,z))
    box(b,m[1]);lid(l,m[1])

EXPECTED=48
def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H079 Terrace • 28 double-six dominoes and fitted slide case",sc.collection)
    c["references"]=list(REFS);c["scope"]="Complete original double-six domino set with actual fitting case and double rows."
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






def inspect_geometry(ray):
    down=(0.,0.,-1.);up=(0.,0.,1.)
    def hit(n,p,d,k,z,t=.019,L=44.):
        w=ray(n,p,d,L)
        if w is None:raise ValueError(n+" did not retain physical test surface")
        close(w[k],z,t,n+" measured physical seat or relief")
        return w
    pips=0
    for i,(a,b) in enumerate(PAIRS):
        x,y,z=case_rel(i);x+=CASE_X;y+=CASE_Y;n=tile_name(a,b)
        expected=pip_coords(a,b)
        for A in (-13.48,13.48):
            for X in (-7.02,0.,7.02):
                for Y in (-7.05,0.,7.05):
                    u=A+X;v=Y;k=(u,v) in expected
                    hit(n,(x+u+.016,y+v+.013,z+T+2.),down,2,z+(PIP if k else T),.020,4.)
                    if k:
                        pips+=1
                        pp=ray(n,(x+u+RI-.22,y+v+.018,z+T+2.),down,4.)
                        if pp is None or not z+PIP+.04<pp[2]<z+T-.047:
                            raise ValueError(n+" dots need actual bored bevel and basin, not printed pigment")
                        hit(n,(x+u+RI+.071,y+v+.015,z+T+2.),down,2,z+T,.014,4.)
        for X,Y in ((.211,.641),(-.214,-4.28),(.313,8.217)):
            hit(n,(x+X,y+Y,z+T+1.2),down,2,z+DIV,.018,3.8)
        for xx,yy in ((.12,.04),(-19.98,7.22),(20.07,-6.64)):
            hit(n,(x+xx,y+yy,z-1.69),up,2,z,.013,3.2)
        Z=NAMES[1] if i<14 else tile_name(*PAIRS[i-14])
        hit(Z,(x+3.41,y+1.89,z+1.25),down,2,z,.014,3.9)
    for j,S in enumerate((-1.,1.)):
        x=CASE_X+S*(RAIL_X+.36)
        hit(NAMES[2+j],(x,CASE_Y+.6,28.21),down,2,TRACK_LO,.015,5.7)
        hit(NAMES[4+j],(x,CASE_Y+.6,28.21),up,2,TRACK_HI,.016,5.7)
        n=LID_NAMES[0];X=LID_X+S*(LID_W-.18)
        hit(n,(X,LID_Y+.18,8.25),down,2,LID_SIDE_TOP-LID_BOTTOM,.017,10.8)
        hit(n,(X,LID_Y+.18,-1.86),up,2,0.,.017,4.5)
    for n,yy,z in ((NAMES[6],-102.82,30.20),(NAMES[7],102.81,23.74)):
        hit(n,(CASE_X+.12,CASE_Y+yy,38.81),down,2,z,.019,19.)
    for n in LID_NAMES[:2]:
        if ray(n,(LID_X+.24,LID_Y+MAX_Y-4.68,12.91),down,18.4) is not None:
            raise ValueError("physical finger notch obstructed")
        hit(n,(LID_X+16.31,LID_Y+MAX_Y-4.68,12.91),down,2,
            (LID_SIDE_TOP if n==LID_NAMES[0] else LID_TOP)-LID_BOTTOM,.016,18.4)
    if pips!=168:raise ValueError("incorrect number of double-six dots")
    return {"pieces":28,"pairs":"each unordered pair 0..6 exactly once","bores_count":pips,"dividing_grooves":28,
            "all_identical_blind_backs":True,"actual_two_column_tiers":[14,14]}
def slide_metrics():
    values=(CHAMBER_X-LID_W,TRACK_HI-LID_SIDE_TOP,LID_BOTTOM-TRACK_LO,RAIL_X-(STOW_X+W),
            PITCH-2*H,2*(STOW_X-W)-.79,LID_BOTTOM-(LINER+2*T),MIN_Y+99.75,LID_W-RAIL_X,RAIL_X-54.22,
            LID_BOTTOM-23.74)
    if min(values)<.22 or max(values)>2.45:raise ValueError("real lid or domino clearance lost")
    return dict(zip(("tongue_side","tongue_top","tongue_bottom","tile_to_rails","tile_to_tile",
                     "tile_to_divider","box_top_stage","far_stop","rail_capture","cover_to_rail","exit_lip"),
                    (round(x,5) for x in values)))
def verify(label):
    sc=bpy.context.scene
    obs={o.name:o for o in sc.objects if o.type=="MESH"}
    expected_set={tile_name(*p) for p in PAIRS}
    if len(obs)!=EXPECTED or {n for n in obs if n.startswith("Tile_")}!=expected_set or any(o.type not in ("MESH","EMPTY") for o in sc.objects):
        raise ValueError("actual asset-only 48 physical pieces including 28 unique editable tiles required")
    for n in expected_set:
        o=obs[n]
        if len(o.data.materials)!=4 or set(p.material_index for p in o.data.polygons)!={0,1,2,3}:
            raise ValueError(n+" independent face/body/stripe/bored pigment assignments missing")
    R=[]
    for n,o in obs.items():
        b=bmesh.new()
        try:
            b.from_mesh(o.data);b.transform(o.matrix_world)
            raw=sum(not e.is_manifold for e in b.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-7)
            e=sum(not E.is_manifold for E in b.edges);v=b.calc_volume(signed=True)
            area=min((f.calc_area() for f in b.faces),default=0.)
            if e or v<=0. or area<1.e-14 or not o.data.uv_layers:
                raise ValueError(f"{n}: open={e}, volume={v}, min_face={area}, UV={len(o.data.uv_layers)}")
            if n.startswith("Tile_") and len(b.verts)-len(b.edges)+len(b.faces)!=2:
                raise ValueError(n+" bores must be blind cavities")
            R.append((n,len(b.verts),raw,round(v,14)))
        finally:b.free()
    geometry=inspect_geometry(lambda n,p,d,L:cast(obs[n],p,d,L))
    return {"format":label,"physical_parts":R,"tiles_and_box":geometry,"clearance_mm":slide_metrics(),"passed":True}
def audit(a):
    load(a);R=verify(a.format)
    if a.format=="glb":
        with (a.out/(ID+".glb")).open("rb") as f:
            h=f.read(12);n,k=struct.unpack("<II",f.read(8))
            if h[:4]!=b"glTF" or k!=0x4e4f534a:raise ValueError("GLB v2 product container required")
            g=json.loads(f.read(n))
        if len(g.get("meshes",()))!=EXPECTED or len(g.get("images",()))!=8 or any("bufferView" not in q for q in g.get("images",())) or g.get("cameras"):
            raise ValueError("all independent GLB objects and embedded images required, no camera")
    else:
        I=[im for im in bpy.data.images if im.name.startswith("H079 Terrace")]
        if len(I)!=8 or any(not q.packed_file for q in I):raise ValueError("eight internally packed original textures")
    print("H079 QA "+json.dumps(R),flush=True)
def chain_data():
    found=set()
    for i,(a,b) in enumerate(CHAIN):
        Q=tuple(sorted((a,b)))
        if Q not in PAIRS or Q in found or i and CHAIN[i-1][1]!=a:
            raise ValueError("chain shows a duplicate or illegally mismatched domino")
        found.add(Q)
        A=(math.pi*.5 if i==0 else 0. if a<=b else math.pi)
        x=(-159.05 if i==0 else -117.71+54.89*(i-1))
        yield Q,(x,133.16,0.),A
def pose(sc,view):
    if view in ("hero","chain"):
        for Q,p,A in chain_data():place(sc.objects[tile_name(*Q)],p,A)
        if view=="chain":
            Qnames={tile_name(*Q) for Q,_,_ in chain_data()}
            for o in sc.objects:o.hide_render=o.name not in Qnames
    if view=="full":
        for i,Q in enumerate(PAIRS):place(sc.objects[tile_name(*Q)],((i%4-1.5)*62.02,(3-i//4)*32.67,0.))
        for o in sc.objects:
            if not o.name.startswith("Tile_"):o.hide_render=True
    if view in ("sliding","closed"):
        for name in LID_NAMES:place(sc.objects[name],(CASE_X,CASE_Y+(101.7 if view=="sliding" else 0.),0.))
    if view in ("macro","edge"):
        for o in sc.objects:o.hide_render=True
        H=((0,0),(2,6),(4,5)) if view=="macro" else ((0,3),(1,4),(6,6))
        for i,(Q,p,A) in enumerate(zip(H,((-26.12,17.8,0.),(18.1,-13.51,0.),(-40.05,-37.01,0.)),
                                      (math.radians(-11.),math.radians(17.),math.radians(88.)))):
            o=sc.objects[tile_name(*Q)];place(o,p,A);o.hide_render=False
            if view=="edge" and i==1:
                place(o,(p[0],p[1],T),A);o.rotation_euler.x=math.pi
    if view=="tray":
        for n in LID_NAMES:sc.objects[n].hide_render=True
        for i,Q in enumerate(((1,6),(2,6),(3,5),(3,6),(4,5),(4,6),(5,5),(5,6),(6,6))):
            place(sc.objects[tile_name(*Q)],(78.+58.*(i%2),-65.+30.8*(i//2),0.),(.056 if i%2 else -.051))



CAM={
 "hero":((.164,-.463,.454),(.013,.013,.014),.444,.83),
 "chain":((.019,.036,.407),(.018,.128,.005),.422,.44),
 "full":((0.,-.043,.445),(0.,0.,.007),.294,.91),
 "macro":((.071,-.156,.142),(-.012,-.012,.005),.161,.81),
 "tray":((.184,-.398,.468),(.019,-.021,.014),.394,.86),
 "sliding":((.133,-.379,.389),(-.061,.015,.016),.321,1.08),
 "closed":((.135,-.316,.305),(-.063,-.028,.017),.267,1.07),
 "edge":((.087,-.149,.079),(-.012,-.013,.005),.161,.75)}
def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • subdued warm game room tabletop",sc.collection)
    floor=mat("Photo only deep warm pine-slate matte tabletop",.811,(.102,.131,.116))[0]
    rr(c,"Photo only seamless hand-finished tabletop",0.,0.,1450.,1450.,9.,-25.,-.045,floor)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    p,t,z,ratio=CAM[a.view]
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*ratio)
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast"
    sc.view_settings.exposure=-1.32 if a.view in ("edge","macro","chain") else -1.22
    sc.world=bpy.data.worlds.new("Photo only soft warm muted room ambience");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.473,.502,.477,1.);bg.inputs["Strength"].default_value=.285
    for n,q,w,ws,hs,col,look in (
         ("Low raking warm window reads engraved clay",(-.314,-.242,.257),43.5,.223,.176,(1.,.872,.724),(0.,.034,.011)),
         ("Cool gentle outline separates box from tabletop",(.257,-.091,.192),15.6,.101,.167,(.802,.90,1.),(.036,.021,.016)),
         ("Narrow quiet soft copper edge",(-.13,.23,.168),18.1,.157,.111,(1.,.894,.762),(0.,.045,.015)),
         ("Quiet diffused opposite ambient",(.079,-.112,.354),6.7,.259,.209,(.922,.937,.875),(0.,-.035,.024))):
        bpy.ops.object.light_add(type="AREA",location=q);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
