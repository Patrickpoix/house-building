"""Nerita B07. A rosette with six open traps and one interdigitating pair."""
import sys
from pathlib import Path
from math import pi,cos,sin
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from meridian import turn
from camera_finish import plane
from orbifolia import sweep
from corol import lamina,grid
from saddler import unit
from worsted import plain
from nectaria import phyllode,valve,potting,glaze

ASSET="Nerita-B07"
ROOT=PROJECT/"assets"/"Studio"/ASSET


def bowl(out):
    finish=glaze(out)
    base=plain("Biscuit ring",(.357,.249,.178),.754)
    turn("Foot",[(28.,0.),(33.,0.),(33.5,.54),(33.5,3.21),(32.87,3.74),(28.,3.74)],
         base,hollow=True,count=192)
    profile=[(2.,3.49),(33.,3.49),(34.,3.61),(35.1,4.22),(36.36,6.04),
          (37.,8.51),(43.,62.),(43.5,66.),(43.4,67.51),(43.14,68.3),
          (42.47,68.81),(41.28,69.1),(40.56,68.76),(39.84,68.),(39.7,67.1),
          (33.,10.7),(32.1,9.32),(30.1,8.68),(2.,8.68)]
    cup=turn("Vessel",profile,finish,count=288)
    tex=cup.data.uv_layers.active.data
    coords=np.empty((len(tex),2),np.float32)
    tex.foreach_get('uv',coords.ravel())
    v=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(profile,axis=0),axis=1))]/68.
    flank=coords[:(len(profile)-1)*288*4]
    flank[:,0]*=4.
    flank[:,1]=v[flank[:,1].astype(int)]
    tex.foreach_set("uv",coords.ravel())
    r=np.linspace(39.29,.32,131)[:,None]
    a=np.arange(432)[None,:]*2.*pi/432.
    x,y=r*np.cos(a),r*np.sin(a)
    rng=np.random.default_rng(932)
    grain=.217*np.cos(1.58*x+np.sin(y))*np.sin(1.04*y+.53*x)
    clumps=np.maximum(0.,np.sin(x*.856+y*.431)+np.cos(1.223*y-x*.107)-.412)**1.33
    lift=(rng.normal(0.,.173,x.shape)+.587*clumps+grain)*np.minimum(1.,r/4.)
    z=65.+.8*(1.-(r/39.5)**2)+lift+.147*np.cos(1.89*x+1.3*y)
    cap=np.stack((x,y,z),axis=2)
    skirt=np.array([np.column_stack((d*np.cos(a[0]),d*np.sin(a[0]),np.full(432,h)))
                    for d,h in [(3.,8.55),(29.,8.55),(31.,9.),(33.,10.9)]])
    soil=sweep("Peat",.001*np.vstack((skirt,cap)),potting(out))
    plane(soil,86.)


# Bearing, petiole reach, hinge height, leaf breadth, trap length,
# tip elevation, roll, open angle and pigment family.
LEAVES=[
    (-113.,54.,94.,12.4,30.5,2.,21.,82.,1),
    (-48.,61.,83.,12.7,25.2,4.,-21.,0.,1),
    (14.,43.,113.,10.7,28.6,29.,16.,69.,1),
    (78.,62.,86.,13.7,23.4,5.,-5.,96.,0),
    (144.,44.,99.,12.,28.1,2.,32.,76.,1),
    (195.,59.,81.,13.5,19.1,-10.,13.,94.,0),
    (109.,18.,114.,7.3,18.,49.,-17.,67.,0)]


def tube(name,spine,r,mat,n=16,tip=None,neck=0):
    t=unit(np.gradient(spine,axis=0))
    # Choose the least parallel world direction once, not at every ring.
    e=np.eye(3)[np.argmin(np.max(np.abs(t),axis=0))]
    u=unit(np.cross(t,e))
    v=np.cross(t,u)
    a=np.arange(n)*2.*pi/n
    rings=(u[:,None,:]*np.cos(a)[None,:,None]+v[:,None,:]*np.sin(a)[None,:,None])
    obj=sweep(name,.001*(spine[:,None,:]+rings*r[:,None,None]),mat)
    if tip is not None:
        mesh=obj.data
        mesh.materials.append(tip)
        selection=np.zeros(len(mesh.polygons),np.int32)
        selection[n*neck:-2*n]=1
        selection[-n:]=1
        mesh.polygons.foreach_set("material_index",selection)
    return obj


