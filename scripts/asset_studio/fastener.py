"""Discrete opposed garment zipper rows along a curved placket."""
from math import pi
import numpy as np
from mathutils import Matrix,Vector
from baffles import HIGH,form,cord
from saddler import arc,unit
from orbifolia import sweep
from meridian import profile,metal
from lune import surface
from worsted import plain


def teeth(name,chain,centres,mat,side):
    # Along each element: head, throat, shoulder and tape bite.
    stations=np.array([[-.87,.96,.84],[-.75,1.23,1.03],[-.54,1.29,1.13],
                       [-.17,1.14,1.2],[.0,1.02,1.21],[.33,.79,1.18],
                       [.83,.76,1.11],[1.01,.89,1.18],[1.21,1.56,1.29],
                       [1.45,1.76,1.44],[3.29,1.76,1.43],[3.54,1.59,1.26]])
    x,h,d=stations.T
    a=np.arange(16)*(2.*pi/16)+pi/16.
    y=d[:,None]*np.sign(np.cos(a))*abs(np.cos(a))**.53
    z=h[:,None]*np.sign(np.sin(a))*abs(np.sin(a))**.53
    # Follow arc distance rather than equal vertical steps through the collar.
    axis=arc(chain)
    s=centres[:,None,None]+z
    tangent=unit(np.gradient(chain,axis=0))
    P=np.stack([np.interp(s,axis,vector) for vector in chain.T],axis=-1)
    T=unit(np.stack([np.interp(s,axis,t) for t in tangent.T],axis=-1))
    direction=np.array((side,0.,0.))
    B=np.cross(T,direction)
    pts=P+direction*x[None,:,None,None]+y[None,:,:,None]*B
    ids=np.arange(pts.size//3).reshape(pts.shape[:-1])
    nxt=np.roll(ids,-1,axis=2)
    q=np.stack((ids[:,:-1],nxt[:,:-1],nxt[:,1:],ids[:,1:]),axis=-1).reshape(-1,4)
    head=ids[:,0,::-1].tolist()
    heel=ids[:,-1,:].tolist()
    uv=np.column_stack((np.cos(a),np.sin(a)))
    coords=np.vstack((np.tile([(0,0),(1,0),(1,1),(0,1)],(len(q),1)),np.tile(uv,(len(ids)*2,1))))
    surface(name,(pts.reshape(-1,3)*.001).tolist(),q.tolist()+head+heel,coords,mat)
    print("CHECK TEETH",name,len(centres))


def zipper(tape):
    row=plain("Resin teeth",(.017,.027,.038),.324)
    metalwork=metal("Satin copper",(.51,.249,.135),.268)
    h=np.linspace(0.,HIGH,523)
    center=form(np.zeros_like(h),h)
    center[:,0]=0.
    path=arc(center)
    direction=unit(np.gradient(center,axis=0))
    y=np.cross(direction,(1.,0.,0.))
    for sign in (-1,1):
        # Both tapes stop just inside the bound edge, leaving room for the teeth.
        section=[(2.87,-.53),(13.6,-.53),(13.74,-.31),(13.74,.31),
                 (13.6,.53),(2.87,.53),(2.76,.29),(2.76,-.29)]
        if sign<0:
            section=section[::-1]
        rings=np.stack([center+(sign*x,0.,0.)+y*v for x,v in section],axis=1)
        sweep("Tape",rings*.001,tape)
        chain=np.arange(15.1+(sign+1)*1.15,path[-1]-14.,4.6)
        teeth("Molded "+("left" if sign<0 else "right"),center,chain,row,sign)
    # An internal wind flap anchored to one side only.
    strip=[(-13.,.21),(-10.,.37),(-6.14,4.29),(6.3,4.29)]
    flap=np.stack([center+(x,0.,0.)+y*v for x,v in strip],axis=1)
    i=np.arange(flap.size//3).reshape(flap.shape[:-1])
    q=np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),axis=-1).reshape(-1,4)
    from last import shell
    front=flap.reshape(-1,3)
    back=(flap+1.13*y[:,None,:]).reshape(-1,3)
    shell("Wind flap",front,back,front[:,(0,2)]/120.,q,tape,tape)
    pull(center,direction,y,metalwork)


def pull(center,direction,y,brass):
    # Local axes: transverse, up the zip, outward normal.
    def plate(name,loop,width,z,where=-10):
        ob=profile(name,loop,width,0.,brass,min(width*.26,.31))
        frame=np.column_stack(((1.,0.,0.),direction[where],-y[where]))
        ob.matrix_world=Matrix(frame).to_4x4()
        ob.location=Vector(center[where]-y[where]*z)*.001

    def block(name,x1,x2,a,b,z,w,i=-10):
        plate(name,[(x1,a),(x2,a),(x2,b),(x1,b)],w,z,i)
    block("Retainer",-5.,1.,-5.,5.,-1.87,3.74,5)
    block("Pin",.86,4.6,-4.7,5.,-1.41,2.82,5)
    wing=[(-5.1,-8.1),(5.1,-8.1),(5.1,-.84),(7.1,3.75),(7.1,6.9),
          (6.1,7.8),(-6.1,7.8),(-7.1,6.9),(-7.1,3.75),(-5.1,-.84)]
    plate("Upper wing",wing,1.35,1.88)
    plate("Lower wing",wing,1.35,-3.23)
    block("Bridge",-1.68,1.68,1.8,7.54,-2.12,4.24)
    for sign in (-1,1):
        x=sign*4.55
        block("Guide lip",x-.53,x+.53,-7.8,-1.2,.51,1.62)
        block("Guide lip",x-.53,x+.53,-7.8,-1.2,-2.13,1.62)
        x=sign*3.37
        block("Upper stop",x-1.1,x+1.1,7.51,11.22,-1.08,2.16)

    # A bent tab with a real opening around the slider bridge.
    block("Bail seat",-1.58,1.58,3.86,6.8,3.02,4.8)
    block("Bail foot",-1.58,1.58,-5.51,-2.84,3.02,4.8)
    block("Crossbar",-1.58,1.58,-5.24,6.6,7.18,1.38)
    path=[]
    for x,h,a in ((2.6,-2.1,0.),(-2.6,-2.1,pi/2),(-2.6,-23.8,pi),(2.6,-23.8,1.5*pi)):
        for t in np.linspace(a,a+pi/2,14):
            path.append((x+2.31*np.cos(t),h+2.31*np.sin(t)))
    path=np.array(path)
    d=arc(np.vstack((path,path[0])))
    samples=np.arange(177)*d[-1]/177
    path=np.stack([np.interp(samples,d,np.r_[p,p[0]]) for p in path.T],axis=1)
    v=path[:,1]+2.49
    w=5.61-.124*v
    p=center[-10]+path[:,0,None]*np.array((1.,0.,0.))+v[:,None]*direction[-10]-w[:,None]*y[-10]
    cord("Pull tab",p,np.broadcast_to(-y[-10],p.shape),brass,1.212)
