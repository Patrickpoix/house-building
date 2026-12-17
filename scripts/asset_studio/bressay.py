"""Bressay T05: a porous heather-wool neck warmer with individually resolved, compressible yarn."""
from pathlib import Path
import sys,json
from math import pi
import bpy,numpy as np
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from yarn_course import W,COURSES,SIDES,shade,basis,unit,drawrings
from camera_finish import material
from hide import lattice
ASSET="Bressay-T05";ROOT=PROJECT/"assets"/"Studio"/ASSET;REPEAT=61.92

def staples(rng,n):
    # Dye individual short staple marks in unspun coordinates (5.3 x 61.92 mm).
    # A periodic twist later carries these into each ply; they are not evenly spaced stripe lines.
    mix=np.zeros((n,n,3),np.float32);weight=np.zeros((n,n),np.float32);height=np.zeros((n,n),np.float32)
    dyes=np.array([[.748,.585,.438],[.411,.277,.257],[.624,.364,.275],[.680,.597,.516],[.450,.402,.367]],np.float32)
    for i in range(3990):
        x0,y0=rng.random(2)*[5.3,REPEAT];L=rng.uniform(.37,2.72);R=rng.uniform(.008,.028)
        bend=rng.uniform(-.083,.083);tilt=rng.uniform(-.105,.105)
        w=abs(bend)+abs(tilt)*L+3*R
        lx=int((x0-w)*n/5.3);hx=int((x0+w)*n/5.3)+2;ly=int((y0-L-.06)*n/REPEAT);hy=int((y0+L+.06)*n/REPEAT)+2
        ix=np.arange(lx,hx);iy=np.arange(ly,hy)
        xx=(ix[None,:]+.5)*5.3/n-x0;yy=(iy[:,None]+.5)*REPEAT/n-y0
        v=yy/L;cap=np.clip(1.-v*v,0.,1.)
        side=xx-tilt*yy-bend*np.sin(pi*v)*cap
        alpha=np.exp(-(side/(R+.005))**2)*cap*rng.uniform(.36,.87)
        rank=np.ix_(iy%n,ix%n);dye=dyes[rng.choice(5,p=[.25,.16,.33,.09,.17])]
        mix[rank]+=alpha[...,None]*dye;weight[rank]+=alpha;height[rank]+=.0037*alpha
    # Row-wise periodic transport onto the cylindrical yarn.
    q=np.arange(n);shift=(np.arange(n)*6+.9*np.sin(2*pi*np.arange(n)/n)).astype(np.int32)
    ii=(q[None,:]-shift[:,None])%n;jj=q[:,None]
    return mix[jj,ii],weight[jj,ii],height[jj,ii]

def wool(out,edge=False):
    rng=np.random.default_rng(2807 if edge else 918)
    n=2048;q=(np.arange(n,dtype=np.float32)+.5)/n;u=q[None,:];v=q[:,None]
    fleck=lattice(rng,511);heather=lattice(rng,55);long=lattice(rng,167)
    phase=2*pi*(3.*u-18.*v);groove=(.5+.5*np.cos(phase))**2.4
    hairs=np.sin(2*pi*(34.*u-201.*v)+.37*long+.22*fleck);soft=np.maximum(0.,heather-.20)
    dye=np.array([.373,.247,.205] if edge else [.550,.343,.265],np.float32)
    cream=np.array([.793,.664,.535],np.float32)
    base=(dye+(cream-dye)*(.37*soft)[...,None])*(1.+.087*heather+.042*fleck-.093*groove+.025*hairs)[...,None]
    mix,sw,sh=staples(rng,n)
    blend=np.clip(sw*.85,0.,.90)
    base=base*(1.-blend[...,None])+mix/np.maximum(sw[...,None],.00003)*blend[...,None]
    mat=material(out,"Walnut heather edge" if edge else "Burnt sienna heather",base,.858+.037*fleck+.017*groove,
                 .0025*hairs-.0066*groove+.0036*fleck+sh,17.8)
    inp=mat.node_tree.nodes["Principled BSDF"].inputs;inp["Sheen Weight"].default_value=.24
    inp["Sheen Tint"].default_value=(.257,.141,.091,1.);inp["Sheen Roughness"].default_value=.67;inp["Specular IOR Level"].default_value=.172
    return mat

