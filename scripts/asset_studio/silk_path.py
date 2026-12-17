"""Threaded needle, split foot, tension pair and bobbin path for Filare."""
import numpy as np
from math import pi
from orbifolia import sweep
from saddler import unit
from carriage import block
from meridian import turn
from casting import pierced_steel
from camera_finish import material
from hide import lattice
from worsted import plain


def line(name,points,radius,mat,n=14):
    # Parallel transport avoids rolling a silk filament when it turns
    # through successive guide eyes with unrelated axes.
    p=np.asarray(points,float)
    e=unit(np.diff(p,axis=0))
    t=unit(np.vstack((e[0],e[:-1]+e[1:],e[-1])))
    u=np.zeros_like(p)
    u[0]=unit(np.cross(t[0],np.eye(3)[np.argmin(np.abs(t[0]))]))
    for i in range(1,len(t)):
        u[i]=unit(u[i-1]-t[i]*np.dot(u[i-1],t[i]))
    v=np.cross(t,u)
    a=np.arange(n)[None,:,None]*(2.*pi/n)
    circle=u[:,None,:]*np.cos(a)+v[:,None,:]*np.sin(a)
    return sweep(name,.001*(p[:,None,:]+radius*circle),mat)


def rounded(points,amount):
    samples=[np.asarray(points[0],float)]
    t=np.linspace(0.,1.,14)[:,None]
    for a,p,b in zip(points,points[1:],points[2:]):
        p=np.asarray(p,float)
        reach=min(amount,.33*np.linalg.norm(b-p),.33*np.linalg.norm(a-p))
        left=p+reach*unit(a-p)
        right=p+reach*unit(b-p)
        samples.extend((1.-t)**2*left+2.*t*(1.-t)*p+t*t*right)
    return np.vstack([*samples,points[-1]])


def needle(steel,brass):
    def fitting(name,profile,mat):
        return turn(name,profile,mat,origin=(-120.,-5.,0.),count=56)
    fitting("Bar sleeve",[(4.66,91.2),(5.36,92.),(5.52,99.)],brass)
    fitting("Needle bar",[(3.16,75.4),(3.16,96.)],steel)
    fitting("Chuck",[(4.17,71.),(4.68,71.44),(4.68,78.92),(4.1,79.34)],steel)
    turn("Clamp",[(1.32,3.7),(1.32,6.6),(2.75,6.81,.218),(2.71,9.,.22),
                  (2.28,9.41)],brass,axis=(1,0,0),origin=(-120.,-5.,74.4),knurl=26)
    pierced_steel(steel)
    turn("Pressure spring cover",[(5.4,90.),(5.47,97.)],brass,origin=(-120.,9.,0.))
    turn("Presser bar",[(2.82,52.),(2.82,94.)],steel,origin=(-120.,9.,0.))
    block("Heel",(-120.,7.48,46.86),12.43,7.16,9.44,steel,.93)
    for s in (-1.,1.):
        x=-120.+4.83*s
        block("Foot", (x,-2.9,46.98),3.11,14.39,2.68,steel,.541)
        t=np.linspace(0.,1.,23)
        p=np.stack([np.full_like(t,x),-9.4-7.14*t,48.35+3.18*t*t],axis=-1)
        line("Upturned toe",p,1.333,steel,24)


def three_ply(out):
    rng=np.random.default_rng(4207)
    q=np.arange(2048,dtype=np.float32)/2048.
    a=2.*pi*(q[None,:]-q[:,None])
    phase=3.*a+.087*lattice(rng,17)
    plies=(.5-.5*np.cos(phase))**3.62
    tracks=np.sin(31.*a+.326*np.sin(phase)+.023*lattice(rng,179))
    haze=lattice(rng,164)
    sheen=1.-.255*plies+.039*tracks+.033*haze
    h=-.0145*plies+.00087*tracks+.00016*haze
    silk=np.array([.874,.439,.119],np.float32)*sheen[...,None]
    return material(out,"Amber silk",silk,.448+.084*plies+.04*haze,h,1.08)


def spun(name,path,r,mat,n):
    obj=line(name,path,r,mat,n)
    arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    tex=obj.data.uv_layers.active.data
    coords=np.empty((len(tex),2),np.float32)
    tex.foreach_get("uv",coords.ravel())
    wall=coords[:-6*n]
    wall[:,1]=arc[wall[:,1].astype(np.int32)]/1.27
    tex.foreach_set("uv",coords.ravel())


