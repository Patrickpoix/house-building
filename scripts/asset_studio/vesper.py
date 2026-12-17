"""Vesper C02. Original relief porcelain screen in a walnut table cradle."""
from pathlib import Path
from math import pi
import sys
import bpy
import numpy as np
from mathutils import Vector
PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from worsted import plain
from orbifolia import sweep
from meridian import turn,metal
from camera_finish import material
from hide import lattice
from texture_a019_study import RESOLUTION as N
from estuary_relief import level,ease
from echo import crown

ASSET="Vesper-C02"
ROOT=PROJECT/"assets"/"Studio"/ASSET
XMAX=63.
BOTTOM=17.
def crest(x):
    u=np.clip((np.abs(x)-XMAX+3.6)/3.6,0.,1.)
    shoulder=3.6*(1.-np.sqrt(1.-u*u))
    return 124.+16.3*np.cos(np.pi*x/(2*XMAX))-shoulder
def depth(x,z):
    margin=np.minimum.reduce((XMAX-np.abs(x),z,crest(x)-z))
    rim=1.81+.38*np.exp(-((margin-2.42)/.64)**2)-.13*np.exp(-((margin-4.27)/.50)**2)
    w=ease((margin-4.3)/2.2)
    return rim*(1.-w)+w*level(x,z)

def porcelain(out):
    # Clouded, rough transmission with weak surface glaze. Do not tint the landscape:
    # all illustrated value comes from panel geometry and the light behind it.
    mat=crown("Bone white / cast porcelain",(.47,.452,.428),.00054,.0016,.47)
    sh=mat.node_tree.nodes["Principled BSDF"]
    sh.inputs["Base Color"].default_value=(.865,.803,.699,1.)
    sh.inputs["Transmission Weight"].default_value=.83
    sh.inputs["IOR"].default_value=1.49
    sh.inputs["Coat Weight"].default_value=.20
    sh.inputs["Coat Roughness"].default_value=.29
    # Uniform biscuit and fine orange-peel glaze. The image is never baked into these maps.
    rng=np.random.default_rng(2107)
    broad=lattice(rng,29)
    frit=lattice(rng,604)
    fleck=lattice(rng,927)
    body=np.array((.927,.891,.831),np.float32)*(1.+.007*broad+.005*frit)[...,None]
    surface_finish=material(out,"Fired slip",body,.445+.038*frit+.014*broad,
                            .0034*frit+.0015*fleck,132.)
    src=surface_finish.node_tree.nodes["Principled BSDF"]
    for slot in ("Base Color","Roughness","Normal"):
        node=src.inputs[slot].links[0].from_node
        if slot=="Normal":node=node.inputs["Color"].links[0].from_node
        tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=node.image
        value=tex.outputs["Color"]
        if slot=="Normal":
            normal=mat.node_tree.nodes.new("ShaderNodeNormalMap")
            mat.node_tree.links.new(value,normal.inputs["Color"]);value=normal.outputs[0]
        mat.node_tree.links.new(value,sh.inputs[slot])
    bpy.data.materials.remove(surface_finish)
    return mat

def plaque(mat):
    nu,nv=301,349
    x=np.linspace(-XMAX,XMAX,nu)
    xv=np.broadcast_to(x[None,:],(nv,nu))
    zv=np.linspace(0.,1.,nv)[:,None]*crest(x)[None,:]
    thickness=depth(xv,zv)
    fr=np.stack((xv,-thickness,zv+BOTTOM),axis=-1)
    bk=fr.copy();bk[:,:,1]=0.
    pts=.001*np.vstack([fr.reshape(-1,3),bk.reshape(-1,3)])
    stride=nu*nv
    k=np.arange(stride,dtype=np.int32).reshape(nv,nu)
    q=np.stack((k[:-1,:-1],k[:-1,1:],k[1:,1:],k[1:,:-1]),axis=-1).reshape(-1,4)
    perimeter=np.r_[k[0,:],k[1:,-1],k[-1,-2::-1],k[-2:0:-1,0]]
    end=np.roll(perimeter,-1)
    side=np.stack((end,perimeter,perimeter+stride,end+stride),axis=1)
    faces=np.vstack((q,q[:,::-1]+stride,side))
    uv=np.stack((pts[:,0]/.130+.5,(pts[:,2]-.015)/.147),axis=1)
    loops=uv[faces]
    # The two broad faces may share a plane projection. The finite rim may not:
    # its front and rear coordinates coincide in that projection, erasing its tangent basis.
    rim=np.r_[perimeter,perimeter[:1]]
    arc=np.r_[0.,np.linalg.norm(np.diff(pts[rim,:][:,[0,2]],axis=0),axis=1).cumsum()]
    i,j=arc[:-1]/.132,arc[1:]/.132
    h=thickness.ravel()[rim]*.001/.132
    loops[-len(perimeter):]=np.stack([np.c_[j,i*0],np.c_[i,i*0],np.c_[i,h[:-1]],np.c_[j,h[1:]]],axis=1)
    return surface("Moon and estuary relief",pts.tolist(),faces.tolist(),loops.reshape(-1,2).tolist(),mat)