def tube(name,rings,arc,material,closed=False):
    count,sides,_=rings.shape;nextrow=count if closed else count-1
    a=np.arange(nextrow)[:,None];b=np.arange(sides)[None,:];ip=(b+1)%sides;ap=(a+1)%count
    quad=np.stack(np.broadcast_arrays(a*sides+b,a*sides+ip,ap*sides+ip,ap*sides+b),axis=-1).reshape(-1,4).astype(np.int32)
    v=rings.reshape(-1,3)
    uv=np.empty((nextrow,sides,4,2),np.float32)
    uv[:,:,0,0]=b/sides;uv[:,:,1,0]=(b+1)/sides;uv[:,:,2,0]=(b+1)/sides;uv[:,:,3,0]=b/sides
    uv[:,:,0,1]=arc[:nextrow,None]/REPEAT;uv[:,:,1,1]=arc[:nextrow,None]/REPEAT
    if closed:nxt=np.r_[arc[1:],arc[-1]+np.linalg.norm(rings[-1].mean(axis=0)-rings[0].mean(axis=0))]
    else:nxt=arc[1:]
    uv[:,:,2,1]=nxt[:,None]/REPEAT;uv[:,:,3,1]=nxt[:,None]/REPEAT
    indices=quad.ravel();tex=uv.reshape(-1,2);sizes=np.full(len(quad),4,np.int32)
    if not closed:
        centers=[len(v),len(v)+1];v=np.vstack([v,rings[0].mean(axis=0),rings[-1].mean(axis=0)])
        tris=[];tu=[];p=np.arange(sides)*2*pi/sides
        for k,(row,mid) in enumerate(zip([0,count-1],centers)):
            for i in range(sides):
                j=(i+1)%sides;face=[mid,row*sides+i,row*sides+j];coords=[(.5,.5),(.5+.46*np.cos(p[i]),.5+.46*np.sin(p[i])),(.5+.46*np.cos(p[j]),.5+.46*np.sin(p[j]))]
                if not k:face=face[::-1];coords=coords[::-1]
                tris.extend(face);tu.extend(coords)
        indices=np.r_[indices,np.asarray(tris,np.int32)];tex=np.vstack([tex,tu]).astype(np.float32)
        sizes=np.r_[sizes,np.full(2*sides,3,np.int32)]
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set("co",(.001*v).astype(np.float32).ravel())
    me.loops.add(len(indices));me.loops.foreach_set("vertex_index",indices)
    me.polygons.add(len(sizes));me.polygons.foreach_set("loop_start",np.r_[0,np.cumsum(sizes[:-1])].astype(np.int32))
    me.polygons.foreach_set("use_smooth",np.ones(len(sizes),np.bool_))
    me.update(calc_edges=True);layer=me.uv_layers.new(name="Ply");layer.data.foreach_set("uv",tex.ravel());me.materials.append(material)
    if me.validate():raise ValueError(("invalid yarn tube",name))
    ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob

def border_frames(which):
    # Three loosely twisted finishing cords. Each is a closed tube; no cap across the neck opening.
    count=W*32;a=np.arange(count)*2*pi/count;u=a/(2*pi)
    x=np.clip((u-.83)/.17,0.,1.);seam=x*x*(3.-2*x)
    d=np.minimum(u,1.-u)
    spiral=u-seam+.45*np.exp(-(d/.032)**2)
    v=((COURSES-.30 if which=="Neck" else -.47)+spiral)/COURSES
    _,up,n=basis(a,v);base=shade(a,v)
    rib=1.03*np.tanh(2.22*np.cos(2*pi*(u*W-.25)/4.))
    base+=n*rib[:,None]
    return u,base,n,up

def cord_centres(which,i):
    u,base,n,up=border_frames(which)
    angle=2*pi*62.0*u+i*2*pi/3.+.094*np.sin(u*2*pi*4.)
    p=base+.78*(np.cos(angle)[:,None]*n+np.sin(angle)[:,None]*up)
    return p,n

def borders(which,material):
    obs=[]
    for i in range(3):
        p,n=cord_centres(which,i)
        tangent=unit(np.roll(p,-1,axis=0)-np.roll(p,1,axis=0));sec=unit(np.cross(tangent,n));first=unit(np.cross(sec,tangent))
        t=2*pi*np.arange(8)/8.
        direction=first[:,None,:]*np.cos(t)[None,:,None]+sec[:,None,:]*np.sin(t)[None,:,None]
        arc=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        rad=.724*(1.-.047*(.5+.5*np.cos(3*t[None,:]-2*pi*arc[:,None]/3.44))**1.8)
        obs.append(tube(which+" binding "+str(i+1),p[:,None,:]+direction*rad[:,:,None],arc,material,True))
    return obs

