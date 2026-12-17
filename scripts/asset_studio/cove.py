"""Cove S02. Upholstered round chair with a rising, channeled back."""
from math import pi
from pathlib import Path
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn,metal
from worsted import plain
from lune import surface,skin
from orbifolia import sweep
from saddler import arc,edging,unit
from boucle import boucle,TILE

ASSET="Cove-S02"
ROOT=PROJECT/"assets"/"Studio"/ASSET
R=346.
A=1.962
PADS=13


def press(radius,z,theta,extra,seat,cord):
    """Relax the hidden upholstery against the actual seat profile at each azimuth."""
    # The padded return also sweeps forward, so its azimuth differs from the main arc.
    angle=pi/2-theta-np.arctan2(extra,radius)
    u=(angle%(2*pi))*seat.shape[1]/(2*pi)
    i=u.astype(int)%seat.shape[1]
    w=(u-np.floor(u))[:,:,None]
    def section(row):
        a=row[i]*(1.-w)+row[(i+1)%len(row)]*w
        return np.hypot(a[:,:,0],a[:,:,1]),a[:,:,2]
    target=np.zeros_like(radius)
    r0,z0=section(seat[1])
    for row in seat[2:16]:
        r1,z1=section(row)
        t=(z-z0)/np.maximum(z1-z0,.0001)
        target=np.where((t>=0.)&(t<=1.),r0+(r1-r0)*t,target)
        r0,z0=r1,z1
    r,zbase=section(cord)
    d=2.24**2-(z-zbase)**2
    target=np.maximum(target,np.where(d>0.,r+np.sqrt(np.maximum(d,0.)),0.))
    ease=np.logaddexp(0.,(target-np.hypot(radius,extra)-.083)*2.)*.5
    return radius+ease*np.hypot(radius,extra)/radius


