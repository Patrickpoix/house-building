"""Pinna H01. Open-back stereo headset in a neutral upright presentation pose."""
from math import pi,cos,sin
from mathutils import Matrix,Vector
from pathlib import Path
import sys
import numpy as np
import bpy

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from orbifolia import sweep
from lune import surface
from meridian import metal,turn,profile
from worsted import plain
from headpad import textiles

ASSET="Pinna-H01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
W,H=86.,52.8
TAU=2*pi


def place(side,x,y,z):
    return np.stack(np.broadcast_arrays(side*(W+z),x,H+side*y),axis=-1)*.001


def power(a,e):
    return np.sign(a)*np.abs(a)**e


def cushion(side,mat,hem):
    """Compress the pile into the attachment collar. Bias crease depth to the inside."""
    n,m=480,76
    a=TAU*np.arange(n)[None,:]/n
    b=TAU*np.arange(m)[:,None]/m
    profile=power(np.cos(b),.814)
    cross=power(np.sin(b),.792)
    rng=np.random.default_rng(227+side)
    gathers=.114*np.sin(71*a+3.1*np.cos(17*a)+cross)
    for k in range(52):
        phase=(k+rng.uniform(-.34,.34))*TAU/52+cross*rng.uniform(-.051,.051)
        fold=1.-np.cos(a-phase)
        width=rng.uniform(.009,.022)
        gathers+=rng.uniform(.49,1.47)*(.34*np.exp(-fold/(3.3*width**2))
                                        -np.exp(-fold/(.52*width**2)))
    radius=10.08+.26*np.sin(7*a)+gathers*(.56-.39*profile)*(.29+.71*cross**2)
    depth=-20.+11.9*cross+.32*np.cos(a*3)*np.maximum(0,-cross)
    y=(32.46+radius*profile)*np.cos(a)
    z=(41.48+radius*profile)*np.sin(a)
    pts=place(side,y,z,depth)
    ids=np.arange(m*n).reshape(m,n)
    next_row=np.roll(ids,-1,0)
    quads=np.stack((ids,np.roll(ids,-1,1),np.roll(next_row,-1,1),next_row),axis=-1)
    # Four wraps around the ear and one around the section, with no interpolation
    # across UV seams. Edges are joined geometrically and can be edited directly.
    uv=np.stack(np.broadcast_arrays(4*np.arange(n+1)[None,:]/n,
                                    np.arange(m+1)[:,None]/m),axis=-1)
    corners=np.stack((uv[:-1,:-1],uv[:-1,1:],uv[1:,1:],uv[1:,:-1]),axis=2)
    surface("Memory foam / gathered pile",pts.reshape(-1,3).tolist(),
            quads.reshape(-1,4).tolist(),corners,mat)
    b=TAU*np.arange(14)[:,None]/14
    r=10.02+.26*np.sin(7*a)+.42*np.cos(b)
    p=place(side,(32.46+r)*np.cos(a),(41.48+r)*np.sin(a),-20+.45*np.sin(b))
    ids=np.arange(14*n).reshape(14,n)
    nx=np.roll(ids,-1,0)
    f=np.stack((ids,np.roll(ids,-1,1),np.roll(nx,-1,1),nx),axis=-1)
    surface("Outer welt",p.reshape(-1,3).tolist(),f.reshape(-1,4).tolist(),
            np.tile([(0,0),(1,0),(1,1),(0,1)],(14*n,1)),hem)


def disk(side,r,z,mat):
    backing=turn("Acoustic scrim",[(r-.8,z-.51),(r,z-.45),(r,z+.45),(r-.8,z+.51)],
                 mat,origin=(side*W,0,H),axis=(side,0,0),count=192)
    backing.scale.x=1.2
    # True planar UVs on both sides; the exposed portion reveals the woven backing.
    me=backing.data
    xyz=np.asarray([v.co for v in me.vertices])
    uv=xyz[:,:2]*[1.2/.036,1/.036]
    me.uv_layers.active.data.foreach_set("uv",uv[np.array([l.vertex_index for l in me.loops])].astype(np.float32).ravel())


