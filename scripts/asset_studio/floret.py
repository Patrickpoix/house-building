"""Zephyr | pigmented cut scape, reflexed involucre and the receptacle."""
import numpy as np
from math import pi
from camera_finish import material
from hide import lattice
from lune import surface
from corol import grid,lamina
from orbifolia import sweep
from anemochory import CENTER,AXIS,frame,unit
from worsted import plain


def pigment(out):
    rng=np.random.default_rng(326)
    x=np.arange(2048,dtype=np.float32)/2048.
    t=x[:,None]
    u=x[None,:]
    grain=lattice(rng,507)
    mask=lattice(rng,26)
    stripe=np.cos(2.*pi*(u*13.+.049*mask+.14*np.sin(2.*pi*(u*3.+t))))
    olive=np.array([.412,.491,.184],np.float32)
    tint=np.array([.577,.294,.184],np.float32)
    blush=np.clip(.25+.31*lattice(rng,5)+.145*mask,0.,1.)[...,None]
    color=(olive*(1.-blush)+tint*blush)*(1.+.123*stripe+.103*grain+.077*mask)[...,None]
    stalk=material(out,"Sap",color,.527+.058*mask,.011*stripe+.0026*grain,24.)
    rim=np.abs(t-.5)
    edge=np.clip((rim-.359)*11.,0.,1.)[...,None]
    fade=np.clip((u-.46+mask*.037)*2.,0.,1.)[...,None]
    green=np.array([.24,.322,.109],np.float32)*(1.-fade)+tint*fade
    cream=np.array([.811,.753,.562],np.float32)
    veins=np.exp(-((t-.5)/.05)**2)+.34*np.cos(2.*pi*(16.*t+.073*mask))
    color=(green*(1.-edge)+cream*edge)*(1.+.167*veins+.073*mask+.08*grain)[...,None]
    bract=material(out,"Parchment margins",color,.559+.111*mask,.003*veins+.0018*grain,4.)
    fuzz=np.clip(.42*lattice(rng,231),0.,1.)
    curd=np.array([.736,.673,.446],np.float32)*(1.-.143*mask+.117*grain+.187*fuzz)[...,None]
    core=material(out,"Receptacle",curd,.763+.057*mask,.031*fuzz+.003*grain,24.)
    wash=np.array([.428,.332,.211],np.float32)
    ribs=np.cos(2.*pi*(u*13.+.039*mask))
    scales=np.clip((t-.46)*4.,0.,1.)
    color=wash*(1.+.117*mask+.158*ribs+.154*scales+.096*grain)[...,None]
    fruit=material(out,"Russet",color,.691+.067*mask,.003*ribs+.00039*grain,2.92)
    return stalk,bract,core,fruit



def stipple(out):
    # The style remnant sits inside a stippled annulus where the hairs attach.
    rng=np.random.default_rng(819264)
    t=.76*(np.arange(2048,dtype=np.float32)/2048.-.5)
    r=np.hypot(t[None,:],t[:,None])
    radial=np.arctan2(t[:,None],t[None,:])
    cloud=lattice(rng,12)
    cells=lattice(rng,66)
    grit=lattice(rng,314)
    dist=r+.0046*cloud+.0023*cells
    scar=np.clip((.096-dist)*60.,0.,1.)
    rim=np.exp(-((dist-.124)/.028)**2)
    bud=np.exp(-((dist-.053)/.019)**2)
    tooth=np.clip((dist-.185)*11.,0.,1.)*(.5+.5*np.cos(75.*radial+.66*cells))
    cream=np.array([.877,.802,.573],np.float32)
    olive=np.array([.542,.425,.248],np.float32)
    mark=cream*(1.-scar[...,None])+olive*scar[...,None]
    color=mark*(1.+.083*cloud+.094*cells+.049*grit+.174*rim+.097*tooth+.198*bud)[...,None]
    h=.00093*cells+.00015*grit+.0032*rim+.0016*tooth+.0013*bud
    return material(out,"Style remnant",color,.621+.098*cells,h,.76)


def medallion(o,rings,center,x,y):
    uv=o.data.uv_layers.active.data
    pts=np.vstack([np.asarray(rings).reshape(-1,3),rings[0].mean(0),rings[-1].mean(0)])
    xy=.5+(pts-center)@np.array([x,y]).T/.76
    idx=np.empty(len(uv),np.int32)
    o.data.loops.foreach_get("vertex_index",idx)
    uv.foreach_set("uv",xy[idx].astype(np.float32).ravel())


def chart(o,count,v):
    uv=o.data.uv_layers.active.data
    xy=np.empty((len(uv),2),np.float32)
    uv.foreach_get("uv",xy.ravel())
    wall=xy[:-count*6]
    wall[:,1]=v[wall[:,1].astype(int)]
    xy[-count*6:]=.035*xy[-count*6:]+.112
    uv.foreach_set("uv",xy.ravel())


