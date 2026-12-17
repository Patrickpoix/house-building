"""Kora T02. Closed asymmetrical trefoil with a sampled contact envelope."""
from math import pi
from pathlib import Path
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from saddler import unit
from jersey import cloth

ASSET="Kora-T02"
ROOT=PROJECT/"assets"/"Studio"/ASSET
N,M=1920,320


def spine():
    t=np.linspace(0.,2.*pi,8*N+1)
    rad=108.+46.*np.cos(3.*t)+5.*np.cos(t-.318)
    path=np.stack((rad*np.cos(2.*t),rad*np.sin(2.*t),
                   48.*np.sin(3.*t)+4.03*np.sin(4.*t+.29)),axis=1)
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    p=np.arange(N)*arc[-1]/N
    c=np.stack([np.interp(p,arc,v) for v in path.T],axis=1)
    return c,np.interp(p,arc,t),arc[-1]


def envelope(centres,outward,radius,total):
    # At a crossing, limit radial travel to the bisector of the two runs.
    # Exclude neighbours along the same tube, not nearby turns of the knot.
    k=np.arange(N)
    result=radius.copy()
    for i,p in enumerate(centres):
        other=centres-p
        d=np.sum(other*other,axis=1)
        s=np.minimum((k-i)%N,(i-k)%N)*total/N
        nearby=(s>142.)&(d<111.**2)
        if not nearby.any():
            continue
        rays=np.maximum(1.,other[nearby]@outward[i].T)
        cap=np.min((d[nearby]*.5)[:,None]/rays,axis=0)-.136
        diff=cap-result[i]
        loaded=result[i]+1.42*np.exp(-((diff-5.1)/6.82)**2)
        result[i]=np.minimum(loaded,cap)-np.maximum(0.,3.-np.abs(cap-loaded))**2/12.
    print("COMPRESSION",int(np.sum(radius-result>.1)),round(float(np.max(radius-result)),3),flush=True)
    return result


def knit_frame(c):
    # Parallel-transport the cross-section. Return the residual twist evenly
    # over one circuit so the visible wales meet at closure.
    forward=unit(np.roll(c,-1,axis=0)-np.roll(c,1,axis=0))
    right=unit(np.cross(forward,np.array((0.,0.,1.))))
    down=np.cross(forward,right)
    next_r=np.roll(right,-1,axis=0)
    omega=np.arctan2((next_r*down).sum(axis=1),(next_r*right).sum(axis=1))
    turn=np.r_[0.,-np.cumsum(omega)]
    turn-=np.linspace(0.,turn[-1]-2.*pi*round(turn[-1]/(2.*pi)),N+1)
    theta=turn[:-1,None]+2.*pi*np.arange(M)[None,:]/M
    normal=np.cos(theta)[...,None]*right[:,None,:]+np.sin(theta)[...,None]*down[:,None,:]
    return forward,theta,normal


def tension(c,normal,total):
    # Keep long stitches on the outer bends from stretching too much. Balance
    # the length error against shear across neighbouring wales on a periodic grid.
    rest=c[:,None,:]+50.*normal
    step=np.linalg.norm(np.roll(rest,-1,axis=0)-np.roll(rest,1,axis=0),axis=2)*N/(2.*total)
    along=2.*pi*np.fft.fftfreq(N,total/N)[:,None]
    across=np.fft.fftfreq(M,1./M)[None,:]/50.
    denominator=along**2+(.65*across)**2
    denominator[0,0]=1.
    offset=np.fft.ifft2(-1j*along*np.fft.fft2(step-1.)/denominator).real
    u,v=np.meshgrid(np.linspace(0.,4.,M+1),np.linspace(0.,24.,N+1))
    v+=np.pad(offset,((0,1),(0,1)),mode="wrap")*24./total
    assert np.min(np.diff(v,axis=0))>0.
    return u,v


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    mat,h=cloth(out)
    c,t,total=spine()
    forward,theta,normal=knit_frame(c)
    u,v=tension(c,normal,total)
    sample=h[(v[:-1,:-1]*len(h)).astype(int)%len(h),(u[:-1,:-1]*len(h)).astype(int)%len(h)]
    bend=unit(np.roll(forward,-1,axis=0)-np.roll(forward,1,axis=0))
    crease=np.maximum(0.,(bend[:,None,:]*normal).sum(axis=2))**4
    ripples=np.sin(2.*pi*v[:-1,:-1]*3.+1.27*np.cos(theta)+.7*np.sin(9.*t[:,None]))
    swell=1.1*np.sin(5.*t[:,None]+2.*theta)+.79*np.cos(8.*t[:,None]+theta)
    gather=.754+.292*np.cos(5.*t[:,None]+3.*theta)
    radius=50.+swell+crease*gather*(1.56*ripples-.53*ripples**2)+.331*(sample-.3)
    radius=envelope(c,normal,radius,total)
    points=c[:,None,:]+radius[...,None]*normal
    z=points[:,:,2]+89.
    points[:,:,2]=np.maximum(0.,z)+np.maximum(0.,3.-np.abs(z))**2/12.
    ids=np.arange(N*M).reshape(N,M)
    jj=np.roll(ids,-1,axis=1)
    faces=np.stack((ids,jj,np.roll(jj,-1,axis=0),np.roll(ids,-1,axis=0)),axis=-1)
    atlas=np.stack((u,v),axis=-1)
    uv=np.stack((atlas[:-1,:-1],atlas[:-1,1:],atlas[1:,1:],atlas[1:,:-1]),axis=2)
    surface("Stockinette trefoil",(.001*points).reshape(-1,3).tolist(),faces.reshape(-1,4).tolist(),
            uv.reshape(-1,2),mat)
    print("TUBE",round(total,2),int(np.sum(points[:,:,2]==0.)),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker=ROOT/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip()!="*":
        raise ValueError("Expected local-only asset namespace")
    output=ROOT/tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