def stalk(k,f,b,n,reach,high,breadth,green):
    u,t=grid(119,43)
    width=.57+.5*breadth*np.sin(pi*u)**.716*(.88+.18*u)
    width*=1.+.027*np.sin(24.*u+1.1*k)
    if k==6:
        width*=.67+.33*np.minimum(1.,7.*u)
    channel=np.exp(-(t/.176)**2)
    x=2.+(reach-2.)*u
    y=width*t+np.sin(pi*u)*np.sin(.93*k+3.4*u)*(1.16 if k==6 else 4.35)
    z=62.4+(high-62.4)*u+(8.+2.71*sin(k*1.6))*np.sin(pi*u)
    z=z+t*t*width*.215-.29*channel+.4*t*np.sin(u*5.74+k)
    z+=np.sin(29.*u+2.*t+k)*.17*t**4
    stem=x[...,None]*f+y[...,None]*b+z[...,None]*n
    # A true heightfield offset prevents foldovers in the tapering channel.
    normal=n*min(2.1,np.hypot(1.,(high-62.4)/(reach-2.)))
    lamina("Wing %d"%k,stem,normal,(.31+.62*channel+.096*np.sin(4.*u))[...,None],green)
    return reach*f+high*n


def lobes(k,origin,d,b,n,span,angle,palette):
    # Both lobes share a raised midrib. Local transverse and surface vectors
    # have independent signs; preserve adaxial UVs on mirrored lobes.
    skin,spine,tip,base,lever=palette
    u=np.linspace(0.,1.,113)
    def ridge(t):
        return origin+(span*t)[...,None]*d+(.053*span*np.sin(t*pi))[...,None]*n
    tube("Hinge %d"%k,ridge(u),.48-.145*u,spine,24)
    u,v=grid(113,59)
    v=(v+1.)*.5
    for sign in (-1,1):
        side="R" if sign>0 else "L"
        label=str(k)+side
        width=.561+span*.382*(np.sin(u*pi)**.633)*(1.+.092*(u-.5))
        theta=(.5*angle+sign*3.8*sin(1.91*k))*pi/180.
        if angle==0.:
            y=.279+width*.254*np.sin(pi*v)
            z=width*v
        else:
            sag=width*.088*np.sin(pi*v)
            y=.244+width*v*sin(theta)-sag*cos(theta)
            z=width*v*cos(theta)+sag*sin(theta)
            z+=.097*np.sin(32.*u+sign+k)*v**3
        q=ridge(u)+sign*y[...,None]*b+z[...,None]*n
        du,dv=np.gradient(q,axis=(0,1))
        inside=sign*unit(np.cross(du,dv))
        thick=.342+.127*(1.-v)+.056*np.exp(-((v-.966)/.086)**2)
        # Offset through the average plane, not the steep terminal
        # gradient. Keep the geometric normals for the tactile hairs.
        chart_normal=np.broadcast_to(-sign*cos(theta)*b+sin(theta)*n,q.shape)
        if sign<0:
            panel(label,q[:,::-1],chart_normal[:,::-1],thick[:,::-1],skin,True)
        else:
            panel(label,q,chart_normal,thick,skin,False)
        margin(label,q,d,b,n,span,sign,angle,spine,tip)
        sensors(label,q,inside,thick,d,b,n,span,sign,angle,base,lever)


def panel(label,points,normals,thickness,skin,mirror):
    name="Lobe "+label
    lamina(name,points,normals,thickness[...,None],skin)
    me=bpy.data.objects[name].data
    uv=me.uv_layers.active.data
    xy=np.empty((len(uv),2),np.float32)
    uv.foreach_get("uv",xy.ravel())
    idx=np.empty(len(uv),np.int32)
    me.loops.foreach_get("vertex_index",idx)
    if mirror:
        xy[:,1]=1.-xy[:,1]
    xy[:,1]=.5*xy[:,1]+.5*(idx<np.prod(points.shape[:2]))
    # Cut a separate green selvage; never stretch the entire interior
    # chart into the narrow band between the stacked UV islands.
    edge=2*(points.shape[0]+points.shape[1]-2)
    side=xy[-4*edge:].reshape(edge,4,2)
    perimeter=points.reshape(-1,3)[idx[-4*edge::4]]
    length=np.r_[0.,np.cumsum(np.linalg.norm(np.roll(perimeter,-1,axis=0)-perimeter,axis=1))]/31.
    side[:,:2,0]=length[:-1,None]
    side[:,2:,0]=length[1:,None]
    side[:,:,1]=[.968,.957,.957,.968]
    uv.foreach_set("uv",xy.ravel())


