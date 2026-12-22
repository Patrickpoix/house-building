"""H078 • Autumn Current original complete tabletop Go (Weiqi/Baduk) set.
British Go Association equipment proportions and play guidance, not a replica:
https://www.britgo.org/learners/make.html
https://www.britgo.org/files/rules/rulesofplay.pdf
Actual 19 crossed lines in each direction, 9 star points, two hollow wooden
bowls and two independently fitted lids with all 181 black/180 white stones.
Six-photo perspectives show play by placement, not the unrelated chess rules.
"""
import argparse,json,math,re,struct,sys,tempfile
from collections import Counter
from pathlib import Path
import bpy,bmesh,numpy as np
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,lattice,mat,png,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus

ID="H078"
REFS=("https://www.britgo.org/learners/make.html","https://www.britgo.org/files/rules/rulesofplay.pdf")
PX=22.35;PY=23.93;TOP=36.50;GZ=36.545;ZHA=36.574
STD=(181,180)
COL="ABCDEFGHJKLMNOPQRST"
RAD=(10.92,10.73);TH=(8.15,8.1)
CEN=((-313.4,59.6),(313.4,-41.4))
LIDS=((-316.3,-118.7),(316.3,133.75))
RIM=79.2
GRID="Board_Connected_real_19_by_19_inlaid_grid"
LC="Board_Actual_A_to_T_file_markings_without_I"
EXPECTED=394
WHITE_MESH="WhiteGoStone_lenticular_editable"
BLACK_MESH="BlackGoStone_lenticular_editable"
FONT={
"J":"00111/00010/00010/00010/00010/10010/01100",
"Q":"01110/10001/10001/10001/10101/10010/01101",
"1":"00100/01100/00100/00100/00100/00100/01110","2":"01110/10001/00001/00010/00100/01000/11111",
"0":"01110/10001/10011/10101/11001/10001/01110","5":"11111/10000/10000/11110/00001/00001/11110",
"6":"01110/10000/10000/11110/10001/10001/01110","7":"11111/00001/00010/00100/01000/01000/01000",
"8":"01110/10001/10001/01110/10001/10001/01110","9":"01110/10001/10001/01111/00001/00001/01110","Z":"11111/00001/00010/00100/01000/10000/11111",
"3":"11110/00001/00001/01110/00001/00001/11110","4":"00010/00110/01010/10010/11111/00010/00010",
"A":"01110/10001/10001/11111/10001/10001/10001","B":"11110/10001/10001/11110/10001/10001/11110",
"C":"01111/10000/10000/10000/10000/10000/01111","D":"11110/10001/10001/10001/10001/10001/11110",
"E":"11111/10000/10000/11110/10000/10000/11111","G":"01111/10000/10000/10111/10001/10001/01111",
"I":"11111/00100/00100/00100/00100/00100/11111","L":"10000/10000/10000/10000/10000/10000/11111",
"F":"11111/10000/10000/11110/10000/10000/10000","H":"10001/10001/10001/11111/10001/10001/10001",
"K":"10001/10010/10100/11000/10100/10010/10001","M":"10001/11011/10101/10101/10001/10001/10001","N":"10001/11001/10101/10011/10001/10001/10001",
"O":"01110/10001/10001/10001/10001/10001/01110","P":"11110/10001/10001/11110/10000/10000/10000",
"R":"11110/10001/10001/11110/10100/10010/10001","S":"01111/10000/10000/01110/00001/00001/11110",
"F":"11111/10000/10000/11110/10000/10000/10000","H":"10001/10001/10001/11111/10001/10001/10001",
"T":"11111/00100/00100/00100/00100/00100/00100","U":"10001/10001/10001/10001/10001/10001/01110",
"Y":"10001/10001/01010/00100/00100/00100/00100","V":"10001/10001/10001/10001/10001/01010/00100","W":"10001/10001/10001/10101/10101/11011/10001",
"+":"00000/00100/00100/11111/00100/00100/00000","-":"00000/00000/00000/11111/00000/00000/00000",
" ":"00000/00000/00000/00000/00000/00000/00000"}
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","setup","opening","capture","stone","vessel","closed","grid"),default="hero")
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









