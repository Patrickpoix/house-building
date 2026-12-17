"""Settle a bias-crimped square in Blender. Only the final mesh is retained."""
from math import pi
import bpy
import numpy as np

GRID=75
SIDE=.45
SCALE=4.


def fall():
    n=GRID
    s=SIDE*SCALE
    scene=bpy.context.scene
    scene.gravity=(0.,0.,-9.81)
    bpy.ops.mesh.primitive_plane_add(size=7.)
    table=bpy.context.object
    table.modifiers.new("Temporary table","COLLISION")
    table.collision.thickness_outer=.002
    table.collision.cloth_friction=22.
    j=(np.arange(n)-(n-1)*.5)/(n-1)
    u,v=np.meshgrid(j,j)
    # Turn the weft into an uneven accordion. The unstrained rest shape is a flat square.
    a=(1.29-.24*u)*np.sin(2*pi*(3.82*u+.059*np.sin(14.*u)))
    a+=.22*np.sin(17*u+1.)+.151*np.sin(63.*u)
    aa=.5*(a[:,1:]+a[:,:-1])
    def integrate(t):
        return np.column_stack((np.zeros(n),np.cumsum(t,axis=1)))*s/(n-1)
    x=integrate(np.cos(aa))
    x-=x[:,n//2,None]
    y=s*v
    z=integrate(np.sin(aa))
    z-=z.mean(axis=1,keepdims=True)
    # A gentle lopsided lay-down biases the first point of contact.
    z+=.096*v+.014*np.sin(9.*v+1.)+.024*u*v+.012*np.cos(7.*u+6.*v)
    z+=.023-z.min()
    p=np.stack((x,y,z),axis=-1)
    faces=[(i,i+1,i+1+n,i+n) for i in range(n*(n-1)) if i%n<n-1]
    me=bpy.data.meshes.new("Settle")
    me.from_pydata(p.reshape(-1,3).tolist(),[],faces)
    me.update()
    sheet=bpy.data.objects.new("Crimp",me)
    scene.collection.objects.link(sheet)
    sheet.shape_key_add(name="Basis")
    rest=sheet.shape_key_add(name="Flat")
    flat=np.stack((u*s,v*s,np.zeros_like(u)),axis=-1)
    rest.data.foreach_set("co",flat.ravel().astype(np.float32))
    mod=sheet.modifiers.new("Relax","CLOTH")
    cfg=mod.settings
    cfg.rest_shape_key=rest
    rest.value=0.
    sheet.active_shape_key_index=0
    cfg.quality=11
    cfg.mass=.014
    cfg.tension_stiffness=147.
    cfg.compression_stiffness=147.
    cfg.shear_stiffness=78.
    cfg.bending_stiffness=.39
    cfg.air_damping=.2
    cfg.time_scale=.69
    cc=mod.collision_settings
    cc.use_self_collision=True
    cc.collision_quality=4
    cc.distance_min=.0032
    cc.self_distance_min=.005
    cc.self_friction=9.
    P=np.empty(n*n*3,np.float32)
    for frame in range(1,67):
        scene.frame_set(frame)
        obj=sheet.evaluated_get(bpy.context.evaluated_depsgraph_get())
        obj.data.vertices.foreach_get("co",P)
        if frame%6==1:
            print("CHECK SIM",frame,np.min(P[2::3]),np.max(P[2::3]),flush=True)
    settled=P.reshape(n,n,3).astype(float)/SCALE
    print("CHECK RANGE",np.ptp(settled,axis=(0,1)))
    for k in range(2):
        lengths=np.linalg.norm(np.diff(settled,axis=k),axis=2)*(n-1)/SIDE
        print("CHECK WIDTH",np.round(np.percentile(lengths,[0,5,50,95,100]),3))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return settled


def ease(points,count=180):
    # Reproject rest lengths and shear on the coarse drape, not the dense render mesh.
    length=SIDE/(len(points)-1)
    p=points.copy()
    links=[(p[:,:-1],p[:,1:],length,.213),
           (p[:-1],p[1:],length,.213),
           (p[:-1,:-1],p[1:,1:],length*2**.5,.165),
           (p[1:,:-1],p[:-1,1:],length*2**.5,.165)]
    for i in range(count):
        for q,r,d,m in links:
            delta=r-q
            corr=m*(1.-d/np.maximum(1e-8,np.linalg.norm(delta,axis=2,keepdims=True)))*delta
            q+=corr
            r-=corr
        p[:,:,2]=np.maximum(p[:,:,2],.001)
    return p

def refine(p,rate=4):
    # Bicubic. Extrapolate both edges, avoiding shrinkage at the four corners.
    for k in range(2):
        a=p.swapaxes(k,0)
        t=np.linspace(0.,len(a)-1,1+rate*(len(a)-1))
        i=np.minimum(np.floor(t).astype(int),len(a)-2)
        u=(t-i)[:,None,None]
        b=np.concatenate(((2*a[0]-a[1])[None],a,(2*a[-1]-a[-2])[None]))
        A,B,C,D=[b[i+j] for j in range(4)]
        p=(B+.5*u*((C-A)+u*((2*A-5*B+4*C-D)+u*(-A+3*B-3*C+D)))).swapaxes(k,0)
    return p


def distribute(p):
    u=np.linspace(0,1,len(p))
    out=np.empty_like(p)
    for i,row in enumerate(p):
        d=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(row,axis=0),axis=1))]
        for j in range(3):
            out[i,:,j]=np.interp(u*d[-1],d,row[:,j])
    return out
