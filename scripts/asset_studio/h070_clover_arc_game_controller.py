"""H070 • Clover Arc, original wireless-style two-hand game controller.
Functional references only, not a replica: Pro Controller layout and Xbox
textured grips, shoulder triggers and directional pad.
https://en-americas-support.nintendo.com/app/answers/detail/a_id/27538/p/988/c/898
https://www.xbox.com/en-US/accessories/controllers/xbox-wireless-controller
Real tilting sticks, a directional rocker, four action keys and two physically
pivoting shoulder triggers. Appearance only, no pairing or electronics.
"""
import argparse,json,math,re,struct,sys
from pathlib import Path
import bpy,bmesh
from mathutils import Matrix,Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from h001_bookends import aim,collection,mat,solid
from h002_boot_jack import blank,close,flat,rounded
from h003_mailbox import coat_rect
from h004_house_number import circle,annulus
from h038_loam_room_thermostat import skin,onhole,clip_corner
ID="H070"
REFS=("https://en-americas-support.nintendo.com/app/answers/detail/a_id/27538/p/988/c/898",
      "https://www.xbox.com/en-US/accessories/controllers/xbox-wireless-controller")
FACE="Sculpted_faceshell_with_five_real_open_control_wells"
ACTION="Four_physical_key_wells_in_single_layered_action_bezel"
CROSS="Independent_Dpad_four_way_rocker"
DPX=-50.05;DPY=12.05;AX=50.05;AY=12.05
STICKS=((-23.65,-9.8,"L"),(21.81,-10.8,"R"))
CEN=(.1,12.85)
ROCKER_R=12.55;PIV=28.18
AXIS_Y=37.39;AXIS_Z=24.18
TX=48.05;PRESS=13.0;TILT=18.0;DTILT=7.35
DLEG="Dpad_independent_polarized_top_triangles"
FLEG="Normal_reading_Clover_Arc_center_and_rear_legends"
KEYS=((-1,-1,"3"),(1,-1,"2"),(1,1,"1"),(-1,1,"4"))
EXPECTED=92
FONT={
"1":"00100/01100/00100/00100/00100/00100/01110","2":"01110/10001/00001/00010/00100/01000/11111",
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
FWORDS=(("CLOVER ARC",-15.32,27.94,.536),("PAIR",-5.09,4.41,.47))
def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("build","audit","render"));p.add_argument("revision")
    p.add_argument("--project-root",type=Path,required=True);p.add_argument("--format",choices=("blend","glb"),default="blend")
    p.add_argument("--view",choices=("hero","controls","underside","triggers","pressed","aim","rocker","charge"),default="hero")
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




def palm(x,y):
    e=max(0.,min(1.,(-y-23.)/11.))
    return x+math.copysign(2.35*e**2*(abs(x)/72.)**2,x),y-22.8*e**1.43*math.exp(-((abs(x)-54.)/20.3)**2)
def cover(x,y,z):
    x,y=palm(x,y);return x,y,z

def layered(c,n,prof,verts,m,fn=None):
    N=len(verts);F=len(prof);v=[];f=[];u=[]
    for a,b,z in prof:
        v.extend(((a*x,b*y,z) if fn is None else fn(a*x,b*y,z)) for x,y in verts)
    for i in range(F):
        k=(i+1)%F
        for j in range(N):
            l=(j+1)%N
            f.append((i*N+j,i*N+l,k*N+l,k*N+j))
            u.append(((j/N,i/F),((j+1)/N,i/F),((j+1)/N,(i+1)/F),(j/N,(i+1)/F)))
    return geom(c,n,v,f,u,m)

