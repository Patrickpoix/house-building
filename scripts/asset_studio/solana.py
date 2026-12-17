"""Solana W02. A helically lapped shell with a pinched crown and spring brim."""
from math import pi
from pathlib import Path
import sys
import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from saddler import unit,edging
from camera_finish import plane
from meridian import turn
from worsted import plain
from plaiting import REPEAT,RIBBON,straw,ribbon

ASSET="Solana-W02"
ROOT=PROJECT/"assets"/"Studio"/ASSET
TURNS=35
SIDES=416
ASPECT=(.936,1.064)
PROFILE=np.array([(6.,108.),(18.,109.),(39.,117.),(56.,122.),(67.,123.7),
                  (73.,123.1),(79.,119.),(83.,112.),(85.75,102.),
                  (89.6,67.),(92.9,37.),(94.,27.),(95.1,23.7),
                  (97.88,21.8),(103.6,21.44),(119.,21.8),(144.,17.5),
                  (163.,13.3),(176.,12.3),(184.,13.1)])
ARC=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(PROFILE,axis=0),axis=1))]
PITCH=ARC[-1]/TURNS
SLOPE=np.gradient(PROFILE,ARC,axis=0)


def section(x):
    # Piecewise cubic interpolation through the blocking profile.
    i=np.clip(np.searchsorted(ARC,x)-1,0,len(ARC)-2)
    w=ARC[i+1]-ARC[i]
    u=((x-ARC[i])/w)[...,None]
    ease=u*u*(3.-2.*u)
    p=PROFILE[i]*(1.-ease)+PROFILE[i+1]*ease
    p+=u*(u-1.)*w[...,None]*((u-1.)*SLOPE[i]+u*SLOPE[i+1])
    return p[...,0],p[...,1]


def block(t,q):
    a=2.*pi*t
    r,z=section(q*PITCH)
    # Narrow the sides of the crown above the ribbon, stronger near the nose.
    pinch=np.exp(-((np.abs(np.cos(a))-.57)/.213)**2)
    mask=np.clip((z-65.)/31.,0.,1.)**2*np.exp(-((r-85.)/16.)**2)
    r=r-12.48*pinch*mask*np.maximum(0.,-np.sin(a))
    x=r*np.cos(a)*ASPECT[0]
    y=r*np.sin(a)*ASPECT[1]
    z=z-9.32*np.exp(-((x+2.3)/19.)**2)*np.sin(np.clip((r-6.)/75.,0.,1.)*pi)**2*np.clip((z-91.)/15.,0.,1.)
    edge=np.clip((r-100.)/84.,0.,1.)
    z+=edge**1.74*(3.47*np.cos(2.*a+.4)+9.74*np.sin(3.*a+1.27)+1.7*np.sin(a-.35))
    return np.stack((x,y,z),axis=-1)


def offset(t,q):
    return unit(np.cross(block(t,q+.0001)-block(t,q-.0001),
                         block(t+.00001,q)-block(t-.00001,q)))