def board(c,m):
    ash,walnut,mark,cream,black,white,dark,metal=m
    rr(c,"Board_Quarter_sawn_honey_table_goban_flat_face",0.,0.,211.32,227.14,4.45,7.92,TOP,ash)
    rr(c,"Board_Separate_solid_rounded_walnut_base",0.,0.,208.21,224.31,4.01,2.09,8.01,walnut)
    rr(c,"Board_Dark_cushion_parent_floor_thin_plane",0.,0.,205.64,221.82,3.93,1.16,2.98,dark)
    for i,(x,y) in enumerate(((-184.2,-201.),(184.2,-201.),(-184.2,201.),(184.2,201.))):
        disc(c,"Board_Individual_low_rubber_foot_"+str(i),x,y,0.,2.36,11.58,0.,dark,fn=None)
    for j,y in enumerate((-226.76,226.76)):
        rr(c,"Board_Hand_finish_fine_inlaid_walnut_edge_"+str(j),0.,y,201.08,.41,.38,31.9,32.59,walnut)
    grid(c,mark)
    for i in (3,9,15):
        for j in (3,9,15):
            disc(c,"Board_Independent_star_point_"+str(i).zfill(2)+"_"+str(j).zfill(2),
                 (i-9)*PX,(j-9)*PY,36.477,ZHA,1.875,0.,mark,fn=None)
    w=tuple((ch,(i-9)*PX-1.39,-222.32,.7) for i,ch in enumerate(COL))
    write(c,LC,w,36.483,36.568,mark,fn=None)
    write(c,"Board_Far_side_flipped_for_facing_player_inlaid_coord",w,36.483,36.568,mark,lambda x,y,z:(-x,-y,z))
    for s in (-1.,1.):
        z=tuple((str(i+1),s*206.20-(2.6 if i>=9 else 1.42),(i-9)*PY+2.07,.661) for i in range(19))
        write(c,"Board_Ranks_inlaid_"+("Right" if s>0 else "Left"),z,36.483,36.568,mark,fn=None)

def grid(c,m):
    X=[j*PX+k for j in range(-9,10) for k in (-.43,.43)]
    Y=[j*PY+k for j in range(-9,10) for k in (-.43,.43)]
    v=[];f=[];u=[];mp={}
    def vertex(i,j,h):
        a=i,j,h
        if a not in mp:mp[a]=len(v);v.append((X[i],Y[j],36.11+h*.435))
        return mp[a]
    def cell(i,j):return 0<=i<len(X)-1 and 0<=j<len(Y)-1 and (i%2==0 or j%2==0)
    def face(q):
        p=tuple(vertex(*a) for a in q);f.append(p)
        if all(v[k][2]==v[p[0]][2] for k in p):u.append(tuple((.5+v[k][0]/425.,.5+v[k][1]/457.) for k in p))
        else:u.append(((0.,0.),(.42,0.),(.42,.07),(0.,.07)))
    for i in range(len(X)-1):
        for j in range(len(Y)-1):
            if not cell(i,j):continue
            P=((i,j),(i+1,j),(i+1,j+1),(i,j+1))
            face(tuple((a,b,1) for a,b in P));face(tuple((a,b,0) for a,b in reversed(P)))
            for d,k in enumerate(((i,j-1),(i+1,j),(i,j+1),(i-1,j))):
                if cell(*k):continue
                a,b=P[d];e,f0=P[(d+1)%4]
                face(((a,b,0),(e,f0,0),(e,f0,1),(a,b,1)))
    geom(c,GRID,v,f,u,m)


# Cross sections expressed as (radius, height); a real thick wall joins both curves.
INB=((1.2,9.2),(31.11,9.2),(42.4,9.41),(51.08,12.25),(60.55,16.87),(67.09,21.99),(72.68,29.77),
     (75.38,38.37),(76.35,49.08),(77.04,64.8),(77.51,76.05),(77.84,78.78),(78.27,RIM))
OUTB=((42.13,1.09),(47.11,1.09),(51.3,2.13),(61.82,5.34),(70.26,11.05),(76.09,17.29),
      (81.36,26.69),(84.54,38.4),(85.11,49.09),(84.9,60.33),(84.13,70.55),(83.72,76.61),(83.55,78.61),(82.92,RIM))
INNER_LID=((.63,7.95),(16.98,7.91),(29.1,7.72),(49.99,6.42),(63.82,4.37),(76.5,2.81),
           (82.88,2.52),(83.9,.81),(84.07,.12))
