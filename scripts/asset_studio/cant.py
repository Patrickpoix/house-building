"""Bent ash frame and bow geometry for Lento. Local dimensions in millimetres."""
from math import pi,cos,sin
import numpy as np
from lute_wood import strips
from sixway import ribbon
from saddler import unit
from texture_a019_study import RESOLUTION as N
from camera_finish import material
from meridian import turn

R=1270.
AXLE=302.
TILE=397.
X=np.array((1.,0.,0.))
Y=np.array((0.,1.,0.))


def ash(out):
    rng=np.random.default_rng(167)
    d=np.arange(N,dtype=np.float32)/N
    ripple=.56*strips(rng,3,22)+.21*strips(rng,6,49)
    late=.5+.5*np.cos(2.*pi*(78.*d[:,None]+ripple))
    flecks=strips(rng,41,1094)
    pore=np.maximum(0.,strips(rng,188,1577)-.91)*(.13+.87*late**2)
    tone=1.+.048*ripple+.041*flecks-.081*late**5-.186*pore+.042*strips(rng,4,25)
    base=tone[...,None]*np.array((.713,.519,.323),np.float32)
    return material(out,"Amber ash",base,.351+.042*flecks+.089*pore,
                    .006*flecks-.058*pore-.018*late**6,TILE)


def curve(q,r,s,t,n):
    u=np.linspace(0.,1.,n+1)[:,None]
    return (1.-u)**3*q+3.*u*(1.-u)**2*r+3.*u*u*(1.-u)*s+u**3*t


def beam(name,p,axis,w,h,r,wood,phase):
    p=np.asarray(p,float)
    T=unit(np.gradient(p,axis=0))
    B=unit(np.cross(T,axis))
    A=np.cross(B,T)
    # Blend into a small end roundover rather than shearing off the end grain.
    def ring(i,trim=0.,rise=0.):
        a=np.arange(12)*pi/22.
        x,y=np.cos(a),np.sin(a)
        w0=np.broadcast_to(w,(len(p),))[i]-r
        h0=np.broadcast_to(h,(len(p),))[i]-r
        u=w0+(r-trim)*x
        v=h0+(r-trim)*y
        U=np.r_[u,-u[::-1],-u,u[::-1]]
        V=np.r_[v,v[::-1],-v,-v[::-1]]
        return p[i]+T[i]*rise+U[:,None]*A[i]+V[:,None]*B[i]
    rings=[ring(0,3.,-3.),ring(0,1.3,-2.6),ring(0,.35,-1.53)]
    rings.extend(ring(i) for i in range(len(p)))
    rings.extend([ring(-1,.35,1.53),ring(-1,1.3,2.6),ring(-1,3.,3.)])
    ob=ribbon(name,np.array(rings),wood,TILE,phase)
    me=ob.data
    uv=me.uv_layers.active.data
    for f in me.polygons[-96:]:
        idx=0 if f.index<len(me.polygons)-48 else -1
        for i in f.loop_indices:
            q=np.array(me.vertices[me.loops[i].vertex_index].co)*1000.-p[idx]
            uv[i].uv=(np.dot(q,A[idx])/TILE+.18,np.dot(q,B[idx])/TILE+.58)
    return ob


def undercarriage(wood,bronze):
    a=np.r_[np.linspace(-.375,0.,82)[:-1],np.linspace(0.,.457,102)]
    y,z=(R-18.)*np.sin(a),R-(R-18.)*np.cos(a)
    fore=np.vstack((curve((-253.,49.),(-247.,171.),(-238.,368.),(-242.,482.),52),
                    curve((-242.,482.),(-245.,562.),(-240.,613.),(-152.,622.),33)[1:],
                    curve((-152.,622.),(-41.,633.),(142.,594.),(251.,610.),57)[1:]))
    rear=np.vstack((curve((325.,68.),(293.,166.),(153.,216.),(194.,397.),49),
                    curve((194.,397.),(237.,587.),(303.,743.),(365.,924.),73)[1:]))
    for i,side in enumerate((-1,1)):
        x=side*AXLE
        def pos(cur):
            return np.c_[np.full(len(cur),x),cur]
        beam("Bow",pos(np.c_[y,z]),X,23.,18.,8.9,wood,.41+1.27*i)
        through=np.linspace(0.,1.,len(fore))
        palm=1./(1.+np.exp(-(through-.59)*31.))
        beam("Handrail",pos(fore),X,20.+13.*palm,22.-5.*palm,11.,wood,.74+.37*i)
        beam("Back post",pos(rear),X,21.,22.,10.,wood,.23+.85*i)
        yz=np.array([[y,340.-.073*(y+29.)] for y in np.linspace(-242.,186.,34)])
        beam("Seat bearer",pos(yz),X,18.,24.,6.,wood,.31+.35*i)
        for y0,z0,a0 in ((-239.,358.,20.),(183.,325.,21.),(249.,607.,33.),(350.,883.,21.)):
            turn("Bolt",[(7.5,18.),(7.5,20.9),(6.8,21.7),(5.4,21.7),
                 (5.,21.36),(4.7,21.69),(4.1,21.81)],bronze,
                 origin=(x+side*(a0-21.),y0,z0),axis=(side,0.,0.),count=56)
    for y0 in (-238.,-29.,160.):
        p=np.array([[x,y0,340.-.073*(y0+29.)] for x in np.linspace(-290.,290.,42)])
        beam("Deck rail",p,Y,24.,20.,7.,wood,.41+.0017*y0)
    for z0,y0 in ((494.,230.),(698.,292.),(882.,353.)):
        p=np.array([[x,y0+45.*(1.-(x/302.)**2),z0] for x in np.linspace(-292.,292.,64)])
        beam("Back bow",p,Y,19.,23.,8.,wood,(z0/329.)%1.)