def shell(mat):
    # The transverse parameter is clamped only at the first and last lap.
    # A shared index maps the top of each course to the bottom one turn later.
    m=SIDES
    span=m*(TURNS+1)
    v=np.array([0.,.034,.067,.105,.16,.245,.38,.57,.75,.89,.945,.979,1.])
    relief=np.array([-.134,-.022,.189,.248,.211,.112,.022,.008,.012,.047,.026,-.061,-.134])
    n=len(v)-1
    t=np.arange(-m,TURNS*m+1)[:,None]/m
    lo=np.maximum(t,0.)
    hi=np.minimum(t+1.,float(TURNS))
    q=lo+(hi-lo)*v
    coords=block(t,q)
    normal=offset(t,q)
    # Keep the cut ends flat where each compressed lap vanishes.
    amount=np.minimum(1.,(hi-lo)*4.)*np.minimum(1.,np.minimum(q,TURNS-q)*2.)
    height=.739+relief*amount
    h=height[...,None]*normal
    path=block(t[:,0],(.5*(lo+hi))[:,0])
    run=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    print("COURSE",round(run[-1],3),"mm",round(PITCH,4),"mm pitch",flush=True)
    count=(span-1)*n+m
    ids=np.empty(q.shape,np.int32)
    ids[1:-1,:-1]=np.arange((span-1)*n).reshape(span-1,n)
    ids[1:span-m,-1]=ids[m+1:span,0]
    ids[span-m:span,-1]=np.arange(count-m,count)
    ids[0,:]=ids[m,0]
    ids[-1,:]=ids[span-m,-1]
    verts=np.empty((2*count,3))
    verts[ids]=coords+h
    verts[ids+count]=coords-h
    xy=np.stack(np.broadcast_arrays(run[:,None]/REPEAT,.326+(q-lo)*PITCH/REPEAT),axis=-1)
    cells=np.arange(ids.size).reshape(ids.shape)
    quads=np.stack((cells[:-1,:-1],cells[:-1,1:],cells[1:,1:],cells[1:,:-1]),axis=-1)
    tri=np.vstack((quads[1:,:,[0,1,2]].reshape(-1,3),quads[:-1,:,[0,2,3]].reshape(-1,3)))
    front=ids.ravel()[tri]
    back=front[:,::-1]+count
    uv=xy.reshape(-1,2)[tri]
    rim=np.r_[ids[:m,0],ids[-m-1:-1,-1]]
    src=np.r_[rim[:m],rim[m:][::-1]].reshape(2,m)
    dst=np.roll(src,-1,axis=1)
    wall=np.stack((src,dst,dst+count,src+count),axis=-1).reshape(-1,4)
    edge=verts[src]
    steps=np.linalg.norm(np.roll(edge,-1,axis=1)-edge,axis=2)
    arc=np.column_stack((np.zeros(2),np.cumsum(steps,axis=1)))/REPEAT
    seam=np.empty((2,m,4,2))
    seam[:,:,:2,0]=arc[:,:-1,None]
    seam[:,:,1:3,0]=arc[:,1:,None]
    seam[:,:,3,0]=arc[:,:-1]
    seam[:,:,:,1]=[.22,.22,.19,.19]
    faces=np.vstack((front,back)).tolist()+wall.tolist()
    chart=np.vstack((uv.reshape(-1,2),uv[:,::-1].reshape(-1,2),seam.reshape(-1,2)))
    surface("Lapped spiral",(.001*verts).tolist(),faces,chart,mat)

    # A continuous lockstitch top thread. Sample by physical distance instead
    # of angular increment to keep the stitch pitch even around the crown.
    tc=np.linspace(0.,TURNS-1.,4*(TURNS-1)*m+1)
    center=block(tc,tc+.191)
    line=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(center,axis=0),axis=1))]
    length=np.arange(.24,line[-1]-4.,3.78)
    stitch=np.array([0.,.051,.134,.258,.51,.78,.918,.973])
    lift=np.array([.424,.753,.971,1.032,1.062,1.032,.955,.717])
    s=(length[:,None]+3.78*stitch).ravel()
    t=np.interp(s,line,tc)
    q=t+.191
    normal=offset(t,q)
    path=block(t,q)+normal*np.tile(lift,(len(s)//len(lift),1)).reshape(-1,1)
    thread=plain("Spun flax",(.477,.317,.137),.596)
    edging("Top stitch",path,normal,.104,thread,8)


def loop(name,rings,xy,mat):
    # Rows along the loop; columns around the binding cross section.
    # Parameter angle is not length, particularly on the flattened keeper.
    steps=np.linalg.norm(np.roll(rings,-1,axis=0)-rings,axis=2).mean(axis=1)
    s=np.r_[0.,np.cumsum(steps)]
    repeats=max(1,round(65.*s[-1]/RIBBON))
    xy[:,:,0]=s[:,None]/s[-1]*(repeats/65.)
    m,n=rings.shape[:2]
    i=np.arange(m*n).reshape(m,n)
    j=np.roll(i,-1,axis=1)
    faces=np.stack((i,j,np.roll(j,-1,axis=0),np.roll(i,-1,axis=0)),axis=2)
    charts=np.stack((xy[:-1,:-1],xy[:-1,1:],xy[1:,1:],xy[1:,:-1]),axis=2)
    return surface(name,(.001*rings).reshape(-1,3).tolist(),faces.reshape(-1,4).tolist(),
                   charts.reshape(-1,2),mat)


def bind(mat):
    # Oval folded tape covering the outermost cut.
    t=np.arange(800)/800.
    q=np.full_like(t,TURNS-.093)
    outer=offset(t,q)
    path=block(t,q)
    across=unit(block(t,q+.01)-block(t,q-.01))
    angle=np.arange(20)[None,:,None]*pi/10.
    ring=path[:,None,:]+1.52*across[:,None,:]*np.cos(angle)+1.21*outer[:,None,:]*np.sin(angle)
    xy=np.stack(np.broadcast_arrays(np.linspace(0.,32.,801)[:,None],
                                     np.linspace(.1,.36,21)[None,:]),axis=-1)
    loop("Ink edge",ring[:,::-1],xy[:,::-1],mat)


def collar(deg,z,clearance):
    r=94.-.11*(z-27.)+clearance
    x=ASPECT[0]*r*np.cos(deg)
    y=ASPECT[1]*r*np.sin(deg)
    return np.stack(np.broadcast_arrays(x,y,z),axis=-1)


def sash(name,z,space,mat,turns):
    a=np.linspace(0.,2.*pi,512,endpoint=False)[:,None]
    q=np.array([-1.,-.998,-.992,-.98,-.937,-.84,-.62,-.36,0.,.36,.62,.84,.937,.98,.992,.998,1.])
    edge=np.sqrt(np.minimum(1.,1.-q*q)*np.minimum(42.,1./np.maximum(.001,1.-q*q)))
    line=np.r_[q,q[-2:0:-1]][None,:]
    rise=np.r_[edge,-edge[-2:0:-1]][None,:]
    wobble=.091*np.sin(8.*a+line)+.043*np.sin(19.*a-3.*line)
    ring=collar(a,z[0]+line*z[1],space+.382*rise+wobble)
    uv=np.stack(np.broadcast_arrays(np.linspace(0.,turns,513)[:,None],
                                     .5+np.r_[line[0],-1.][None,:]*z[1]/RIBBON),axis=-1)
    return loop(name,ring[:,::-1],uv[:,::-1],mat)

def bow(mat):
    a=np.arange(280)[:,None]*pi/140.
    w=np.linspace(-1.,1.,29)
    c=np.r_[w,w[::-1]][None,:]
    d=np.r_[np.ones(len(w)),-np.ones(len(w))][None,:]
    center=-.667
    for k,(span,cant) in enumerate(((-52.,-1.89),(47.,2.76))):
        # Keep the two folded wings open at their outer edges.
        u=span*.519+abs(span)*.48*np.sin(a)
        scale=np.clip(u/span,0.,1.)
        height=8.41+6.83*scale**.76
        z=46.2+height*c+cant*scale+.653*np.cos(2.61*scale+1.92*c)
        pleat=(1.-scale)**2*np.sin(6.34*c+.439)
        bulge=(1.86+3.35*scale)*np.cos(a)
        delta=.278*d
        radial=3.81+3.34*scale+1.067*pleat+(bulge+delta*np.cos(a))
        angular=center+(u+delta*np.sin(a))/92.
        rings=collar(angular,z,radial)
        xy=np.stack(np.broadcast_arrays(np.linspace(0.,3.,281)[:,None],
                                         .5+.418*np.r_[c[0],-1.][None,:]),axis=-1)
        loop("Gather %d"%k,rings[:,::-1],xy[:,::-1],mat)
    # Vertical wrap around both wing roots.
    s=np.arange(144)[:,None]*pi/72.
    x=np.sign(np.cos(s))*np.abs(np.cos(s))**.392
    y=np.sign(np.sin(s))*np.abs(np.sin(s))**.392
    z=46.1+(10.8+.43*d)*y+.173*np.sin(pi*c)
    r=4.117+(2.53+.276*d)*x+.061*c*c
    rings=collar(center+c*.073,z,r)
    xy=np.stack(np.broadcast_arrays(np.linspace(0.,1.5,145)[:,None],
                                     .5+.184*np.r_[c[0],-1.][None,:]),axis=-1)
    loop("Keeper",rings,xy,mat)


def seat():
    # Fit a common plane to the three natural lows of the folded edge.
    # Rotate the entire asset as a rigid unit, without flattening the brim.
    from mathutils import Vector,Matrix
    me=bpy.data.objects["Ink edge"].data
    p=np.array([tuple(v.co) for v in me.vertices])
    slope=np.zeros(2)
    for _ in range(9):
        z=(p[:,2]+p[:,:2]@slope).reshape(-1,20)
        e=z.min(axis=1)
        i=np.where((e<np.roll(e,1))&(e<np.roll(e,-1)))[0]
        if len(i)!=3:
            raise ValueError("Three rim lows needed")
        pts=p[i*20+np.argmin(z[i],axis=1)]
        a,b,c=np.linalg.solve(np.column_stack((pts[:,:2],np.ones(3))),-pts[:,2])
        slope=np.array((a,b))
    force=np.linalg.solve(np.vstack((pts[:,:2].T,np.ones(3))),(0.,0.,1.))
    if min(force)<=0.:
        raise ValueError("Crown axis outside support")
    normal=Vector((a,b,1.))
    rot=normal.rotation_difference(Vector((0.,0.,1.))).to_matrix().to_4x4()
    matrix=Matrix.Translation((0.,0.,c/normal.length))@rot
    for ob in bpy.context.scene.objects:
        ob.data.transform(matrix)
    print("CONTACT",pts*1000.,force,flush=True)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    grass=straw(out)
    ink=ribbon(out)
    shell(grass)
    bind(ink)
    sash("Grosgrain",(46.2,15.1),1.137,ink,16.)
    sash("Sweatband",(40.3,12.),-1.033,ink,16.)
    bow(ink)
    top=turn("Button",[(5.93,106.96),(6.32,107.22),(6.27,108.79),
                        (5.98,109.13),(4.91,109.22),(2.71,109.34)],grass,count=104)
    plane(top,REPEAT)
    seat()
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