def tucked(rings,path,n):
    extension=[];targets=[]
    for sign,(which,k,neighbor,station) in enumerate([("Hem",0,1,-24),("Neck",-1,-2,24)]):
        cord,_=cord_centres(which,0);target=cord[station];start=path[k];targets.append(target.tolist())
        forward=unit(start-path[neighbor]);q=np.linspace(0.,1.,19)[:,None]
        a=start;b=start+forward*1.94-n[k]*.28;c=target-n[k]*1.83;d=target
        pts=(1-q)**3*a+3*(1-q)**2*q*b+3*(1-q)*q*q*c+q**3*d
        tangent=unit(np.gradient(pts,axis=0))*(1 if sign else -1)
        across=unit(np.cross(tangent,n[k]));outward=unit(np.cross(across,tangent))
        al=np.arange(SIDES)*2*pi/SIDES;dr=outward[:,None,:]*np.cos(al)[None,:,None]+across[:,None,:]*np.sin(al)[None,:,None]
        rad=np.linalg.norm(rings[k]-start,axis=1)[None,:]*(1.-.78*(q*q*(3.-2*q)))
        rs=pts[:,None,:]+rad[:,:,None]*dr
        extension.append((pts[1:],rs[1:]))
    cp=np.vstack([extension[0][0][::-1],path,extension[1][0]])
    rr=np.concatenate([extension[0][1][::-1],rings,extension[1][1]])
    ac=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(cp,axis=0),axis=1))];ac-=ac[len(extension[0][0])]
    return rr,ac,targets

