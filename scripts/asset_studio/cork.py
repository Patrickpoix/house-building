"""Agglomerated cork: sample a 3D cut on two conformal hemisphere charts."""
from math import pi
from itertools import product
import numpy as np
from camera_finish import material
from texture_a019_study import RESOLUTION as N
from orbifolia import sweep

# Each hemisphere fills a separate disk. Leave padding for normal derivatives.
RAD=.479


def noise(x,y,z,field):
    i,j,k=[v.astype(np.int32) for v in (x,y,z)]
    a,b,c=[v%1. for v in (x,y,z)]
    value=0.
    for dx,dy,dz in product((0,1),repeat=3):
        weight=(a if dx else 1.-a)*(b if dy else 1.-b)*(c if dz else 1.-c)
        value+=weight*field[(i+dx)%64,(j+dy)%64,(k+dz)%64]
    return value


def granules(x,y,z,table):
    i,j,k=[np.floor(v).astype(np.int32) for v in (x,y,z)]
    one=two=1e6
    tone=0.
    for a,b,c in product((-1,0,1),repeat=3):
        key=table[(i+a)%64,(j+b)%64,(k+c)%64]
        dist=((x-(i+a)-key[:,0])**2+(y-(j+b)-key[:,1])**2+(z-(k+c)-key[:,2])**2)
        tone=np.where(dist<one,key[:,3],tone)
        two=np.minimum(np.maximum(dist,one),two)
        one=np.minimum(dist,one)
    return tone,np.sqrt(two)-np.sqrt(one)


def cork(out,radius):
    rng=np.random.default_rng(1823)
    sites=rng.uniform(.124,.876,(64,64,64,4)).astype(np.float32)
    cloud=rng.standard_normal((64,64,64),dtype=np.float32)
    base=np.zeros((N,N,3),np.float32)
    height=np.zeros((N,N),np.float32)
    rough=np.full_like(height,.73)
    p=(np.arange(N,dtype=np.float32)+.5)/N
    mats=[]
    for sign,name in ((-1.,"Lower cork"),(1.,"Upper cork")):
        center=.5
        u=(p[None,:]-center)/RAD
        v=sign*(p[:,None]-center)/RAD
        ii,jj=np.nonzero(u*u+v*v<1.061)
        for start in range(0,len(ii),65536):
            group=slice(start,start+65536)
            index=(ii[group],jj[group])
            a,b=u[0,index[1]],v[index[0],0]
            step=1.+a*a+b*b
            x=radius*(1.+2.*a/step)
            y=radius*(1.+2.*b/step)
            z=radius*(1.+sign*(2./step-1.))
            fine=noise(8.1*x,8.1*y,8.1*z,cloud)
            middle=noise(2.94*x,2.94*y,2.94*z,cloud)
            dust=noise(16.8*x,14.7*y,17.72*z,cloud)
            coarse=noise(.234*x,.234*y,.285*z,cloud)
            grain,edge=granules(x*.497+.129*middle,y*.607+.071*fine,z*.751+.09*middle,sites)
            pore=noise(x*1.47+middle*.19+90.,y*2.68,z*2.86,cloud)
            fissure=np.clip(-1.45*pore-.964,0.,1.)
            boundary=np.exp(-(edge/.074)**2)
            pith=np.clip(.637+.764*grain+.096*coarse+.115*middle+.161*fine-.302*boundary+.11*dust,0.,1.62)
            pith*=1.-.86*fissure
            base[index]=np.array([.462,.293,.168],dtype=np.float32)*pith[:,None]
            rough[index]=.674+.09*fine+.136*fissure+.074*grain+.046*dust
            # Stereographic differential length: 2R / (1 + |uv|^2).
            height[index]=step*(.036*grain-.037*boundary-.121*fissure+.012*fine+.009*middle+.005*dust)
        mats.append(material(out,name,base,rough,height,2.*radius/RAD))
    return mats


def ball(mats,r,z):
    theta=np.linspace(-pi/2.,pi/2.,161)[1:-1,None]
    u=np.arange(256)[None,:]*2.*pi/256.
    xyz=np.stack(np.broadcast_arrays(np.cos(theta)*np.cos(u),np.cos(theta)*np.sin(u),
                                     np.sin(theta)),axis=2)
    obj=sweep("Cork ball",.001*(xyz*r+np.array([0.,0.,z])),mats[0])
    me=obj.data
    me.materials.append(mats[1])
    normals=np.vstack((xyz.reshape(-1,3),[0.,0.,-1.],[0.,0.,1.]))
    # Correct both fan centres to the true poles.
    for k in (-1,-2):
        me.vertices[len(me.vertices)+k].co.z=.001*(z+r*normals[k,2])
    loop=np.empty(len(me.loops),np.int32)
    me.loops.foreach_get("vertex_index",loop)
    sign=np.where(np.array([face.center.z for face in me.polygons])>.001*z,1.,-1.)
    me.polygons.foreach_set("material_index",(sign>0.).astype(np.int32))
    hemisphere=np.repeat(sign,[p.loop_total for p in me.polygons])
    x,y,w=normals[loop].T
    uv=(.5+RAD*np.stack((x,hemisphere*y),axis=1)/(1.+abs(w[:,None])))
    me.uv_layers.active.data.foreach_set("uv",uv.astype(np.float32).ravel())
    me.update()
    return obj
