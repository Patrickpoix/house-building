"""Tide L01. Pleated paper lantern. Build independently editable off and on versions."""
from pathlib import Path
from math import pi,cos,sin
import sys
import numpy as np
import bpy

HERE=Path(__file__).resolve().parent
PROJECT=Path.cwd()
sys.path[:0]=[str(HERE),str(PROJECT/"scripts")]
from worsted import plain
from texture_a019_study import RESOLUTION,save_image
from lune import surface
from orbifolia import sweep
from meridian import turn,metal
from hide import lattice

ASSET="Tide-L01"
ROOT=PROJECT/"assets"/"Studio"/ASSET
TAU=2*pi
PLEATS=44
RUN=.602
HEIGHT=.178
START=.0315
GAUGE=.00044


def fibre(rng):
    """Lay short strands on a periodic sheet, in physical rather than pixel angles."""
    size=RESOLUTION
    mat=np.zeros((size,size),np.float32)
    count=47000
    x,y=rng.uniform(0,size,(2,count))
    angle=rng.uniform(0,TAU,count)
    span=rng.uniform(.0008,.0057,count)
    curl=rng.uniform(-.00038,.00038,count)
    value=rng.choice((-1,1),count)*rng.uniform(.12,1,count)
    for t in np.linspace(-.5,.5,17):
        f=x+size/RUN*(t*span*np.cos(angle)-curl*np.sin(angle)*t*t*4)
        g=y+size/HEIGHT*(t*span*np.sin(angle)+curl*np.cos(angle)*t*t*4)
        i,j=np.floor(f).astype(int),np.floor(g).astype(int)
        for dy in (0,1):
            for dx in (0,1):
                amplitude=(1-abs(f-i-dx))*(1-abs(g-j-dy))
                np.add.at(mat,((j+dy)%size,(i+dx)%size),value*amplitude*(1-2*t*t))
    return np.tanh(mat)


