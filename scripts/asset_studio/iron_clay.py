"""Original gravity-run iron-glaze look, not a kiln or chemical simulation."""
import numpy as np
from math import pi
from hide import lattice
from camera_finish import material
from lune import surface
def glaze(out,finish='iron'):
    rng=np.random.default_rng(582);s=(np.arange(2048,dtype=np.float32)+.5)/2048;u=s[None,:];v=s[:,None]
    fr=lattice(rng,431);b=lattice(rng,19);chips=lattice(rng,611);flow=np.zeros((2048,2048),np.float32)
    for k in range(137):
        x=rng.random();w=rng.uniform(.00064,.00629);height=rng.uniform(.17,.87);root=rng.uniform(.70,1.17)
        fall=(root-v)/height;slope=rng.uniform(-.012,.013);loc=x+fall*slope+.00094*np.sin(9.*v+k*.35)+.00061*fr
        d=(u-loc+.5)%1.-.5;pulse=np.clip(np.minimum((1.12-fall)*7.,(fall+.15)*5.),0,1)
        taper=(.44+.56*np.maximum(1.-fall,0.))**.48;fil=np.exp(-(d/(w*taper))**2)*pulse
        flow=np.maximum(flow,fil*rng.uniform(.13,.94))
    tones=np.clip(.45*flow+.19*flow**3+.087*b,0,1)
    ember=np.stack([.015+tones*.290,.011+tones**1.25*.096,.008+tones**1.6*.027],axis=-1)*(1+.068*chips[...,None])
    rough=np.clip(.275+.050*fr+.061*tones-.036*flow**3,.19,.44)
    motif='Black iron brown flow glaze'
    if finish=='cream':
        # Warm neutral glaze with visible wood-ash runs at the rim, anchored to the
        # same original gravity field as the iron-glaze study; no simulated chemistry.
        veil=.125*flow+.055*b+.029*fr;flecks=np.clip((chips-.26)*3.,0,1)**2
        cloud=1.-.131*flecks
        ember=np.stack([.721+veil*.235,.609+veil*.197,.474+veil*.111],axis=-1)*cloud[...,None]
        rough=np.clip(.316+.041*fr+.027*b-.055*flow,.24,.42);motif='Oat cream kiln pool glaze'
    elif finish!='iron':raise ValueError('unknown glaze')
    clay=material(out,motif,ember,rough,.0058*flow+.00045*fr+.0013*b+.00032*chips,76.)
    clay.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.13
    clay.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value=.31
    exposed=material(out,'Unglazed speckled buff stoneware',(1.+.125*b+.080*fr-.075*chips)[...,None]*np.array([.184,.108,.070]),.665+.086*fr,.014*chips+.0041*b,83.)
    return clay,exposed
def profile(name,rings,mat,variant='pot',N=244):
    # Interpolate radial-z with a bounded slope. Keep the explicitly small cylindrical
    # lid tongue and rim seat on their declared dimensions, rather than overshooting.
    a=np.array(rings,float)
    R=[];raw=[]
    for i,(r,s) in enumerate(zip(a,a[1:])):
        dz=np.linalg.norm(s[:2]-r[:2]);n=max(1,int(np.ceil(dz/(.67 if dz>3 else .31))))
        for t in np.arange(n)/n:
            v=r*(1-t)+s*t
            if variant in ('pot','lid') and dz>.50 and not (50.4<r[1]<55.9 or 50.4<s[1]<55.9):
                start=a[max(i-1,0),:2];end=a[min(i+2,len(a)-1),:2];m1=s[:2]-start;m2=end-r[:2]
                for m in [m1,m2]:m*=dz/max(dz,np.linalg.norm(m))
                v[:2]+=t*(1-t)*((1-t)*(m1-(s[:2]-r[:2]))-t*(m2-(s[:2]-r[:2])))
                v[0]=max(0.,v[0])
            R.append(v);raw.append(i)
    R.append(a[-1]);raw.append(len(a)-2);R=np.array(R)
    angles=np.arange(N)*2*pi/N;v=[];faces=[];uv=[];mi=[];ix=[]
    for r,z in R[:,:2]:
        i=len(v)
        if r<1.e-8:ix.append([i]);v.append((0,0,z*.001));continue
        h=.16*np.sin(3*angles+.033*z)+.094*np.sin(7*angles-.051*z)
        spread=np.clip((r-21.)/29.,0,1)*np.clip((57-z)/15.,0,1) if variant=='pot' else 0.
        x=(r+h*spread);ringz=z+spread*.042*np.sin(angles*7+.41*z)
        v.extend(np.c_[x*np.cos(angles),x*np.sin(angles),ringz]*.001);ix.append(list(range(i,i+N)))
    for i,A in enumerate(ix[:-1]):
        B=ix[i+1];y0=R[i,1]/78.;y1=R[i+1,1]/78.
        for j in range(N):
            nxt=(j+1)%N;x0=j/N;x1=(j+1)/N
            if len(A)==1:
                f=[A[0],B[nxt],B[j]];uv.extend([((x0+x1)*.5,y0),(x1,y1),(x0,y1)])
            elif len(B)==1:
                f=[A[j],A[nxt],B[0]];uv.extend([(x0,y0),(x1,y0),((x0+x1)*.5,y1)])
            else:
                f=[A[j],A[nxt],B[nxt],B[j]];uv.extend([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])
            faces.append(f);mi.append(int(a[raw[i],2]))
    o=surface(name,v,faces,uv,mat[0]);o.data.materials.append(mat[1]);o.data.polygons.foreach_set('material_index',np.asarray(mi,np.int32))
    return o