def scape(plant):
    # Open lumen and cut annulus; the stem is a closed tube, not a disk.
    m,n=199,56
    t=np.linspace(0.,1.,m)[:,None]
    p0=np.array([0.,0.,.48])
    p1=np.array([-13.,6.,65.])
    p2=CENTER-AXIS*59.
    p3=CENTER-AXIS*3.14
    p=(1.-t)**3*p0+3.*t*(1.-t)**2*p1+3.*t*t*(1.-t)*p2+t**3*p3
    e=unit(np.gradient(p,axis=0))
    u=unit(np.cross(e,[0.,1.,0.]))
    v=np.cross(e,u)
    a=np.arange(n)*2.*pi/n
    normal=u[:,None,:]*np.cos(a[:,None])+v[:,None,:]*np.sin(a[:,None])
    r=(2.13-.665*t+.438*t**19)*(1.+.019*np.cos(8.*a+.6*t)+.057*np.cos(2.*a))
    outer=p[:,None,:]+r[...,None]*normal
    inner=p[:,None,:]+(r-.253)[...,None]*normal
    points=np.vstack([outer,inner[::-1]])
    points[:,:,2]-=outer[0,:,2].min()
    points[:,:,2]+=outer[0,:,2].min()*np.r_[t,t[::-1]]
    lengths=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=-1))]/24.
    chart=np.r_[lengths, lengths[::-1]+.011]
    faces=[]
    uv=[]
    for j in range(2*m):
        h=(j+1)%(2*m)
        for i in range(n):
            k=(i+1)%n
            faces.append((j*n+i,j*n+k,h*n+k,h*n+i))
            uv.extend([(i/n,chart[j]),((i+1)/n,chart[j]),((i+1)/n,chart[h]),(i/n,chart[h])])
    surface("Hollow scape",(.001*points.reshape(-1,3)).tolist(),faces,uv,plant)


def collar(skin):
    a,b=frame(AXIS)
    rng=np.random.default_rng(38971)
    t,u=grid(48,15)
    for k in range(28):
        inner=k%2
        phi=k*pi/14.+rng.uniform(-.026,.026)
        radial=a*np.cos(phi)+b*np.sin(phi)
        side=np.cross(AXIS,radial)
        reach=rng.uniform(8.11,9.09) if inner else rng.uniform(5.17,7.39)
        x=t*reach
        y=(1.77+.302*(1.-np.exp(-x/.72))+
           (rng.uniform(.373,.474) if inner else rng.uniform(.136,.204))*x+.014*x*x)
        z=-3.523-.37*(1-inner)-.926*x
        width=(.18+.72*(np.sin(np.pi*t)**.77))*(.65 if not inner else .81)*(1.-.763*t*t)
        theta=.114*np.sin(7.*t+k)*t*t
        lateral=width*u+.139*np.sin(5.*t+phi)*t
        lip=.078*u*u+.061*np.exp(-(u/.234)**2)+theta*u
        p=CENTER+(y+lip)[...,None]*radial+z[...,None]*AXIS+lateral[...,None]*side
        lamina("Bract",p,radial,(.088-.041*t)[...,None],skin)


def globe(core,rays,keep):
    a,b=frame(AXIS)
    rng=np.random.default_rng(84829)
    t=np.linspace(-.5*pi+.031,.5*pi-.031,96)
    angle=np.arange(156)*pi/78.
    n=a*np.cos(angle[:,None])+b*np.sin(angle[:,None])
    axes=np.cos(t[:,None,None])*n+np.sin(t[:,None,None])*AXIS
    rho=4.089+.022*np.sin(15.*angle)*np.cos(t[:,None])+.013*rng.normal(size=axes.shape[:2])
    globe=sweep("Dome",.001*(CENTER+rho[...,None]*axes),core)
    chart(globe,156,np.linspace(.21,.79,len(t)))
    scar=plain("Abscission",(.368,.273,.167),.713)
    for k,d in enumerate(rays[~keep]):
        x,y=frame(d)
        u=np.arange(26)*pi/13.
        v=np.cos(u[:,None])*x+np.sin(u[:,None])*y
        v*=rng.uniform(.856,1.023)*(.94+.033*np.sin(3.*u[:,None]+.66*k)+.014*np.cos(7.*u[:,None]))
        rings=[CENTER+d*r+v*w for r,w in [(3.95,.259),(4.127,.289),(4.172,.245),
                                            (4.193,.146),(4.133,.11),(4.105,.079)]]
        sweep("Scar",.001*np.asarray(rings),scar)