def margin(label,q,d,b,n,length,sign,angle,spine,rose):
    count=17 if length>=26. else 15 if length>=21. else 13
    u=np.linspace(.032,.968,count)+sign*.24*.93/(count-1)
    target=q[:,-1]
    t=np.linspace(0.,1.,18)
    for j,x in enumerate(u):
        i=int(round(x*(len(target)-1)))
        root=target[i]
        guide=unit(q[i,-1]-q[i,-2])
        size=length*(.158+.102*sin(pi*x)+.019*sin(34.*x+sign))
        # Guard teeth on a shut trap cross the midplane in alternate gaps.
        slope=(-.48 if not angle else -.064)
        travel=unit(n+sign*b*slope+(x-.5)*d*.94)
        bend=.347*t*t if angle else -.071*t*t
        arc=(t-.031)[:,None]*travel+sign*b*bend[:,None]
        path=root+size*arc-.126*guide*(1.-t[:,None])**4
        radii=(.012+.286*(1.-t)**1.51)*(.863+.094*sin(39.*x+sign))
        radii[0]*=.64
        tube("Guard "+label+" %02d"%j,path,radii,spine,12,rose,10+j%4)


def sensors(label,q,inside,thick,d,b,n,span,sign,angle,base,lever):
    for j,(x,y) in enumerate(((.29,.633),(.50,.348),(.71,.633))):
        i=int(round((x+sign*.017)*(len(q)-1)))
        col=int(round(y*(q.shape[1]-1)))
        anchor=q[i,col]
        root=anchor+inside[i,col]*thick[0,col]*.5
        axis=unit(inside[i,col]+.127*(j-1)*d+(.184 if angle else .081)*n)
        length=(2.8 if j==1 else 3.115)*min(1.,span/27.)
        t=np.array([-.074,.032,.113,.172,.206,.251,.309,.707,length-.082,length])
        r=np.array([.161,.134,.084,.0575,.091,.086,.073,.061,.021,.009])
        tube("Sensor "+label+" %d"%j,root+t[:,None]*axis,r,base,16,lever,4)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    bowl(out)
    petiole=phyllode(out)
    # Two young, tightly curved shoots break the exposed centre.
    for i,(x,y,h,radius) in enumerate(((.18,-.71,13.4,1.44),(-.86,1.12,8.1,1.08))):
        t=np.linspace(0.,1.,33)
        spine=np.column_stack((x*(.58+1.1*t*t)+.76*np.sin(t*3.71),
                               y*(.47+t)+.86*t,63.8+h*t))
        radius=radius*(.42+.57*np.sin(pi*t)**.68-.31*t)
        tube("Heart %d"%i,spine,radius,plain("Blush %d"%i,(.274,.395,.051),.51),24)
    skins=(valve(out,0),valve(out,1))
    grass=plain("Marginal spine",(.418,.55,.087),.44)
    rose=plain("Bronze tip",(.437,.125,.061),.483)
    base=plain("Basal podium",(.534,.645,.133),.495)
    lever=plain("Rose lever",(.581,.197,.153),.413)
    for k,(azimuth,reach,height,width,span,pitch,roll,angle,wine) in enumerate(LEAVES):
        a,p,r=np.deg2rad([azimuth,pitch,roll])
        forward=np.array((cos(a),sin(a),0.))
        cross=np.array((-sin(a),cos(a),0.))
        vertical=np.array((0.,0.,1.))
        origin=stalk(k,forward,cross,vertical,reach,height,width,petiole)
        d=forward*cos(p)+vertical*sin(p)
        b=cross*cos(r)+np.cross(d,cross)*sin(r)
        lobes(k,origin,d,b,np.cross(d,b),span,angle,(skins[wine],grass,rose,base,lever))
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
