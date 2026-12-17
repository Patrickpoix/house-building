"""Original warm stone chip fields; model contact caps lie on the real polished datum."""
from math import pi,sin,cos
import numpy as np
from ocellus import Batch
from camera_finish import material
from hide import lattice
from worsted import plain
from texture_a019_study import RESOLUTION as ATLAS_WIDTH,save_image
RZ=467.5
def radius(theta):
    return 218.+10.7*np.cos(3*theta+.17)+4.3*np.sin(2*theta-.62)+2.5*np.sin(5*theta+.2)
def mineral_atlas(out,tones):
    # A single baked colour atlas shared by all cut chips. No relief added at the
    # polished plane. Veins are pigment structure, not a height or transparency effect.
    n=ATLAS_WIDTH//3;pitch=(np.arange(n,dtype=np.float32)+.5)/n
    U=pitch[None,:];V=pitch[:,None]
    rng=np.random.default_rng(827)
    fine=lattice(rng,391)[:n,:n];medium=lattice(rng,109)[:n,:n];coarse=lattice(rng,29)[:n,:n]
    atlas=np.zeros((ATLAS_WIDTH,ATLAS_WIDTH,3),dtype=np.float32)
    for k,(_,rgb,_) in enumerate(tones):
        P=2.1*U+1.0*V+.27*np.sin(8*U+5*V+.72*k)+.44*coarse+.10*medium
        vein=np.exp(-((np.sin(pi*P))/.29)**2)
        stipple=np.maximum(np.abs(fine)-.42,0)**.86
        if k in (0,5):
            pigment=.048*coarse+.025*medium+.013*fine+.17*vein
        elif k==3:
            pigment=.047*coarse+.03*medium+.074*stipple
        elif k==2:
            pigment=.037*coarse+.018*medium+.012*fine+.054*vein
        else:
            pigment=.055*coarse+.038*medium+.011*fine+.070*vein
        x=k%3*n;y=k//3*n
        atlas[y:y+n,x:x+n]=np.clip((1.+pigment[...,None])*np.array(rgb),0,1)
    tex=save_image("Sora_original_mineral_cuts",atlas,False,output=out,pack=True)
    mats=[]
    for name,rgb,rough in tones:
        mat=plain(name,rgb,rough);tree=mat.node_tree;t=tree.nodes.new("ShaderNodeTexImage")
        t.image=tex;tree.links.new(t.outputs["Color"],tree.nodes["Principled BSDF"].inputs["Base Color"])
        mats.append(mat)
    return mats