def reel(out,steel,brass):
    felt=plain("Thread seat",(.218,.072,.033),.78)
    ivory=plain("Boxwood",(.468,.254,.123),.419)
    yarn=plain("Core",(.583,.125,.018),.528)
    yarn.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value=.112
    def ring(name,p,mat):
        turn(name,p,mat,origin=(67.,0.,0.),count=112)
    ring("Spool socket",[(9.8,196.),(9.8,206.5),(8.98,207.8),(7.2,208.)],brass)
    ring("Spindle felt",[(13.9,207.75),(14.8,208.2),(14.8,210.16),(12.8,210.5)],felt)
    ring("Spool pin",[(2.2,207.9),(2.23,266.6),(1.59,267.5)],steel)
    turn("Spool",[(2.38,210.24),(16.8,210.24),(17.68,211.07),(17.6,213.62),
                  (16.91,214.27),(9.8,214.52),(9.72,253.96),(16.94,254.01),
                  (17.83,254.85),(17.83,257.29),(16.76,257.9),(2.38,257.9)],
         ivory,origin=(67.,0.,0.),hollow=True)
    section=[(9.66,214.33),(14.66,214.36),(15.5,215.26)]
    section.extend((15.45+.133*np.sin(.81*z),z) for z in np.linspace(215.37,252.81,92))
    section.extend([(15.12,253.6),(14.3,254.1),(9.64,254.1)])
    turn("Wound silk",section,yarn,hollow=True,origin=(67.,0.,0.),count=101)
    # Wind individual raised turns across the soft pack.
    u=np.linspace(0.,1.,104*86)
    z=215.39+37.19*u
    a=2.*pi*104.*u
    r=15.48+.133*np.sin(.81*z)
    filament=three_ply(out)
    spun("Lay",np.column_stack((67.+r*np.cos(a),r*np.sin(a),z)),.159,filament,8)
    return filament


def guides(brass,steel,black):
    def disk(name,profile,mat,knurl=0):
        turn(name,profile,mat,axis=(0.,-1.,0.),origin=(-108.6,0.,143.),knurl=knurl,count=88)
    disk("Tension spindle",[(4.428,16.),(4.428,46.)],brass)
    for s in (-1.,1.):
        profile=[(4.33,.338),(9.9,.338),(10.49,.65),(10.55,1.17),(9.2,1.53),(4.33,1.9)]
        profile=[(r,35.7+s*z) for r,z in profile]
        turn("Tension plate",profile if s>0 else profile[::-1],steel,hollow=True,
             axis=(0.,-1.,0.),origin=(-108.6,0.,143.),count=112)
    disk("Setting",[(6.1,39.),(6.6,40.,.373),(6.65,45.,.392),(5.9,45.45)],black,31)
    disk("Nut",[(3.6,45.5),(3.74,46.94),(3.25,47.48),(1.,47.55)],brass)


def threading(yarn,steel):
    top=np.array([[67.,-15.41,236.],[-74.,-15.54,218.],[-104.05,-35.7,186.],
                  [-104.05,-35.7,143.]])
    t=np.linspace(0.,-pi,61)
    seat=np.column_stack((-108.6+4.55*np.cos(t),np.full(len(t),-35.7),143.+4.55*np.sin(t)))
    lower=np.array([[-113.15,-35.7,143.],[-113.15,-35.7,163.],[-124.,-45.,185.5],
                    [-146.,-29.,147.25],[-145.,-9.,103.],[-135.,-5.,85.],
                    [-120.66,-5.,60.5],[-119.33,-5.,60.5]])
    # Set each guide from the incoming and outgoing rays. The thread seats
    # against the far side of the eye instead of bending freely in midair.
    def turn_at(a,p,b,name,support):
        di,do=unit(p-a),unit(b-p)
        direction=unit(di+do)
        force=unit(do-di)
        theta=np.arccos(np.clip(di@do,-1.,1.))*.5
        radius=.637
        point=p+force*(radius/np.cos(theta))
        centre=point+force*.943
        profile=[(2.24+.52*np.cos(v),.52*np.sin(v)) for v in np.linspace(0.,2.*pi,20,endpoint=False)]
        turn(name,profile,steel,axis=direction,origin=centre,hollow=True,count=72)
        arm=np.asarray(support)-centre
        end=centre+2.245*unit(arm-(arm@direction)*direction)
        line(name+" arm",[support,end],.792 if name!="Lift eye" else 1.24,steel,24)
        angles=np.linspace(-theta,theta,20)
        return point+radius*(np.sin(angles[:,None])*direction-np.cos(angles[:,None])*force)
    guides=[
        turn_at(*top[:3],"Crown eye",(-74.,-13.,184.)),
        turn_at(*top[1:],"Inlet",(-105.,-19.,186.))]
    points=[top[0:1],*guides,seat]
    for j,(name,start) in enumerate((("Exit",(-113.,-22.,163.)),("Lift eye",(-123.,-23.,184.)),
                                      ("Cheek",(-130.,-12.,148.)),("Brow",(-131.,-6.,109.)),
                                      ("Bottom eye",(-130.,-5.,97.)))):
        points.append(turn_at(*lower[j:j+3],name,start))
    tail=rounded([lower[5],lower[6],lower[7],(-110.,-5.,54.),(-107.1,-15.,47.12),
                  (-103.,-24.,45.99),(-96.,-31.,45.99),(-85.,-30.,45.99)],1.76)
    spun("Thread",np.vstack([*points,tail[1:]]),.132,yarn,20)
