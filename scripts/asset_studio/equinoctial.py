"""Equatorial band: a separate 512-pixel field for each hour."""
from math import pi
import numpy as np
from instrument_face import Print
from camera_finish import material
from hide import lattice
from lute_wood import strips
from keyfield import inscribe

RADIUS=115.
HOUR=pi/12.
WIDTH=RADIUS*HOUR
SPAN=27.6
ZOOM=.372
ROMAN=("VII","VIII","IX","X","XI","XII","I","II","III","IV","V")


def tile(j):
    return np.array([j%4-1.5,j//4-1.5])*12.5


def roman(stroke,word):
    advance={"I":3.03,"V":6.89,"X":6.86}
    offset=-.5*sum(advance[c] for c in word)
    for c in word:
        x=offset+.5*advance[c]
        if c=="I":
            stroke(x,-3.89,x,3.89,.832)
            for v in [-3.9,3.9]:
                stroke(x-1.13,v,x+1.13,v,.364)
        elif c=="V":
            stroke(x-2.62,3.89,x,-3.86,.932)
            stroke(x,-3.86,x+2.62,3.89,.46)
            for d in [-2.62,2.62]:
                stroke(x+d-.742,3.89,x+d+.742,3.89,.347)
        else:
            stroke(x-2.47,3.92,x+2.47,-3.92,.906)
            stroke(x+2.47,3.92,x-2.47,-3.92,.464)
            for y in [-3.9,3.9]:
                for d in [-2.47,2.47]:
                    stroke(x+d-.76,y,x+d+.76,y,.351)
        offset+=advance[c]


def numerals(out):
    plate=Print()
    for j,label in enumerate(ROMAN):
        origin=tile(j)
        def line(x,y,z,w,pen,red=False):
            plate.line(origin+ZOOM*np.array([x,y]),origin+ZOOM*np.array([z,w]),ZOOM*pen,red)
        roman(line,label)
        for side in [-1.,1.]:
            # Half-hour ticks straddle seams. The print continues under
            # the trim on both sides to avoid scaling the tick spacing.
            line(-15.8,side*12.45,15.8,side*12.45,.224)
            for k in range(-6,7):
                x=k*WIDTH/12.
                dist,pen=(6.2,.693) if k==0 else (4.47,.471) if abs(k)==6 else (
                    (3.26,.357) if k%3==0 else (1.84,.249))
                line(x,12.*side,x,(12.-dist)*side,pen)
            if j==5:
                for sign in [-1.,1.]:
                    line(sign*1.12,6.38*side,0.,4.95*side,.411,True)
                    line(sign*1.12,6.38*side,0.,7.81*side,.411,True)
    inscribe(plate,"SOLARIUM",-12.5,19.55,1.628)
    inscribe(plate,"30 N",-12.5,17.54,1.124)
    for sign in [-1,1]:
        plate.line((-12.5+sign*2.53,17.54),(-12.5+sign*5.15,17.54),.107,True)
    a=np.linspace(0.,2.*pi,26)
    ring=np.stack([-12.27+.136*np.cos(a),17.88+.136*np.sin(a)],axis=1)
    for p,q in zip(ring,ring[1:]):
        plate.line(p,q,.083)
    rng=np.random.default_rng(882)
    wear=lattice(rng,16)
    tooth=lattice(rng,589)
    grain=strips(rng,156,1481)
    gold=np.array([.858,.677,.393],np.float32)
    navy=np.array([.059,.102,.115],np.float32)
    garnet=np.array([.608,.107,.052],np.float32)
    mask=plate.ink
    enamel=np.maximum(mask,plate.accent)
    color=gold*(1.+.043*wear+.044*grain+.027*tooth)[...,None]
    color=color*(1.-mask[...,None])+navy*mask[...,None]
    color=color*(1.-plate.accent[...,None])+garnet*plate.accent[...,None]
    rough=.449+.053*wear+.036*tooth+.03*grain-.08*enamel
    h=.002*grain+.0019*tooth-.062*enamel
    dial=material(out,"Apparent solar time",color,rough,h,50./ZOOM)
    dial.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.558
    return dial


def rose(out):
    plate=Print()
    for j in range(72):
        angle=j*pi/36.
        dx,dy=np.sin(angle),np.cos(angle)
        def xy(x,y):
            return (x*dy+y*dx,y*dy-x*dx)
        major=j%9==0
        if major:
            r=12.93 if j%18==0 else 9.26
            for k in [-1.,1.]:
                plate.line(xy(0.,r),xy(1.96*k,3.08),.302)
                plate.line(xy(1.96*k,3.08),xy(0.,.741),.263)
            plate.line(xy(.0,.0),xy(.0,r),.346,j==0)
        plate.line(xy(0.,19.92 if major else 21.67),xy(0.,22.31),.403 if major else .219)
    for label,x,y in [('N',0.,16.49),('E',16.49,0.),('W',-16.49,0.),('S',0.,-16.49)]:
        inscribe(plate,label,x,y,4.07,label=='N')
    t=(np.arange(2048,dtype=np.float32)+.5)*50./2048.-25.
    r=np.hypot(t[None,:],t[:,None])
    lines=np.maximum(plate.ink,np.clip((.143-np.abs(r-20.83))*41.,0.,1.))
    rng=np.random.default_rng(33)
    grit=lattice(rng,542)
    body=np.array([.079,.185,.187],np.float32)
    accent=np.array([.904,.733,.427],np.float32)
    red=np.array([.812,.245,.112],np.float32)
    color=body*(1.-lines[...,None])+lines[...,None]*accent
    color=color*(1.-plate.accent[...,None])+red*plate.accent[...,None]
    return material(out,"True north",color,.379+.058*grit,.00139*grit-.041*lines,50.)


def verdigris(out):
    rng=np.random.default_rng(5926)
    mottling=lattice(rng,8)
    grain=strips(rng,83,628)
    dust=lattice(rng,472)
    islands=np.clip(.39*(.76*mottling+.53*lattice(rng,38)+.406*dust-.537),0.,1.)
    cyan=np.array([.181,.427,.362],np.float32)
    bronze=np.array([.228,.207,.119],np.float32)
    matrix=bronze*(1.+.179*mottling+.071*grain+.082*dust)[...,None]
    color=matrix*(1.-islands[...,None])+cyan*islands[...,None]
    dye=material(out,"Oxide",color,.407+.139*islands+.034*dust,.003*grain+.013*islands,129.)
    dye.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value=.701
    return dye