def platen(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    contour=[palm(x,y) for x,y in rounded(-72.,72.,-34.,34.,9.4)]
    layered(c,"Single_continuous_hollow_two_grip_shell_wall",((.917,.96,5.95),(.964,.986,9.23),(.99,1.,16.12),
       (1.013,1.009,24.7),(1.011,1.005,29.06),(1.,1.,30.28),(.946,.947,30.28),
       (.933,.937,27.3),(.934,.931,16.2),(.890,.905,8.12),(.882,.9,5.95)),contour,deep)
    layered(c,"Continuous_patined_warm_rim_between_shell_halves",((1.008,.999,29.56),(1.008,1.003,30.2),
            (1.,1.002,30.74),(.990,.980,30.85),(.982,.971,29.56)),contour,trim)
    geom(c,"Actual_curving_lower_closed_chassis",*blank([(x*.939,y*.975) for x,y in contour],flat(5.87),flat(8.13)),deep)
    domains=(-72.,-34.23,-10.32,8.8,32.82,72.)
    holes=((DPX,DPY,15.52,15.52,15.43),(STICKS[0][0],STICKS[0][1],10.32,10.32,10.24),
           (CEN[0],CEN[1],5.35,5.12,2.54),(STICKS[1][0],STICKS[1][1],10.78,10.78,10.71),
           (AX,AY,17.08,17.08,17.0))
    geom(c,FACE,*skin(domains,holes,30.31,33.15,(-34.,34.),24),clay,cover)

def under(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    for s,n in ((1.,"R"),(-1.,"L")):
        t=math.radians(s*15.65);w=math.cos(t);u=math.sin(t)
        def uv(x,y):return s*52.45+x*w-y*u,-28.76+x*u+y*w
        def ht(x,y):return .38+.00285*x*x+.00214*y*y
        N=96;v=[];f=[];uvs=[]
        for j,(kx,ky,o,p) in enumerate(((.964,.985,0.,0.),(.988,1.,.65,0.),
              (1.,1.,2.73,0.),(.972,.978,4.85,0.),(.861,.89,6.9,0.),(.615,.634,7.76,0.))):
            for i in range(N):
                t0=i*math.tau/N;x=12.63*kx*math.cos(t0);y=22.06*ky*math.sin(t0)
                a,b=uv(x,y);v.append((a,b,ht(x,y)+o))
        for j in range(5):
            for i in range(N):
                k=(i+1)%N;a=j*N;b=a+N;g=(a+i,a+k,b+k,b+i)
                f.append(g);uvs.append(((i/N,j/6),((i+1)/N,j/6),((i+1)/N,(j+1)/6),(i/N,(j+1)/6)))
        q=list(range(5*N,6*N))
        f.append(tuple(q));uvs.append(tuple(((v[i][0]-s*52.45)/51.+.5,(v[i][1]+28.76)/54.+.5) for i in q))
        def add(q):
            f.append(tuple(q));uvs.append(tuple(((v[i][0]-s*52.45)/51.+.5,(v[i][1]+28.76)/54.+.5) for i in q))
        for j,r in enumerate((.68,.34)):
            p=len(v);outer=0 if j==0 else p-N
            for i in range(N):
                t0=i*math.tau/N;x=.964*12.63*r*math.cos(t0);y=.985*22.06*r*math.sin(t0)
                a,b=uv(x,y);v.append((a,b,ht(x,y)))
            for i in range(N):
                k=(i+1)%N;add((outer+i,p+i,p+k,outer+k))
        a,b=uv(0.,0.);center=len(v);v.append((a,b,ht(0.,0.)))
        for i in range(N):
            k=(i+1)%N;add((p+i,center,p+k))
        geom(c,n+"_Curved_twist_rubberized_palm_support",v,f,uvs,rub)
        vv=[];ff=[];uu=[]
        for iy in range(-6,7):
            for ix in range(-4,5):
                x=ix*2.55+.5*(iy%2);y=iy*2.79
                if (x/10.9)**2+(y/18.24)**2>.93:continue
                a,b=uv(x,y);h=ht(x,y);r=.46+.034*math.cos(ix+2*iy)
                d,g,u1=blank(circle(a,b,r,12),flat(h-.277),flat(h+.24));k=len(vv)
                vv.extend(d);ff.extend(tuple(k+i for i in q) for q in g);uu.extend(u1)
        geom(c,n+"_Actual_fine_raised_stipple_caps_under_palms",vv,ff,uu,plum)
    rr(c,"Inset_underside_nonfunctional_serial_plate",0.,12.61,21.4,7.1,2.41,5.53,6.01,trim)
    for s in (-1,1):
        for y in (-6.53,22.34):
            x=s*(29.9 if y>0 else 40.11)
            disc(c,"Separate_recessed_lower_joining_screw_"+str(x)+str(y),x,y,5.65,5.99,2.14,0.,brass,fn=None)
    # Three independent internal structural bridges and solid hangerless compartment.
    rr(c,"Inner_bridge_for_gimbals_and_direction_rocker",0.,2.7,38.72,20.7,7.4,15.62,18.68,deep)
    rr(c,"Interior_backstrap_reinforcement_for_trigger_axes",0.,26.45,60.32,4.51,2.76,17.54,22.98,black)

def grid_action(c,m):
    H=16.982;P=5.65;T=22;pts=[];faces=[];uv=[];mp={}
    def vertex(p,z):
        x,y=p;k=round(x,8),round(y,8),z
        if k not in mp:
            mp[k]=len(pts);t=math.sqrt(.5);pts.append((AX+t*(x-y),AY+t*(x+y),z))
        return mp[k]
    def face(q):
        faces.append(tuple(q))
        if len({pts[j][2] for j in q})==1:uv.append(tuple(((pts[j][0]-AX)/34.7+.5,(pts[j][1]-AY)/34.7+.5) for j in q))
        else:uv.append(((0.,0.),(.07,0.),(.07,.125),(0.,.125)))
    for s,t,l in KEYS:
        x0,x1=(-H,0.) if s==-1 else (0.,H);y0,y1=(-H,0.) if t==-1 else (0.,H)
        cx=s*P;cy=t*P;outer=[];inner=[]
        for i in range(4*T):
            a,b=divmod(i,T);k=b/T
            u,v=((2*k-1.,-1.),(1.,2*k-1.),(1.-2*k,1.),(-1.,1.-2*k))[a]
            x=x0+(x1-x0)*(u+1.)*.5;y=y0+(y1-y0)*(v+1.)*.5
            outer.append(clip_corner(x,y,H,H,H))
            theta=math.atan2(v,u);inner.append(onhole(math.cos(theta),math.sin(theta),(cx,cy,4.31,4.31,4.28)))
        for i in range(4*T):
            j=(i+1)%(4*T)
            a,b=outer[i],outer[j];d,e=inner[i],inner[j];lo=29.33;hi=33.61
            A,B,C,D=[vertex(p,lo) for p in (a,b,d,e)]
            V,W,X,Y=[vertex(p,hi) for p in (a,b,d,e)]
            face((A,C,D,B));face((V,W,Y,X));face((C,X,Y,D))
            # True outer folded wall only (no duplicate internal cell edge).
            if abs(math.hypot(*a)-H)<1.e-7 and abs(math.hypot(*b)-H)<1.e-7:
                face((A,B,W,V))
    return geom(c,ACTION,pts,faces,uv,m)


def spool(c,n,x,y,prof,m,loop=False,seg=96):
    v=[];f=[];u=[]
    for r,z,s in prof:
        for i in range(seg):
            a=i*math.tau/seg;g=r+s*math.cos(24*a)
            v.append((x+g*math.cos(a),y+g*math.sin(a),z))
    for j in range(len(prof) if loop else len(prof)-1):
        a=j*seg;b=((j+1)%len(prof))*seg
        for i in range(seg):
            k=(i+1)%seg;f.append((a+i,a+k,b+k,b+i))
            u.append(((i/seg,j/len(prof)),((i+1)/seg,j/len(prof)),((i+1)/seg,(j+1)/len(prof)),(i/seg,(j+1)/len(prof))))
    if not loop:
        for j in (0,len(prof)-1):
            q=list(range(j*seg,(j+1)*seg));q=q[::-1] if j==0 else q
            f.append(tuple(q));u.append(tuple(((v[i][0]-x)/28.+.5,(v[i][1]-y)/28.+.5) for i in q))
    return geom(c,n,v,f,u,m)
def center_key(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    x,y=CEN
    geom(c,"Genuine_center_function_key_gasket",*skin((x-5.34,x+5.34),[(x,y,3.48,3.16,1.64)],32.14,33.61,(y-5.09,y+5.09),24),trim)
    rr(c,"Independent_accessible_center_pair_key",x,y,3.27,2.95,1.52,29.7,34.91,deep)
    rr(c,"Warm_amber_activity_guide_bead",x,y,.712,.718,.625,34.86,35.22,ivory)
    write(c,FLEG,FWORDS,33.11,33.37,cream,fn=None)

def sticks(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    for x,y,n in STICKS:
        spool(c,n+"_Actual_open_thumbstick_gimbal_bezel",x,y,((6.44,30.37,0.),(6.44,34.17,0.),(7.04,34.54,0.),
              (10.20,34.54,0.),(10.61,33.89,0.),(10.99,33.27,0.),(10.99,32.79,0.),(8.97,30.37,0.)),trim,True)
        spool(c,n+"_Shadow_guard_and_inward_support_under_bezel",x,y,((7.51,24.58,0.),(7.51,30.48,0.),
              (9.24,31.35,0.),(10.1,30.54,0.),(10.23,24.58,0.)),black,True)
        spool(c,n+"_Independent_yaw_pitch_gimbal_core",x,y,((1.15,24.09,0.),(2.91,24.52,0.),(4.51,25.65,0.),
               (5.2,27.17,0.),(5.34,28.18,0.),(5.06,29.59,0.),(4.36,30.92,0.),(3.23,32.01,0.),(1.21,32.32,0.)),deep)
        spool(c,n+"_Thumb_axis_with_true_continuous_neck",x,y,((2.65,27.9,0.),(3.68,29.65,0.),(3.71,32.13,0.),
               (3.76,36.31,0.),(4.53,37.06,0.),(4.67,38.16,0.),(4.47,39.62,0.),(3.48,40.38,0.)),deep)
        spool(c,n+"_Independent_thumb_cap_with_concave_finger_bowl",x,y,((3.42,38.85,0.),(6.73,39.32,0.),
               (8.39,39.97,.082),(8.93,41.2,.193),(8.94,42.04,.152),(8.52,42.85,.12),
               (7.83,43.12,.091),(7.15,42.67,0.),(5.85,41.95,0.),(4.07,41.69,0.),(1.61,41.64,0.)),rub)
        spool(c,n+"_Friction_ring_where_thumb_rim_meets_stem",x,y,((6.24,39.93,0.),(6.24,40.35,0.),(8.23,40.35,0.),(8.23,39.93,0.)),plum,True)

def dpad(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    spool(c,"Dpad_open_chamfered_annular_outer_shell",DPX,DPY,((14.41,30.51,0.),(14.41,34.09,0.),(14.59,34.48,0.),
           (15.51,34.48,0.),(15.97,33.67,0.),(15.97,33.08,0.),(15.11,30.51,0.)),trim,True)
    disc(c,"Dpad_independent_spherical_central_rocker_base",DPX,DPY,27.52,31.38,4.71,0.,black,fn=None)
    spool(c,"Dpad_separate_rocker_ball",DPX,DPY,((1.36,28.35,0.),(2.23,28.64,0.),(3.0,29.49,0.),(3.3,30.36,0.),
           (2.8,31.48,0.),(1.84,32.44,0.)),deep)
    arm=ROCKER_R
    q=[(-4.23,-arm),(4.23,-arm),(4.91,-arm+.67),(4.91,-5.39),(5.39,-4.91),(arm-.67,-4.91),
       (arm,-4.23),(arm,4.23),(arm-.67,4.91),(5.39,4.91),(4.91,5.39),(4.91,arm-.67),
       (4.23,arm),(-4.23,arm),(-4.91,arm-.67),(-4.91,5.39),(-5.39,4.91),(-arm+.67,4.91),
       (-arm,4.23),(-arm,-4.23),(-arm+.67,-4.91),(-5.39,-4.91),(-4.91,-5.39),(-4.91,-arm+.67)]
    geom(c,CROSS,*blank([(DPX+x,DPY+y) for x,y in q],flat(31.43),flat(36.04)),deep)
    polys=[]
    for a in (0.,math.pi*.5,math.pi,math.pi*1.5):
        polys.append([(DPX+x*math.cos(a)-y*math.sin(a),DPY+x*math.sin(a)+y*math.cos(a))
                      for x,y in ((8.39,-1.51),(10.62,0.),(8.39,1.51))])
    # A finite-thickness position legend, physically attached to the tilted keycap.
    v=[];f=[];u=[]
    def z(x,y):return 36.04
    for p in polys:
        w,j,k=blank(p,lambda x,y:z(x,y)-.022,lambda x,y:z(x,y)+.129);p0=len(v)
        v.extend(w);f.extend(tuple(p0+i for i in q) for q in j);u.extend(k)
    geom(c,DLEG,v,f,u,cream)

def action(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    grid_action(c,plum)
    spool(c,"Action_station_ever_so_slightly_raised_copper_lip",AX,AY,((16.53,32.98,0.),(16.53,34.,0.),
          (16.88,34.14,0.),(17.33,33.73,0.),(17.34,33.16,0.),(17.15,32.98,0.)),trim,True)
    for l,(s,t,n) in enumerate(KEYS):
        X=AX+(s-t)*5.65*math.sqrt(.5);Y=AY+(s+t)*5.65*math.sqrt(.5)
        old=(red,teal,orange,deep)[l]
        spool(c,"Independent_action_key_"+n,X,Y,((3.05,28.92,0.),(3.78,30.21,0.),(3.93,34.2,0.),
            (3.71,35.66,0.),(3.19,36.31,0.),(2.78,36.47,0.)),old)
        write(c,"Actual_readable_action_mark_"+n,((n,X-1.04,Y+1.58,.462),),36.44,36.61,cream,fn=None)


def trigger(c,n,x,m):
    yz=((37.97,24.08),(39.13,26.26),(43.51,26.03),(48.12,24.42),(51.26,21.81),
        (52.09,19.34),(51.43,17.56),(48.98,16.22),(45.48,16.39),(42.05,18.13),(39.58,20.52))
    a=x-9.43;b=x+9.43;v=[];f=[];u=[];N=len(yz);cy=44.1;cz=21.35
    for s,t in ((a,.89),(a+1.03,1.),(b-1.03,1.),(b,.89)):
        v.extend((s,cy+(y-cy)*t,cz+(z-cz)*t) for y,z in yz)
    for j in range(3):
        for i in range(N):
            k=(i+1)%N;g=j*N;h=g+N
            f.append((g+i,g+k,h+k,h+i));u.append(((i/N,j/4),((i+1)/N,j/4),((i+1)/N,(j+1)/4),(i/N,(j+1)/4)))
    for j in (0,3):
        q=tuple(range(j*N,(j+1)*N));q=q[::-1] if j==0 else q
        f.append(q);u.append(tuple(((v[i][1]-36.)/18.,(v[i][2]-15.)/14.) for i in q))
    return geom(c,n+"_Independent_swinging_index_finger_trigger",v,f,u,m)

def shoulder(c,m):
    clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black=m
    fn=lambda y,z,x:(x,y,z)
    for x,n in ((-TX,"L"),(TX,"R")):
        rr(c,n+"_Fixed_shoulder_finishes_rear_case_edge",x,27.27,14.78,6.93,4.1,30.65,35.77,deep,xz)
        rr(c,n+"_Separate_upper_rounded_shoulder_bumper",x,38.95,12.45,7.17,4.31,30.12,34.98,plum)
        disc(c,n+"_Actual_through_steel_trigger_axle",AXIS_Y,AXIS_Z,x-11.59,x+11.59,.855,0.,brass,fn)
        for s,j in ((-1,"inner"),(1,"outer")):
            p=x+s*10.62
            disc(c,n+"_Fixed_rear_axle_support_"+j,AXIS_Y,AXIS_Z,p-.97,p+.97,2.68,.89,deep,fn)
            rr(c,n+"_Fixed_support_bracket_below_bumper_"+j,p,22.85,1.09,3.43,.81,33.30,37.2,deep,xz)
        disc(c,n+"_Moving_independent_trigger_around_axle",AXIS_Y,AXIS_Z,x-8.73,x+8.73,2.33,.905,plum,fn)
        rr(c,n+"_Moving_trigger_to_index_paddle_bridge",x,23.85,7.95,1.7,1.04,37.39,40.14,plum,xz)
        trigger(c,n,x,plum)
        for i in range(7):
            xx=x+(i-3)*2.08
            rr(c,n+"_Moving_independent_trigger_tread_"+str(i),xx,20.03,.31,1.06,.238,51.45,52.26,rub,xz)
    geom(c,"Recessed_real_USB_C_charge_open_mouth",*skin((-7.46,7.46),[(0.,23.74,4.32,1.79,1.48)],
         33.17,39.51,(19.59,27.93),24),trim,xz)
    rr(c,"Independent_raised_USBC_tongue_in_rear_recess",0.,23.66,3.37,.458,.331,34.59,38.18,teal,xz)
    rr(c,"Genuine_inset_USB_C_depth_stop",0.,23.74,4.18,1.73,1.41,33.42,34.54,black,xz)
    for i in range(9):
        rr(c,"Nine_separate_rear_charge_contacts_"+str(i),.702*(i-4),24.122,.174,.064,.044,35.81,37.64,brass,xz)

def materials():
    clay=mat("H070 warm oat putty hand-polished upper deck",.48,(.405,.31,.221),.16)[0]
    deep=mat("H070 grounding fig-black body and action keys",.465,(.109,.083,.091),.31)[0]
    plum=mat("H070 desaturated berry for directional and shoulder grips",.433,(.252,.125,.156),.24)[0]
    cream=mat("H070 unobtrusive fleck of light cream geometry type",.593,(.815,.696,.509),.09)[0]
    trim=mat("H070 soft antique copper ring highlights",.402,(.423,.246,.136),.74)[0]
    rub=mat("H070 charcoal prune rubber contact surface",.719,(.063,.045,.052),.04)[0]
    ivory,b=mat("H070 gentle amber press indication bead",.337,(.817,.36,.079))
    b.inputs["Emission Color"].default_value=(1.,.394,.077,1.);b.inputs["Emission Strength"].default_value=.43
    brass=mat("H070 warm brushed brass axle and connector contact",.333,(.663,.472,.259),.81)[0]
    teal=mat("H070 muted green jade accent button and USB core",.493,(.114,.249,.194),.13)[0]
    red=mat("H070 earthy faded red action button",.487,(.469,.133,.102),.13)[0]
    orange=mat("H070 toasted russet gold alternative button",.47,(.573,.312,.123),.18)[0]
    black=mat("H070 unreflective quiet mullberry interior",.682,(.034,.026,.029),.16)[0]
    return clay,deep,plum,cream,trim,rub,ivory,brass,teal,red,orange,black

def product(c,m):
    platen(collection("01 • Hand-formed upper and lower clamshell",c),m)
    under(collection("02 • Two real stippled overmold grips and inner supports",c),m)
    a=collection("03 • Two analog assemblies, four-way rock and actual action keys",c)
    center_key(a,m);sticks(a,m);dpad(a,m);action(a,m)
    shoulder(collection("04 • Independent true triggers and tactile shoulder pieces",c),m)

def build(a):
    a.asset.mkdir(parents=True,exist_ok=True);i=a.asset/".gitignore"
    if not i.exists():
        with i.open("x",encoding="ascii") as f:f.write("*\n")
    if i.read_text(encoding="ascii").strip()!="*":raise RuntimeError("local-only ignore missing")
    a.out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.unit_settings.system="METRIC";sc.unit_settings.length_unit="MILLIMETERS"
    c=collection("H070 Clover Arc • original two-hand game controller",sc.collection)
    c["references"]=list(REFS);c["scope"]="Original game controller appearance. Independent physical motions, no connectivity or electrical claims."
    product(c,materials());bpy.context.view_layer.update();verify("preflight")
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





def hit(ray,n,p,d,lim,axis,expected,tol,why):
    q=ray(n,p,d,lim)
    if q is None:raise ValueError(n+" "+why+" target surface missed")
    close(q[axis],expected,tol,n+" "+why)
    return q




def clearance(vertices):
    margins=[]
    for x,y,n in STICKS:
        p=vertices(n+"_Thumb_axis_with_true_continuous_neck")
        for j in range(36):
            a=j*math.tau/36.;cv=math.cos(a);sv=math.sin(a)
            for k in range(0,19,3):
                t=math.radians(k);co=math.cos(t);s=math.sin(t)
                for X,Y,Z in p:
                    U=(X-x)*cv+(Y-y)*sv;V=(Y-y)*cv-(X-x)*sv;W=Z-PIV
                    z=PIV+W*co-U*s
                    if 30.37<=z<=34.54:margins.append(6.44-math.hypot(U*co+W*s,V))
    if not margins or min(margins)<=.45:raise ValueError("analog stick blocked during defined travel")
    trig=[]
    for n in ("L","R"):
        p=vertices(n+"_Independent_swinging_index_finger_trigger")
        for k in range(14):
            t=math.radians(k);c=math.cos(t);s=math.sin(t)
            for x,y,z in p:
                Y=AXIS_Y+(y-AXIS_Y)*c-(z-AXIS_Z)*s;Z=AXIS_Z+(y-AXIS_Y)*s+(z-AXIS_Z)*c
                if 31.78<=Y<=46.12:trig.append(30.12-Z)
    if not trig or min(trig)<=.91:raise ValueError("index finger trigger collision with fixed bumper")
    rocker=[]
    for x,y,z in vertices(CROSS):
        for sign in (-1.,1.):
            k=math.radians(sign*DTILT);Y=(y-DPY)*math.cos(k)-(z-30.36)*math.sin(k)
            rocker.append(14.41-math.hypot(x-DPX,Y))
    if min(rocker)<=.28:raise ValueError("physical D-pad too close to guard")
    return [round(x,5) for x in (min(margins),min(trig),min(rocker))]

def inspect_geometry(ray):
    down=(0.,0.,-1.);back=(0.,-1.,0.)
    for x,y,n in STICKS:
        if ray(FACE,(x+.43,y+.19,42.6),down,16.5) is not None:raise ValueError("false analog well")
        if ray(n+"_Actual_open_thumbstick_gimbal_bezel",(x+.41,y+.24,38.5),down,10.09) is not None:
            raise ValueError("actual thumbstick aperture obstructed by bezel")
        hit(ray,n+"_Actual_open_thumbstick_gimbal_bezel",(x+7.33,y+.14,38.43),down,9.71,2,34.54,.025,"annular guard outer witness")
        hit(ray,n+"_Independent_thumb_cap_with_concave_finger_bowl",(x+.21,y+.16,46.7),down,9.4,2,41.64,.023,"thumb bowl center")
    for x,y in ((DPX,DPY),(AX,AY),CEN):
        if ray(FACE,(x+.23,y+.19,42.),down,14.) is not None:raise ValueError("operation opening masked on clamshell")
    for s,t,n in KEYS:
        x=AX+(s-t)*5.65*math.sqrt(.5);y=AY+(s+t)*5.65*math.sqrt(.5)
        if ray(ACTION,(x+.23,y+.03,42.6),down,15.) is not None:raise ValueError("no real action key passage")
        hit(ray,"Independent_action_key_"+n,(x+.12,y+.19,41.43),down,7.97,2,36.47,.024,"individually moving action key")
        for a,b,on in glyph(n,x-1.04,y+1.58,.462):
            if (ray("Actual_readable_action_mark_"+n,(a,b,41.89),down,9.2) is not None)!=on:raise ValueError("action key marking orientation")
    hit(ray,CROSS,(DPX+9.38,DPY+.14,42.91),down,10.,2,36.04,.018,"complete D-pad press wing")
    if ray(CROSS,(DPX+8.2,DPY+8.2,41.6),down,14.) is not None:raise ValueError("D-pad incorrectly filled in a corner")
    for n,x in (("L",-TX),("R",TX)):
        hit(ray,n+"_Actual_through_steel_trigger_axle",(x+.11,AXIS_Y+.1,28.92),down,9.21,2,AXIS_Z+.849,.035,"independent actual axle")
        if ray(n+"_Moving_independent_trigger_around_axle",(x,AXIS_Y,24.34),(1.,0.,0.),9.8) is not None:
            raise ValueError("trigger barrel not open along the pivot")
        hit(ray,n+"_Separate_upper_rounded_shoulder_bumper",(x+.17,42.1,39.33),down,12.63,2,34.98,.023,"fixed upper bumper")
    port="Recessed_real_USB_C_charge_open_mouth"
    if ray(port,(1.16,44.1,23.02),back,11.6) is not None:raise ValueError("charge opening is a decal")
    hit(ray,"Independent_raised_USBC_tongue_in_rear_recess",(.29,44.51,23.78),back,10.,1,38.18,.021,"separate internal connector tongue")
    for war,x,y,d in FWORDS:
        for u,v,on in glyph(war,x,y,d):
            if (ray(FLEG,(u,v,39.0),down,10.0) is not None)!=on:raise ValueError("right-reading surface geometry")
    return {"real_analog_sticks":2,"experimental_photo_stick_tilt_deg":TILT,"four_direction_rocker":True,
            "single_bezel_with_four_separate_physical_action_keys":True,"separate_trigger_axes":2,
            "one_photo_trigger_pressed_deg":PRESS,"c_oriented_recessed_charge_jack_geometric_only":True}

def verify(label):
    obs={o.name:o for o in bpy.context.scene.objects if o.type=="MESH"}
    if len(obs)!=EXPECTED or any(o.type not in {"MESH","EMPTY"} for o in bpy.context.scene.objects):
        raise ValueError(f"{len(obs)} vs {EXPECTED} asset parts")
    req={FACE:-8,ACTION:-6,"Dpad_open_chamfered_annular_outer_shell":0,"Recessed_real_USB_C_charge_open_mouth":0}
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
    def coords(n):
        o=obs[n];return [tuple(1000.*x for x in o.matrix_world@v.co) for v in o.data.vertices]
    f["motion_margins_mm_shaft_trigger_and_rocker"]=clearance(coords)
    return {"format":label,"passed":True,"parts":rows,"physical_controls":f}

def audit(a):
    load(a);d=verify(a.format)
    if a.format=="glb":
        f=a.out/(ID+".glb")
        with f.open("rb") as p:
            h,v,n=struct.unpack("<4sII",p.read(12));k,j=struct.unpack("<I4s",p.read(8))
            if h!=b"glTF" or v!=2 or n!=f.stat().st_size or j!=b"JSON":raise ValueError("invalid GLB container")
            q=json.loads(p.read(k))
        if len(q.get("meshes",[]))!=EXPECTED or any("TEXCOORD_0" not in p["attributes"] for m in q["meshes"] for p in m["primitives"]):
            raise ValueError("GLB separate meshes or actual UVs lost")
        d["independent_uv_meshes"]=EXPECTED
    print("H070 QA "+json.dumps(d),flush=True)


def pose(sc,view):
    def rotate(sub,p,a,v):
        V=Vector(tuple(x/1000. for x in p));t=Matrix.Translation(V)
        m=t@Matrix.Rotation(math.radians(a),4,v)@t.inverted()
        for o in sc.objects:
            if sub(o.name):o.matrix_world=m@o.matrix_world
    if view=="aim":
        for x,y,n in STICKS:
            a=math.radians(39. if n=="L" else -111.)
            rotate(lambda N:N in (n+"_Independent_yaw_pitch_gimbal_core",n+"_Thumb_axis_with_true_continuous_neck",
                     n+"_Independent_thumb_cap_with_concave_finger_bowl",n+"_Friction_ring_where_thumb_rim_meets_stem"),
                   (x,y,PIV),TILT,Vector((-math.sin(a),math.cos(a),0.)))
    if view=="pressed":
        rotate(lambda n:n.startswith(("R_Moving_","R_Independent_swinging_index_finger_trigger")),
               (TX,AXIS_Y,AXIS_Z),PRESS,"X")
    if view=="rocker":
        rotate(lambda n:n in (CROSS,DLEG,"Dpad_separate_rocker_ball"),(DPX,DPY,30.36),DTILT,"X")
    if view=="underside":
        objs=[o for o in sc.objects if o.type=="MESH"]
        m=Matrix.Rotation(math.pi,4,"X")
        z=min((m@o.matrix_world@v.co).z for o in objs for v in o.data.vertices)
        m=Matrix.Translation(Vector((0.,0.,.00015-z)))@m
        for o in objs:o.matrix_world=m@o.matrix_world

def render(a):
    f=a.out/f"{a.format}-{a.view}-{a.size}.png"
    if f.exists():raise FileExistsError(f)
    load(a);sc=bpy.context.scene
    pose(sc,a.view)
    c=collection("Photo only • evening calm game controller bench",sc.collection)
    table=mat("Photo only desaturated green-grey backdrop",.784,(.125,.155,.141))[0]
    coat_rect(c,"Photo only shadow catching tabletop",-563.,563.,-438.,470.,-25.,-.08,table,r=12.8,ed=0.)
    sc.render.engine="CYCLES";sc.cycles.samples=a.samples;sc.cycles.use_denoising=True
    sc.cycles.max_bounces=11
    if a.device=="OPTIX":
        p=bpy.context.preferences.addons["cycles"].preferences;p.compute_device_type="OPTIX";p.refresh_devices()
        if not any(d.type=="OPTIX" for d in p.devices):raise RuntimeError("OptiX unavailable")
        for q in p.devices:q.use=q.type=="OPTIX"
        sc.cycles.device="GPU"
    else:sc.cycles.device="CPU"
    sc.render.resolution_x=a.size;sc.render.resolution_y=round(a.size*(.83 if a.view in ("hero","underside","aim","rocker") else .69))
    sc.render.resolution_percentage=100;sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGB"
    sc.view_settings.view_transform="AgX";sc.view_settings.look="AgX - Medium High Contrast";sc.view_settings.exposure=-1.16
    sc.world=bpy.data.worlds.new("Photo only • natural quiet room bounce");sc.world.use_nodes=True
    bg=sc.world.node_tree.nodes["Background"];bg.inputs["Color"].default_value=(.481,.523,.488,1.)
    bg.inputs["Strength"].default_value=.32
    s=-1. if a.view in ("triggers","pressed","charge") else 1.
    for n,p,w,ws,hs,col,look in (
        ("Warm near slender gradient on formed shell",(-.148,-s*.167,.187),9.95,.147,.101,(1.,.855,.731),(0.,-.006,.03)),
        ("Cool edge from game room window",(.143,-s*.041,.089),4.99,.061,.087,(.80,.913,1.),(.014,s*.006,.025)),
        ("Low afterglow across trigger relief",(-.077,s*.11,.129),6.16,.115,.058,(1.,.851,.737),(0.,s*.026,.026)),
        ("High muted room bounce",(.054,-s*.118,.198),4.04,.122,.142,(.907,.946,.901),(0.,-.009,.033))):
        bpy.ops.object.light_add(type="AREA",location=p);o=bpy.context.object;o.name="Photo only • "+n
        o.data.energy=w;o.data.shape="RECTANGLE";o.data.size=ws;o.data.size_y=hs;o.data.color=col;aim(o,look)
    modes={"hero":((.114,-.191,.207),(0.,-.005,.023),.204),
           "controls":((.022,-.086,.226),(0.,.001,.034),.169),
           "underside":((.058,.117,.21),(0.,.006,.028),.185),
           "triggers":((.064,.201,.121),(0.,.035,.024),.174),
           "pressed":((.089,.157,.08),(0.,.041,.026),.167),
           "aim":((.013,-.132,.103),(0.,-.009,.034),.112),
           "rocker":((-.086,-.054,.096),(-.045,.01,.032),.069),
           "charge":((.012,.15,.098),(0.,.035,.024),.065)}
    pos,look,zoom=modes[a.view];bpy.ops.object.camera_add(location=pos)
    cam=bpy.context.object;sc.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=zoom;cam.data.clip_start=.0005
    aim(cam,look);sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)

if __name__=="__main__":
    a=cli()
    {"build":build,"audit":audit,"render":render}[a.action](a)
