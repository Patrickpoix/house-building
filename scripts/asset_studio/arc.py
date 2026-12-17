"""Arc S01 / a tensioned saddle-hide sling over twin rails. Independent asset, metres."""
from pathlib import Path
import sys
from math import pi, sin, cos
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
PROJECT=Path.cwd()
sys.path[:0]=[str(HERE),str(PROJECT/"scripts")]
from hide import full_grain,TILE
from lune import surface
from worsted import plain
from orbifolia import sweep
from meridian import turn,metal

ASSET="Arc-S01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
TAU=2*pi
FRONT=np.array([-.320,.416])
HEAD=np.array([.347,.802])
RADIUS=.016
HALF=.002
SPAN=.312
RAIL=.341
X=np.array([1.,0.,0.])


def spine():
    """Solve offset tangent points against the roller radii, then sample by arc length."""
    a=.263
    radius=RADIUS+HALF
    left,right=FRONT.copy(),HEAD.copy()
    for _ in range(12):
        dy,dz=right-left
        y0=(left[0]+right[0])/2-a*np.arcsinh(dz/(2*a*np.sinh(dy/(2*a))))
        args=(np.array([left[0],right[0]])-y0)/a
        angles=np.arctan(np.sinh(args))
        left,right=np.stack((FRONT,HEAD))+radius*np.stack((-np.sin(angles),np.cos(angles)),axis=1)
    z0=left[1]-a*(np.cosh(args[0])-1)
    t=np.linspace(0,1,249)
    s0,s1=a*np.sinh(args)
    q=np.arcsinh((s0+(s1-s0)*t)/a)
    center=np.column_stack((y0+a*q,z0+a*(np.cosh(q)-1)))
    if np.max(abs(center[[0,-1]]-[left,right]))>1e-7:
        raise ValueError("Roll tangency")
    front=np.linspace(angles[0]+3.21,angles[0],36,endpoint=False)
    back=np.linspace(angles[1],angles[1]-3.21,37)[1:]
    wrap=lambda angle,at: at+radius*np.column_stack((-np.sin(angle),np.cos(angle)))
    pos=np.vstack((wrap(front,FRONT),center,wrap(back,HEAD)))
    pitch=np.r_[front,np.arctan(np.sinh(q)),back]
    normal=np.column_stack((np.zeros_like(pitch),-np.sin(pitch),np.cos(pitch)))
    locus=np.column_stack((np.zeros(len(pos)),pos))
    depth=np.r_[np.zeros(len(front)),np.sin(pi*t)**1.6,np.zeros(len(back))]
    arclength=np.r_[0,np.linalg.norm(np.diff(locus,axis=0),axis=1).cumsum()]
    print("CATENARY", "tangent error",np.max(abs(center[[0,-1]]-[left,right])),
          "neutral length",arclength[-1],"seat",z0,flush=True)
    return locus,normal,depth,arclength


def cut(locus,normal,depth,arc,u):
    # Return the unoccupied cut: short edge turn-in and center settling, fixed at both ends.
    s=(arc/arc[-1])[:,None]
    lift=depth[:,None]
    span=SPAN-.020*lift
    au=np.abs(u)
    dist=span*(1-au)
    settle=-.022*lift*(1-u*u)
    seam=-.00032*np.exp(-((dist-.008)/.00185)**2)-.00022*np.exp(-((dist-.014)/.0017)**2)
    gather=0.
    for at in (.073,.927):
        g=(s-at)*np.sign(.5-at)
        fold=(dist-.019-.24*g)/(.013+.14*np.maximum(g,0))
        gather+=.0043*(np.exp(-fold**2)-.57*np.exp(-((fold-1.6)/.95)**2))*np.exp(-(g/.122)**2)
    turn_in=lift*(.003*au**7+.0024*au**4*np.cos(3*pi*s))
    delta=settle+turn_in+gather*np.minimum(1,lift*7)
    mid=locus[:,None,:]+(span*u)[:,:,None]*X+normal[:,None,:]*delta[:,:,None]
    bevel=np.clip((.00065-dist)/.00065,0,1)
    face=mid+normal[:,None,:]*(HALF+seam-.00039*bevel**2)[:,:,None]
    backing=mid-normal[:,None,:]*(HALF-.00039*bevel**2)[:,:,None]
    return face,backing


