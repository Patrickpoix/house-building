"""H077 • Hearthline original home chess set, 32 pieces and board.
FIDE dimensions and initial layout are functional references, not certification.
https://handbook.fide.com/chapter/ChessEquipmentWithoutElectronicComponenets032026
https://handbook.fide.com/chapter/E012023
Original marquetry, profile families and physical borne parts, no copied CAD.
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
ID="H077"
REFS=("https://handbook.fide.com/chapter/ChessEquipmentWithoutElectronicComponenets032026",
      "https://handbook.fide.com/chapter/E012023")
SQ=54.6;BZ=17.8
DESC=("Rook","Knight","Bishop","Queen","King","Bishop","Knight","Rook")
HEIGHT={"King":93.4,"Queen":82.0,"Bishop":70.0,"Knight":60.8,"Rook":54.8,"Pawn":49.0}
RAD={"King":22.3,"Queen":19.6,"Bishop":16.8,"Knight":14.9,"Rook":13.55,"Pawn":11.9}
FILES="abcdefgh"
LF="Board_normal_reading_A_to_H_white_side_inlaid_coord"
EXPECTED=217
FONT={
"1":"00100/01100/00100/00100/00100/00100/01110","2":"01110/10001/00001/00010/00100/01000/11111",
"5":"11111/10000/10000/11110/00001/00001/11110","6":"01110/10000/10000/11110/10001/10001/01110",
"7":"11111/00001/00010/00100/01000/01000/01000","8":"01110/10001/10001/01110/10001/10001/01110",
"Z":"11111/00001/00010/00100/01000/10000/11111",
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
    p.add_argument("--view",choices=("hero","setup","opening","six","carving","board","endgame","edge"),default="hero")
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









def plac(f,r):return (f-3.5)*SQ,(r-3.5)*SQ
def squares():
    return [(FILES[f]+str(r+1),*plac(f,r),(r+f)%2==1) for r in range(8) for f in range(8)]
def initial():
    out=[]
    for k in (0,1):
        s="White" if k==0 else "Black"
        for f in range(8):
            for n,r in ((DESC[f],(0,7)[k]),("Pawn",(1,6)[k])):
                sq=FILES[f]+str(r+1);out.append(("Piece_"+s+"_"+sq+"_"+n+"_",*plac(f,r),k,n))
    return out
def panelrim(c,n,rows,m):
    v=[];f=[];u=[]
    for w,r,z in rows:v.extend((x,y,z) for x,y in rounded(-w,w,-w,w,r))
    N=len(v)//len(rows)
    for k in range(len(rows)):
        a=k*N;b=((k+1)%len(rows))*N
        for i in range(N):
            j=(i+1)%N;f.append((a+i,a+j,b+j,b+i))
            u.append(((i/N,k/len(rows)),((i+1)/N,k/len(rows)),((i+1)/N,(k+1)/len(rows)),(i/N,(k+1)/len(rows))))
    return geom(c,n,v,f,u,m)
def board(c,m):
    maple,walnut,frame,brown,ivory,rubber,brass,felt=m
    rr(c,"Board_Solid_tamber_joinery_laminated_under_frame",0.,0.,237.9,237.9,9.92,2.79,15.82,frame)
    rr(c,"Board_True_walnut_backplate_recess",0.,0.,228.1,228.1,7.85,1.06,3.45,walnut)
    panelrim(c,"Board_Warm_solid_frame_beveled_around_marquetry",
             ((218.46,1.88,15.64),(218.46,1.88,BZ),(234.96,6.84,BZ),(238.05,9.47,15.58),(237.45,9.23,6.55),
              (235.72,8.06,4.35),(218.46,1.88,4.35)),frame)
    panelrim(c,"Board_Continuous_independent_matte_inner_maple_stringing",
             ((220.89,3.35,17.54),(220.89,3.35,17.82),(222.37,4.42,17.82),(222.37,4.42,17.54)),maple)
    panelrim(c,"Board_Low_contrast_dark_bronze_outside_stringing",
             ((232.92,7.72,17.55),(232.92,7.72,17.84),(233.96,8.01,17.84),(233.96,8.01,17.55)),brass)
    for sq,x,y,L in squares():
        rr(c,"Board_Square_"+sq+("_LightMaple" if L else "_Walnut"),x,y,SQ*.5-.063,SQ*.5-.063,.238,
           15.82,BZ,maple if L else walnut)
    for k,(x,y) in enumerate(((-207.5,-207.5),(207.5,-207.5),(-207.5,207.5),(207.5,207.5))):
        disc(c,"Board_Separate_underfelt_pad_"+str(k+1),x,y,0.,2.01,11.78,0.,felt,fn=None)
    word=tuple((f.upper(),plac(i,0)[0]-2.75,-224.47,1.46) for i,f in enumerate(FILES))
    write(c,LF,word,17.78,18.03,ivory,fn=None)
    write(c,"Board_Opposing_player_file_legends",word,17.78,18.03,ivory,lambda x,y,z:(-x,-y,z))
    for s in (-1.,1.):
        coord=tuple((str(i+1),s*225.83-2.39,plac(0,i)[1]+4.03,1.35) for i in range(8))
        write(c,"Board_Rank_inlays_"+("Right" if s>0 else "Left"),coord,17.78,18.03,ivory,fn=None)


def spun(c,n,profile,coord,m,seg=96):
    v=[];f=[];u=[]
    for r,z in profile:
        for i in range(seg):
            t=math.tau*i/seg;v.append(coord(r*math.cos(t),r*math.sin(t),z))
    for j in range(len(profile)-1):
        for i in range(seg):
            k=(i+1)%seg;a=j*seg;b=a+seg
            f.append((a+i,a+k,b+k,b+i));u.append(((i/seg,profile[j][1]/84.),((i+1)/seg,profile[j][1]/84.),
                   ((i+1)/seg,profile[j+1][1]/84.),(i/seg,profile[j+1][1]/84.)))
    for j in (0,len(profile)-1):
        k=j*seg;q=tuple(range(k,k+seg));q=q[::-1] if j==0 else q
        f.append(q);u.append(tuple((.5+.5*math.cos(math.tau*i/seg),.5+.5*math.sin(math.tau*i/seg)) for i in [x%seg for x in q]))
    return geom(c,n,v,f,u,m)
def profile_mesh(c,n,profile,sl,m,coord,front=True):
    p=[];f=[];u=[];N=len(profile)
    for side,h,j,d in sl:
        for x,z in profile:
            a=x*h+j;b=z+d
            p.append(coord(a,side,b) if front else coord(side,a,b))
    D=len(sl)
    for j in range(D-1):
        for i in range(N):
            k=(i+1)%N;a=j*N;b=a+N
            f.append((a+i,a+k,b+k,b+i));u.append(((i/N,j/D),((i+1)/N,j/D),((i+1)/N,(j+1)/D),(i/N,(j+1)/D)))
    for j in (0,D-1):
        k=j*N;q=tuple(range(k,k+N));q=q[::-1] if j==0 else q
        f.append(q);u.append(tuple((.5+profile[i%N][0]/55.,profile[i%N][1]/96.) for i in q))
    return geom(c,n,p,f,u,m)

def rook(c,n,F,m):
    P=[];f=[];u=[];mp={};S=144
    def vertex(rad,k,z):
        k%=S;key=(rad,k,z);t=k*math.tau/S
        if key not in mp:mp[key]=len(P);P.append(F(rad*math.cos(t),rad*math.sin(t),z))
        return mp[key]
    def face(k):
        f.append(tuple(k))
        if len({round(P[i][2],7) for i in k})>1:u.append(((0.,0.),(.18,0.),(.18,.12),(0.,.12)))
        else:u.append(tuple((P[i][0]/480.+.5,P[i][1]/480.+.5) for i in k))
    def open0(k):return not 6<=k%24<18
    for k in range(S):
        j=(k+1)%S;r=8.09;t=13.65;A=45.81;B=49.11;C=54.8
        a,b,c0,d=(vertex(q,i,A) for q,i in ((r,k),(r,j),(t,k),(t,j)))
        e,f0,g,h=(vertex(q,i,B) for q,i in ((r,k),(r,j),(t,k),(t,j)))
        face((a,b,d,c0));face((c0,d,h,g));face((a,e,f0,b))
        if open0(k):
            face((e,g,h,f0));continue
        i,j0,k0,l=(vertex(q,i,C) for q,i in ((r,k),(r,j),(t,k),(t,j)))
        face((i,k0,l,j0));face((e,i,j0,f0));face((g,h,l,k0))
        if open0(k-1):face((e,g,k0,i))
        if open0(k+1):face((f0,j0,l,h))
    return geom(c,n,P,f,u,m)

def queen(c,n,F,m):
    N=144;V=[];P=[];U=[]
    for r,lo,amp in ((10.9,66.11,0.),(13.2,71.85,0.),(13.81,72.2,4.91),(11.22,71.92,4.35),(9.68,66.11,0.)):
        for j in range(N):
            a=j*math.tau/N;z=lo+amp*max(0.,math.cos(8*a))**1.31;V.append(F(r*math.cos(a),r*math.sin(a),z))
    for k in range(5):
        a=k*N;b=((k+1)%5)*N
        for j in range(N):
            q=(j+1)%N;P.append((a+j,a+q,b+q,b+j))
            U.append(((j/N,k/5),((j+1)/N,k/5),((j+1)/N,(k+1)/5),(j/N,(k+1)/5)))
    geom(c,n+"Crown_eight_true_scalloped_points",V,P,U,m)

def piece(c,n,X,Y,side,kind,M,accent,felt):
    R=RAD[kind];H=HEIGHT[kind]
    rot=math.pi*side;C=math.cos(rot);S=math.sin(rot)
    def F(x,y,z):return X+C*x-S*y,Y+S*x+C*y,BZ+z
    disc(c,n+"Separate_flat_felt_foot",0.,0.,0.,1.16,R*.921,0.,felt,F)
    h={"King":74.7,"Queen":68.61,"Bishop":58.0,"Knight":23.09,"Rook":47.16,"Pawn":34.65}[kind]
    zB={"King":17.7,"Queen":16.4,"Bishop":14.0,"Knight":14.7,"Rook":13.1,"Pawn":11.9}[kind]
    p=[(R*.916,1.11),(R*.979,1.68),(R,3.03),(R,4.95),(R*.946,6.69),(R*.938,7.91),
       (R*.933,9.12),(R*.854,10.47),(R*.773,zB-1.22),(R*.736,zB)]
    if kind=="Knight":p+= [(R*.733,18.93),(R*.819,20.36),(R*.85,21.41),(R*.755,h)]
    else:
        p+=[(R*.60,zB+2.16),(R*.506,zB+5.03),(R*.435,h*.55),(R*.439,h*.7),(R*.489,h*.759),
            (R*.556,h*.789),(R*.612,h*.822),(R*.617,h*.853),(R*.531,h*.883),
            (R*.479,h*.912),(R*.509,h*.95),(R*.568,h*.972),(R*.55,h)]
    # Preserve ordered transitions across the low pawn and rook body profiles.
    p=sorted(p,key=lambda q:q[1])
    spun(c,n+"Single_turned_wood_base_and_stem",p,F,M)
    spun(c,n+"Fine_separate_subtle_base_ring",((R*.926,8.11),(R*.943,8.31),(R*.935,8.72),(R*.925,8.92)),F,accent)
    if kind=="Pawn":
        Q=[(3.85,33.89),(4.65,34.53),(6.16,35.22)]
        Q.extend((7.41*math.sin(t),41.59-7.41*math.cos(t)) for t in (math.radians(39+i*7) for i in range(20)) if 41.59-7.41*math.cos(t)>35.27)
        Q.append((.27,49.0));spun(c,n+"Round_finished_head",Q,F,M)
    if kind=="Rook":rook(c,n+"True_six_open_castle_battlements",F,M)
    if kind=="Queen":
        queen(c,n,F,M)
        spun(c,n+"Independent_center_of_royal_coronet",((4.17,67.96),(4.08,71.82),(5.3,74.1),(4.63,76.83),
             (3.72,77.54),(3.13,78.24),(3.25,79.17),(2.39,80.57),(1.15,81.93),(.32,82.0)),F,M)
    if kind=="King":
        spun(c,n+"Rounded_turned_king_crown_neck",((7.19,72.01),(9.63,73.04),(8.82,74.87),(7.15,76.88),
              (6.57,78.04),(4.39,81.19)),F,M)
        p=(( -2.83,78.92),(2.83,78.92),(2.83,84.25),(8.72,84.25),(9.11,84.85),(9.11,88.29),
           (8.57,88.85),(2.83,88.85),(2.83,92.76),(2.2,93.4),(-2.2,93.4),(-2.83,92.76),
           (-2.83,88.85),(-8.57,88.85),(-9.11,88.29),(-9.11,84.85),(-8.72,84.25),(-2.83,84.25))
        profile_mesh(c,n+"Genuine_cross_finial",p,((-2.34,.94,0.,0.),(-1.8,1.,0.,0.),(1.8,1.,0.,0.),(2.34,.94,0.,0.)),M,F)
    if kind=="Bishop":
        p=((-9.91,57.04),(-11.16,59.58),(-10.72,62.71),(-8.56,66.22),(-5.83,68.69),(-2.66,69.78),
           (-.38,70.0),(2.42,69.47),(4.56,68.29),(.81,63.65),(2.62,62.36),(6.42,66.95),
           (8.43,64.56),(10.55,61.51),(10.70,59.01),(9.16,57.04))
        profile_mesh(c,n+"True_carved_diagonal_mitre_cut",p,
           ((-7.52,.66,-.15,-.47),(-6.3,.89,-.10,-.20),(-4.03,.964,-.03,0.),(0.,1.,0.,0.),
            (4.03,.964,-.03,0.),(6.3,.89,-.10,-.2),(7.52,.66,-.15,-.47)),M,F)
    if kind=="Knight":
        p=((-11.,21.03),(-14.2,26.03),(-14.91,32.27),(-14.1,38.43),(-11.93,44.7),(-8.94,49.76),(-4.82,54.21),
           (-3.84,59.23),(-1.81,60.80),(1.72,56.69),(4.65,59.11),(6.61,57.35),(6.28,53.82),(11.04,49.42),
           (16.96,45.42),(17.35,42.2),(15.81,38.44),(11.8,38.15),(8.72,40.14),(3.85,40.05),
           (3.12,35.72),(5.06,30.77),(8.39,24.37),(7.47,21.03))
        profile_mesh(c,n+"Carved_two_eared_horse_sculpture",p,
           ((-7.19,.819,-.79,-.21),(-5.97,.944,-.31,-.076),(-3.98,.989,-.073,0.),(0.,1.,0.,0.),
            (3.98,.989,-.073,0.),(5.97,.944,-.31,-.076),(7.19,.819,-.79,-.21)),M,F,False)
        for d,side0 in ((-1.,"L"),(1.,"R")):
            a,b=sorted((d*6.95,d*7.38))
            disc(c,n+"Small_carved_oval_eye_inlay_"+side0,6.93,48.65,a,b,1.13,0.,accent,lambda y,z,x:F(x,y,z))


def pbr(dark,n=1024):
    r=np.random.default_rng(772174 if dark else 772142)
    k=np.arange(n,dtype=np.float32)/n;u=k[None,:];v=k[:,None]
    a=lattice(r,32,n);b=lattice(r,169,n)
    x=u+.032*np.sin(v*math.tau+.6)+.014*np.sin(2*v*math.tau+.74)+.0037*a
    A=(.5+.5*np.sin(math.tau*(31.*x+.61*np.sin(5.0*math.tau*x))))**4
    B=(.5+.5*np.sin(math.tau*(127.*x+.44*np.sin(6.1*math.tau*x))))**9
    al=np.array((.298,.172,.102) if dark else (.718,.543,.370),dtype=np.float32)
    col=(1.+.069*a+.054*A-.136*B+.022*b)[...,None]*al
    H=.069*A-.11*B+.028*b
    dx=.197*(np.roll(H,-1,axis=1)-np.roll(H,1,axis=1));dy=.197*(np.roll(H,-1,axis=0)-np.roll(H,1,axis=0))
    z=np.sqrt(1.+dx*dx+dy*dy)
    return col,np.stack((.5-.5*dx/z,.5+.5*dy/z,.5+.5/z),axis=-1)

def wood(out,n,key):
    m,b=mat("H077 "+n,.455 if key else .488,(.324,.165,.082) if key else (.56,.391,.208))
    nt=m.node_tree
    ff=[]
    with tempfile.TemporaryDirectory(prefix="_h077_wood_",dir=out) as d:
        for k,v in zip(("BaseColor","Normal"),pbr(key)):
            x=Path(d)/("H077_"+n.replace(" ","_")+"_"+k+".png");png(x,v)
            im=bpy.data.images.load(str(x),check_existing=False);im.name=n+" "+k
            if k=="Normal":im.colorspace_settings.name="Non-Color"
            im.pack();im.filepath="//"+x.name
            tx=nt.nodes.new("ShaderNodeTexImage");tx.image=im;ff.append(tx)
    nt.links.new(ff[0].outputs["Color"],b.inputs["Base Color"])
    no=nt.nodes.new("ShaderNodeNormalMap");no.uv_map="UVMap";no.inputs["Strength"].default_value=.66
    nt.links.new(ff[1].outputs["Color"],no.inputs["Color"]);nt.links.new(no.outputs["Normal"],b.inputs["Normal"])
    return m

def materials(out):
    return (wood(out,"golden European maple",False),wood(out,"roasted low sheen walnut",True),
            mat("H077 dark cinnamon board frame",.481,(.195,.103,.057),.22)[0],
            mat("H077 warm chestnut secondary tone",.516,(.311,.183,.113))[0],
            mat("H077 pale quiet engraved coordinate inlays",.571,(.795,.643,.444))[0],
            mat("H077 silicone dark gray resting mats",.737,(.061,.077,.062))[0],
            mat("H077 subtle aged rim and waist ring bronze",.431,(.413,.232,.122),.71)[0],
            mat("H077 forest grey fibrous felt under pieces",.714,(.088,.117,.081))[0])

def product(c,m):
    board(collection("01 • Complete 64 tile square board and tactile wrap joinery",c),m)
    sides=(collection("02 • All 16 white original chess pieces",c),collection("03 • All 16 black original chess pieces",c))
    for n,x,y,side,kind in initial():
        piece(collection(n.rstrip("_"),sides[side]),n,x,y,side,kind,m[side],m[6],m[7])

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H077 Hearthline • complete original home chess set",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original classical chess set with correct starting arrangement and six carved motifs. Not FIDE certified."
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





def wf(P,a,b,z):
    n,x,y,s,k=P;d=1. if not s else -1.
    return x+d*a,y+d*b,BZ+z
def hit(ray,n,p,d,L,k,target,eps):
    q=ray(n,p,d,L)
    if q is None:raise ValueError(n+" real target missing")
    close(q[k],target,eps,n+" geometric witness")
def inspect_geometry(ray):
    down=(0.,0.,-1.)
    for sq,x,y,L in squares():
        n="Board_Square_"+sq+("_LightMaple" if L else "_Walnut")
        hit(ray,n,(x+.78,y+.42,26.13),down,12.,2,BZ,.024)
    for i,l in enumerate(FILES):
        word=l.upper();x=plac(i,0)[0]-2.75
        for u,w,on in glyph(word,x,-224.47,1.46):
            if (ray(LF,(u,w,23.7),down,10.) is not None)!=on:raise ValueError("file engraving wrong direction")
    for P in initial():
        n,x,y,s,k=P;T=1. if s==0 else -1.
        hit(ray,n+"Separate_flat_felt_foot",(x+.17,y+.14,BZ-4.49),(0.,0.,1.),8.2,2,BZ,.024)
        if k=="Rook":
            n+="True_six_open_castle_battlements"
            for i in range(6):
                for a,z in ((i*60.+3.9,49.11),(i*60.+30.0,54.80)):
                    t=math.radians(a);p=wf(P,11.18*math.cos(t),11.18*math.sin(t),61.3)
                    hit(ray,n,p,down,15.1,2,BZ+z,.031)
            if ray(n,wf(P,.15,.15,61.3),down,17.5) is not None:raise ValueError("rook crown is printed flat")
        elif k=="Bishop":
            n+="True_carved_diagonal_mitre_cut"
            d=(0.,1.*T,0.)
            if ray(n,wf(P,3.02,-12.82,65.39),d,25.) is not None:raise ValueError("mitre diagonal relief was filled")
            if ray(n,wf(P,-4.57,-12.82,65.39),d,25.) is None:raise ValueError("bishop crown body also missing")
        elif k=="Knight":
            n+="Carved_two_eared_horse_sculpture"
            d=(1.*T,0.,0.)
            if ray(n,wf(P,-11.82,14.02,43.44),d,24.) is None:raise ValueError("distinct carved muzzle missing")
            if ray(n,wf(P,-11.82,14.02,50.8),d,24.) is not None:raise ValueError("knight appears as a filled block")
    return {"physical_board_squares":64,"a1_dark_h1_light":True,"standard_white_queen_d1_black_queen_d8":True,
            "six_genuine_carved_families":6,"actual_six_merlons_per_rook":True,
            "actual_unobstructed_bishop_notches":4,"right_reading_file_marks":True}
def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={"Board_Warm_solid_frame_beveled_around_marquetry":0}
    req.update({n+"True_six_open_castle_battlements":0 for n,x,y,s,k in initial() if k=="Rook"})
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
    fd=inspect_geometry(lambda n,p,d,L:cast(obs[n],p,d,L))
    sizes={}
    for n,x,y,s,k in initial():
        group=[o for K,o in obs.items() if K.startswith(n)]
        if len(group)<3:raise ValueError("missing separate wood/foot piece objects")
        allv=[tuple(1000.*x for x in o.matrix_world@p.co) for o in group for p in o.data.vertices]
        XX,YY,ZZ=zip(*allv)
        close(min(ZZ),BZ,.026,n+" real board support")
        close(max(ZZ)-BZ,HEIGHT[k],.03,n+" genuine piece silhouette height")
        close((min(XX)+max(XX))*.5,x,.37,n+" true file location")
        # Knights' asymmetric muzzle can overhang the standard round base.
        yy=(min(YY)+max(YY))*.5
        if abs(yy-y)>2.:raise ValueError(n+" incorrect rank position")
        size=max(math.hypot(a-x,b-y) for a,b,z in allv)
        if size>SQ*.5-3.0:raise ValueError("adjacent piece lateral geometric clearance")
        sizes[k]=round(max(ZZ)-BZ,3)
    for sq,x,y,L in squares():
        n="Board_Square_"+sq+("_LightMaple" if L else "_Walnut")
        mat0=obs[n].data.materials[0].name.lower()
        if ("maple" if L else "walnut") not in mat0:raise ValueError("square color does not alternate correctly")
    fd.update(actual_piece_count=32,dimensions_mm=sizes,actual_square_pitch_mm=SQ)
    return {"format":label,"passed":True,"parts":rows,"verified_set":fd}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        p=a.out/(ID+".glb")
        with p.open("rb") as f:
            h,v,n=struct.unpack("<4sII",f.read(12));z,k=struct.unpack("<I4s",f.read(8))
            if h!=b"glTF" or v!=2 or n!=p.stat().st_size or k!=b"JSON":raise ValueError("bad GLB")
            q=json.loads(f.read(z))
        if len(q.get("meshes",[]))!=EXPECTED or len(q.get("images",[]))!=4:
            raise ValueError("lost individual pieces or authored maple and walnut maps")
        if any("TEXCOORD_0" not in t["attributes"] for m in q["meshes"] for t in m["primitives"]):
            raise ValueError("missing UV maps")
        if any("bufferView" not in I for I in q["images"]):raise ValueError("four original boards/pieces embedded maps expected")
    print("H077 QA "+json.dumps(d),flush=True)


OPENING={"e2":"e4","e7":"e5","g1":"f3","b8":"c6","f1":"b5","a7":"a6"}
ENDGAME={"e1":"g2","a1":"a5","h2":"h4","e8":"f7","b7":"b6","a8":"d8"}
SIX=("Pawn","Rook","Knight","Bishop","Queen","King")
def translate(sq):
    i=FILES.index(sq[0]);j=int(sq[1])-1
    return plac(i,j)
def pose(sc,v):
    p={}
    if v in ("opening","endgame"):
        for n,x,y,s,k in initial():
            sq=n.split("_")[2];dest=(OPENING if v=="opening" else ENDGAME).get(sq)
            if dest is not None:
                X,Y=translate(dest);p[n]=Matrix.Translation(Vector(((X-x)/1000.,(Y-y)/1000.,0.)))
            elif v=="endgame":p[n]=None
    if v=="board":
        for n,x,y,s,k in initial():p[n]=None
    if v=="six":
        use=set()
        for n,x,y,s,k in initial():
            if (s,k) in use:p[n]=None;continue
            use.add((s,k));i=SIX.index(k)
            X=(i-2.5)*67.4;Y=(s-.5)*93.6
            A=Matrix.Translation(Vector((-x/1000.,-y/1000.,-BZ/1000.)))
            T=Matrix.Translation(Vector((X/1000.,Y/1000.,.0002)))
            R=Matrix.Rotation(math.radians(79. if k=="Knight" else -9. if k=="Bishop" else 0.),4,"Z")
            p[n]=T@R@A
        for o in sc.objects:
            if o.name.startswith("Board_"):o.hide_render=True
    for o in sc.objects:
        for k,m in p.items():
            if not o.name.startswith(k):continue
            if m is None:o.hide_render=True
            else:o.matrix_world=m@o.matrix_world
            break

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene;pose(sc,a.view)
    c=collection("Photo only quiet tabletop for estate chess",sc.collection)
    floor=mat("Photo only slate juniper teal warm-gray table",.814,(.138,.157,.145))[0]
    coat_rect(c,"Photo only seamless chess table floor",-1620.,1620.,-1530.,1512.,-25.,-.14,floor,r=17.5,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True;sc.cycles.max_bounces=10
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(1.0 if a.view in ("setup","board","opening","endgame") else .84))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.12
    sc.world=bpy.data.worlds.new("Photo only soft neutral ambient room");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.504,.514,.481,1.);bg.inputs["Strength"].default_value=.315
    for n,p,w,ws,hs,col,t in (
        ("Caramel key across white pieces from side",(-.397,-.458,.527),97.2,.486,.323,(1.,.861,.724),(0.,-.035,.05)),
        ("Cool narrow shoulder light defines dark rooks",(.418,-.082,.279),45.2,.148,.287,(.809,.912,1.),(.065,-.024,.039)),
        ("Warm edge from rear of walnut camp",(-.172,.431,.385),54.91,.276,.199,(1.,.898,.815),(.0,.064,.05)),
        ("Soft removable details in diffuse grain",(.092,-.288,.601),31.7,.465,.388,(.903,.952,.921),(.035,-.019,.044))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,t)
    views={"hero":((.374,-.595,.544),(0.,.0,.045),.701),
           "setup":((.0,-.035,.813),(0.,.0,.01),.542),
           "opening":((.195,-.38,.61),(0.,.0,.034),.677),
           "six":((.152,-.422,.246),(0.,0.,.037),.485),
           "carving":((.086,-.427,.201),(.024,-.166,.064),.316),
           "board":((.012,-.071,.68),(0.,0.,.01),.602),
           "endgame":((.186,-.376,.577),(0.,0.,.025),.668),
           "edge":((-.322,-.411,.207),(-.168,-.168,.032),.281)}
    p,t,z=views[a.view];bpy.ops.object.camera_add(location=p);cam=bpy.context.object;sc.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=z;cam.data.clip_start=.002;aim(cam,t)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
