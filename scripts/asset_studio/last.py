"""Millimetre left last, closed leather panel mesh and tangent-plane eyelet bores."""
from math import pi
import numpy as np
from saddler import unit
from lune import surface

BREAK=244.
HEEL=48.
TURN=np.pi*HEEL
TAIL=2.*BREAK+TURN
EYES=(127.,143.,159.,175.)


def ease(x,a,b):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def floor(s):
    return 12.+8.*np.maximum(0.,(60.-s)/60.)**2+18.*ease(s,118.,217.)


def last(s):
    # Narrow on the medial side through the waist; follow the big toe medially.
    center=-7.+7.*ease(s,12.,105.)+5.*ease(s,110.,167.)-5.*ease(s,168.,241.)
    width=45.+4.*ease(s,36.,90.)-12.*ease(s,96.,202.)-.5*ease(s,200.,242.)
    width*=np.sqrt(np.maximum(.000004,1.-np.maximum(0.,1.-s/53.)**2))
    height=28.+15.*ease(s,16.,118.)+39.*ease(s,111.,202.)
    height*=np.sqrt(np.maximum(.000004,1.-np.maximum(0.,1.-s/30.)**2))
    return center,width,height


def quarter(u,v):
    s=np.where(u>TAIL/2,TAIL-u,u)
    turn=np.clip((u-BREAK)/HEEL,0.,pi)
    s=np.minimum(s,BREAK)
    s+=ease(s,130.,103.)*(9.*(1.-v)-6.*np.sin(pi*v))
    c,w,h=last(s)
    edge=1.31-.095*ease(s,116.,177.)-.554*ease(s,179.,217.)+.123*ease(s,219.,244.)
    angle=edge*(1.-v)
    space=1.47+5.35*ease(s,113.,127.)*ease(s,205.,180.)*ease(angle,.28,.89)
    r=(w+space)*np.cos(angle)
    x=c+np.cos(turn)*r
    y=s-146.+(HEEL+space)*np.cos(angle)*np.sin(turn)
    z=floor(s)-1.16+(h+space+1.16)*np.sin(angle)
    return np.stack((x,y,z),axis=-1)


def frame(u,v):
    at=quarter(u,v)
    a=quarter(u+.002,v)-quarter(u-.002,v)
    b=quarter(u,v+.0001)-quarter(u,v-.0001)
    normal=unit(np.cross(b,a))
    return at,normal,unit(a),unit(b)


def shell(name,front,back,uv,faces,leather,lining):
    n=len(front)
    pairs=np.stack((faces,np.roll(faces,-1,axis=1)),axis=2).reshape(-1,2)
    _,ix,counts=np.unique(np.sort(pairs,axis=1),axis=0,return_index=True,return_counts=True)
    p,q=pairs[ix[counts==1]].T
    assert len(np.unique(p))==len(p) and np.array_equal(np.sort(p),np.sort(q))
    edge=np.stack((p,p+n,q+n,q),axis=-1)
    skin=np.vstack((faces,faces[:,::-1]+n))
    xy=np.vstack((uv,uv))
    trim=xy[edge]
    trim[:,1:3]+=(.006,.007)
    obj=surface(name,(.001*np.vstack((front,back))).tolist(),np.vstack((skin,edge)).tolist(),
                np.vstack((xy[skin].reshape(-1,2),trim.reshape(-1,2))),leather)
    obj.data.materials.append(lining)
    for f in obj.data.polygons:
        if len(faces)<=f.index<len(skin):
            f.material_index=1
    return obj