def panel(info,grain,lining,edge):
    locus,normal,depth,arc=info
    margin=np.array([0,.0002,.00055,.0012,.003,.005,.006,.007,.008,.009,
                     .010,.012,.013,.014,.015,.016,.018,.021,.025,.030])
    u=np.r_[-1+margin/SPAN,np.linspace(-.887,.887,85),1-margin[::-1]/SPAN][None,:]
    face,back=cut(*info,u)
    n,m=face.shape[:2]
    count=n*m
    verts=np.vstack((face.reshape(-1,3),back.reshape(-1,3))).tolist()
    faces,uv=[],[]
    for offset in (0,count):
        for i in range(n-1):
            for j in range(m-1):
                a=i*m+j+offset
                quad=(a,a+1,a+m+1,a+m)
                if offset:
                    quad=quad[::-1]
                faces.append(quad)
                uv.extend(((u[0,k%m]+1)*SPAN/TILE,arc[(k%count)//m]/TILE) for k in quad)
    boundary=[*range(m),*(i*m+m-1 for i in range(1,n)),*range(count-2,count-m-1,-1),
              *(i*m for i in range(n-2,0,-1))]
    for i,j in zip(boundary,boundary[1:]+boundary[:1]):
        faces.append((i,i+count,j+count,j))
        uv.extend(((0,0),(0,1),(1,1),(1,0)))
    hide=surface("01 / Saddle cut",verts,faces,uv,grain)
    hide.data.materials.append(lining)
    hide.data.materials.append(edge)
    step=(n-1)*(m-1)
    for poly in hide.data.polygons:
        poly.material_index=min(2,poly.index//step)
    return hide


def seams(info,thread):
    locus,normal,depth,arc=info
    # Keep stitch length approximately constant even where the width contracts.
    sides=[]
    for sign in (-1,1):
        for inset in (.008,.014):
            u=sign*(1-inset/(SPAN-.020*depth[:,None]))
            face,_=cut(*info,u)
            sides.append(face[:,0])
    verts,faces,uv=[],[],[]
    for path in sides:
        distances=np.r_[0,np.linalg.norm(np.diff(path,axis=0),axis=1).cumsum()]
        centers=np.arange(.004,distances[-1]-.003,.0052)
        samples=np.linspace(-.5,.5,7)
        d=centers[:,None]+samples*.0046
        pos=np.stack([np.interp(d,distances,col) for col in path.T],axis=2)
        vectors=np.stack([np.interp(d,distances,col) for col in normal.T],axis=2)
        pos+=(.00022-.00059*(2*samples[None,:])**6)[:,:,None]*vectors
        tangent=np.gradient(pos,axis=1)
        tangent/=np.linalg.norm(tangent,axis=2,keepdims=True)
        across=np.cross(vectors,tangent)
        across/=np.linalg.norm(across,axis=2,keepdims=True)
        up=np.cross(tangent,across)
        angles=np.arange(6)*TAU/6
        grid=pos[:,:,None,:]+.00031*(across[:,:,None,:]*np.cos(angles)[None,None,:,None]
                                  +up[:,:,None,:]*np.sin(angles)[None,None,:,None])
        for run in grid:
            o=len(verts)
            verts.extend(run.reshape(-1,3).tolist())
            for k in range(6):
                for j in range(6):
                    base=o+k*6
                    h=(j+1)%6
                    faces.append((base+j,base+h,base+h+6,base+j+6))
                    uv.extend(((0,0),(1,0),(1,1),(0,1)))
            for k in (0,6):
                loop=tuple(o+k*6+j for j in range(6))
                if k==0:
                    loop=loop[::-1]
                for j in range(1,5):
                    faces.append((loop[0],loop[j],loop[j+1]))
                    uv.extend(((0,0),(1,0),(0,1)))
    return surface("02 / Four lockstitch rows",verts,faces,uv,thread)


def frame(enamel,bronze,shoe):
    # Two bent side members. The cross-rails carry the weight, not the thin cosmetic caps.
    def segment(p0,p1,p2,p3,n):
        u=np.linspace(0,1,n+1)[:,None]
        return (1-u)**3*p0+3*(1-u)**2*u*p1+3*(1-u)*u*u*p2+u**3*p3
    low=np.array([-.293,.018])
    high=np.array([.235,.018])
    rail=np.vstack((segment(FRONT,[-.339,.284],[-.361,.146],[-.361,.081],28),
                    segment([-.361,.081],[-.361,.046],[-.336,.018],low,16)[1:],
                    segment(low,[-.145,.018],[.090,.018],high,14)[1:],
                    segment(high,[.284,.018],[.299,.049],[.302,.090],16)[1:],
                    segment([.302,.090],[.311,.248],[.334,.627],HEAD,38)[1:]))
    curve=np.column_stack((np.zeros(len(rail)),rail))
    axis=np.gradient(curve,axis=0)
    axis/=np.linalg.norm(axis,axis=1)[:,None]
    other=np.cross(axis,X)
    for sign in (-1,1):
        rings=[p+X*(sign*RAIL)+.012*np.stack(
                [X*cos(a)+v*sin(a) for a in np.arange(36)*TAU/36]) for p,v in zip(curve,other)]
        sweep("03 / Bent runner "+str(sign),rings,enamel)
        for at in (-.266,.210):
            turn("04 / Elastomer glide",[(9,0),(11,0),(12,1),(12,4.6),(10,6.3),(7,7.6)],
                 shoe,origin=(sign*RAIL*1000,at*1000,0),count=48)
    for label,(y,z) in (("05 / Foot roller",FRONT),("06 / Head roller",HEAD)):
        at=(0,y*1000,z*1000)
        turn(label,[(13.7,-356),(15.2,-355.6),(16,-354.5),(16,354.5),(15.2,355.6),(13.7,356)],
             enamel,origin=at,axis=(1,0,0))
        for sign in (-1,1):
            turn("07 / Bearing trim",[(8.8,355.8),(12.2,355.8),(12.3,356.6),(11.5,357.22),
                 (8.9,357.3)],bronze,origin=at,axis=(sign,0,0))
            turn("08 / Recessed fixing",[(2,357.21),(5.5,357.21),(5.5,357.61),
                 (4.9,358),(2,358)],enamel,origin=at,axis=(sign,0,0),count=48)
    turn("09 / Rear stretcher",[(6.8,-337),(8.1,-335),(8.1,335),(6.8,337)],enamel,
         origin=(0,306,161),axis=(1,0,0),count=48)


def anchors(info,bronze):
    path,normal,depth,arc=info
    for k in (5,-6):
        for x in (-.283,-.170,-.057,.057,.170,.283):
            location=path[k]+x*X
            turn("10 / Saddle stud",[(1.9,-3),(2.7,-3),(2.7,1.6),(4.81,1.96),
                 (4.72,2.46),(4.24,2.87),(2.7,3.06),(1.1,3.11)],bronze,
                 origin=tuple(1000*location),axis=tuple(normal[k]),count=40)


def check_sling(scene):
    """Evaluate interfaces in world space; parts have different origins and orientations."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    meshes=[o for o in scene.objects if o.type=="MESH"]
    points={o.name:[o.matrix_world @ v.co for v in o.data.vertices] for o in meshes}
    trees={o.name:BVHTree.FromPolygons(points[o.name],[tuple(p.vertices) for p in o.data.polygons])
           for o in meshes}
    group=lambda key:[name for name in trees if name.startswith(key+" /")]
    contact=lambda a,b:bool(trees[a].overlap(trees[b]))
    legs=group("03")
    rollers=group("05")+group("06")
    panel=group("01")[0]
    studs=group("10")
    pads=group("04")
    checks=(len(pads)==4 and all(abs(min(v.z for v in points[p]))<1e-6 for p in pads),
            all(any(contact(p,l) for l in legs) for p in pads),
            len(legs)==len(rollers)==2 and all(contact(r,l) for r in rollers for l in legs),
            len(studs)==12 and all(contact(k,panel) and any(contact(k,r) for r in rollers)
                                   for k in studs),
            all(contact(group("09")[0],l) for l in legs),
            not any(contact(panel,l) for l in legs))
    if not all(checks):
        raise ValueError(("Sling contact failure", checks))
    yz=np.asarray([tuple(p)[1:] for p in points[panel]])
    for center in (FRONT,HEAD):
        radius=np.linalg.norm(yz-center,axis=1).min()
        if abs(radius-RADIUS)>1e-5:
            raise ValueError("Roll contact radius differs from neutral cut")
    print("SLING QA",checks,flush=True)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    enamel=metal("Blued steel",(.067,.080,.088),.36)
    bronze=metal("Satin bronze",(.53,.267,.123),.33)
    shoe=plain("Quiet feet",(.026,.025,.025),.85)
    grain=full_grain(out)
    lining=grain.copy()
    lining.name="Chestnut / split backing"
    tree=lining.node_tree
    bs=tree.nodes["Principled BSDF"]
    for key in ("Base Color","Roughness"):
        tree.nodes.remove(bs.inputs[key].links[0].from_node)
    bs.inputs["Base Color"].default_value=(.161,.058,.023,1)
    bs.inputs["Roughness"].default_value=.74
    bs.inputs["Coat Weight"].default_value=0
    bs.inputs["Sheen Weight"].default_value=.19
    edge=plain("Waxed edges",(.078,.024,.009),.51)
    thread=plain("Saddle flax",(.651,.454,.245),.83,.088)
    info=spine()
    panel(info,grain,lining,edge)
    seams(info,thread)
    frame(enamel,bronze,shoe)
    anchors(info,bronze)
    check_sling(bpy.context.scene)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",out,flush=True)


if __name__=="__main__":
    tag=sys.argv[sys.argv.index("--")+1]
    assert tag.startswith("r") and tag[1:].isdigit()
    assert (PROJECT/"scripts"/"texture_a019_study.py").is_file()
    ROOT.mkdir(exist_ok=True,parents=True)
    marker=ROOT/".gitignore"
    if not marker.exists():
        with marker.open("x",encoding="ascii") as guard:
            guard.write("*\n")
    if marker.read_text(encoding="ascii").strip()!="*":
        raise ValueError("Expected local-only asset namespace")
    output=ROOT/tag
    output.mkdir(parents=True,exist_ok=False)
    build(output)
