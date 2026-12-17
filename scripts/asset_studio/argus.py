"""Argus N02: distal Indian peafowl train covert, open filament geometry; display asset."""
from math import pi,sin,cos
from pathlib import Path
import bpy,sys,numpy as np
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from ocellus import L,shaftline,quill_radius,barb_line,region,optics,Batch,sweep
ASSET='Argus-N02';ROOT=PROJECT/'assets'/'Studio'/ASSET
def rows():
    return np.r_[np.arange(27.,132.,3.05),np.arange(133.,157.,1.37),np.arange(157.8,233.,.83)]
def quadribbon(batch,source,tang,side,sgn,length,width,roll,crown,col):
    # Each barbule is a short double-sided closed leaf prism with a separate dun reverse.
    # Ring basis constructed with right-handed (side,up,direction) so every face points outwards.
    d=.59*tang+sgn*.807*side;d/=np.linalg.norm(d)
    e=np.cross(d,[0.,0.,1.]);e/=np.linalg.norm(e);u=np.cross(d,e)
    # u is oriented downward with this basis; upper chromatic faces selected by world normal.
    e,u=e*cos(roll)+u*sin(roll),-e*sin(roll)+u*cos(roll)
    v=[];f=[];g=[];uv=[]
    for t,w in zip((0.,.32,.70,1.),(.125,1.,.89,.046)):
        p=source+t*length*d+.109*t*t*length*tang
        p=p.copy();p[2]+=crown*sin(pi*t)+.039*length*t
        a=e*(w*width);h=u*((.008+.12*width)*(.50+.50*w));v.extend([p+a,p+h,p-a,p-h])
    for j in range(3):
        for k in range(4):
            z=(k+1)%4;face=[4*j+k,4*j+z,4*j+4+z,4*j+4+k];f.append(face)
            g.append(col if k in (2,3) else 0);uv.extend([(j/3.,k/4.),(j/3.,(k+1)/4.),((j+1)/3.,(k+1)/4.),((j+1)/3.,k/4.)])
    f.extend([[3,2,1,0],[12,13,14,15]]);g.extend([0,col]);uv.extend([(0,.5),(.5,0),(1,.5),(.5,1)]*2)
    batch.record(v,f,g,uv)
def main(tag):
    if not (tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('private local folder')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    ker,mats=optics(out);a=np.linspace(0.,L,255);b=Batch();rad=quill_radius(a);sweep(b,shaftline(a),rad,rad*.76,12);b.finish('Rachis - distal covert',[ker])
    ys=rows();rng=np.random.default_rng(11015);nbarb=0;nmic=0
    for chunk in range(0,len(ys),6):
        prim=Batch();micro=Batch();count=0
        for i in range(chunk,min(len(ys),chunk+6)):
            yy=ys[i]
            for sgn in [-1,1]:
                y=yy+(sgn==1)*.24+.088*sin(i*.92);t=np.linspace(0,1,67);p=barb_line(y,sgn,i,t)
                rad=(.032+.111*(1-t)**.89)*(.89+.10*sin(i*.572));sweep(prim,p,rad,rad*.68,6);count+=1
                dl=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
                dense=np.clip((y-131)/37.,0,1);spacing=.77-.344*dense
                ar=np.arange(.60+.14*rng.random(),dl[-1]-.14,spacing)
                for j,dist in enumerate(ar):
                    frac=dist/dl[-1];t0=np.interp(dist,dl,t);dy=barb_line(y,sgn,i,np.array([max(0.,t0-.001),t0,min(1.,t0+.001)]))
                    tan=dy[2]-dy[0];tan/=np.linalg.norm(tan);side=np.cross([0.,0.,1.],tan);side/=np.linalg.norm(side)
                    for lr in [-1,1]:
                        along=dist+(.057 if lr==1 else -.057);land=np.array([np.interp(along,dl,p[:,h]) for h in range(3)])
                        # Alternate density from porous lower wisps to close packed upper coverts.
                        reg=region(land[0],land[1]);width=(.064 if reg==1 else .161)*(.66+.34*sin(pi*frac)**.35)*rng.uniform(.86,1.18)
                        ll=(1.18+.25*(1-dense)+.16*sin(i*.76+frac*3.7))*(.73+.27*sin(pi*frac)**.45)*rng.uniform(.91,1.10)
                        if reg==1 and (j+3*i)%13==2 and lr<0:continue
                        roll=.20*sin(.281*i+.44*sgn+2.2*frac)+.15*lr+.055*rng.normal()
                        quadribbon(micro,land,tan,side,lr,ll,width,roll,.050+.04*rng.random(),reg);nmic+=1
        nbarb+=count;prim.finish('Barb axes %03d'%chunk,[ker]);obj=micro.finish('Individually rooted barbules %03d'%chunk,mats)
        obj['microscopic_optics']='artistic angular approximation; not a lattice reconstruction'
        if chunk%30==0:print('ARGUS',chunk,nmic,flush=True)
    print('ARGUS total',nbarb,nmic,flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