def halo(rings,path,mat,body):
    # Only the longer flyaway fibres are geometry; the dense short nap belongs to the PBR.
    # Sample the actual tube edge, not an ideal centreline radius, so compressed yarn stays attached.
    rng=np.random.default_rng(4137);count=3570;sid=5
    candidates=np.arange(1,len(path)-1);q=candidates/len(path)
    mass=.08+.92*(np.exp(-(q/.128)**2)+np.exp(-((1.-q)/.146)**2))
    ix=np.sort(rng.choice(candidates,count,replace=False,p=mass/mass.sum()))
    j=rng.integers(0,rings.shape[1],count);w=rng.uniform(.13,.87,count)[:,None];ii=np.arange(count)
    base=rings[ix,j]*(1.-w)+rings[ix,(j+1)%rings.shape[1]]*w;nn=unit(base-path[ix])
    tangent=unit(path[ix+1]-path[ix-1]);twist=unit(np.cross(nn,tangent))
    ang=rng.uniform(-.82,.82,count);along=unit(np.cos(ang)[:,None]*tangent+np.sin(ang)[:,None]*twist)
    along*=rng.choice([-1.,1.],count)[:,None]
    L=rng.uniform(.74,1.88,count);long=rng.random(count)<.09;L[long]*=1.38
    rise=rng.uniform(.24,.61,count);rise[long]*=1.18
    qs=np.array([0.,.25,.64,1.]);t=qs[None,:,None]
    points=base[:,None,:]+L[:,None,None]*t*along[:,None,:]+(-.028+rise[:,None,None]*L[:,None,None]*(t*.76+t*t*.24))*nn[:,None,:]
    points+=.16*L[:,None,None]*np.sin(pi*t)*twist[:,None,:]
    # Prove each root crosses the actual outer triangle, even on a compressed return.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update();tree=BVHTree.FromObject(body,bpy.context.evaluated_depsgraph_get())
    keep=[]
    for i in range(count):
        hp,nh,_,_=tree.find_nearest(Vector(base[i]*.001));h=np.asarray(hp)*1000.;normal=np.asarray(nh)
        if np.dot(normal,nn[i])<.49:continue
        points[i,0]=h-.071*normal;points[i,1]=h+.101*normal+.05*along[i]
        for j in (0,1):
            pp=Vector(points[i,j]*.001);v0,n0,_,_=tree.find_nearest(pp)
            signed=(pp-v0).dot(n0)
            if (j==0 and signed>-.000032) or (j==1 and signed<.000031):break
        else:keep.append(i)
    keep=np.asarray(keep,np.int32);points=points[keep];nn=nn[keep];ix=ix[keep]
    count=len(keep)
    tan=unit(np.gradient(points,axis=1));across=unit(np.cross(tan,nn[:,None,:]));out=unit(np.cross(across,tan))
    a=2*pi*np.arange(sid)/sid;d=out[:,:,None,:]*np.cos(a)[None,None,:,None]+across[:,:,None,:]*np.sin(a)[None,None,:,None]
    rad=rng.uniform(.012,.024,count)[:,None]*(1.-.68*qs[None,:]);v=points[:,:,None,:]+rad[:,:,None,None]*d
    # Joined buffers contain independent closed hair solids and are never used as a hidden support.
    template=[];tex=[]
    for q in range(3):
        for k in range(sid):
            h=(k+1)%sid;template.append([q*sid+k,q*sid+h,(q+1)*sid+h,(q+1)*sid+k])
            tex.extend([(k/sid,q/3),((k+1)/sid,q/3),((k+1)/sid,(q+1)/3),(k/sid,(q+1)/3)])
    # Each cap is a planar pentagon; a separate centre isn't needed.
    template.extend([list(reversed(range(sid))),list(range(3*sid,4*sid))])
    for cc in [a[::-1],a]:tex.extend(np.c_[.5+.45*np.cos(cc),.5+.45*np.sin(cc)].tolist())
    flat=np.asarray([k for f in template for k in f],np.int32);sizes=np.tile(np.array([len(f) for f in template],np.int32),count)
    ids=(flat[None,:]+(4*sid*np.arange(count,dtype=np.int32))[:,None]).ravel();uv=np.tile(np.asarray(tex,np.float32),(count,1))
    me=bpy.data.meshes.new("Spun flyaway fibres");me.vertices.add(v.size//3);me.vertices.foreach_set('co',(.001*v).astype(np.float32).ravel())
    me.loops.add(len(ids));me.loops.foreach_set("vertex_index",ids);me.polygons.add(len(sizes))
    me.polygons.foreach_set("loop_start",np.r_[0,np.cumsum(sizes[:-1])].astype(np.int32));me.polygons.foreach_set("use_smooth",np.ones(len(sizes),np.bool_))
    me.update(calc_edges=True);lay=me.uv_layers.new(name="Fibre");lay.data.foreach_set("uv",uv.ravel());me.materials.append(mat)
    if me.validate():raise ValueError("invalid flyaways")
    ob=bpy.data.objects.new("Sparse fibre halo",me);bpy.context.scene.collection.objects.link(ob)
    return ob,ix

def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local-only")
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    sienna=wool(out);edge=wool(out,True);rings,arc,path,n,_,_,stats=drawrings()
    ext,ac,targets=tucked(rings,path,n);body=tube('Continuous 36 turn yarn',ext,ac,sienna)
    from worsted import plain
    fluff=plain('Heather fibres',(.263,.138,.096),.87,.15);fuzz,ix=halo(rings,path,fluff,body)
    stats['tuck_endpoints_mm']=targets;stats['flyaways']=len(ix);stats['strand_with_tails_m']=float((ac[-1]-ac[0])/1000.)
    obs=[body,fuzz]+borders('Neck',edge)+borders('Hem',edge)
    low=1.
    for ob in obs:
        c=np.empty((len(ob.data.vertices),3),np.float32);ob.data.vertices.foreach_get("co",c.ravel());low=min(low,c[:,2].min())
    for ob in obs:ob.location.z=-float(low)+.000002
    stats["floor_shift_mm"]=-1000.*float(low);stats["borders"]="three twisted cords at each open edge"
    with (out/"construction.json").open("x") as fp:json.dump(stats,fp,indent=2)
    print("SPUN-YARN",json.dumps(stats),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    # Blender 5.2 exports static sheen tint without its weight. The BLEND is already saved;
    # normalise the temporary export graph to the glTF combined constant, keeping geometry intact.
    for mat in (sienna,edge,fluff):
        inp=mat.node_tree.nodes["Principled BSDF"].inputs;weight=inp["Sheen Weight"].default_value
        if weight>0.:
            tint=list(inp["Sheen Tint"].default_value);inp["Sheen Tint"].default_value=(*[weight*x for x in tint[:3]],1.)
            inp["Sheen Weight"].default_value=1.
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_texcoords=True,
        export_normals=True,export_tangents=True,export_materials="EXPORT",export_image_format="AUTO")
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