OUTER_LID=((85.71,.12),(86.25,.65),(86.09,2.57),(85.4,4.3),(83.05,5.93),(79.12,7.03),
           (66.16,9.12),(46.02,10.32),(26.9,10.91),(14.,11.41),(6.38,11.6),(.7,11.6))
LID_MAX=11.6
SEATED=RIM-1.64
BOWL_NAMES=("Bowl_Black_hollow_turned_walnut_main_body","Bowl_White_hollow_turned_honey_ash_main_body")
LID_NAMES=("Bowl_Black_independent_actual_fitting_capture_lid","Bowl_White_independent_actual_fitting_capture_lid")

def revolve(c,n,prof,m,xf,seg=120,uv="side"):
    V=[];F=[];U=[]
    for a,z in prof:
        for i in range(seg):
            t=i*math.tau/seg;V.append(xf(a*math.cos(t),a*math.sin(t),z))
    K=len(prof)
    for j in range(K-1):
        a=j*seg;b=a+seg
        for k in range(seg):
            i=(k+1)%seg;F.append((a+k,a+i,b+i,b+k))
            U.append(((k/seg,prof[j][1]/88.),((k+1)/seg,prof[j][1]/88.),((k+1)/seg,prof[j+1][1]/88.),(k/seg,prof[j+1][1]/88.)))
    for j in (0,K-1):
        q=tuple(range(j*seg,(j+1)*seg));q=q[::-1] if j==0 else q
        F.append(q);U.append(tuple((.5+.5*math.cos((k%seg)*math.tau/seg),.5+.5*math.sin((k%seg)*math.tau/seg)) for k in q))
    return geom(c,n,V,F,U,m)

def bowl(c,k,m):
    ash,walnut,mark,cream,black,white,dark,metal=m
    x,y=CEN[k];z0=LIDS[k]
    wood=(walnut,ash)[k]
    revolve(c,BOWL_NAMES[k],OUTB+tuple(reversed(INB)),wood,lambda a,b,z:(x+a,y+b,z))
    disc(c,("Black" if k==0 else "White")+"_Bowl_floor_felt_support_ring",x,y,0.,1.54,46.28,40.32,dark,fn=None)
    disc(c,("Black" if k==0 else "White")+"_Bowl_aged_honey_fine_decorative_band",x,y,70.27,70.78,84.29,83.57,metal,fn=None)
    revolve(c,LID_NAMES[k],INNER_LID+OUTER_LID,wood,lambda a,b,z:(z0[0]+a,z0[1]+b,LID_MAX-z+.10))
    disc(c,("Black" if k==0 else "White")+"_Lid_thin_underfelt_center_rest",
         z0[0],z0[1],.0,.47,6.29,0.,dark,fn=None)

def stone_prof(k):
    r=RAD[k];z=TH[k]
    return [(r*a,z*b) for a,b in ((.116,0.),(.198,.014),(.325,.047),(.479,.098),(.645,.189),
           (.796,.276),(.907,.375),(.973,.461),(1.,.51),(.989,.568),(.947,.643),
           (.869,.715),(.758,.794),(.608,.879),(.438,.944),(.279,.979),(.148,.995),(.079,1.))]

def ir(z):
    for (r0,a),(r1,b) in zip(INB,INB[1:]):
        if a<=z<=b and a!=b:return r0+(r1-r0)*(z-a)/(b-a)
    return INB[0 if z<INB[0][1] else -1][0]

def wall_room(k,z):
    p=stone_prof(k)
    bul=[ir(z+h)-r for r,h in p]
    for r,t in INB:
        if z<t<z+TH[k]:
            u=t-z
            for (a,h),(b,i) in zip(p,p[1:]):
                if h<=u<=i:
                    bul.append(r-(a+(b-a)*(u-h)/(i-h)));break
    return min(bul)