def grille(side,mat):
    """Open radial air gaps. Perforations are modelled rather than drawn."""
    count,m,n=72,32,12
    angle=TAU*np.arange(count)[:,None,None]/count
    q=np.linspace(0,1,m)[None,:,None]
    t=TAU*np.arange(n)[None,None,:]/n
    radius=8.3+29.52*q
    tangent=angle+.298*q-.143*q*q+(.228+.404*q)*power(np.cos(t),.64)/radius
    depth=11.75-2.94*q*q+.61*power(np.sin(t),.68)
    pts=place(side,radius*np.cos(tangent),1.2*radius*np.sin(tangent),depth)
    ids=np.arange(count*m*n).reshape(count,m,n)
    a,b=ids[:,:-1],ids[:,1:]
    faces=np.stack((a,np.roll(a,-1,axis=2),np.roll(b,-1,axis=2),b),axis=-1).reshape(-1,4)
    uv=[np.tile([(0,0),(1,0),(1,1),(0,1)],(len(faces),1))]
    faces=faces.tolist()
    for k,sign in ((0,-1),(-1,1)):
        tri=np.asarray([(0,j,j+1) for j in range(1,n-1)])
        faces.extend(ids[:,k,::sign][:,tri].reshape(-1,3).tolist())
        uv.append(np.tile([(0,0),(1,0),(.5,1)],(count*len(tri),1)))
    surface("Seventy-two forming ribs",pts.reshape(-1,3).tolist(),faces,
            np.vstack(uv),mat)