def quarters(leather,lining):
    # 32 samples on the boundary of each 8 by 8 cell cutout.
    x=np.r_[np.arange(103.,244.),np.linspace(BREAK,BREAK+TURN,153),
            TAIL-np.arange(243.,102.,-1.)]
    a,b=np.meshgrid(x,np.linspace(0.,1.,77))
    points,normals,_,_=frame(a,b)
    idx=np.arange(a.size).reshape(a.shape)
    cells=np.stack((idx[:-1,:-1],idx[1:,:-1],idx[1:,1:],idx[:-1,1:]),axis=-1)
    keep=np.ones(cells.shape[:2],bool)
    eyelets=[]
    for side in (1,-1):
        for s in EYES:
            u=s if side==1 else TAIL-s
            i=np.argmin(abs(x-u))
            j=10
            keep[j-4:j+4,i-4:i+4]=False
            ring=np.s_[j-4:j+5,i-4:i+5]
            p,n,t,bv=frame(u,j/76.)
            y=unit(np.cross(t,n))
            h=points[ring]-p
            a0=np.arctan2(h@y,h@t)
            shape=np.maximum(*np.abs(np.mgrid[-4:5,-4:5]))==4
            rim=p+2.48*(np.cos(a0)[...,None]*t+np.sin(a0)[...,None]*y)
            points[ring][shape]=rim[shape]
            normals[ring][shape]=n
            eyelets.append((p,n,t*side,y))
    at,faces=np.unique(cells[keep],return_inverse=True)
    outer=points.reshape(-1,3)[at]
    inner=outer-1.62*normals.reshape(-1,3)[at]
    uv=np.c_[a.ravel()[at],86.*b.ravel()[at]]/148.
    obj=shell("Quarters",outer,inner,uv,faces.reshape(-1,4),leather,lining)
    normal=normals.reshape(-1,3)[at]
    obj.data.normals_split_custom_set_from_vertices(np.vstack((normal,-normal)).tolist())
    return eyelets


def vamp(leather,lining):
    t,y=np.meshgrid(np.linspace(-1.,1.,155),np.r_[np.geomspace(.012,12.,44),np.linspace(13.,204.,237)])
    y=y-ease(y,185.,204.)*8.4*t**4
    roll=.5*pi*(1.-.63*ease(y,115.,136.))*t
    c,w,h=last(y)
    sn,cs=np.sin(roll),np.cos(roll)
    # Break creases follow the ball joint, with a small medial offset.
    q=y+5.*t*t+2.6*t+1.1*np.sin(9.*t)
    crease=0.
    for center,width,d in ((83.,3.,.35),(91.,2.,.5),(98.,3.3,.32)):
        crease+=d*(.38*np.exp(-((q-center)/5.8)**2)-np.exp(-((q-center)/width)**2))
    xx=c+w*sn
    zz=floor(y)-1.16+(h+1.16)*cs+crease*cs**2-6.1*ease(y,182.,204.)*cs
    front=np.stack((xx,y-146.,zz),axis=-1)
    back=front.copy()
    back[:,:,0]-=1.62*sn*np.minimum(1.,w/7.)
    back[:,:,1]+=1.62*ease(y,29.,0.)
    back[:,:,2]-=1.62*cs*ease(y,0.,17.)
    uv=np.stack((roll*w,y),axis=-1)/148.
    idx=np.arange(y.size).reshape(y.shape)
    quad=np.stack((idx[:-1,:-1],idx[:-1,1:],idx[1:,1:],idx[1:,:-1]),axis=-1)
    shell("Vamp",front.reshape(-1,3),back.reshape(-1,3),uv.reshape(-1,2),
          quad.reshape(-1,4),leather,lining)


def sole_shape(s,extra):
    c=last(np.clip(s,0.,BREAK))[0]
    w=last(np.clip(s,53.,BREAK))[1]
    room=ease(s,91.,108.)*1.78
    w=w+extra+room
    r=np.maximum(np.maximum(0.,(53.-s)/(53.+extra)),(s-BREAK)/(HEEL+1.78+extra))
    return c,w*np.sqrt(np.maximum(1.e-5,1.-r*r))


def layers(name,mat,extra,base,top,heel=False):
    from orbifolia import sweep
    lo,hi=(218. if heel else -extra),BREAK+HEEL+1.78+extra
    t=np.linspace(0.,1.,219 if not heel else 95)
    s=lo+(hi-lo)*(.5-.5*np.cos(pi*t))
    c,w=sole_shape(s,extra)
    if heel:
        w*=.918+.082*ease(s,lo,lo+7.)
    u=top(s) if callable(top) else top+0.*s
    d=base(s) if callable(base) else base+0.*s
    bevel=np.minimum(np.minimum(.47,.35*(u-d)),.35*w)
    result=[]
    for x,z,flip in ((1.,u,-1.),(1.,d,1.),(-1.,d,1.),(-1.,u,-1.)):
        arc=np.linspace(0.,pi/2,6)
        if flip*x>0.:
            arc=arc[::-1]
        for a in arc:
            result.append(np.c_[c+x*(w-bevel*(1.-np.sin(a))),s-146.,z+flip*bevel*(1.-np.cos(a))])
    return sweep(name,.001*np.stack(result,axis=1),mat)