def pack(k):
    # Low columns seat against the solid interior floor or sloping bowl wall.
    # Stones in one column share an axis and meet flat lens lands, rather than
    # hovering on a volume/point proxy. Neighboring columns are truly clear.
    res=[];x0,y0=CEN[k];pitch=22.78;layers=[]
    rot=math.radians(11.7+17.8*k);co=math.cos(rot);si=math.sin(rot)
    for i in range(-4,5):
        for l in range(-4,5):
            a=pitch*(l+.5*(i%2))+.29*math.cos(i*2.46+l*1.13+k)
            b=pitch*math.sqrt(.75)*i+.27*math.sin(1.78*i+2.13*l+k)
            r=math.hypot(a,b)
            if r>63.4:continue
            lo=9.2;hi=RIM-.5-TH[k]
            if wall_room(k,lo)>=r+.017:hi=lo
            else:
                if wall_room(k,hi)<r+.017:raise ValueError("one lateral stone column cannot fit")
                for _ in range(34):
                    t=(lo+hi)*.5
                    if wall_room(k,t)<r+.017:lo=t
                    else:hi=t
            layers.append([x0+a*co-b*si,y0+a*si+b*co,hi,0])
    for j in range(STD[k]):
        Q=min(layers,key=lambda p:(p[2],p[0]+.07*p[1]))
        if Q[2]+TH[k]>RIM-.5:raise ValueError("lid wood cannot seat over the full stone inventory")
        res.append(tuple(Q));Q[2]+=TH[k];Q[3]+=1
    return res

def stone_name(k,j):return ("Stone_Black_" if k==0 else "Stone_White_")+str(j+1).zfill(3)
def stones(c,k,m):
    p=pack(k);M=m[4+k]
    first=revolve(c,stone_name(k,0),stone_prof(k),M,lambda x,y,z:(x,y,z),seg=72)
    first.data.name=(BLACK_MESH,WHITE_MESH)[k]
    for j,(x,y,z,d) in enumerate(p):
        if j==0:o=first
        else:o=bpy.data.objects.new(stone_name(k,j),first.data);c.objects.link(o)
        o.location=(x/1000.,y/1000.,z/1000.)
        o.rotation_euler.z=math.radians((j*37.13+19.3*k)%360.)


def pbr(n=1024,style=0):
    rng=np.random.default_rng(781119+41*style)
    k=np.arange(n,dtype=np.float32)/n
    u=k[None,:];v=k[:,None];a=lattice(rng,27,n);b=lattice(rng,163,n)
    if style==2:
        z=u+.016*np.sin(v*math.tau)+.0022*a
        veins=(.5+.5*np.sin(2*math.pi*(42.*z+.405*np.sin(z*math.tau*7))))**3.7
        return ((.957-.095*veins+.026*b)[...,None]*np.array((.81,.714,.568),dtype=np.float32),)
    z=u+.052*np.sin(v*math.tau+.69)+.018*np.sin(v*math.tau*3.)+.0023*a
    x=(.5+.5*np.sin(2*math.pi*(41.*z+.6*np.sin(z*math.tau*6))))**4
    y=(.5+.5*np.sin(2*math.pi*(139.*z+.44*np.sin(z*math.tau*8))))**8
    d=np.array((.641,.481,.328) if style==0 else (.403,.241,.143),dtype=np.float32)
    col=(1.+.066*a+.055*x-.16*y+.028*b)[...,None]*d
    h=.087*x-.115*y+.026*b
    dx=.19*(np.roll(h,-1,axis=1)-np.roll(h,1,axis=1));dy=.19*(np.roll(h,-1,axis=0)-np.roll(h,1,axis=0))
    w=np.sqrt(1.+dx*dx+dy*dy)
    return col,np.stack((.5-.5*dx/w,.5+.5*dy/w,.5+.5/w),axis=-1)

def mapped(out,n,rough,col,i):
    m,b=mat(n,rough,col);T=m.node_tree;nodes=[]
    with tempfile.TemporaryDirectory(prefix="_h078_surface_",dir=out) as t:
        for k,q in zip(("BaseColor","Normal"),pbr(1024,i)):
            f=Path(t)/("H078_"+str(i)+"_"+k+".png");png(f,q)
            im=bpy.data.images.load(str(f),check_existing=False);im.name="H078 original "+str(i)+" "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+f.name
            nd=T.nodes.new("ShaderNodeTexImage");nd.image=im;nodes.append(nd)
    T.links.new(nodes[0].outputs["Color"],b.inputs["Base Color"])
    if len(nodes)>1:
        nm=T.nodes.new("ShaderNodeNormalMap");nm.uv_map="UVMap";nm.inputs["Strength"].default_value=.67
        T.links.new(nodes[1].outputs["Color"],nm.inputs["Color"]);T.links.new(nm.outputs["Normal"],b.inputs["Normal"])
    return m