def cup(side,m):
    def ring(name,section,mat,hollow=True):
        item=turn(name,section,mat,hollow=hollow,origin=(side*W,0,H),axis=(side,0,0),count=192)
        item.scale.x=1.2
        return item
    cushion(side,m["pile"],m["piping"])
    ring("Inner baffle",[(22.,-9.8),(39.,-9.8),(41.8,-9.25),(42.4,-8.4),
         (42.4,-7.6),(41.8,-7.3),(22.,-7.3)],m["iron"])
    shell=ring("Ear shell",[(37.3,-7.5),(41.,-7.5),(42.67,-7.4),(43.43,-6.84),(44.,-4.1),
         (44.,3.8),(43.91,4.5),(43.5,5.4),(42.8,6.4),(41.25,7.7),(39.38,8.59),
         (37.32,8.72),(37.03,8.4),(37.03,6.93),(37.3,6.72)],m["bronze"])
    ring("Isolator",[(42.,-7.68),(42.7,-7.68),(43.41,-7.45),(43.41,-6.81),
         (43.27,-6.74),(42.,-6.65)],m["iron"])
    ring("Grille surround",[(36.88,8.02),(37.5,8.02),(38.48,8.46),(38.58,8.96),
         (38.44,9.32),(37.61,9.66),(37.11,9.66),(36.88,9.42)],m["iron"])
    ring("Reveal",[(37.53,9.64),(37.98,9.5),(37.98,9.67),(37.53,9.73)],m["gold"])
    disk(side,38.7,-8.24,m["scrim"])
    disk(side,37.62,6.28,m["scrim"])
    grille(side,m["blade"])
    ring("Grille centre",[(7.65,10.77),(8.68,11.08),(8.87,11.27),(8.87,12.15),
         (8.68,12.51),(8.13,12.68),(7.9,12.68),(7.79,12.44)],m["gold"])
    ring("Inlaid medallion",[(7.31,10.94),(7.96,11.32),(7.96,12.45),(7.53,12.79),
         (6.,12.91),(1.,13.07)],m["iron"],False)
    for j in (-1,1):
        axle=(0,j,0)
        turn("Trunnion",[(2.82,43.42),(3.65,43.72),(3.65,46.69),(2.57,46.69),
             (2.57,51.12),(3.82,51.12),(4.01,51.32),(4.01,51.97),(3.74,52.21),
             (2.88,52.23)],m["iron"],origin=(side*W,0,H),axis=axle)
        turn("Pivot inlay",[(1.44,52.22),(2.64,52.22),(2.56,52.34),(1.54,52.34)],
             m["gold"],origin=(side*W,0,H),axis=axle,hollow=True,count=80)
    # Recessed socket for a detachable cable. Cables are not part of the accessory.
    axis=(0,-.8,-.6)
    # Form a real opening through the drum before inserting the insulating sleeve.
    here=Vector((side*W,0,H))+Vector(axis)*44.
    bpy.ops.mesh.primitive_cylinder_add(vertices=96,radius=.00292,depth=.022,location=.001*here)
    cutter=bpy.context.object
    cutter.data.uv_layers.active.name="Cut"
    cutter.data.polygons.foreach_set("use_smooth",np.ones(len(cutter.data.polygons),bool))
    cutter.rotation_euler=Vector((0,0,1)).rotation_difference(Vector(axis)).to_euler()
    bpy.context.view_layer.objects.active=shell
    cut=shell.modifiers.new("Socket bore","BOOLEAN")
    cut.object=cutter
    cut.operation="DIFFERENCE"
    cut.solver="EXACT"
    bpy.ops.object.modifier_apply(modifier=cut.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    tri=shell.modifiers.new("Resolve aperture","TRIANGULATE")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    # The hidden wall of the aperture must not pull the satin highlight inward.
    # Prescribe a radial normal at each lip vertex on the cylindrical land.
    mesh=shell.data
    normals=[]
    for v in mesh.vertices:
        x,y,z=v.co
        if abs(z)<.0031 and x*x+y*y>.0439**2:
            normals.append(Vector((x,y,0)).normalized())
        else:
            normals.append(v.normal.copy())
    mesh.normals_split_custom_set_from_vertices(normals)
    turn("Mini jack collar",[(1.86,41.24),(2.89,41.24),(2.89,45.67),
         (3.34,45.67),(3.34,48.33),(3.18,48.67),(2.91,48.74),
         (1.99,48.74),(1.86,48.53)],m["iron"],
         origin=(side*W,0,H),axis=axis,hollow=True,count=96)
    turn("Socket contact",[(1.8,41.59),(1.89,41.59),(1.91,48.49),(1.8,48.53)],
         m["gold"],origin=(side*W,0,H),axis=axis,hollow=True,count=96)
    turn("Socket well",[(.58,41.29),(1.91,41.29),(1.91,41.67),(1.66,41.74)],
         m["piping"],origin=(side*W,0,H),axis=axis,count=96)


def rounded(name,center,x,y,half_width,half_depth,mat,repeat=0,n=28):
    t=TAU*np.arange(n)/n
    u=half_width*power(np.cos(t),.46)
    v=half_depth*power(np.sin(t),.46)
    rings=center[:,None,:]+x[:,None,:]*u[None,:,None]+y[:,None,:]*v[None,:,None]
    obj=sweep(name,.001*rings,mat)
    if repeat:
        row=np.r_[0,np.linalg.norm(np.diff(center,axis=0),axis=1).cumsum()]/repeat
        col=np.r_[0,np.hypot(np.diff(np.r_[u,u[0]]),np.diff(np.r_[v,v[0]])).cumsum()]/repeat
        atlas=np.stack(np.meshgrid(col,row),axis=-1)
        cells=np.stack((atlas[:-1,:-1],atlas[:-1,1:],atlas[1:,1:],atlas[1:,:-1]),axis=2)
        layer=obj.data.uv_layers.active
        uv=np.empty(len(layer.data)*2,np.float32)
        layer.data.foreach_get("uv",uv)
        uv[:cells.size]=cells.ravel()
        layer.data.foreach_set("uv",uv)
    return obj


def bridge(m):
    for side in (-1,1):
        u=np.linspace(-pi/2+.058,pi/2-.058,111)
        center=np.stack((np.full(len(u),side*W),49*np.sin(u),H+60*np.cos(u)),axis=1)
        x=np.tile([-1.,0.,0.],(len(u),1))
        normal=np.stack((np.zeros_like(u),np.sin(u)/49,np.cos(u)/60),axis=1)
        normal/=np.linalg.norm(normal,axis=1,keepdims=True)
        rounded("Fork",center,x,normal,3.52,2.09,m["iron"])
        for j in (-1,1):
            turn("Bearing eye",[(2.625,46.68),(4.2,46.68),(4.65,46.97),
                 (4.66,50.72),(4.26,51.11),(2.625,51.11)],
                 m["iron"],origin=(side*W,0,H),axis=(0,j,0),hollow=True)
        for z,thick,mat in ((110.,6.73,m["iron"]),(116.7,1.26,m["gold"]),
                            (117.93,11.07,m["iron"])):
            hull=[(side*(W+a),b) for a,b in ((-8.8,-9.8),(-6.43,-13.2),(3.84,-13.2),
                  (6.2,-10.62),(6.2,10.62),(3.84,13.2),(-6.43,13.2),(-8.8,9.8))]
            profile("Adjuster housing",hull,thick,z,mat,.286)
        for y in (-6.,6.):
            turn("Flush rivet",[(1.22,6.18),(1.69,6.21),(1.72,6.29),(1.53,6.45),(.87,6.49)],
                 m["bronze"],origin=(side*W,y,123.53),axis=(side,0,0),count=64)
        letter=[(-1.6,2.34),(-.99,2.34),(-.99,-1.72),(1.54,-1.72),
                (1.54,-2.34),(-1.6,-2.34)] if side<0 else [
                (-1.72,-2.34),(-1.72,2.34),(.78,2.34),(1.61,1.62),
                (1.61,.37),(.8,-.37),(.493,-.37),(.401,-.48),(1.75,-2.34),(.92,-2.34),
                (-.55,-.37),(-.92,-.37),(-.92,.22),(.54,.22),(.99,.64),
                (.99,1.37),(.54,1.76),(-1.12,1.76),(-1.12,-2.34)]
        glyph=profile("Channel mark",letter,.074,0,m["gold"],.016)
        glyph.rotation_euler=Matrix(((0,0,side),(side,0,0),(0,1,0))).to_euler()
        glyph.location=(side*(W+6.165)*.001,0,.12336)
    t=np.linspace(-pi/2,pi/2,177)
    x=np.tile([0.,1.,0.],(len(t),1))
    normal=np.stack((np.sin(t),np.zeros_like(t),np.cos(t)),axis=1)
    def band(rise,r,y=0.):
        return np.stack((r*np.sin(t),np.full_like(t,y),126.+rise*np.cos(t)),axis=1)
    for edge in (-1,1):
        rounded("Spring bow",band(89.,W,7.94*edge),x,normal,3.46,.861,m["bronze"])
    end=np.sin(t)**8
    width=1-.26*end
    arc=band(68.,79.+4.1*end)
    rounded("Suspended fabric sling",arc,x*width[:,None],normal,12.97,2.86,m["pile"],75.)
    for sign in (-1,1):
        rounded("Sling border",arc+x*(12.82*sign*width[:,None]),x,normal,.54,.651,m["piping"],n=12)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    pile,scrim=textiles(out)
    mats=dict(pile=pile,scrim=scrim,iron=metal("Ink / alloy",(.056,.061,.069),.352),
              blade=metal("Oxide / satin",(.205,.192,.167),.347),
              piping=plain("Graphite cord",(.025,.027,.028),.784),
              bronze=metal("Brushed chestnut",(.397,.222,.137),.34),
              gold=metal("Warm trim",(.602,.435,.242),.275))
    for side in (-1,1):
        cup(side,mats)
    bridge(mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
                              export_texcoords=True,export_normals=True,export_tangents=True,
                              export_materials="EXPORT",export_image_format="AUTO")
    print("BUILT",ASSET,flush=True)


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
