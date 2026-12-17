"""Sora-S07 tripod side table with separate deeply embedded top aggregates."""
from pathlib import Path
from math import pi,cos,sin
import sys,bpy,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from warm_terrazzo import RZ,batchstones,radius
from oat_flax import blonde_ash
from tarn import rail
from lune import surface
from worsted import plain
ASSET='Sora-S07';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def countertop(m):
    Q=360;theta=np.arange(Q)*2*pi/Q;R=radius(theta);V=[];F=[];UV=[];start=[]
    xy=np.c_[R*np.cos(theta),R*np.sin(theta)]
    perimeter=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(np.vstack([xy,xy[:1]]),axis=0),axis=1))]
    rows=[(0.,RZ-22.7),(.36,RZ-22.7),(.78,RZ-22.7),(.977,RZ-22.48),(.99,RZ-21.1),(1.,RZ-19.0),(1.002,RZ-17.22),
        (1.002,RZ-4.7),(.999,RZ-3.1),(.994,RZ-1.48),(.987,RZ-.41),(.978,RZ),(.77,RZ),(.48,RZ),(.25,RZ),(0.,RZ)]
    for k,h in rows:
        i=len(V)
        if not k:start.append([i]);V.append((0.,0.,h));continue
        start.append(list(range(i,i+Q)));V.extend(zip(R*k*np.cos(theta),R*k*np.sin(theta),np.full(Q,h)))
    for j,(a,b) in enumerate(zip(start,start[1:])):
        for k in range(Q):
            h=(k+1)%Q
            if len(a)==1:poly=[a[0],b[h],b[k]]
            elif len(b)==1:poly=[a[k],a[h],b[0]]
            else:poly=[a[k],a[h],b[h],b[k]]
            z=[V[i][2] for i in poly]
            if max(z)-min(z)<.81:
                uv=[(.5+V[i][0]/462.,.5+V[i][1]/462.) for i in poly]
            else:
                u0,u1=perimeter[[k,k+1]]/462.
                uv=[(u0,.31+(z[0]-RZ)/462.),(u1,.31+(z[1]-RZ)/462.),(u1,.31+(z[2]-RZ)/462.),(u0,.31+(z[3]-RZ)/462.)]
            UV.extend(uv);F.append(poly)
    o=surface('Polished cream mineral tabletop',(np.array(V)*.001).tolist(),F,UV,m)
    for f in o.data.polygons:
        if abs(f.normal.z)>.999:f.use_smooth=False
    return o
def trestle(mat):
    T=np.linspace(0,1,157);cord=plain('Dark floor protector',(.251,.184,.124),.73)
    for j,a in enumerate(np.array([0.,2*pi/3,4*pi/3])+.34):
        r=127.+32.*(1-T)**1.23;Z=.06+452.6*T;p=np.c_[r*cos(a),r*sin(a),Z]
        skin=17.4+8.55*T+2.96*np.sin(pi*T)**.74;rail('Tapered ash leg '+str(j+1),p,skin,skin*.87,mat[0],[-sin(a),cos(a),0])
        s=np.array([[p[0,0],p[0,1],.032],[p[0,0],p[0,1],.7],[p[0,0],p[0,1],1.47],[p[0,0],p[0,1],2.13]])
        rail('Solid cork shoe '+str(j+1),s,np.array([16.5,17.,17.2,16.81]),np.array([14.08,14.29,14.4,14.21]),cord,[-sin(a),cos(a),0])
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    m=batchstones(out);countertop(m);trestle(blonde_ash(out))
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