def materials(out):
    ash=mapped(out,"H078 honey oiled ash with fine endgrain streaks",.488,(.47,.30,.172),0)
    walnut=mapped(out,"H078 warmed walnut carved bowl trim",.462,(.265,.146,.072),1)
    mark=mat("H078 softly dark ink in the real grid channels",.692,(.048,.041,.035),.05)[0]
    cream=mat("H078 warm ochre board accent",.55,(.533,.371,.205),.11)[0]
    black,b=mat("H078 dark charcoal blue rounded slate stone",.365,(.059,.066,.059),.16)
    b.inputs["Coat Weight"].default_value=.13;b.inputs["Coat Roughness"].default_value=.39
    white=mapped(out,"H078 quiet oyster shell white stones",.378,(.635,.574,.455),2)
    dark=mat("H078 muted mushroom felt underneath bowls and board",.743,(.11,.094,.071),.04)[0]
    metal=mat("H078 muted honey-bronze fine bowl line",.426,(.47,.302,.153),.7)[0]
    return ash,walnut,mark,cream,black,white,dark,metal

def product(c,m):
    board(collection("01 • True 19 by 19 physical intersections and nine stars",c),m)
    for k,s in enumerate(("Black","White")):
        b=collection("02 • "+s+" turned hollow bowl and capture lid",c);bowl(b,k,m)
        st=collection("03 • "+s+" full official-style number of independently editable stones",c);stones(st,k,m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H078 Autumn Current • original full board and 361 Go stones",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original 19-line board, two fitted capture lids and 361 solid stones actual inventory. Not competition equipment certified."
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





OPENING=((3,3),(15,15),(15,3),(3,15),(9,3),(15,9),(3,9),(9,15),(4,5),(14,13),
         (12,4),(5,14),(6,8),(14,6),(10,10),(4,12),(10,6),(17,12))
CAPTURE=((2,3),(3,3),(3,2),(14,14),(4,3),(15,16),(3,4))

def liberties(P,S):
    path=[P];group={P};empty=set();k=S[P][0]
    while path:
        a,b=path.pop()
        for X,Y in ((a-1,b),(a+1,b),(a,b-1),(a,b+1)):
            if not (0<=X<19 and 0<=Y<19):continue
            q=X,Y
            if q not in S:empty.add(q)
            elif S[q][0]==k and q not in group:group.add(q);path.append(q)
    return group,empty

def game(moves):
    S={};removed=[];numbers=[0,0];prev=None
    for j,t in enumerate(moves):
        k=j%2
        if t in S or any(e<0 or e>18 for e in t):raise ValueError("occupied or invalid board intersection")
        before={a:u for a,(u,_) in S.items()}
        q=STD[k]-1-numbers[k];numbers[k]+=1;S[t]=(k,q)
        x,y=t
        for a in ((x+1,y),(x-1,y),(x,y-1),(x,y+1)):
            if a in S and S[a][0]!=k:
                gp,lib=liberties(a,S)
                if not lib:
                    for p in sorted(gp):removed.append((k,S.pop(p)))
        if not liberties(t,S)[1]:raise ValueError("suicidal photo-play step")
        if prev=={a:u for a,(u,_) in S.items()}:raise ValueError("immediate photo-game ko")
        prev=before
    return S,removed

def hit(ray,n,p,d,L,k,t,eps):
    q=ray(n,p,d,L)
    if q is None:raise ValueError(n+" real surface absent")
    close(q[k],t,eps,n+" actual hardware limit")
def inspect_board(ray):
    d=(0.,0.,-1.)
    for i in range(19):
        for j in range(19):
            hit(ray,GRID,((i-9)*PX+.12,(j-9)*PY+.11,40.),d,5.5,2,GZ,.019)
    for i in range(18):
        for j in range(18):
            if ray(GRID,((i-8.5)*PX,(j-8.5)*PY,40.),d,5.5) is not None:
                raise ValueError("board is a chess-like filled cell rather than a true crossed line field")
    for i in (3,9,15):
        for j in (3,9,15):
            hit(ray,"Board_Independent_star_point_"+str(i).zfill(2)+"_"+str(j).zfill(2),
                 ((i-9)*PX+.19,(j-9)*PY+.17,40.),d,6.1,2,ZHA,.023)
    for k,n in enumerate(BOWL_NAMES):
        x,y=CEN[k]
        hit(ray,n,(x+.17,y+.24,RIM+11.22),d,86.22,2,9.2,.031)
        hit(ray,n,(x+80.8,y+.41,RIM+9.18),d,13.,2,RIM,.025)
        x,y=LIDS[k]
        hit(ray,LID_NAMES[k],(x+.25,y+.33,19.5),d,19.8,2,LID_MAX+.1-7.95,.031)
    for i,ch in enumerate(COL):
        for u,v,on in glyph(ch,(i-9)*PX-1.39,-222.32,.7):
            if (ray(LC,(u,v,40.0),d,9.) is not None)!=on:raise ValueError("file engraving reversed")
    A,_=game(OPENING);B,R=game(CAPTURE)
    if len(A)!=18 or len(B)!=6 or R!=[(0,(1,179))]:
        raise ValueError("photo-only realistic opening and demonstrated capture changed")
    return {"real_19_by_19_intersections":361,"true_engraved_star_points":9,"actual_independent_turned_lids":2,
            "file_markers_skip_I":True,"photo_placement_sequence_legal":True,"go_rules_not_chess":True}

def inventory(pos):
    walls=[];neighbors=[];tops=[];hold=[]
    for k in (0,1):
        C=pack(k);layers={}
        ex,ey=CEN[k];P=[]
        for i,Q in enumerate(C):
            x,y,z=p=pos(stone_name(k,i))
            if math.dist(p,Q[:3])>.035:raise ValueError("stone packing position changed in native or GLB assets")
            wall=wall_room(k,z)-math.hypot(x-ex,y-ey)
            if wall<.011:raise ValueError("contained lens wall overlap")
            walls.append(wall)
            tops.append(z+TH[k])
            xy=(round(x,4),round(y,4));layers.setdefault(xy,[]).append(z)
            P.append((x,y,z))
        for xy,Z in layers.items():
            zs=sorted(Z)
            m=wall_room(k,zs[0])-math.hypot(xy[0]-ex,xy[1]-ey)
            if abs(zs[0]-9.2)>.06 and not .010<m<.025:
                raise ValueError("one whole column has no actual bowl or neighbor geometric support")
            for a,b in zip(zs,zs[1:]):
                close(b-a,TH[k],.017,"lens stack contact between same actual column")
                hold.append(b-a)
        ls=list(layers)
        neighbors.extend(math.dist(p,q)-2.*RAD[k] for i,p in enumerate(ls) for q in ls[i+1:])
    if min(neighbors)<.12 or max(tops)>SEATED+1.0 or min(walls)<.01:raise ValueError("bowl practical fixture clearance")
    return {"full_supported_inventory":[181,180],"lowest_wall_clearance_mm":round(min(walls),4),
            "tightest_neighbor_horizontal_clearance_mm":round(min(neighbors),4),
            "top_stone_z_mm":round(max(tops),4),"footprint_control_stack_intervals":len(hold)}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"unexpected model with {len(obs)} parts, expected {EXPECTED}")
    unique=set();rows=[]
    for n,o in obs.items():
        h=o.data.as_pointer()
        if h in unique:continue
        unique.add(h);bm=bmesh.new()
        try:
            bm.from_mesh(o.data)
            raw=sum(not e.is_manifold for e in bm.edges)
            if raw and label=="glb":bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1.e-7)
            bd=sum(not e.is_manifold for e in bm.edges);vol=bm.calc_volume(signed=True)
            ar=min((p.calc_area() for p in bm.faces),default=0.)
            if bd or vol<=0. or ar<1.e-14 or not o.data.uv_layers:raise ValueError(f"{n}: closed volume failure {bd}, {ar}, {vol}")
            if n==GRID and len(bm.verts)-len(bm.edges)+len(bm.faces)!=-646:raise ValueError("324 true open square spaces")
            rows.append((n,raw,bd,round(vol,14)))
        finally:bm.free()
    geom=inspect_board(lambda n,p,d,L:cast(obs[n],p,d,L))
    geom.update(inventory(lambda n:tuple(1000.*x for x in obs[n].matrix_world.translation)))
    expected_mesh_datums=EXPECTED-361+2
    if len(rows)!=expected_mesh_datums:raise ValueError("361 editable stone nodes should share exactly two datums")
    return {"format":label,"passed":True,"unique_meshes":rows,"actual_go_geometry":geom}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));z,t=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or t!=b"JSON":raise ValueError("bad GLB")
            q=json.loads(f.read(z))
        if len(q.get("meshes",[]))!=EXPECTED-361+2 or len(q.get("images",[]))!=5:
            raise ValueError("packed wood/shell images or efficient shared geometry lost")
        for sn,count in (("Stone_Black_",181),("Stone_White_",180)):
            j=[x["mesh"] for x in q["nodes"] if x.get("name","").startswith(sn) and "mesh" in x]
            if len(j)!=count or len(set(j))!=1:raise ValueError("shared but individually movable stone inventory missing")
        if any("TEXCOORD_0" not in q0["attributes"] for m in q["meshes"] for q0 in m["primitives"]):
            raise ValueError("actual UV map missing")
    print("H078 QA "+json.dumps(d),flush=True)


