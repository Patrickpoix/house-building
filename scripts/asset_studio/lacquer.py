"""Fictional label and continuous radial phase for a twelve-inch vinyl pressing."""
from math import pi
import numpy as np
from instrument_face import Print,FIELD
from keyfield import inscribe
from camera_finish import material,plane
from meridian import turn
from worsted import plain
from hide import lattice
from texture_a019_study import RESOLUTION as N

LABEL=102.
# Radii in mm and the number of turns in each zone. Multiple vinyl bands
# use a different pitch; the lead-in has three turns over 4.75 mm.
ZONES=np.array([51.,53.4,61.,78.3,79.47,101.,102.14,124.2,125.23,146.05,150.8])
TURNS=np.array([0.,1.,1.,133.,1.,158.,1.,171.,1.,154.,3.])
PHASE=np.cumsum(TURNS)


def sleeve(out):
    plate=Print()
    inscribe(plate,"PERIHELION",0.,12.3,3.12)
    inscribe(plate,"AMBIENT",0.,8.54,1.13,True)
    for j,(a,b) in enumerate((("01","MOONRISE"),("02","STONE"),("03","TIDELINE"),("04","MERCURY"))):
        y=-7.-2.28*j
        inscribe(plate,a,-4.87,y,1.12,True)
        inscribe(plate,b,-2.+.431*(len(b)-1),y,1.06)
    inscribe(plate,"A",-17.,0.,3.58)
    inscribe(plate,"33",17.,.98,1.87)
    inscribe(plate,"RPM",17.,-1.26,.94)
    inscribe(plate,"P-061",0.,-18.4,1.05)
    rng=np.random.default_rng(221)
    axis=(np.arange(N,dtype=np.float32)+.5)*FIELD/N-FIELD*.5
    x,y=axis[None,:],axis[:,None]
    radius=np.hypot(x,y)
    ring=np.minimum.reduce([abs(radius-r) for r in (20.87,21.18,23.44)])
    # Four orbital traces in knockout, confined to the label margins.
    mask=np.zeros_like(radius)
    for k in range(4):
        t=.18+.11*k
        d=np.hypot((x*np.cos(t)+y*np.sin(t))*.45,y*np.cos(t)-x*np.sin(t))
        mask+=np.clip((.086-abs(d-5.2-.421*k))*N/FIELD,0.,1.)
    fine=lattice(rng,1367)
    paper=np.where((radius>8.)&(radius<19.)&(abs(x)>10.)&(abs(y)>2.9),mask,0.)
    accent=np.maximum(plate.accent,np.maximum(paper,(ring<.067)))
    stripe=(y<(-16.71+.25*x))&(radius<20.68)
    base=np.where(stripe[...,None],np.array([.253,.076,.04]),np.array([.842,.365,.097]))
    base*=(1.+.036*fine+.022*lattice(rng,12))[...,None]
    ink=np.array([.023,.036,.042])
    ivory=np.array([.944,.842,.631])
    base=base*(1.-accent[...,None])+ivory*accent[...,None]
    base=base*(1.-plate.ink[...,None])+np.where(stripe[...,None],ivory,ink)*plate.ink[...,None]
    return material(out,"Perihelion A",base,.67+.043*fine,.003*fine-.012*plate.ink,LABEL)


def cutting(out):
    # 64 identical rows make the one-turn phase offset at the UV seam exact.
    p=(np.arange(N,dtype=np.float32)+.5)/N
    u=p[None,:]*2.*pi
    v=(p[:,None]*64.+.5)%1.-.5
    width=.195+.004*np.sin(3.*u)+.003*np.cos(9.*u)
    scoop=np.clip(width-abs(v),0.,1.)
    height=-.058*scoop
    polish=np.clip(scoop*19.,0.,1.)
    tone=(1.+.014*np.cos(7.*u)+.31*polish)
    rgb=np.array([.011,.014,.019],np.float32)*tone[...,None]
    rough=.226+.059*polish+.006*np.sin(5.*u)
    mat=material(out,"Spiral lacquer",rgb,rough,height,64.*.133)
    mat.node_tree.nodes["Principled BSDF"].inputs["Anisotropic"].default_value=.608
    return mat


def phase(r):
    return np.interp(r,ZONES,PHASE)


def pressing(out,top,tip):
    dark=plain("Vinyl body",(.013,.014,.018),.27)
    groove=cutting(out)
    section=[(3.632,top-1.9),(148.6,top-1.9),(150.46,top-1.88),(150.75,top-1.72),
             (150.8,top-1.45),(150.8,top-.21),(150.68,top-.051)]
    start=len(section)
    section.extend([(r,top) for r in [150.51,*ZONES[-2:0:-1],51.]])
    end=len(section)-1
    section+=[(50.,top-.093),(3.632,top-.093)]
    count=1280
    disc=turn("Perihelion",section,dark,hollow=True,count=count)
    mesh=disc.data
    mesh.materials.append(groove)
    mat=np.zeros(len(mesh.polygons),np.int32)
    mat[start*count:end*count]=1
    mesh.polygons.foreach_set("material_index",mat)
    offset=phase(np.hypot(*tip))+np.arctan2(tip[1],tip[0])/(2.*pi)
    # Increasing polar angle follows the spiral towards the centre. Clock
    # radial phase so the nominal tip is over a groove, not a ridge.
    angle=np.arange(count+1)/count
    r=np.array([v[0] for v in section[start:end+1]])
    along=(phase(r[:,None])-offset+angle[None,:])/64.
    coord=np.stack((np.broadcast_to(angle,along.shape),along),axis=-1)
    cells=np.stack((coord[:-1,:-1],coord[:-1,1:],coord[1:,1:],coord[1:,:-1]),axis=2)
    data=mesh.uv_layers.active.data
    uv=np.empty((len(data),2),np.float32)
    data.foreach_get("uv",uv.ravel())
    uv[4*start*count:4*end*count]=cells.reshape(-1,2)
    data.foreach_set("uv",uv.ravel())
    label=turn("Stock label",[(3.637,top-.106),(49.88,top-.106),(49.96,top-.073),
                (49.93,top+.046),(49.83,top+.076),(3.637,top+.076)],sleeve(out),hollow=True,count=512)
    plane(label,LABEL)
