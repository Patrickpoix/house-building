"""Smooth cast-enamel bodies. Coordinates and edge breaks in mm."""
import numpy as np
from lune import surface
from hide import lattice
from camera_finish import material


def soft(a,b,k):
    return np.minimum(a,b)-np.maximum(k-np.abs(a-b),0.)**2/(4.*k)


def cap(radial,axial,k):
    a,b=radial+k,axial+k
    return np.hypot(np.maximum(a,0.),np.maximum(b,0.))+np.minimum(0.,np.maximum(a,b))-k


def casting(x,y,z):
    # Slightly bellied pillar and oval foot flare into the arm. The cheeks
    # need continuous reflections, especially at the underarm transition.
    foot=np.exp(-np.maximum(z-48.,0.)/12.)
    hip=np.exp(-((z-182.)/31.)**2)
    cx=98.+6.5*np.sin((z-55.)*.018)
    radius=29.+15.*foot+6.8*hip
    stem=cap(np.hypot(x-cx,.947*y)-radius,np.abs(z-123.)-76.,6.)
    h=np.clip((x+122.)/244.,0.,1.)
    rz=17.+9.8*h**2+4.*np.exp(-h/.108)
    arm=cap(np.hypot(y,(z-176.-7.4*h**2)*.969)-rz,np.abs(x-2.)-132.,5.5)
    level=np.clip((z-99.)/92.,0.,1.)
    nose=np.hypot(1.146*(x+121.),.88*y)-19.8-5.38*level
    head=cap(nose,np.abs(z-150.)-54.,6.4)
    return soft(soft(stem,arm,25.),head,19.)


def cells(field,pitch,origin):
    # Each crossing edge is dual to a quad. Average all zero crossings
    # belonging to a cell rather than dividing the smooth form into slabs.
    faces=[]
    points=[]
    for axis in range(3):
        lo,hi=[slice(None)]*3,[slice(None)]*3
        lo[axis],hi[axis]=slice(None,-1),slice(1,None)
        a,b=field[tuple(lo)],field[tuple(hi)]
        idx=np.where((a<0.)!=(b<0.))
        edge=np.stack(idx,axis=1)
        x=edge.astype(float)
        x[:,axis]+=a[idx]/(a[idx]-b[idx])
        e,f=np.eye(3,dtype=int)[[(axis+1)%3,(axis+2)%3]]
        ring=edge[:,None,:]+np.stack((-e-f,-f,0*e,-e))[None,:,:]
        flip=a[idx]>=0.
        ring[flip]=ring[flip,::-1]
        ids=np.ravel_multi_index(tuple(ring.transpose(2,0,1)),field.shape)
        faces.append(ids)
        points.append(x)
    ids,rev=np.unique(np.vstack(faces),return_inverse=True)
    idx=rev.reshape(-1,4)
    count=np.bincount(idx.ravel()).astype(float)[:,None]
    verts=np.zeros((len(ids),3))
    np.add.at(verts,idx,np.vstack(points)[:,None,:])
    verts/=count
    for gain in (.61,.47,.32):
        means=np.zeros_like(verts)
        np.add.at(means,idx,np.mean(verts[idx],axis=1)[:,None,:])
        verts+=gain*(means/count-verts)
    return origin+pitch*verts,idx


def body(mat):
    pitch=.76
    origin=np.array([-151.12,-54.13,39.44])
    coords=[np.arange(v,end,pitch,dtype=np.float32) for v,end in zip(origin,[156.,54.,221.])]
    dist=casting(*np.ix_(*coords))
    verts,faces=cells(dist,pitch,origin)
    v=verts[faces]
    axis=np.argmax(np.abs(np.cross(v[:,2]-v[:,0],v[:,3]-v[:,1])),axis=1)
    uv=np.take_along_axis(v,(axis[:,None,None]+[1,2])%3,axis=2)
    return surface("Cast standard",(.001*verts).tolist(),faces.tolist(),uv.reshape(-1,2)/117.,mat)


def pierced_steel(mat):
    # Resolve the eye and longitudinal groove on the same surface as the
    # point. The bore is subtracted from the blank, not painted on a plate.
    pitch=.032
    origin=np.array([-1.2,-1.2,55.72])
    x,y,z=np.ix_(*[np.arange(a,b,pitch,dtype=np.float32)
                   for a,b in zip(origin,[1.2,1.2,72.85])])
    bulb=np.exp(-((z-60.52)/1.85)**2)
    radius=np.interp(z,[56.06,58.42,64.,68.2,70.02,72.53],[.012,.549,.567,.586,.933,.933])
    body=np.hypot(x*(1.+.485*bulb),y)-radius-.112*bulb
    blank=np.maximum(body,np.maximum(56.06-z,z-72.46))
    hole=(np.hypot(y/.374,(z-60.5)/.976)-1.)*.374
    groove=np.hypot(x+radius+.108,y)-.196
    cut=soft(hole,np.maximum(groove,60.96-z),.08)
    verts,faces=cells(-soft(-blank,cut,.104),pitch,origin)
    pos=verts+[-120.,-5.,0.]
    return surface("Eye",(.001*pos).tolist(),faces.tolist(),
                   verts[faces,1:].reshape(-1,2),mat)


def enamel(out):
    rng=np.random.default_rng(9391)
    peel=.648*lattice(rng,352)+.23*lattice(rng,816)
    cloud=lattice(rng,21)
    base=np.array([.064,.22,.197],np.float32)*(1.+.032*peel+.061*cloud)[...,None]
    mat=material(out,"Lacquer",base,.271+.031*peel+.022*cloud,.0068*peel,117.)
    shader=mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Coat Weight"].default_value=.258
    shader.inputs["Coat Roughness"].default_value=.235
    return mat