def timber(out):
    rng=np.random.default_rng(5538)
    q=np.linspace(0.,1.,N,endpoint=False,dtype=np.float32)
    x=q[None,:];z=q[:,None]
    phase=z*42.+.72*np.sin(2.*pi*x)+.225*np.sin(4.*pi*x-3.*z)+.53*np.sin(5.7*z)
    grain=.70*np.cos(2*pi*phase)+.24*np.cos(4*pi*phase)+.09*np.cos(12*pi*phase)
    pores=np.maximum(lattice(rng,800)-.58,0.)
    stain=.045*lattice(rng,22)+.054*lattice(rng,162)
    rgb=np.array([.356,.226,.142],np.float32)*(1.+.119*grain+stain-.32*pores)[...,None]
    return material(out,"Oil finished walnut",rgb,.385+.042*grain+.074*pores,
                    .0086*grain-.016*pores+.0021*lattice(rng,648),146.)

def timber_rail(name,xhalf,ymin,ymax,z0,z1,mat):
    cy=(ymin+ymax)/2.;hy=(ymax-ymin)/2.; n=16 if hy>1. else 5
    # Rounded rectangle perimeter, variable inset rings create a tactile edge bevel.
    rings=[]
    for inset,z in [(1.0,z0),(.35,z0+.16),(.05,z0+.56),(0.,z0+1.13),
                    (0.,z1-1.13),(.05,z1-.56),(.35,z1-.16),(1.,z1)]:
        inset*=min(1.,hy*.34)
        hx=xhalf-inset;ry=hy-inset;r=min(3.9,ry*.51)
        pts=[]
        for j,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            ang=np.linspace(j*pi/2.,(j+1)*pi/2.,n+1)
            pts.extend(np.column_stack((sx*(hx-r)+r*np.cos(ang),cy+sy*(ry-r)+r*np.sin(ang),
                                        np.ones_like(ang)*z)))
        rings.append(np.array(pts))
    ob=sweep(name,.001*np.stack(rings),mat)
    me=ob.data; xyz=np.array([v.co[:] for v in me.vertices]);ids=np.array([l.vertex_index for l in me.loops])
    uv=xyz[:,(0,1)]/.146
    uv[:,1]+=xyz[:,2]/.146
    me.uv_layers.active.data.foreach_set("uv",uv[ids].astype(np.float32).ravel())
    return ob

def mounting(out):
    wood=timber(out)
    felt=plain("Wool felt / charcoal",(.034,.029,.025),.86)
    brass=metal("Satin bronze pins",(.565,.312,.130),.34)
    timber_rail("Continuous seat",69.,-17.,18.,3.0,BOTTOM,wood)
    timber_rail("Front jaw",67.5,-14.,-2.31,BOTTOM-.08,25.1,wood)
    timber_rail("Rear jaw",67.5,.46,15.,BOTTOM-.08,25.1,wood)
    timber_rail("Rear felt",62.1,-.036,.65,17.1,24.52,felt)
    timber_rail("Front felt",62.1,-2.48,-1.77,17.1,24.52,felt)
    for x in (-49.,49.):
        for y in (-9.,10.):
            turn("Foot pad",[(3.7,.0),(4.37,.29),(4.48,1.25),(4.4,2.79),(4.,3.26)],felt,origin=(x,y,0.),count=48)
        for y,direction in [(-13.97,-1.),(14.98,1.)]:
            turn("Peened pin",[(1.43,-.39),(1.54,-.05),(1.52,.12),(1.41,.26),(.95,.39),(.22,.43)],
                 brass,origin=(x,y,21.05),axis=(0.,direction,0.),count=56)

def build(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()): raise ValueError("revision")
    if not (PROJECT/"scripts"/"texture_a019_study.py").is_file(): raise ValueError("wrong checkout")
    ROOT.mkdir(parents=True,exist_ok=True)
    mark=ROOT/".gitignore"
    if not mark.exists(): mark.write_text("*\n",encoding="ascii")
    if mark.read_text().strip()!="*":raise ValueError("local-only namespace required")
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    plaque(porcelain(out));mounting(out)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_texcoords=True,
                              export_normals=True,export_tangents=True,export_materials="EXPORT",export_image_format="AUTO")
if __name__=="__main__":build(sys.argv[sys.argv.index("--")+1])
