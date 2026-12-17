"""Tarn-S06 original low ash stand with a concave Danish paper-cord seat."""
from pathlib import Path
from math import pi,cos,sin
import sys,bpy,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from paper_seat import X,Y,Z,saddle,weave
from oat_flax import blonde_ash
from isola import spun
from ocellus import Batch,sweep
from lune import surface
from worsted import plain
ASSET='Tarn-S06';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def rail(name,pts,hside,vrad,m,axis):
    p=np.asarray(pts);K=22;V=[];F=[];UV=[]
    for j,q in enumerate(p):
        t=p[min(j+1,len(p)-1)]-p[max(0,j-1)];t/=np.linalg.norm(t)
        ort=np.asarray(axis)-t*np.dot(axis,t);ort/=np.linalg.norm(ort);cross=np.cross(t,ort)
        for a in np.arange(K)*2*pi/K:
            c=np.sign(cos(a))*abs(cos(a))**.69;s=np.sign(sin(a))*abs(sin(a))**.69
            V.append(q+hside[j]*c*ort+vrad[j]*s*cross)
    for j in range(len(p)-1):
        for i in range(K):
            h=(i+1)%K;F.append([j*K+i,j*K+h,(j+1)*K+h,(j+1)*K+i]);UV.extend([(i/K,j/(len(p)-1)),((i+1)/K,j/(len(p)-1)),((i+1)/K,(j+1)/(len(p)-1)),(i/K,(j+1)/(len(p)-1))])
    for j,rev in [(0,True),(len(p)-1,False)]:
        o=len(V);V.append(p[j])
        for i in range(K):
            h=(i+1)%K;f=[o,j*K+i,j*K+h];F.append(f[::-1] if rev else f)
            UV.extend([(.5,.5) if k==o else (.5+.49*cos(2*pi*(k%K)/K),.5+.49*sin(2*pi*(k%K)/K)) for k in F[-1]])
    return surface(name,(np.array(V)*.001).tolist(),F,UV,m)
def frame(ash):
    t=np.linspace(0,1,99)
    for sx in [-1,1]:
        for sy in [-1,1]:
            p=np.c_[sx*(191.+24*(1.-t)**1.35),sy*(145.+17*(1.-t)**1.15),.18+420.*t]
            side=13.2+8.9*t**.94-2.4*np.exp(-((t-.97)/.17)**2)
            rail('Splayed ash support '+str(sx)+' / '+str(sy),p,side,.91*side,ash[0],[1,0,0])
    for sign in [-1,1]:
        w=np.linspace(-X+2,X-2,130);p=np.c_[w,np.full(len(w),sign*(Y+2.5)),saddle(w,sign*Y)-11.38]
        rail('Wrapped long rail '+str(sign),p,np.full(len(w),8.2),np.full(len(w),9.97),ash[0],[0,1,0])
        w=np.linspace(-Y+1,Y-1,103);p=np.c_[np.full(len(w),sign*(X+2.5)),w,saddle(sign*X,w)-11.20]
        rail('Wrapped end rail '+str(sign),p,np.full(len(w),8.05),np.full(len(w),9.69),ash[0],[1,0,0])
    for sign in [-1,1]:
        w=np.linspace(-199,199,65);z=138.+7.9*(w/199.)**2
        rail('Low stabilizer '+str(sign),np.c_[w,np.full(len(w),sign*153.8),z],np.full(len(w),6.8),np.full(len(w),8.64),ash[0],[0,1,0])
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local-only')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    ash=blonde_ash(out);cord=spun(out)
    for m,rgb in zip(cord,[(.736,.575,.343),(.429,.252,.112),(.655,.459,.248)]):
        for n in m.node_tree.nodes:
            if n.type=='MIX' and n.data_type=='RGBA':
                k={s.identifier:s for s in n.inputs};k['B_Color'].default_value=(*rgb,1.)
    frame(ash);weave(cord)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_image_format='AUTO',export_format='GLB',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
