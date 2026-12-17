"""Original marine-colour millefiori paperweight: encased internally partitioned cane cuts."""
from math import pi,cos,sin
from pathlib import Path
import numpy as np,bpy,sys
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from meridian import turn
from echo import crown
from worsted import plain
from camera_finish import material
from hide import lattice
from texture_a019_study import save_image
ASSET="Iride-V04";ROOT=PROJECT/"assets"/"Studio"/ASSET;CASE="Polished clear glass crown";BED="Cobalt frit cushion"
def frit(out):
    rng=np.random.default_rng(1805);n=2048;s=(np.arange(n,dtype=np.float32)+.5)/n
    x=s[None,:]*2.-1.;y=s[:,None]*2.-1.
    cloud=.41*lattice(rng,66)+.33*lattice(rng,239)+.26*lattice(rng,790)
    web=.5+.5*np.tanh(4.7*(cloud-.45));ph=np.sin(49*x+15*y+.6*np.sin(17*y)+.48*cloud)
    core=np.array([.082,.172,.209],np.float32);f=np.array([.384,.617,.593],np.float32)
    col=(core+(f-core)*(.44*web)[...,None])*(.989+.039*ph+.073*cloud)[...,None]
    return material(out,"Storm blue fused frit",col,.248+.019*cloud,.00039*cloud,66.)
def bed(mat):
    n=256;p=[(1.1,2.59),(18.,2.56),(26.4,2.82),(29.1,3.46),(29.65,4.25),(29.79,5.39)]
    for r in np.linspace(29.7,.38,77):p.append((r,5.49+4.18*(1.-(r/30.)**2)))
    ob=turn(BED,p,mat,count=n)
    me=ob.data;c=np.empty((len(me.vertices),3),np.float32);me.vertices.foreach_get("co",c.ravel())
    ids=np.empty(len(me.loops),np.int32);me.loops.foreach_get("vertex_index",ids)
    me.uv_layers.active.data.foreach_set("uv",((c[ids,:2]/.067)+.5).ravel())
    return ob
def centres():
    f=[(0.,0.,4.13,9,0.,0)]
    for k in range(8):
        u=k*2*pi/8+.14;f.append((8.1*cos(u),8.1*sin(u),2.77,6+(k%2),u*.83,1+k%2))
    for k in range(16):
        u=k*2*pi/16-.046;rr=15.53+.45*cos(8*u)
        f.append((rr*cos(u),rr*sin(u),2.55+.24*(k%2),6+(k%3),u+.17,3 if k%2 else 0))
    for k in range(24):
        u=k*2*pi/24+.115;rr=24.13+.38*cos(8*u-.3)
        f.append((rr*cos(u),rr*sin(u),2.56+.18*cos(8*u),5+(k%2)*3,u*.91,1 if k%3 else 3))
    return f
def marbling(out):
    rng=np.random.default_rng(853);s=(np.arange(2048,dtype=np.float32)+.5)/2048;u=s[None,:];v=s[:,None]
    coarse=lattice(rng,9);mist=lattice(rng,91);grain=lattice(rng,520)
    phase=2*pi*(8.8*u+.78*np.sin(2*pi*v)+.81*coarse+.12*mist)
    vein=(.5+.5*np.sin(phase))**6.7
    tint=np.clip(.961-.047*vein+.016*coarse+.009*mist+.0032*grain,.83,.995)
    rough=np.clip(.211+.042*vein+.017*coarse+.012*mist,.14,.30)
    base=save_image('Fused opal wisp',np.repeat(tint[:,:,None],3,axis=2),False,output=out,pack=True)
    grain=save_image('Fused opal roughness',rough,True,output=out,pack=True)
    return base,grain
