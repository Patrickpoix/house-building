"""Shoal S04. A slumped twill floor seat with a continuous cradle and shaped gussets."""
import sys
from pathlib import Path
from math import pi
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from denim import denim,TILE
from worsted import plain
from saddler import saddle,unit,arc
from lune import surface
from fabric_cut import unroll

ASSET="Shoal-S04"
ROOT=PROJECT/"assets"/"Studio"/ASSET

# Centre and side profiles (y,z), followed by half-span. Close underneath.
CONTROLS=np.array([
    [0,0,0,27,351],
    [-209,0,-169,26,355],
    [-351,9,-289,39,338],
    [-431,58,-368,78,317],
    [-467,135,-403,137,304],
    [-425,213,-377,193,306],
    [-302,245,-276,233,318],
    [-172,207,-157,274,333],
    [-54,164,-57,295,332],
    [53,154,28,321,327],
    [120,177,99,369,301],
    [159,244,163,434,287],
    [206,354,205,481,261],
    [235,465,244,523,246],
    [263,548,275,551,237],
    [302,602,304,569,226],
    [369,622,352,571,212],
    [436,565,398,518,219],
    [464,409,427,393,257],
    [477,232,432,231,307],
    [449,89,390,109,322],
    [394,28,326,61,329],
    [280,3,228,37,339],
    [163,0,125,29,342],
],np.float64)


def sample():
    p=CONTROLS
    t=np.arange(32)[None,:,None]/32.
    a,b,c,d=[np.roll(p,i,axis=0)[:,None,:] for i in (1,0,-1,-2)]
    q=.5*(2.*b+t*((-a+c)+t*((2.*a-5.*b+4.*c-d)+t*(-a+3.*b-3.*c+d))))
    return q.reshape(-1,5)


def lengths(p,axis):
    step=np.linalg.norm(np.diff(p,axis=axis),axis=-1)
    shape=list(step.shape)
    shape[axis]=1
    return np.concatenate((np.zeros(shape),np.cumsum(step,axis=axis)),axis=axis)


def wrap(data):
    xyz=np.moveaxis(data,1,0)[:,:,None]
    cy,cz,ey,ez,w=xyz
    phase=np.arange(len(data))[:,None]/32.
    v=np.sin(np.linspace(-1.301,1.301,245)[None,:])/np.sin(1.301)
    t=abs(v)
    g=np.exp(-((phase-9.1)/3.38)**2)
    seam=.014+.986*t**3*(3.45-2.45*t)
    y=cy+(ey-cy)*seam
    z=cz+(ez-cz)*seam
    x=w*v+12.*np.sin(.36*phase+.32)*g+6.44*np.sin(.261799388*phase)*v*v
    crest=np.exp(-((phase-15.92)/2.65)**2)
    x+=crest*(21.5+9.1*np.sin(3.3*v)+4.2*np.cos(phase*.53))
    z+=crest*(15.1*v+4.9*np.sin(8.9*v+.53*phase))
    y+=crest*(9.3*v-4.6*np.cos(6.5*v-phase*.49))
    # Broad tension ridges cross the seat pocket; fine creases grow only at the hem.
    for j,(origin,slope,amp,size) in enumerate(((4.45,.69,7.,.196),(5.64,.67,5.,.13),
        (6.45,1.53,6.8,.156),(8.19,-1.17,11.,.228),(9.62,1.38,14.4,.23),
        (10.16,2.13,11.,.174),(11.63,1.49,9.,.164),(11.2,3.22,8.,.17),
        (14.64,.276,8.,.268),(17.28,-.5,6.,.184),(17.04,.971,7.9,.184))):
        sign=1.-2.*(j%2)
        pull=np.clip((v*sign-.097+.21*np.cos(2.52*j))/.997,0.,1.)
        d=(phase-origin-slope*pull**1.64-.116*np.sin(6.5*v+j))/(size*(1.34-.65*pull))
        fold=amp*pull**.95*(.28*np.exp(-((d+1.76)/1.24)**2)-np.exp(-d*d))
        fold*=1.-.995*t**6
        z+=fold*np.cos((phase-6)*.155)
        y-=fold*np.sin((phase-6)*.155)
    z+=g*(6.8*np.sin(6.77*v+phase*.54)+4.64*v)
    y+=g*(7.*np.cos(4.7*v+.12*phase))
    z+=3.3*np.exp(-((phase-5.19)/.9)**2)*np.sin(10.*v+1.4)
    z+=t**7*(.31*np.sin(15.969763*phase+.27*v)+.37*np.sin(7.06858347*phase+2.74*v))
    z=np.maximum(0.,z-6.2)
    y+=.97*t**4*np.cos(25.2*v+phase)*np.exp(-((phase-11.)/2.4)**2)
    return np.stack((x,y,z),axis=-1)