def paper(out):
    rng=np.random.default_rng(134)
    filaments=fibre(rng)
    pulp=.54*lattice(rng,24)+.39*lattice(rng,79)+.31*lattice(rng,193)
    tooth=lattice(rng,590)
    values=np.arange(RESOLUTION,dtype=np.float32)/RESOLUTION
    u,v=values[None,:],values[:,None]
    lap=np.clip(1-(1-u)*RUN/.004,0,1)
    texture=.024*pulp+.073*filaments+.012*tooth
    tint=np.array((.831,.783,.687),np.float32)
    base=(1+texture-.051*lap)[...,None]*tint
    roughness=.782+.029*pulp+.033*tooth-.066*filaments
    h=.000021*filaments+.000014*pulp+.000007*tooth
    gy=(np.roll(h,1,axis=0)-np.roll(h,-1,axis=0))*RESOLUTION/(2*HEIGHT)
    gx=(np.roll(h,1,axis=1)-np.roll(h,-1,axis=1))*RESOLUTION/(2*RUN)
    normal=np.stack((gx,gy,np.ones_like(h)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    # An outward radiance approximation for the paper, not a measured transmission profile.
    crest=.5+.5*np.cos(TAU*PLEATS*u)
    endshade=1-.55*(np.exp(-v/.074)+np.exp(-(1-v)/.074))
    diffuser=.74+.22*np.exp(-((v-.45)/.315)**2)
    emission=endshade*diffuser*(.81+.19*crest)*(1-.19*lap)*(1-.049*pulp-.064*filaments)
    amber=np.array((1,.747,.412),np.float32)
    mat=plain("Oat / mulberry fibre",(.69,.59,.441),.807,.062)
    tree=mat.node_tree
    shader=tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value=.245
    for j,(channel,data,linear) in enumerate((("Base Color",base,False),
            ("Roughness",roughness,True),("Normal",normal*.5+.5,True),
            ("Emission Color",np.clip(emission[...,None]*amber,0,1),False))):
        tex=tree.nodes.new("ShaderNodeTexImage")
        tex.location=(-850,540-j*360)
        tex.image=save_image("Tide_"+channel.replace(" ",""),data,linear,output=out,pack=True)
        tex.extension="EXTEND"
        y=tex.outputs["Color"]
        if channel=="Normal":
            node=tree.nodes.new("ShaderNodeNormalMap")
            node.location=(-430,-236)
            node.inputs["Strength"].default_value=.67
            tree.links.new(y,node.inputs["Color"])
            y=node.outputs["Normal"]
        tree.links.new(y,shader.inputs[channel])
    shader.inputs["Emission Strength"].default_value=0
    return mat


def shade(mat):
    # constant developed facet width: s² = 4 R² sin²(delta/2) + 4 d² cos²(delta/2).
    m=2*PLEATS
    delta=TAU/m
    section=RUN/m
    t=np.linspace(0,1,87)
    radius=.063+.027*np.sin(pi*t)**.87*(1.096-.226*t)
    d=np.sqrt((section/2)**2-(radius*np.sin(delta/2))**2)/np.cos(delta/2)
    theta=np.arange(m)*delta
    angle=theta[None,:]+(.054*np.sin(pi*(t-.5)))[:,None]
    raw=radius[:,None]+d[:,None]*np.where(np.arange(m)%2,-1,1)
    plan=np.stack((raw*np.cos(angle),raw*np.sin(angle)),axis=-1)
    facet=np.linalg.norm(plan-np.roll(plan,1,axis=1),axis=2)
    assert np.max(np.abs(facet-section))<1e-8
    # A short quadratic return prevents splayed zero-radius knife edges in silhouette.
    r=.083
    before=plan*(1-r)+np.roll(plan,1,axis=1)*r
    after=plan*(1-r)+np.roll(plan,-1,axis=1)*r
    line=[before*(1-f)**2+2*plan*f*(1-f)+after*f*f for f in (0,.25,.5,.75,1)]
    line.append(.5*(plan+np.roll(plan,-1,axis=1)))
    points=np.stack(line,axis=2).reshape(len(t),-1,2)
    n=points.shape[1]
    center=np.dstack((points,np.broadcast_to((START+t*HEIGHT)[:,None],(len(t),n))))
    radial=np.cross(np.roll(center,-1,axis=1)-np.roll(center,1,axis=1),np.gradient(center,axis=0))
    radial/=np.linalg.norm(radial,axis=2,keepdims=True)
    outside=center+radial*GAUGE*.5
    inside=center-radial*GAUGE*.5
    count=len(t)*n
    verts=np.vstack((outside.reshape(-1,3),inside.reshape(-1,3))).tolist()
    faces,uv=[],[]
    u=np.ravel((np.arange(m)[:,None]+np.array([-r,-r/2,0,r/2,r,.5])+r)/m)
    u=np.r_[u,1.]
    for off in (0,count):
        for k in range(len(t)-1):
            for i in range(n):
                a,b=off+k*n+i,off+k*n+(i+1)%n
                q=(a,b,b+n,a+n)
                tex=((u[i],t[k]),(u[i+1],t[k]),(u[i+1],t[k+1]),(u[i],t[k+1]))
                faces.append(q if off==0 else q[::-1])
                uv.extend(tex if off==0 else tex[::-1])
    for k in (0,len(t)-1):
        for i in range(n):
            a,b=k*n+i,k*n+(i+1)%n
            q=(a,b,b+count,a+count)
            faces.append(q if k else q[::-1])
            uv.extend(((0,0),(1,0),(1,1),(0,1)))
    print("FOLDS",PLEATS,"facet",round(section*1000,5),
          "mm; max rib diameter",round(2000*max(np.hypot(outside[:,:,0],outside[:,:,1]).ravel()),2))
    return surface("01 / Pleated shell",verts,faces,uv,mat)


def fixtures(brown,brass,rubber,core):
    # Nominal dimensions in mm; all component meshes are saved in metres.
    turn("02 / Anti-slip ring",[(45,0),(51.5,0),(52,.45),(52,1.77),(51,2.17),
         (45,2.17),(44.8,1.77),(44.8,.4)],rubber,hollow=True)
    turn("03 / Battery foot",[(49,2),(55,2),(57,2.84),(59,5.2),(61,11.26),
         (63.82,22.31),(64.5,25.7),(64.26,26.1),(60,26.33)],brown)
    turn("04 / Foot hairline",[(57,26.31),(64.29,26.31),(64.57,26.47),
         (64.6,27.22),(64.36,27.39),(58,27.39)],brass)
    turn("05 / Lower capture",[(60,27.33),(65.6,27.33),(66.43,27.66),(66.86,28.25),
         (66.89,33.82),(66.69,34.58),(66.04,34.85),(60,34.85)],brown)
    turn("06 / Opal column",[(13,34.7),(20.2,34.7),(20.4,35.4),(20.4,205.2),
         (20,206.63),(15,206.63)],core)
    turn("07 / Upper capture",[(60,206.22),(66.67,206.22),(67.05,206.67),
         (67.14,208.71),(66.93,209.9),(66.28,210.2),(59,210.2)],brown)
    turn("08 / Brass shadow line",[(58,210.11),(66.28,210.11),(66.51,210.28),
         (66.55,211.14),(66.29,211.23),(57,211.23)],brass)
    turn("09 / Crown",[(51,211.1),(66.29,211.1),(66.24,211.71),(65.9,212.23),
         (64.65,213.1),(59,214.46),(43,216.2),(23,217),(13,217)],brown)
    turn("10 / Dimmer detent",[(7.6,216.93),(15.4,216.93),(15.6,217.15),
         (15.5,217.59),(7.6,217.59)],rubber)
    turn("11 / Thumbwheel",[(8.8,217.44),(13.1,217.44),(13.2,217.81,.09),
         (13.2,222.9,.09),(12.9,223.21),(12.6,223.4),(11,223.5)],brass,knurl=84)
    turn("12 / Index",[(.40,223.44),(.74,223.44),(.77,223.51),(.63,223.57),(.44,223.57)],
         rubber,origin=(0,-9.35,0),count=32)
    # Flush, underside-only contacts for a charging cradle.
    for sign in (-1,1):
        turn("13 / Contact",[(1.8,1.51),(2.4,1.56),(2.53,1.88),(2.13,2.07),(1.8,2.07)],
             brass,origin=(sign*9,0,0),count=40)
        turn("14 / Handle socket",[(4.8,214.14),(6.4,214.14),(6.6,214.46),
             (6.41,216.77),(5.1,219.8),(4.4,220.4),(3.2,220.42)],brass,
             origin=(sign*48,0,0),count=72)
    # Quarter-round returns tangent to a straight grip, with a constant section through bends.
    def bend(x,z,r,start):
        a=np.linspace(start,start-pi/2,19)
        return np.column_stack((x+r*np.cos(a),np.zeros(len(a)),z+r*np.sin(a)))
    path=np.vstack(([[-48,0,218],[-48,0,240],[-48,0,255]],bend(-22,270,26,pi),
                    [[0,0,296]],bend(22,270,26,pi/2),[[48,0,255],[48,0,240],[48,0,218]]))*.001
    tangent=np.gradient(path,axis=0)
    tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    y=np.array([0.,1.,0.])
    rings=[p+.0032*np.stack([cos(a)*y+sin(a)*np.cross(v,y) for a in np.arange(32)*TAU/32])
           for p,v in zip(path,tangent)]
    sweep("15 / Carry bow",rings,brown)


def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    sheet=paper(out)
    shade(sheet)
    body=metal("Blackened olive",(.082,.088,.063),.394)
    brass=metal("Champagne trim",(.658,.431,.222),.303)
    dark=plain("Graphite elastomer",(.015,.018,.017),.87)
    core=plain("Opal diffuser",(.919,.887,.792),.39)
    core.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value=(1,.54,.225,1)
    fixtures(body,brass,dark,core)
    for active in (False,True):
        for mat,value in ((sheet,1.48),(core,2.1)):
            mat.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value=value if active else 0
        key=ASSET+("-on" if active else "")
        bpy.context.scene["Lamp state"]="On" if active else "Off"
        bpy.ops.wm.save_as_mainfile(filepath=str(out/(key+".blend")),compress=True,relative_remap=False)
        bpy.ops.export_scene.gltf(filepath=str(out/(key+".glb")),export_format="GLB",
                                  export_texcoords=True,export_normals=True,export_tangents=True,
                                  export_materials="EXPORT",export_image_format="AUTO")
        print("BUILT",key,flush=True)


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
