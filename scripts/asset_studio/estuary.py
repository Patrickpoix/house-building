"""Estuary T01. One continuous folded wool sheet and separately plied fringes."""
from math import pi
from pathlib import Path
import sys

import bpy
import numpy as np

PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
import texture_a019_study as image
from worsted import plain
from lune import surface

ASSET="Estuary-T01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
W,L=1460.,1670.                   # developed dimensions, millimetres
A,R,H=3.4,7.2,3.0                 # two neutral-axis radii and half-thickness
U=745.
V=602.
B=V+pi*R+606.


def wool(name,dye,rough,fuzz):
    # glTF stores sheen colour, not a separate weight. Author the same product in both.
    mat=plain(name,dye,rough,1)
    mat.node_tree.nodes["Principled BSDF"].inputs["Sheen Tint"].default_value=(fuzz,fuzz,fuzz,1)
    return mat


def yarn(out):
    """Compose a full-length, non-repeating panel rather than painting over folds."""
    n=4096
    rng=np.random.default_rng(71)
    pos=(np.arange(n,dtype=np.float32)+.5)/n
    def ends(count,total):
        q=pos*count
        k=q.astype(np.int32)
        dye=np.tile([(.208,.305,.339)],(count,1)).astype(np.float32)
        d=(.5-abs(.5-(np.arange(count)+.5)/count))*total
        dye[d<17]=(.147,.200,.229)
        dye[(d>21)&(d<26)]=(.839,.786,.691)
        if total==L:
            dye[:]=(.358,.47,.476)
            dye[(d>37)&(d<97)]=(.914,.849,.743)
            dye[(d>44)&(d<50)]=(.651,.359,.203)
            dye[(d>101)&(d<107)]=(.871,.796,.678)
            dye[(d>133)&(d<157)]=(.155,.24,.255)
        dye*=rng.normal(1,.061,(count,1))
        return k,q-.5,dye[k],np.sqrt(1-((q-k-.5)/.537)**2).astype(np.float32)
    ii,u,a,f=ends(864,W)
    jj,v,b,g=ends(1008,L)
    first=np.cos((u[None,:]-jj[:,None]-.5)*(pi/2)).astype(np.float32)
    second=np.cos((ii[None,:]-v[:,None]-.5)*(pi/2)).astype(np.float32)
    warp=f[None,:]*(.134+.041*first)
    weft=g[:,None]*(.134-.041*second)
    melange=rng.normal(0,1,(n,n)).astype(np.float32)
    hair=melange+.61*np.roll(melange,(1,1),axis=(0,1))+.37*np.roll(melange,2,axis=1)
    h=np.maximum(warp,weft)+hair*.008
    flow=np.clip(.50+(warp-weft)*6.9,.04,.96)[...,None]
    color=a[None,:,:]*flow+b[:,None,:]*(1-flow)
    color*=(.739+1.41*h+.071*hair)[...,None]
    rough=np.clip(.91-.63*h+.022*hair,.62,.99)
    # A second UV set resolves yarn crowns; 8 x 9 repeats stay locked to the draft.
    side=2048
    pos=(np.arange(side,dtype=np.float32)+.5)/side
    i,s,_,f=ends(108,W)
    j,t,_,g=ends(112,L)
    fw=f[None,:]*(.157+.052*np.cos((s[None,:]-j[:,None]-.5)*(pi/2)))
    gw=g[:,None]*(.157-.052*np.cos((i[None,:]-t[:,None]-.5)*(pi/2)))
    noise=rng.normal(0,.012,(side,side)).astype(np.float32)
    h=np.maximum(fw,gw)+noise+.62*np.roll(noise,(1,1),axis=(0,1))
    du,dv=[(np.roll(h,1,axis=k)-np.roll(h,-1,axis=k))*side/(2*length)
           for k,length in ((1,W/8),(0,L/9))]
    normal=np.stack((du,dv,np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    mat=wool("Delta / brushed twill",(.063,.121,.149),.84,.125)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    old=image.RESOLUTION
    try:
        image.RESOLUTION=n
        for j,(slot,data) in enumerate((("Base Color",color),("Normal",normal*.5+.5),
                                        ("Roughness",rough))):
            node=tree.nodes.new("ShaderNodeTexImage")
            image.RESOLUTION=len(data)
            node.image=image.save_image("Delta_"+slot.replace(" ",""),np.clip(data,0,1),
                                         slot!="Base Color",output=out,pack=True)
            node.extension="EXTEND"
            node.location=(-850,470-340*j)
            y=node.outputs["Color"]
            if slot=="Normal":
                bump=tree.nodes.new("ShaderNodeNormalMap")
                uv=tree.nodes.new("ShaderNodeUVMap")
                uv.uv_map=bump.uv_map="Ply"
                uv.location=(-1125,72)
                tree.links.new(uv.outputs["UV"],node.inputs["Vector"])
                node.extension="REPEAT"
                bump.location=(-446,-145)
                tree.links.new(y,bump.inputs["Color"])
                y=bump.outputs["Normal"]
            tree.links.new(y,shader.inputs[slot])
    finally:
        image.RESOLUTION=old
    return mat


def relax(x,y,z):
    # A common smooth field maps the entire stack, including the tucked narrow edges.
    w=np.clip(z/41,0,1)
    lift=(4.6+3.7*np.sin(x*.022+y*.013)+2.8*np.cos(x*.036-y*.006)
          +1.3*np.cos(x*.097+y*.031)+1.4*np.sin(x*.027-y*.078))
    corner=20*np.exp(-((x+328)/73)**2-((y+114)/87)**2)
    ox=6.1*np.sin(y*.014+1.8*w)+10*w+1.1*np.cos(y*.093+x*.01)
    oy=(3.*np.cos(x*.027)+13*np.sin(x*.007+2*w)+.67*np.sin(x*.121+y*.02)
        +w*(18*np.sin(x*.009)+13))
    return .001*np.stack((x+ox,y+oy,z+w*(lift+corner+6.8*np.cos(x*.016-y*.018)*np.exp(-((x+110.)/226.)**2))),axis=-1)


def folded(u,v,d):
    alpha=np.clip((u-U)/A,0,pi)
    x=np.minimum(u,U)-374.+(A-d)*np.sin(alpha)-np.maximum(u-U-pi*A,0)
    slot=(d-A)*np.cos(alpha)
    # Alternate turns: the lower ply takes the longer route at the first fold.
    t=np.clip((v-V)/R,0,pi)
    s=np.clip((v-B)/R,0,pi)
    y=(300.-np.minimum(v,V)-(R-slot)*np.sin(t)+np.clip(v-V-pi*R,0,606)
       +(R+slot)*np.sin(s)-np.maximum(v-B-pi*R,0))
    z=H+A+R*(2-np.cos(t)-np.cos(s))+slot*np.cos(t)*np.cos(s)
    return x,y,z


def blanket(material):
    # Keep stripes on the developed sheet.
    us=np.unique(np.r_[np.linspace(0,U,136),np.linspace(U,U+pi*A,25),
                       np.linspace(U+pi*A,W,133)])
    vs=np.unique(np.r_[np.linspace(0,V,96),np.linspace(V,V+pi*R,27),
                       np.linspace(V+pi*R,B,138),np.linspace(B,B+pi*R,27),
                       np.linspace(B+pi*R,L,76)])
    uu,vv=np.meshgrid(us,vs)
    n=uu.size
    ij=np.arange(n).reshape(uu.shape)
    outer=np.r_[ij[0,:-1],ij[:-1,-1],ij[-1,:0:-1],ij[:0:-1,0]]
    p=ij[:-1,:-1].ravel()
    flat=np.stack((p,p+1,p+1+len(us),p+len(us)),axis=1)
    coords=[flat,flat[:,::-1]+n]
    chunks=[]
    cut=[]
    def add(which,angle):
        margin=2.38*(1.-np.cos(angle))
        u=np.clip(uu.ravel()[which],margin,W-margin)
        v=np.clip(vv.ravel()[which],margin,L-margin)
        chunks.append(relax(*folded(u,v,H*np.sin(angle))))
        # Preserve yarn density around the rounded hem; projected UVs stretch there.
        band=abs(angle)*2.72
        def hem(a,span):
            return (band+(a-margin)*(span-2*band)/(span-2*margin))/span
        cut.append(np.stack((hem(u,W),hem(v,L)),axis=-1))
    add(slice(None),-pi/2)
    add(slice(None),pi/2)
    prior=outer
    for j,a in enumerate(np.linspace(-pi/2,pi/2,9)[1:]):
        if j==7:
            ids=outer+n
        else:
            ids=2*n+j*len(outer)+np.arange(len(outer))
            add(outer,a)
        coords.append(np.stack((np.roll(prior,-1),prior,ids,np.roll(ids,-1)),axis=1))
        prior=ids
    faces=np.vstack(coords)
    atlas=np.vstack(cut)[faces]
    obj=surface("01 / Continuous throw",np.vstack(chunks).tolist(),faces.tolist(),atlas,material)
    tile=obj.data.uv_layers.new(name="Ply")
    tile.data.foreach_set("uv",(atlas*(8,9)).astype(np.float32).ravel())
    obj.data.uv_layers["Cut"].active_render=True
    obj.data.uv_layers.active_index=0
    return obj


def spun(out):
    # Build a tangent-space thread relief: irregular short filaments travel diagonally
    # around the ply, in the reverse direction from the larger two-strand twist.
    n=1024
    rng=np.random.default_rng(866)
    grain=rng.standard_normal((n,n),dtype=np.float32)
    r=np.arange(n,dtype=np.float32)/n
    drift=(r*6.4+.013*np.sin(2*pi*7*r)+.005*np.cos(2*pi*18*r))[:,None]
    field=sum(np.roll(grain,k,axis=0)*(6-abs(k)) for k in range(-5,6))*.055
    field=field[:,::4]
    p=(r[None,:]-drift)*field.shape[1]
    j=np.floor(p).astype(int)
    f=p-j
    rows=np.arange(n)[:,None]
    h=(1-f)*field[rows,j%256]+f*field[rows,(j+1)%256]
    fleck=.25*np.sin(2*pi*p/13)+.55*np.sin(2*pi*p/33)+.42*h+.10*grain
    h=.0062*h+.0031*np.sin(2*pi*p/13)
    a,b=[(np.roll(h,1,axis=k)-np.roll(h,-1,axis=k))*n/(2*length)
         for k,length in ((1,7.65),(0,89.))]
    normal=np.stack((a,b,np.ones_like(a)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    old=image.RESOLUTION
    try:
        image.RESOLUTION=n
        source=image.save_image("Spun_Normal",.5+.5*normal,True,output=out,pack=True)
    finally:
        image.RESOLUTION=old
    def brushed(name,tint):
        base=tint*(1+.29*fleck[...,None])
        try:
            image.RESOLUTION=n
            albedo=image.save_image("Spun_"+name.split()[-1],np.clip(base,0,1),
                                     False,output=out,pack=True)
        finally:
            image.RESOLUTION=old
        mat=wool(name,tint,.853,.157)
        tree=mat.node_tree
        diffuse=tree.nodes.new("ShaderNodeTexImage")
        diffuse.image=albedo
        diffuse.location=(-805,435)
        tree.links.new(diffuse.outputs["Color"],tree.nodes["Principled BSDF"].inputs["Base Color"])
        tex=tree.nodes.new("ShaderNodeTexImage")
        tex.location=(-805,120)
        tex.image=source
        bump=tree.nodes.new("ShaderNodeNormalMap")
        bump.location=(-437,85)
        tree.links.new(tex.outputs["Color"],bump.inputs["Color"])
        tree.links.new(bump.outputs["Normal"],tree.nodes["Principled BSDF"].inputs["Normal"])
        return mat
    return brushed("Marl / juniper",np.array([.305,.402,.411])),brushed("Marl / mist",np.array([.221,.333,.365]))


def nap(rings,direction,ply):
    """Sparse short tufts rooted into the plied ends; no alpha cards or camera billboards."""
    rng=np.random.default_rng(731+direction+ply)
    hank=np.repeat(np.arange(len(rings)),28)
    k=np.tile(np.arange(8,64,2),len(rings))+rng.integers(0,2,len(hank))
    i=rng.choice([-1,0,1],len(hank))
    p=rings[hank,k,i]
    out=p-rings[hank,k].mean(axis=1)
    valid=out[:,2]>0
    p,out=p[valid],out[valid]
    a=rings[hank,k+1,i][valid]-p
    b=np.cross(out,a)
    def unit(v):
        return v/np.linalg.norm(v,axis=1)[:,None]
    axis=unit(.7*unit(a)+.55*unit(out)+rng.uniform(-.5,.5,(len(p),1))*unit(b))
    x=unit(np.cross(axis,out))
    y=np.cross(axis,x)
    r=rng.uniform(.000019,.000036,(len(p),1))
    middle=p+axis*.000132
    vertices=np.stack((p-.00024*axis,middle+r*x,middle+r*y,middle-r*x,middle-r*y,
                       middle+rng.uniform(.00029,.00093,(len(p),1))*axis),axis=1)
    tris=np.array([(i+1,(i+1)%4+1,5) for i in range(4)]+
                  [((i+1)%4+1,i+1,0) for i in range(4)])
    faces=(6*np.arange(len(p))[:,None,None]+tris).reshape(-1,3)
    mat=wool("Spun / flecks",(.159,.217,.229),.89,.11)
    surface(f"Nap {direction:+d} / {ply}",vertices.reshape(-1,3).tolist(),faces.tolist(),
            np.tile([(0,0),(1,0),(.5,1)],(len(faces),1)),mat)


def fringe(out):
    # Model two opposing helices per hank, with semi-felted tips rather than knots.
    pale,deep=spun(out)
    steps,radial=73,8
    for end,direction in ((0,1),(L,-1)):
        for ply,mat in enumerate((pale,deep)):
            rng=np.random.default_rng(56+direction)
            rings=[]
            for row,values in enumerate((np.linspace(6.,U-6.,75),
                                         np.linspace(U+pi*A+6.,W-6.,71))):
                u=values[:,None,None]
                x,y,z=folded(u,end,0)
                t=np.linspace(0,1,steps)[None,:,None]
                arc=np.arange(radial)[None,None,:]*(-direction*2*pi/radial)
                # Plies share the centreline. Slow lateral drift reflects combed bundles.
                params=rng.uniform(-1,1,(4,len(values),1,1))
                run,gather,phase,twist=params
                length=90+5.9*run+4.6*np.cos(x*.088)
                drop=.5-.5*np.cos(pi*np.clip(t/.47,0,1))
                angle=2*pi*((4.27+.29*twist)*t+.37*phase)+pi*ply
                endcap=np.clip((t-.943)/.057,0,1)
                radius=(1.202-.325*endcap)*(1+.019*np.sin(4*angle))
                offset=radius+.007
                # Orient each ring with its own helix, leaving the facing pair tangent.
                dx=offset*np.cos(angle)+radius*np.cos(arc+angle)
                dz=offset*np.sin(angle)+radius*np.sin(arc+angle)
                wave=7.*np.sin(x*.035)+1.3*gather+1.9*np.sin(5*t+x*.092)
                xx=x+dx+wave*t**1.4
                yy=y+direction*(t*length-3.6+dx*0)
                support=0 if end==0 else 2*H+2*A+2*R+.165
                zz=z+dz+drop*(support+2.495+5.07*row-z)
                rings.append(relax(xx,yy,zz))
            vertices=np.concatenate(rings,axis=0)
            nap(vertices,direction,ply)
            count=len(vertices)
            grid=np.arange(vertices.size//3).reshape(count,steps,radial)
            sides=np.stack((grid[:,:-1],np.roll(grid[:,:-1],-1,2),
                            np.roll(grid[:,1:],-1,2),grid[:,1:]),axis=-1).reshape(-1,4)
            f=sides.tolist()
            uv=np.zeros((count,steps,radial,2),np.float32)
            uv[:,:,:,0]=np.arange(radial)/radial
            uv[:,:,:,1]=np.linspace(0,1,steps)[:,None]
            cuts=uv.reshape(-1,2)[sides]
            cuts[radial-1::radial,1:3,0]=1.
            caps=np.stack((np.cos(arc),np.sin(arc)),axis=-1).reshape(radial,2)
            uvloops=[cuts.reshape(-1,2)]
            for k,order in ((0,-1),(-1,1)):
                loop=grid[:,k,::order]
                tri=np.array([(0,j,j+1) for j in range(1,radial-1)])
                f.extend(loop[:,tri].reshape(-1,3).tolist())
                uvloops.append(np.tile(caps[::order][tri].reshape(-1,2),(count,1)))
            surface(f"End {direction:+d} / ply {ply+1}",vertices.reshape(-1,3).tolist(),
                    f,np.vstack(uvloops),mat)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    blanket(yarn(out))
    fringe(out)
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