def gusset(edge,sign):
    origin=np.array((sign*416.,117.,168.))
    source=edge[:,None,:]
    phase=np.arange(len(edge))[:,None]/32.
    r=(1.-np.linspace(.008,.989,95))[None,:]
    p=origin+(source-origin)*r[...,None]
    # Keep the apex tangent to the side. Pinch folds die before reaching the pole.
    skin=origin[0]+(source[:,:,0]-origin[0])*r**2.23
    sag=8.*np.sin(phase*.5235987756+sign*.54)*(1.-r)*r
    for k in range(17):
        u=(k+1.6)*1.21+sign*.41*np.sin(k*1.73)+.23*np.cos(k*1.19)
        d=(phase-u-(1.-r)*1.53*np.sin(k*.83+sign)-.05*np.sin(17.4*r+k))/(.103+.087*(1.-r))
        ridge=.36*np.exp(-((d+.94)/1.5)**2)-np.exp(-d*d)
        sag+=ridge*(7.+4.21*np.sin(k*.97))*np.exp(-((r-.851)/(.137+.04*np.cos(k)))**2)
    p[:,:,0]=skin+sign*sag*r*r*(1.-np.exp(-((1.-r)/.092)**2))
    return p,origin



def tailor(mat):
    data=sample()
    body=wrap(data)
    left,a=gusset(body[:,0],-1.)
    right,b=gusset(body[:,-1],1.)
    m,n=body.shape[:2]
    side=left.shape[1]
    grid=np.concatenate((left[:,::-1],body,right),axis=1)
    count=grid.shape[1]
    idx=np.arange(m*count).reshape(m,count)
    ids=np.vstack((idx,idx[0]))
    faces=np.stack((ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]),axis=2)
    sheet=np.concatenate((body,body[:1]),axis=0)
    lines=lengths(sheet,1)
    u=lines-lines[:,n//2,None]
    along=lengths(sheet,0)
    arcpos=np.mean(along,axis=1,keepdims=True)
    v=arcpos+.446*(along-arcpos)
    cloth=np.stack((u,v),axis=2)
    cloth=unroll(sheet,cloth)
    cuts=np.stack((cloth[:-1,:-1],cloth[:-1,1:],cloth[1:,1:],cloth[1:,:-1]),axis=2)
    yz=grid.reshape(-1,3)[:,1:].copy()
    for indices in (idx[:,:side+1][:,::-1],idx[:,-side-1:]):
        original=yz[indices]
        result=unroll(grid.reshape(-1,3)[indices],original,loop=True)
        result+=np.mean(original[:,-1]-result[:,-1],axis=0)
        weight=np.clip(np.linspace(1.,0.,side+1)/.365,0.,1.)
        weight=weight*weight*(3.-2.*weight)
        yz[indices]=original+(result-original)*weight[None,:,None]
    uv=yz[faces]
    uv[:,:side,:,0]*=-1.
    uv[:,side:side+n-1]=cuts
    ring=m*count
    verts=np.vstack((grid.reshape(-1,3),a,b))
    tri=np.vstack((np.column_stack((np.full(m,ring),ids[:-1,0],ids[1:,0])),
                   np.column_stack((np.full(m,ring+1),ids[1:,-1],ids[:-1,-1]))))
    tips=verts[tri][:,:,1:].copy()
    tips[:m,:,0]*=-1.
    islands=np.vstack((uv.reshape(-1,2),tips.reshape(-1,2)))/TILE
    obj=surface("Envelope",(.001*verts).tolist(),faces.reshape(-1,4).tolist()+tri.tolist(),islands,mat)
    return obj,grid,side


def edging_loop(path,normal,cloth):
    d=arc(np.vstack((path,path[0])))
    tangent=unit(np.roll(path,-1,axis=0)-np.roll(path,1,axis=0))
    v=unit(np.cross(normal,tangent))
    b=np.cross(tangent,v)
    r=2.33
    a=np.arange(14)*pi/7
    p=path[:,None,:]+r*((.57+np.sin(a))[None,:,None]*b[:,None,:]+np.cos(a)[None,:,None]*v[:,None,:])
    idx=np.arange(len(p)*len(a)).reshape(len(p),len(a))
    ids=np.pad(idx,((0,1),(0,1)),mode="wrap")
    faces=np.stack((ids[:-1,:-1],ids[:-1,1:],ids[1:,1:],ids[1:,:-1]),axis=-1)
    uv=np.stack(np.meshgrid(np.linspace(0.,2.*pi*r,15),d),axis=-1)/TILE
    coords=np.stack((uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]),axis=-2)
    return surface("Rolled seam",(.001*p).reshape(-1,3).tolist(),
                   faces.reshape(-1,4).tolist(),coords.reshape(-1,2),cloth)


