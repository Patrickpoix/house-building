"""Leaf fenestrations: start with a cut cell complex, then relax boundary loops."""
from math import pi
import numpy as np

FANS=(
    ((.145,.64),(.247,.392),(.382,.317),(.495,.421),
     (.621,.337),(.743,.508),(.841,.699)),
    ((.174,.537),(.314,.348),(.443,.423),(.592,.332),(.709,.494),(.821,.615))
)


def cut_mesh():
    nu,nv=287,367
    x,y=np.meshgrid(np.linspace(-1.,1.,nu),np.linspace(0.,1.,nv))
    u,v=x[:-1,:-1]+1./(nu-1),y[:-1,:-1]+.5/(nv-1)
    field=np.ones_like(u,bool)
    for side,rows in enumerate(FANS):
        a=(2*side-1)*u
        for i,(p,start) in enumerate(rows):
            d=a-start
            t=v-p-.037*d*d+.015*np.sin(8*d+i)*d
            span=.0038+.024*np.maximum(d,0.)**1.7+.122*np.maximum(a-.91,0.)
            notch=(t/span)**2+(np.minimum(d,0.)/.031)**2
            field&=notch>1.
            if .15<p<.84:
                b=a-(.637*start-.02+.017*np.cos(15*p))
                field&=(b/(min(start*.244,.105)))**2+((v-p+.051*b)/(.019+.006*np.cos(7*i)))**2>1.
            if .27<p<.71 and (side or i!=4):
                b=a-.07
                field&=(b/.023)**2+((v-p-.011)/.011)**2>1.
    # Retain a single simple boundary at every cut vertex.
    field[0,:]=True
    field[-1,:]=True
    for _ in range(3):
        a,b,c,d=field[:-1,:-1],field[:-1,1:],field[1:,1:],field[1:,:-1]
        ambiguous=(a==c)&(b==d)&(a!=b)
        if not ambiguous.any():
            break
        a[ambiguous]=False
        b[ambiguous]=False
    raw=np.arange(nu*nv).reshape(nv,nu)[:-1,:-1][field]
    cells=np.stack((raw,raw+1,raw+nu+1,raw+nu),axis=-1)
    ordered,ids=np.unique(cells,return_inverse=True)
    q=ids.reshape(-1,4)
    xy=np.c_[x.ravel()[ordered],y.ravel()[ordered]]
    pairs=np.stack((q,np.roll(q,-1,1)),axis=2).reshape(-1,2)
    _,index,counts=np.unique(np.sort(pairs,axis=1),axis=0,return_index=True,return_counts=True)
    rim=pairs[index[counts==1]]
    order=np.argsort(rim[:,0])
    i,j=rim[order].T
    assert len(np.unique(i))==len(i) and np.array_equal(i,np.sort(j))
    before=j.argsort()
    after=np.searchsorted(i,j)
    a,b=pairs.T
    deg=np.bincount(a,minlength=len(xy))
    fixed=xy[i].copy()
    for k in range(86):
        edge=xy[i]*.5+.25*(xy[i[before]]+xy[i[after]])
        center=np.column_stack([np.bincount(a,weights=t[b])/deg for t in xy.T])
        xy=.56*xy+.44*center
        xy[i]=edge if k<19 else fixed
        if k==18:
            fixed=edge.copy()
    return xy,q,rim


def flat_atlas(uv,points,triangles,resolution):
    # Texture the actual blade projection, not the parameter square. The
    # latter collapses the two heart lobes into a few rows at the sinus.
    atlas=(points[:,:2]+(300.,140.))/600.
    assert np.all((atlas>.007)&(atlas<.993))
    table=np.full((resolution,resolution,2),np.nan,np.float32)
    grid=atlas*resolution-.5
    for start in range(0,len(triangles),3200):
        tri=triangles[start:start+3200]
        p=grid[tri]
        lo=np.ceil(p.min(axis=1)).astype(int)
        box=np.maximum(np.floor(p.max(axis=1)).astype(int)-lo+1,0)
        size=box[:,0]*box[:,1]
        idx=np.repeat(np.arange(len(p)),size)
        row=np.arange(len(idx))-np.repeat(np.cumsum(size)-size,size)
        x=lo[idx,0]+row%box[idx,0]
        y=lo[idx,1]+row//box[idx,0]
        m=np.linalg.inv(p[:,1:]-p[:,:1])
        ab=np.einsum("ij,ijk->ik",np.c_[x,y]-p[idx,0],m[idx])
        weights=np.c_[1.-ab.sum(axis=1),ab]
        valid=weights.min(axis=1)>=-1.e-7
        table[y[valid],x[valid]]=np.einsum("ij,ijk->ik",weights[valid],uv[tri[idx[valid]]])
    # Pad inside each window and outside the outline for filtering.
    for _ in range(10):
        missing=np.isnan(table[:,:,0])
        for axis in (0,1):
            for direction in (-1,1):
                take=missing&~np.roll(missing,direction,axis=axis)
                y,x=np.where(take)
                table[y,x]=table[y-direction*(axis==0),x-direction*(axis==1)]
    return atlas,np.nan_to_num(table)


def blank(u,v):
    a=np.abs(u)
    side=np.sign(u)
    w=(1.65+7.35*(1.-v)+227.*np.sin(pi*v**.78)**.476)*(1.-.099*v)*(1.-.58*v**9)
    t=np.maximum(0.,(v-.93)/.07)
    w=np.where(t>0.,63.628-49.*t-13.228*t*t,w)
    x=u*w*(1.+.032*np.sin(14.*v+side*1.31))
    x*=1.-.036*np.cos(2*pi*pattern(u,v))*a**4
    y=398.*v+37.*v**7-122.*a**1.22*(1.-v)**3+81.*4.*v*(1.-v)*a**1.18
    y+=2.9*(1.-v**13)*a**2*np.sin(32.*v+side*.91)
    z=-.00046*(y-72.)**2-.114*a**1.63*w+.027*w*np.sin(11.*v+.64)*u
    z+=7.4*np.sin(25.*v+2.8*u)*a**2+3.7*np.sin(58.*v+5.2*a)*a**4
    z+=2.95*np.exp(-(x/(3.9-2.2*v))**2)*(1.-v)**.59
    z-=6.7*np.cos(2.*pi*pattern(u,v))*a**1.4
    z+=a**2*(9.*np.sin(14.*v+4.*u)+4.8*np.cos(57.*v-2.3*u))
    z-=19.*v**6
    x+=14.*(y/435.)**5
    return np.stack((x,y,z),axis=-1)


def triangulate(uv,xyz,q):
    # Select the stronger of the two possible diagonals in each clipped quad.
    result=np.full((2,len(q)),1.e9)
    for layer in (uv,xyz[:,:2]):
        for j in range(4):
            tri=np.roll(q,j,axis=1)[:,:3]
            a,b,c=layer[tri].transpose(1,0,2)
            ab,ac=b-a,c-a
            area=ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0]
            result[j%2]=np.minimum(result[j%2],area)
    assert np.all(result.max(axis=0)>0.)
    turn=result[0]<result[1]
    q[turn]=np.roll(q[turn],1,axis=1)
    return np.vstack((q[:,[0,1,2]],q[:,[2,3,0]]))


def pattern(u,v):
    a=np.abs(u)
    steps=[]
    for rows in FANS:
        cuts=np.array([0.,*[p for p,_ in rows],.962,1.])
        steps.append(np.interp(v,cuts,np.arange(len(cuts))).astype(np.float32))
    return np.where(u<0,steps[0],steps[1])-.076*a*a+.024*np.sin(13.*a+5.*v)*a