def pose(sc,name):
    if name in ("opening","capture","stone"):
        path=CAPTURE if name=="capture" else OPENING if name=="opening" else ((9,7),(10,7),(9,8),(10,8),(11,8),(9,9))
        S,R=game(path)
        for (i,j),(k,q) in S.items():
            o=sc.objects[stone_name(k,q)]
            z=ZHA if i in (3,9,15) and j in (3,9,15) else GZ
            o.location=((i-9)*PX/1000.,(j-9)*PY/1000.,z/1000.)
        for receiving,(k,q) in R:
            x,y=LIDS[receiving]
            sc.objects[stone_name(k,q)].location=(x/1000.,y/1000.,(LID_MAX+.10-INNER_LID[0][1])/1000.)
    if name=="closed":
        for k in (0,1):
            x,y=LIDS[k];X,Y=CEN[k]
            start=Matrix.Translation(Vector((-x/1000.,-y/1000.,-(LID_MAX+.10)/1000.)))
            R=Matrix.Rotation(math.pi,4,"X");target=Matrix.Translation(Vector((X/1000.,Y/1000.,SEATED/1000.)))
            sc.objects[LID_NAMES[k]].matrix_world=target@R@start@sc.objects[LID_NAMES[k]].matrix_world
            sc.objects[("Black" if k==0 else "White")+"_Lid_thin_underfelt_center_rest"].hide_render=True
    if name=="grid":
        for o in sc.objects:
            if not o.name.startswith("Board_"):o.hide_render=True

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only • warm minimalist home Go table",sc.collection)
    floor=mat("Photo only muted fir gray tabletop",.828,(.122,.149,.134))[0]
    coat_rect(c,"Photo only unbroken tabletop for board and both bowls",-1623.,1623.,-1580.,1530.,-24.,-.16,floor,r=16.,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=12
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.9 if a.view in ("grid","capture","stone") else .75))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.09
    sc.world=bpy.data.worlds.new("Photo only soft home room shade for stones");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.493,.514,.48,1.)
    bg.inputs["Strength"].default_value=.305
    for n,p,w,ws,hs,col,t in (
        ("Warm crisp outline across curved lenticular stones",(-.419,-.497,.574),126.2,.437,.361,(1.,.865,.733),(0.,-.035,.04)),
        ("Cool slim raking highlight on charcoal slate",(.447,-.104,.296),54.6,.148,.323,(.812,.918,1.),(.085,.014,.038)),
        ("A thin warm shadow falls into empty capture lid",(-.21,.437,.402),65.6,.272,.218,(1.,.871,.759),(.0,.044,.057)),
        ("Quiet diffuse room light behind camera",(.115,-.308,.679),32.6,.43,.414,(.92,.946,.891),(.002,-.019,.042))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,t)
    modes={"hero":((.252,-.69,.737),(0.,.011,.029),1.008),
           "setup":((0.,-.065,1.04),(0.,0.,.025),.887),
           "opening":((.261,-.583,.694),(0.,.009,.031),1.003),
           "capture":((-.047,-.601,.584),(-.185,-.113,.028),.633),
           "stone":((.079,-.191,.177),(.013,-.019,.044),.191),
           "vessel":((-.21,-.423,.321),(-.307,-.029,.04),.371),
           "closed":((.233,-.607,.727),(0.,.011,.033),.984),
           "grid":((.018,-.113,.658),(0.,0.,.037),.584)}
    p,t,z=modes[a.view];bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