def cane(idx,e,mats):
    x,y,R,pet,rot,pal=e;n=368 if idx==0 else 248;axes=np.arange(n)*2*pi/n
    h=5.19+4.18*(1.-(np.hypot(x,y)/30.)**2)+3.73+.17*sin(idx*.73)
    # The top is one filled, connected cross-section; curved material boundaries meet once
    # and share vertices instead of overlaying a flat decal or coplanar pigment discs.
    p=(.5+.5*np.cos(pet*(axes-rot)+.09*np.sin(3*axes+idx)))**.73
    q=(.5+.5*np.cos(2*pet*(axes-rot)+.47))**.8
    # A few bands flare or split: pulled-star filaments reach the outer jacket, unlike
    # concentric flat decals. The face and the exposed body carry the same axial filaments.
    bands=[.10+.015*q,.16+.012*q,.213+.013*p,.26+.073*p,.308+.281*p,.342+.288*p,
           .485+.221*p,.545+.225*p,.776+.024*q,.81+.037*q,.89+.016*q,.962+.024*q+.009*np.sin(3*axes+.8*idx)]
    colors=[2,3,0,2,1,0,4,1,3,0,2,3]
    rule=[(4,7,5,1,2),(0,1,3,7,4),(4,3,1,6,7),(0,6,2,1,3)][pal]
    verts=[];faces=[];groups=[]
    def ring(rad,z,shift=False):
        rr=R*rad;ax=axes+(.033 if shift else 0)
        xx=x+rr*np.cos(ax);yy=y+rr*np.sin(ax)
        zz=z-.0091*(x*(xx-x)+y*(yy-y))+.015*np.cos(2*ax+.4)*rad
        ids=np.arange(len(verts),len(verts)+n);verts.extend(np.c_[xx,yy,zz]);return ids
    def join(A,B,mi,rev=False):
        for j in range(n):
            k=(j+1)%n;f=[A[j],B[j],B[k],A[k]]
            faces.append(f[::-1] if rev else f);groups.append(int(mi[j] if np.ndim(mi) else mi))
    mask=.5+.5*np.cos(2*pet*(axes-rot)+.53)
    jacket=np.where(mask>.933,rule[0],np.where(mask>.81,rule[1],rule[3]))
    apex=len(verts);verts.append((x,y,h+.059))
    inner=None
    for i,rad in enumerate(bands):
        ids=ring(rad,h+.061*(1.-rad**2))
        if inner is None:
            for j in range(n):faces.append((apex,ids[j],ids[(j+1)%n]));groups.append(rule[colors[i]])
        else:join(inner,ids,jacket if i==len(bands)-1 else rule[colors[i]])
        inner=ids
    last=inner;side_first=len(faces)
    for rad,z in [(bands[-1]+.007,h-.10),(bands[-1]+.004,h-.97),(bands[-1]-.041,h-2.95)]:
        ids=ring(rad,z,True);join(last,ids,jacket);last=ids
    side_end=len(faces)
    # The lower cut repeats the pattern, fractionally twisted by the drawing operation.
    for i in range(len(bands)-2,-1,-1):
        ids=ring(.93*bands[i],h-2.95,True);join(last,ids,jacket if i==len(bands)-2 else rule[colors[i+1]]);last=ids
    floor=len(verts);verts.append((x,y,h-2.95))
    for j in range(n):faces.append((floor,last[(j+1)%n],last[j]));groups.append(rule[2])
    v=np.array(verts);uv=[]
    shift=np.array([.17*sin(idx*1.77),.14*cos(idx*.81)])
    for fi,f in enumerate(faces):
        if side_first<=fi<side_end:
            j=(fi-side_first)%n
            uv.extend([(j/n+shift[0],(v[f[0],2]-h)/4.6+shift[1]),(j/n+shift[0],(v[f[1],2]-h)/4.6+shift[1]),((j+1)/n+shift[0],(v[f[2],2]-h)/4.6+shift[1]),((j+1)/n+shift[0],(v[f[3],2]-h)/4.6+shift[1])])
        else:uv.extend((v[list(f),:2]/(2.4*R))+np.array([.5-x/(2.4*R),.5-y/(2.4*R)])+shift)
    ob=surface("Cane %02d"%idx,(v*.001).tolist(),faces,uv,mats[0])
    for m in mats[1:]:ob.data.materials.append(m)
    ob.data.polygons.foreach_set("material_index",np.array(groups,np.int32))
    return ob
def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local only")
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    glass=crown("Sea-clear casing",(.948,.993,1.),.29,.050,.024)
    p=[(.41,1.01),(15.,.82),(25.4,.39),(27.37,.043),(27.91,.002),(28.6,.002),
       (29.09,.096),(30.14,.44),(31.86,1.67),(33.21,3.39),(34.88,6.68)]
    for a in np.linspace(1.742,.004,142):p.append((35.51*sin(a),13.18+33.72*cos(a)))
    turn(CASE,p,glass,count=288);bed(frit(out))
    palette=[("Ice opaline",(.76,.819,.754)),("Petrol",(.011,.193,.201)),("Deep lapis",(.018,.059,.143)),
      ("Cornsilk",(.843,.575,.207)),("Carmine",(.36,.025,.039)),("Manganese",(.14,.057,.159)),
      ("Lagoon",(.053,.416,.392)),("Apricot",(.826,.222,.113))]
    mats=[];wisps,rough=marbling(out)
    for nm,col in palette:
        m=plain(nm,col,.212);s=m.node_tree.nodes["Principled BSDF"];s.inputs["Specular IOR Level"].default_value=.12;s.inputs["Transmission Weight"].default_value=.035
        tree=m.node_tree;b=tree.nodes.new('ShaderNodeTexImage');b.image=wisps
        mix=tree.nodes.new('ShaderNodeMix');mix.data_type='RGBA';mix.blend_type='MULTIPLY'
        ins={x.identifier:x for x in mix.inputs};outs={x.identifier:x for x in mix.outputs}
        ins['Factor_Float'].default_value=1.;ins['B_Color'].default_value=(*col,1.)
        tree.links.new(b.outputs['Color'],ins['A_Color']);tree.links.new(outs['Result_Color'],s.inputs['Base Color'])
        r=tree.nodes.new('ShaderNodeTexImage');r.image=rough;tree.links.new(r.outputs['Color'],s.inputs['Roughness']);mats.append(m)
    for i,e in enumerate(centres()):cane(i,e,mats)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_image_format="AUTO",export_tangents=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
