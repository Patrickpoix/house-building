"""Pallia N01. A detached pair of unequal great scallop valves with genuine ears and wall thickness."""
from pathlib import Path
from math import pi
import numpy as np,bpy,sys
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from shell_growth import rim,waves,pigment,lining,smooth
ASSET="Pallia-N01";ROOT=PROJECT/"assets"/"Studio"/ASSET;LABEL=["Flat left valve","Deep right valve"]
XOFF=[-62.5,62.5]

def contour(a,t,right):
    w=waves(a,t);deg=np.rad2deg(abs(a));body=smooth((76.4-deg)/8.0)
    scallop=.58*np.cos(w)*body*smooth((t-.58)/.42)
    rr=t*(rim(a,right)+scallop)
    x=rr*np.sin(a)+.50*np.sin(pi*t)*np.sin(2*a)
    y=rr*np.cos(a)
    lateral=smooth((np.cos(a)-.06)/.55)
    # A flatter, russet upper valve and a deep ivory lower; the shores meet in one corrugated
    # commissure. Do not squeeze the two cavities out of copies of the same shell.
    m=np.clip(t,0,1);dome=np.sin(pi*m**.80)**1.12*(.003+.997*lateral)
    wgt=(smooth(m/.21)*(.40+1.35*m**.66))*body
    common=wgt*(np.cos(w)+.117*np.sin(2*w+.2))
    ear=.15*np.cos(8*a+.3)*m**1.13*(1.-body)
    internal=common+ear+(-1. if right else 1.)*((25.65 if right else 3.64)*dome+.107)
    growth=np.zeros(np.broadcast_shapes(np.shape(a),np.shape(t)))
    # Distinct accretion ledges, not annual ages.
    for q0,amp in [(.175,.18),(.263,.29),(.398,.30),(.475,.22),(.614,.33),(.737,.38),(.846,.245),(.927,.26)]:
        locus=q0+.0037*np.sin(4*a+.6)+.0019*np.cos(9*a+q0)
        growth+=amp*np.exp(-((m-locus)/(.0039+.002*m))**2)
    thickness=.31+1.07*(1.-m)**.45+.28*np.exp(-((m-.35)/.28)**2)
    thickness+=.46*(1.-smooth(m/.15))+.20*dome+.13*body*(.5+.5*np.cos(w))**2
    # Central triangular ligament resilium seat impression, not a movable ligament.
    pit=.43*np.exp(-((x/3.30)**2+((y-3.78)/1.93)**2))
    if right:internal-=pit
    else:internal+=.78*pit
    outer=internal+(-1 if right else 1)*(thickness+growth)
    return x,y,outer,internal
def build_valve(right,outmat,inmat):
    nt,na=208,449;a=np.linspace(-pi/2,pi/2,na);t=np.linspace(0.,1.,nt+1)[1:]
    aa,tt=np.meshgrid(a,t);x,y,outer,inner=contour(aa,tt,right)
    topz=inner if right else outer;botz=outer if right else inner
    origin_z=contour(np.array(0.),np.array(0.),right)
    t0=float(origin_z[3] if right else origin_z[2]);b0=float(origin_z[2] if right else origin_z[3])
    top=np.vstack([[0,0,t0],np.c_[x.ravel(),y.ravel(),topz.ravel()]])
    bot=np.vstack([[0,0,b0],np.c_[x.ravel(),y.ravel(),botz.ravel()]])
    K=len(top);pos=np.vstack([top,bot]);uvt=np.vstack([[.5,0.],np.c_[(aa.ravel()/pi+.5),tt.ravel()]])
    # Under the dorsal ears and at the thin outer lap, give the edge its own
    # arclength / shell-thickness UVs. The exterior polar chart never folds around the lip.
    fs=[];tex=[];group=[]
    def add(ii,uv,mi):
        fs.append(tuple(ii));tex.extend(uv);group.append(mi)
    mtop=1 if right else 0;mbot=1-mtop
    for i in range(na-1):
        f=np.array([0,1+i+1,1+i]);p=[((i+.5)/(na-1),0.),tuple(uvt[f[1]]),tuple(uvt[f[2]])]
        add(f,p,mtop);add(K+f[::-1],p[::-1],mbot)
    for j in range(nt-1):
        for i in range(na-1):
            k=1+j*na+i;ids=np.array([k,k+1,k+na+1,k+na])
            add(ids,uvt[ids],mtop);add(K+ids[::-1],uvt[ids[::-1]],mbot)
    # Boundary follows the counterclockwise top perimeter. The native plate is watertight.
    outeredge=list(range(K-1,K-na-1,-1))
    boundary=[0]+list(range(na,K,na))+outeredge[1:]+[1+j*na for j in range(nt-2,-1,-1)]
    # Start at apex toward positive-x ear; then march from positive to negative x round the rim.
    ar=0.
    for i,k in enumerate(boundary):
        n=boundary[(i+1)%len(boundary)];nexts=ar+float(np.linalg.norm(top[n]-top[k]))/78.
        add([n,k,K+k,K+n],[(nexts,0.),(ar,0.),(ar,(top[k,2]-bot[k,2])/78.),(nexts,(top[n,2]-bot[n,2])/78.)],1)
        ar=nexts
    ob=surface(LABEL[int(right)],(.001*pos).tolist(),fs,tex,outmat)
    ob.data.materials.append(inmat);ob.data.polygons.foreach_set("material_index",np.asarray(group,np.int32))
    ob.location=(XOFF[int(right)]*.001,0.,(-np.min(pos[:,2])+.004)*.001)
    return ob
def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local-only")
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    inside=lining(out)
    for right in [False,True]:build_valve(right,pigment(out,right),inside)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_texcoords=True,
             export_normals=True,export_tangents=True,export_materials="EXPORT",export_image_format="AUTO")
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
