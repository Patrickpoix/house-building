"""A hand-drawn-in-equations dusk motif on a diagonal 2/2 weave."""
from math import pi,cos,sin
import numpy as np
import texture_a019_study as image
from estuary import wool

DARK=(.055,.155,.205)
PEARL=(.957,.881,.733)
COPPER=(.91,.427,.227)
TIDE=(.153,.449,.476)
GOLD=(.887,.689,.392)


def draw(n):
    # Compose every mark in physical space, not projected on the final folds.
    t=(np.arange(n,dtype=np.float32)+.5)*450./n-225.
    field=np.empty((n,n,3),np.float32)
    rng=np.random.default_rng(174)
    stars=rng.uniform((-195.,-39.,.17),(195.,194.,.82),size=(112,3)).astype(float)
    for row in range(0,n,128):
        paint=field[row:row+128]
        x,y=t[None,:],t[row:row+128,None]
        def ink(d,c):
            a=np.clip(.5-d*7.,0.,1.)[...,None]
            paint[:]+=a*(np.asarray(c,np.float32)-paint)
        paint[:]=np.array(DARK,np.float32)+np.clip(.33-y/410.,0.,1.)[...,None]*np.array(
                    (.071,.17,.166),np.float32)
        for a,b,r in stars:
            if y[0,0]-r-1.<b<y[-1,0]+r+1.:
                ink(np.hypot(x-float(a),y-float(b))-float(r),PEARL)
        moon=np.hypot(x-49.,y-59.)
        for r in (85.,88.,93.,116.):
            ink(abs(moon-r)-(.64 if r==88. else .267),GOLD)
        ink(moon-76.,COPPER)
        for j in range(6):
            # Scudding lines continue into the disc, but never replace its outline.
            h=-2.+j*6.1
            ink(np.maximum(abs(y-h)-(.46+j*.144),moon-76.),GOLD)
        for j in range(11):
            mid=-32.-j*19.+11.*np.sin((x+j*11.)/36.)+7.*np.sin((x-j*15.)/62.)
            ink(y-mid,((.068,.206,.284),TIDE,(.145,.33,.36),DARK)[j%4])
            ink(abs(y-mid)-.67,GOLD if j%3 else PEARL)
            ink(abs(y-mid+3.21)-.31,PEARL)
            m=(x-8.*j+18.)%36.-18.
            ink(np.maximum(abs(y-mid+9.+2.11*np.cos(m/6.))-.44,abs(m)-11.),GOLD)
        # Three banks of sweeping tapered wings, cut with fine feather lines.
        for x0,y0,b,w,ink1 in ((-89.,43.,.25,62.,PEARL),(27.,69.,.41,41.,DARK),
                               (-42.,120.,.21,31.,GOLD),(-118.,-76.,.28,33.,PEARL)):
            u=((x-x0)*cos(b)+(y-y0)*sin(b))/w
            v=(-(x-x0)*sin(b)+(y-y0)*cos(b))/w
            a=abs(u)
            arc=.76*a-.61*a*a+.092*np.sin(5.*a)
            chord=.254*(1.-a)+.044*np.sin(a*pi)
            shape=np.maximum(np.maximum(v-arc,arc-chord-v),a-1.)*w
            ink(shape-.83,DARK)
            ink(shape,ink1)
            for k in range(1,4):
                ink(np.maximum(abs(v-arc+chord*k*.222)*w-.28,(a-.88)*w),
                    GOLD if ink1==DARK else DARK)
            head=np.maximum(abs(u+.029)-.063*(1.06-v),abs(v+.031)-.211)
            ink(head*w,ink1)
        edge=225.-np.maximum(abs(x),abs(y))
        ink(edge-23.,DARK)
        ink(edge-7.1,COPPER)
        for h,width,c in ((3.5,.31,PEARL),(7.2,.63,GOLD),(10.,.36,PEARL),
                          (19.5,.49,GOLD),(22.,1.08,TIDE),(24.,.43,GOLD)):
            ink(abs(edge-h)-width,c)
        long=np.minimum(abs(x),abs(y))
        rhomb=abs(long%12.-6.)+abs(edge-14.71)
        ink(abs(rhomb-3.41)-.58,GOLD)
        ink(rhomb-1.16,COPPER)
        corner=np.hypot(abs(x)-210.,abs(y)-210.)
        ink(corner-7.6,DARK)
        ink(abs(corner-5.8)-.65,GOLD)
        ink(corner-3.35,COPPER)
    return field


def silk_print(out):
    n=2048
    rng=np.random.default_rng(5001)
    value=(np.arange(n,dtype=np.float32)+.5)*228./n
    index=np.floor(value)
    crown=np.sqrt(1.-((value-index-.5)/.537)**2)
    f=.5+.5*np.cos((value[None,:]-index[:,None])*(pi*.5))
    g=.5+.5*np.cos((index[None,:]-value[:,None])*(pi*.5))
    h=np.maximum(crown[None,:]*(.017+.008*f),crown[:,None]*(.025-.008*g))
    h+=rng.normal(0,.00054,(n,n)).astype(np.float32)
    du,dv=[(np.roll(h,1,axis=k)-np.roll(h,-1,axis=k))*n/(2.*37.5) for k in (1,0)]
    normal=np.stack((du,dv,np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    rough=.464-3.83*h+.013*f
    color=draw(4096)
    color*=rng.normal(1.,.011,(4096,4096,1)).astype(np.float32)
    mat=wool("Serein / evening twill",(.043,.123,.14),.383,.16)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    old=image.RESOLUTION
    try:
        image.RESOLUTION=n
        for j,(slot,data) in enumerate((("Base Color",color),("Normal",normal*.5+.5),
                                        ("Roughness",rough))):
            node=tree.nodes.new("ShaderNodeTexImage")
            image.RESOLUTION=len(data)
            node.image=image.save_image("Evening_"+slot.replace(" ",""),np.clip(data,0,1),
                                         slot!="Base Color",output=out,pack=True)
            node.extension="EXTEND"
            node.location=(-850,470-340*j)
            y=node.outputs["Color"]
            if slot!="Base Color":
                uv=tree.nodes.new("ShaderNodeUVMap")
                uv.uv_map="Ply"
                uv.location=(-1125,72)
                tree.links.new(uv.outputs["UV"],node.inputs["Vector"])
                node.extension="REPEAT"
            if slot=="Normal":
                bump=tree.nodes.new("ShaderNodeNormalMap")
                bump.uv_map="Ply"
                bump.location=(-446,-145)
                tree.links.new(y,bump.inputs["Color"])
                y=bump.outputs["Normal"]
            tree.links.new(y,shader.inputs[slot])
    finally:
        image.RESOLUTION=old
    return mat
