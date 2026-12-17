"""Oriel V05, a single warm smoke-amber hollow blown-glass bud vase."""
from pathlib import Path
from math import pi
import sys,numpy as np,bpy

sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from orbifolia import sweep
from delta import medium

ASSET='Oriel-V05'
ROOT=Path.cwd()/'assets'/'Studio'/ASSET
NAME='Oriel continuous rippled amber glass wall'
N=420
A=np.arange(N)*2*pi/N

def ease(x):
    x=np.clip(x,0.,1.)
    return x*x*(3.-2.*x)

def bend(z):
    Z=np.array([2.7,4.,7.1,11.,21.,36.,51.,62.,75.,88.,101.,112.,123.,133.,141.,149.])
    R=np.array([42.1,43.35,45.1,47.65,55.85,65.37,71.6,72.95,70.97,64.6,53.8,42.25,36.65,36.56,39.5,47.5])
    k=np.clip(np.searchsorted(Z,z,side='right')-1,0,len(Z)-2)
    V=np.gradient(R,Z);L=Z[k+1]-Z[k];t=(z-Z[k])/L;q=1.-t
    return (1.+2*t)*q*q*R[k]+t*q*q*L*V[k]+t*t*(3.-2*t)*R[k+1]-t*t*q*L*V[k+1]

def points(r,z):
    return np.stack(np.broadcast_arrays(r*np.cos(A)*1.043+.92*ease(z/123),
        r*np.sin(A)*.953-.83*ease(z/124),z),axis=-1)

def body(z,inside=False):
    zs=np.asarray(z,dtype=float).reshape(-1,1);phase=A+.24*np.sin(A-.68)-.0043*(zs-21)
    wave=.5+.5*np.cos(7*phase+.27*np.sin(2*A))
    ribs=ease((zs-4.4)/36.5)*ease((124.-zs)/61.)
    lip=ease((zs-119.)/30.)
    petal=6*A+.28*np.sin(2*A)+.16*np.sin(4*A+.65)
    wiggle=lip*(4.06*np.cos(petal)+1.23*np.sin(2*A-.63)+.74*np.sin(3*A+.57))
    radial=lip*(2.54*np.cos(petal-.33)+1.14*np.sin(3*A-.1))
    R=bend(zs)+(3.74*wave**1.84-1.42)*ribs+radial
    if inside:R-=3.02+.62*ribs+1.71*wave**1.84*ribs+1.59*ease((20.-zs)/12.)+.27*lip
    return points(R,zs+wiggle)

def rings():
    B=[points(r,z) for r,z in ((4,3.54),(13,3.46),(24,2.81),(30,1.82),(33.5,.77),(35.8,.21),
        (37.3,0.),(39.0,0.),(40.17,.25),(41.23,1.07),(41.84,2.05))]
    levels=np.r_[np.linspace(2.7,126.,137),np.linspace(127.,149.,40)]
    o=body(levels);i=body(levels[levels>=8.19],True)
    e=o[-1]-i[-1];C=.5*(o[-1]+i[-1])
    # Rounded fire-polished lip joins both skins; no overlay, fake transparency,
    # separate color interfaces or capped opening.
    tang=o[-1]-o[-2];tang/=np.linalg.norm(tang,axis=-1)[:,None]
    radial=e/np.linalg.norm(e,axis=-1)[:,None]
    tang-=np.sum(radial*tang,axis=-1)[:,None]*radial
    tang/=np.linalg.norm(tang,axis=-1)[:,None]
    rim=[C+.5*np.cos(x)*e+(.5*np.linalg.norm(e,axis=-1)*np.sin(x))[:,None]*tang for x in np.linspace(0,pi,19)[1:-1]]
    heel=[points(r,z) for r,z in ((37.8,8.14),(35.8,7.93),(33,7.5),(29.5,7.25),(22,7.11),(13,7.03),(4,7.04))]
    return np.concatenate((B,o,rim,i[::-1],heel),axis=0)

def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);marker=ROOT/'.gitignore'
    if not marker.exists():marker.write_text('*\n',encoding='ascii')
    if marker.read_text().strip()!='*':raise ValueError('local only')
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    glass=medium('Transparent ink of warm amber',1.523,(.981,.756,.409),.015,.0062,.064)
    o=sweep(NAME,rings()*.001,glass);o['wall']='closed optical region; open fluid cavity; no liquid'
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_extras=True,export_image_format='AUTO')

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
