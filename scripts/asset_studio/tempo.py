"""Small studio gravity model. Units: g, mm, seconds."""
from math import cos,pi,sqrt
import numpy as np
from instrument_face import FIELD,Print
from keyfield import inscribe
from camera_finish import material
from hide import lattice

PIVOT=68.
SHAFT=-38.
ALLOY=.00845
STEEL=.00783
ANGLE=30.
SETTING=84
G=9806.65
MARKS=(40,42,44,46,48,50,52,54,56,58,60,63,66,69,72,76,80,84,88,92,96,100,
       104,108,112,116,120,126,132,138,144,152,160,168,176,184,192,200,208)


def moments(obj,density):
    # Signed tetrahedron integrals over the actual finished faces. Additive
    # parts are a nominal approximation: tiny assembly overlaps count twice.
    me=obj.data
    me.calc_loop_triangles()
    points=np.array([tuple(obj.matrix_world@v.co) for v in me.vertices])*1000.
    points-=(0.,SHAFT,PIVOT)
    xyz=points[np.array([tuple(t.vertices) for t in me.loop_triangles])]
    masses=density*np.linalg.det(xyz)/6.
    lever=xyz[:,:,2].sum(axis=1)*.25
    plane=xyz[:,:,[0,2]]
    radii=((plane.sum(axis=1)**2).sum(axis=1)+(plane**2).sum(axis=(1,2)))/20.
    return np.array((masses.sum(),masses@lever,masses@radii))


def factor(degrees):
    # Exact amplitude factor for an undriven physical pendulum.
    a,b=1.,cos(pi*degrees/360.)
    for _ in range(6):
        a,b=.5*(a+b),sqrt(a*b)
    return a


def ticks(fixed,slider):
    lower=np.sum([moments(o,rho) for o,rho in fixed],axis=0)
    upper=np.sum([moments(o,rho) for o,rho in slider],axis=0)
    m,s,_=upper
    _,f,j=lower+upper
    depths={}
    for beat in MARKS:
        gamma=(pi*beat/(60.*factor(ANGLE)))**2/G
        # Translate only the upper weight, applying the parallel axis theorem.
        a,b,c=gamma*m,m+2.*gamma*s,gamma*j+f
        distance=-2.*c/(b+sqrt(b*b-4.*a*c))
        depths[beat]=distance
    print("BALANCE",lower,upper,flush=True)
    print("RANGE",depths[40],depths[SETTING],depths[208],flush=True)
    return depths


def rosette(out):
    # Engine-turned counterweight: crossed waves between two burnished rims.
    rng=np.random.default_rng(220)
    dust=lattice(rng,847)
    n=len(dust)
    u=(np.arange(n,dtype=np.float32)+.5)*20./n-10.
    radius=np.hypot(u[None,:],u[:,None])
    a=np.arctan2(u[:,None],u[None,:])
    line=np.zeros_like(radius)
    for sign in (-1.,1.):
        warp=(radius-5.35)*.53
        s=(radius+.332*np.sin(13.*a+sign*warp))/.381
        d=np.abs(s-np.round(s))
        line=np.maximum(line,np.clip((.164-d)*8.,0.,1.))
    field=np.clip(np.minimum(radius-3.24,7.63-radius)*16.,0.,1.)
    edge=np.exp(-((radius-7.94)/.076)**2)+np.exp(-((radius-8.36)/.033)**2)
    amplitude=.63*line*field+.13*edge
    color=np.array((.179,.232,.247))*(1.+amplitude+.037*dust)[...,None]
    color+=np.array((.564,.276,.083))*edge[...,None]
    m=material(out,"Rose engine",color,.317+.047*dust+.12*field*line,
               -.015*field*line+.006*edge+.00084*dust,20.)
    m.node_tree.nodes["Principled BSDF"].inputs['Metallic'].default_value=1.
    return m



def swing(scene):
    from mathutils import Matrix
    import bpy
    names=("Staff","Blade","Boss","Agate","Dial insert","Bob","Bob stud")
    group=[(o,o.matrix_world.copy()) for o in scene.objects
           if o.name in names or o.name.startswith(("Rider ","Slider ","Button "))]
    if len(group)!=16:
        raise ValueError("Unexpected moving group")
    offset=Matrix.Translation((0.,.001*SHAFT,.001*PIVOT))
    def pose(angle):
        turn=offset@Matrix.Rotation(angle*pi/180.,4,"Y")@offset.inverted()
        for obj,base in group:
            obj.matrix_world=turn@base
        bpy.context.view_layer.update()
    return pose


def score(out,heights,span):
    rng=np.random.default_rng(426)
    ink=Print()
    k=FIELD/span
    def line(x1,x2,y,width,red=False):
        ink.line((x1*k,y*k),(x2*k,y*k),width*k,red)
    def label(s,x,y,h,red=False):
        inscribe(ink,s,k*x,k*y,k*h,red)
    for j,bpm in enumerate(MARKS):
        major=bpm in (40,60,80,100,120,144,176,208)
        side=(-1)**j
        z=heights[bpm]
        line(-7.6,7.6,z,.16 if major else .108,major)
        line(7.6*side,8.6*side,z,.172,major)
        label(str(bpm),side*12.11,z,1.81 if bpm<=60 else 2.21,major)
    label("SOTTO",-9.2,span*.5-6.4,2.41)
    label("I 03",9.2,span*.5-6.4,2.31,True)
    label("M M",-9.2,-span*.5+5.3,1.92,True)
    label("BPM",9.2,-span*.5+5.3,1.92,True)
    line(-14.,14.,span*.5-10.2,.256,True)
    line(-14.,14.,-span*.5+9.,.223,True)
    speckle=lattice(rng,775)
    age=lattice(rng,18)
    dye=np.array((.916,.86,.737))*(1.+.012*speckle+.014*age)[...,None]
    dye=dye*(1.-ink.ink[...,None])+ink.ink[...,None]*np.array((.068,.049,.041))
    dye=dye*(1.-ink.accent[...,None])+ink.accent[...,None]*np.array((.627,.173,.11))
    return material(out,"Beat chart",dye,.531+.027*speckle,
                    .0032*speckle-.012*(ink.ink+ink.accent),span)