def batchstones(out):
    rng=np.random.default_rng(803);a=lattice(rng,638);b=lattice(rng,148);c=lattice(rng,32)
    p=1.+.059*c+.042*b-.064*np.clip((a-.25)*1.7,0,1)
    matrix=material(out,'Warm off-white cast mineral matrix',p[...,None]*np.array([.826,.755,.635]),
       .527+.031*b+.013*c,.0019*b+.0011*c+.0012*a,155.)
    tones=[('Mauve marble',(.460,.264,.238),.416),('Ochre offcut',(.576,.418,.211),.402),
        ('Pale shell fleck',(.876,.809,.681),.389),('Russet granite',(.334,.188,.132),.467),
        ('Cream quartz',(.816,.686,.481),.402),('Muted slate marble',(.247,.297,.279),.434)]
    mats=mineral_atlas(out,tones)
    A=[]
    # Spatial grid to avoid overlapping distinct colored chips. The rim ring is
    # populated separately, with genuine side-facing polished caps.
    cell=10.0;seen={}
    for i in range(11000):
        if len(A)>1180:break
        x,y=rng.uniform(-231,231,2);q=np.hypot(x,y);t=np.arctan2(y,x)
        r=.70+7.22*rng.random()**2.75
        if q>radius(t)-r-5.5:continue
        ix,iy=int(x//cell),int(y//cell)
        close=[j for a in range(ix-2,ix+3) for b in range(iy-2,iy+3) for j in seen.get((a,b),[])]
        if any(np.hypot(x-A[j][0],y-A[j][1])<1.155*(r+A[j][2])+.20 for j in close):continue
        seen.setdefault((ix,iy),[]).append(len(A));A.append((x,y,r))
    batch=Batch();uv_rng=np.random.default_rng(1207)
    def chip(O,T,U,normal,r,h,cap,mat):
        M=int(rng.integers(5,9));q=np.arange(M)*2*pi/M+rng.uniform(-.3,.3);y=r*(.67+.28*rng.random())*np.sin(q);x=r*np.cos(q)
        tilt=rng.uniform(.78,1.15,M);a=x*tilt;b=y*tilt
        ps=O+a[:,None]*T+b[:,None]*U;v=np.vstack([ps-normal*h,(O+(ps-O)*.73)-normal*(.32*h),ps+normal*cap])
        f=[];uv=[];g=[];tile=(ATLAS_WIDTH//3)/ATLAS_WIDTH
        us,vs=uv_rng.uniform(-.08,.08,2);turn=uv_rng.uniform(0,2*pi)
        au=a*cos(turn)+b*sin(turn);bv=-a*sin(turn)+b*cos(turn)
        def sample(i):
            j=i%M
            return (tile*(mat%3+.5+us+.039*au[j]),tile*(mat//3+.5+vs+.039*bv[j]))
        for j in range(M):
            k=(j+1)%M
            for zs in (0,1):
                q0=zs*M;f.append([q0+j,q0+k,q0+k+M,q0+j+M])
                uv.extend(sample(i) for i in f[-1]);g.append(mat)
        for j in range(1,M-1):
            f.append([0,j+1,j]);f.append([2*M,2*M+j,2*M+j+1])
            for face in f[-2:]:
                for i in face:uv.append(sample(i))
            g.extend([mat,mat])
        batch.record(v,f,g,uv)
    for x,y,r in A:
        a=rng.uniform(0,2*pi);T=np.array([cos(a),sin(a),0.]);U=np.array([-sin(a),cos(a),0.]);N=np.array([0.,0.,1.])
        chip(np.array([x,y,RZ]),T,U,N,r,r*(.47+.27*rng.random()),.016,int(rng.choice(len(mats),p=[.129,.105,.375,.088,.227,.076])))
    o=batch.finish('Individual visible polished face stone chips',mats)
    for f in o.data.polygons:f.use_smooth=False
    batch=Batch()
    count=346;edge=[];index={};arc_bins=132
    for _ in range(1400):
        if len(edge)==count:break
        th=rng.uniform(0,2*pi)
        t0=th-.0001;t1=th+.0001
        boundary=lambda a:radius(a)*1.002*np.array([cos(a),sin(a)])
        p=boundary(th);T=np.r_[boundary(t1)-boundary(t0),0.];T/=np.linalg.norm(T);U=np.array([0.,0.,1.]);N=np.cross(T,U)
        d=rng.uniform(5.17,16.83);h=RZ-d;O=np.r_[p,h]
        r=min(.44+2.27*rng.random()**1.79,(min(d-4.7,17.22-d)-.07)/1.155)
        j=int(th*arc_bins/(2*pi));near=[k for dj in (-1,0,1) for k in index.get((j+dj)%arc_bins,[])]
        if r<.41 or any(np.linalg.norm(O-q)<1.155*(r+s)+.17 for q,s in near):continue
        index.setdefault(j,[]).append((O,r));edge.append((O,r))
        chip(O,T,U,N,r,rng.uniform(.70,1.65),.021,int(rng.choice(len(mats),p=[.129,.105,.375,.088,.227,.076])))
    o=batch.finish('True edge-exposed mineral chips',mats)
    for f in o.data.polygons:f.use_smooth=False
    return matrix