def cradle(cloth,welt,seat,cord):
    # Extend the upholstered return in the tangent plane rather than collapsing
    # all longitudinal sections into one pole at each end.
    end=np.linspace(.045,pi/2,25,endpoint=False)
    mid=np.linspace(-A,A,PADS*36+1)
    theta=np.r_[np.full_like(end,-A),mid,np.full_like(end,A)][:,None]
    scale=np.r_[np.sin(end),np.ones(len(mid)),np.sin(end[::-1])][:,None]
    extra=np.r_[-np.cos(end),np.zeros(len(mid)),np.cos(end[::-1])][:,None]*67.
    center=1.-np.abs(theta/A)
    cap=551.+217.*np.sin(.5*pi*center)**1.68
    base=244.
    q=np.arange(176)[None,:]*(2*pi/176.)
    u=.55*np.cos(q)+.45*np.tanh(5.*np.cos(q))/np.tanh(5.)
    v=.23*np.sin(q)+.77*np.tanh(2.2*np.sin(q))/np.tanh(2.2)
    t=.5+.5*v
    z=base+t*(cap-base)-v*(1.-scale)*55.
    s=(theta/A+1)*.5*PADS
    # Pull toward stitch lines on the inside and lose the channels below the seat.
    phase=pi*(s+.012*np.sin(2.8*s+v*5.1)*np.sin(pi*t))
    pinch=np.exp(-(np.sin(phase)/.205)**2)
    fade=np.clip(center*PADS*1.4,0.,1.)
    front=(1.-np.tanh(3.6*u))*.5
    active=np.clip((z-328.)/76.,0.,1.)*fade
    fullness=(.58-.42*np.cos(2*phase))
    relief=(8.3*fullness-12.1*pinch)*front*active
    z+=(4.7*fullness-6.4*pinch)*active*np.exp(-((q-pi/2)/.52)**2)
    tuck=np.sin(42.*theta+v*11.)*np.exp(-((z-420.-19.*np.sin(theta*13))/36.)**2)
    radius=R+(72.4+3.*v+1.3*np.sin(theta*6.7)*v)*scale*u
    radius+=np.maximum(0.,v)**2*13.1*center+scale*(-relief+1.78*tuck*front)
    radius=press(radius,z,theta,extra,seat,cord)
    sn,cs=np.sin(theta),np.cos(theta)
    xyz=np.stack((radius*sn+extra*cs,radius*cs-extra*sn,z),axis=2)
    ob=sweep("Channel shell",.001*xyz,cloth)
    m,n=xyz.shape[:2]
    dist=np.linalg.norm(np.roll(xyz,-1,axis=1)-xyz,axis=2)
    cross=np.c_[np.zeros(m),np.cumsum(dist,axis=1)]
    cross-=cross[:,n//4,None]
    line=arc(xyz[:,n//4])
    atlas=np.stack((np.broadcast_to(line[:,None],cross.shape),cross),axis=2)/TILE
    cells=np.stack((atlas[:-1,:-1],atlas[:-1,1:],atlas[1:,1:],atlas[1:,:-1]),axis=2)
    uv=np.empty((len(ob.data.loops),2),np.float32)
    uv[:cells.size//2]=cells.reshape(-1,2)
    for i,k in enumerate((0,-1)):
        a=xyz[k]
        coords=np.stack((a[:,0]*sn[k]+a[:,1]*cs[k],a[:,2]),axis=1)
        tri=np.stack((np.broadcast_to(coords.mean(axis=0),coords.shape),coords,
                      np.roll(coords,-1,axis=0)),axis=1)
        start=cells.size//2+i*3*n
        uv[start:start+3*n]=tri[:,::1 if i else -1].reshape(-1,2)/TILE
    ob.data.uv_layers.active.data.foreach_set("uv",uv.ravel())
    # Follow the front returns down to the plinth, continuing along the underside.
    # Keep an uninterrupted contour rather than clipping a cord at each arm.
    out=unit(np.cross(np.roll(xyz,-1,axis=1)-np.roll(xyz,1,axis=1),np.gradient(xyz,axis=0)))
    def trace(grid):
        end=np.arange(33,-34,-1)
        return np.vstack((grid[:,34],grid[-1,end],grid[::-1,-34],grid[0,end[::-1]]))
    normal=trace(out)
    path=trace(xyz)+.31*normal
    # Round the piping across the two front returns, preserving tangency to the arm.
    for j in (0,m-1,len(path)//2,len(path)//2+m-1):
        idx=(np.arange(-3,4)+j)%len(path)
        s=np.linspace(0.,1.,len(idx))[:,None]
        w=np.hstack(((1-s)**2,2*s*(1-s),s**2))
        elbow=path[idx[::3]].copy()
        elbow[1]+=.44*normal[j]
        path[idx]=w@elbow
        normal[idx]=unit(w@normal[idx[::3]])
    closed_cord("Crown cord",path,normal,1.84,welt)


def cushion(cloth,welt):
    n=432
    t=np.arange(n)*2*pi/n
    x,y=np.cos(t),np.sin(t)
    cut=1.-.005*y+.357*np.maximum(-y,0.)**5
    def row(r,z):
        a=(1.+.005*np.cos(t*7.+.2))*(r*cut)
        ripple=1.55*np.sin(14*t+r*.074)+.62*np.cos(36*t-.13*r)+.34*np.cos(81*t+.097*r)
        relax=np.exp(-((r-263.)/26.)**2)*np.clip((z-355.)/39.,0.,1.)
        edge=a+.53*ripple*relax
        height=z-4.*y*r/286.+ripple*relax
        return .001*np.stack((edge*x,edge*y,height),axis=1)
    border=[(157.,265.),(227.,265.),(253.,268.),(263.,272.),(270.,281.),
            (274.,291.),(276.,304.),(276.3,317.),(276.3,335.),(275.5,350.),
            (274.,365.),(270.,375.),(265.,383.),(257.,390.)]
    plate=[row(r,z) for r,z in border]
    for r in np.linspace(254.,4.,96):
        plate.append(row(r,419.6-28.25*(r/255.)**3.14))
    skin("Crowned seat",plate,cloth,top_start=8,unfold_to=16,side_tile=TILE*.001)
    path=1000.*plate[12]
    face=unit(np.cross(np.roll(path,-1,axis=0)-np.roll(path,1,axis=0),plate[13]-plate[11]))
    closed_cord("Seat border",path+.87*face,face,2.24,welt)
    return np.stack(plate)*1000.,path+.87*face


def closed_cord(name,path,face,r,mat):
    n=len(path)//2
    for start in (0,n):
        ids=np.arange(start,start+n+1)%(2*n)
        edge=edging(name,path[ids],face[ids],r,mat)
        # Use physical UV pitch on the rolled fabric cover rather than one tile per ring.
        layer=edge.data.uv_layers.active.data
        uv=np.empty(len(layer)*2,np.float32)
        layer.foreach_get("uv",uv)
        uv[0::2]*=2*pi*r/(TILE*.42)
        uv[1::2]=np.interp(uv[1::2],np.arange(n+1),arc(path[ids]))/(TILE*.42)
        layer.foreach_set("uv",uv)

def pedestal(cloth,welt):
    bronze=metal("Brown bronze",(.297,.187,.078),.393)
    pad=plain("Recessed foot",(.019,.017,.016),.69)
    turn("Floor glide",[(261.,0.),(273.,0.),(277.,1.),(277.,8.),(274.,9.2),(261.,9.2)],
         pad,hollow=True,count=208)
    turn("Swivel plinth",[(241.,8.),(319.,8.),(326.,9.7),(329.,12.3),
         (329.,45.),(326.,48.),(315.,50.),(132.,50.)],bronze,count=224)
    turn("Separator",[(102.,48.),(264.,48.),(269.,56.),(268.,62.),(161.,63.)],pad,count=224)
    t=np.arange(480)*2*pi/480
    def row(r,z):
        ripple=.64*np.cos(t*32.+.05*z)+.42*np.sin(t*41.+.02*z)
        return .001*np.stack(((r+ripple)*np.cos(t),(r+ripple)*np.sin(t),
                              z+.36*np.sin(t*18.)),axis=1)
    skirt=[row(r,z) for r,z in ((254.,59.),(322.,59.),(359.,63.),(377.,70.),
           (389.,81.),(394.,97.),(397.,124.),(398.,155.),(399.,193.),(399.,225.),
           (397.5,242.),(393.,254.),(386.,261.),(376.,266.),(353.,269.),
           (226.,269.),(122.,269.))]
    skin("Barrel seat base",skirt,cloth,top_start=10,unfold_to=14,side_tile=TILE*.001)
    path=1000.*skirt[4]
    normal=unit(np.cross(np.roll(path,-1,axis=0)-np.roll(path,1,axis=0),skirt[5]-skirt[3]))
    closed_cord("Lower cord",path+.65*normal,normal,2.43,welt)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    cloth=boucle(out)
    welt=cloth.copy()
    welt.name="Bound cord"
    shader=welt.node_tree.nodes["Principled BSDF"]
    tint=shader.inputs["Base Color"]
    welt.node_tree.links.remove(tint.links[0])
    tint.default_value=(.266,.181,.107,1.)
    shader.inputs["Normal"].links[0].from_node.inputs["Strength"].default_value=.476
    pedestal(cloth,welt)
    seat,edge=cushion(cloth,welt)
    cradle(cloth,welt,seat,edge)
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