def welt(grid,side,cloth):
    thread=plain("Topstitch",(.642,.326,.096),.693)
    paths=[]
    for sign,edge in ((1,side),(-1,grid.shape[1]-side-1)):
        guide=grid[:,edge]
        tangent=np.roll(guide,-1,axis=0)-np.roll(guide,1,axis=0)
        cross=unit(grid[:,edge+1]-guide)+unit(guide-grid[:,edge-1])
        normal=unit(np.cross(cross,tangent))
        edging_loop(guide,normal,cloth)
        field=grid[:,edge+sign*np.arange(19)]
        dist=lengths(field,1)
        k=np.arange(len(field))
        col=np.sum(dist<8.2,axis=1)-1
        f=(8.2-dist[k,col])/(dist[k,col+1]-dist[k,col])
        a,b=field[k,col],field[k,col+1]
        path=a+(b-a)*f[:,None]
        tangent=np.roll(path,-1,axis=0)-np.roll(path,1,axis=0)
        face=unit(np.cross(sign*(b-a),tangent))
        paths.append((np.vstack((path,path[:1])),np.vstack((face,face[:1]))))
    saddle(paths,thread,4.87)


def carry(out,obj):
    """Fit a burnished leather loop to the deformed rear panel, not its rest plane."""
    from meridian import turn,metal
    from lento import sienna
    bpy.context.view_layer.update()

    def hit(x,z):
        found,p,normal,_=obj.ray_cast((.001*x,.66,.001*z),(0.,-1.,0.))
        if not found or normal.y<.42:
            raise ValueError(("Missing strap seat",x,z))
        return p.y*1000.,np.asarray(normal)

    x=np.linspace(-99.,131.,173)
    t=np.clip((x+61.)/154.,0.,1.)
    lift=47.*np.sin(pi*t)**1.86
    z=499.-8.7*np.sin(pi*t)**2-.022*x
    top=np.column_stack([x,[hit(a,b)[0] for a,b in zip(x,z)],z])
    top[:,1]+=2.96+lift
    ribbon=[]
    for a,h,b in zip(x,lift,z):
        angle=np.arange(44)*pi/22.
        radial=np.sign(np.cos(angle))*np.abs(np.cos(angle))**.32
        span=np.sign(np.sin(angle))*np.abs(np.sin(angle))**.34
        heights=b+16.4*span
        depth=np.array([hit(a,d)[0] for d in heights])+h+1.22+1.74*radial
        ribbon.append(np.column_stack((np.full(len(angle),a),depth,heights)))
    band=np.stack(ribbon)
    # Follow the deformed cross section all the way around the leather. Its two
    # curved ends are not generally star-shaped: close between paired samples.
    n,m=band.shape[:2]
    index=np.arange(n*m).reshape(n,m)
    closed=np.column_stack((index,index[:,0]))
    facets=np.stack((closed[:-1,:-1],closed[:-1,1:],closed[1:,1:],closed[1:,:-1]),axis=-1)
    section=lengths(np.concatenate((band,band[:,:1]),axis=1),1)
    tile=np.stack((section,np.broadcast_to(arc(top)[:,None],section.shape)),axis=-1)
    coord=np.stack((tile[:-1,:-1],tile[:-1,1:],tile[1:,1:],tile[1:,:-1]),axis=2)
    caps,uv=[],[]
    for k,sign in ((0,-1),(-1,1)):
        for j in range(-11,11):
            quad=[j%m,(j+1)%m,(21-j)%m,(22-j)%m][::sign]
            row=list(dict.fromkeys(quad))
            caps.append(index[k,row].tolist())
            uv.extend(band[k,row,1:]*np.array((sign,1.)))
    coords=np.vstack((coord.reshape(-1,2),uv))/156.
    surface("Lifting tab",(.001*band).reshape(-1,3).tolist(),facets.reshape(-1,4).tolist()+caps,
            coords,sienna(out))
    brass=metal("Satin cap",(.538,.306,.128),.346)
    for a in (-82.,114.):
        b=499.-.022*a
        y,direction=hit(a,b)
        turn("Rivet",[(2.5,-3.6),(2.5,2.23),(5.65,2.24),(5.96,2.38),(5.97,2.76),
                      (5.64,3.25),(4.51,3.61),(2.94,3.99),(.57,4.19)],brass,
             origin=(a,y,b),axis=direction,count=64)
    starts=[]
    for i in (4,-4):
        line=band[:,i]
        tangent=np.gradient(line,axis=0)
        norm=unit(np.cross(band[:,i+1]-band[:,i-1],tangent))
        starts.append((line,norm))
    saddle(starts,plain("Flax thread",(.651,.423,.21),.726),4.23)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    cloth=denim(out)
    obj,grid,side=tailor(cloth)
    carry(out,obj)
    welt(grid,side,cloth)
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
