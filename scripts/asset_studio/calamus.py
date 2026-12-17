"""Calamus I05; open petrol demonstration-window fountain pen and separate matched cap."""
from pathlib import Path
from math import pi,sin,cos
import sys
import numpy as np
import bpy
from mathutils import Vector
PROJECT=Path.cwd();sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from worsted import plain
from meridian import metal
from echo import crown
from pen_finish import ebonite,engraving
ASSET="Calamus-I05";ROOT=PROJECT/"assets"/"Studio"/ASSET
Z=8.14;CAP_X=41.;CAP_Y=23.;MOUTH=90.1;PITCH=.94;TL=5.54
NIB=112.6;VENT=13.20;VR=.595

def shell(name,prof,mat,origin=(0.,0.,Z),n=112,loop=True,rule=None):
    a=np.arange(n)*2*pi/n;ox,oy,oz=origin;ring=[]
    for k,(x,r) in enumerate(prof):
        rr=np.broadcast_to(r,(n,)) if rule is None else np.broadcast_to(rule(k,x,r,a),(n,))
        ring.append(np.c_[np.full(n,x+ox),oy+rr*np.cos(a),oz+rr*np.sin(a)])
    coords=np.vstack(ring);f=[];uv=[]
    for k in range(len(ring) if loop else len(ring)-1):
        h=(k+1)%len(ring);v0=prof[k][0]/57.;v1=prof[h][0]/57.
        if abs(v0-v1)<1e-8:v1=v0+.0013
        for i in range(n):
            j=(i+1)%n;f.append((k*n+i,k*n+j,h*n+j,h*n+i));uv.extend(((i/n,v0),((i+1)/n,v0),((i+1)/n,v1),(i/n,v1)))
    if not loop:
        for k in (0,len(ring)-1):
            center=len(coords);coords=np.vstack([coords,ring[k].mean(axis=0)])
            for i in range(n):
                j=(i+1)%n;face=[center,k*n+i,k*n+j];p=[(.5,.5),(.5+.46*cos(a[i]),.5+.46*sin(a[i])),(.5+.46*cos(a[j]),.5+.46*sin(a[j]))]
                if k==0:face=face[::-1];p=p[::-1]
                f.append(face);uv.extend(p)
    return surface(name,(coords*.001).tolist(),f,uv,mat)

def collar(name,x0,x1,r,inside,mat,origin=(0.,0.,Z)):
    c=min(.12,(x1-x0)*.21)
    return shell(name,[(x0,r-c),(x0+c,r),(x1-c,r),(x1,r-c),(x1,inside),(x0,inside)],mat,origin=origin)
def cusp(x,a):
    phase=(x/PITCH-a/(2*pi))%1.
    # Trapezoidal single start, softened at crest and root.
    q=np.clip((1.-np.abs(2.*phase-1.)-.21)/.59,0.,1.)
    return q*q*(3.-2*q)
def threads(female,finish):
    R0=5.79;rise=.31;clear=.098
    xs=np.linspace(0.,TL,123)
    if not female:
        prof=[(x,R0) for x in xs]+[(TL,4.92),(0.,4.92)]
        def profile(k,x,r,a):
            fade=np.clip(min(x,TL-x)/.52,0.,1.);return r+rise*fade*cusp(x,a) if k<len(xs) else r
        return shell("Section / male thread",prof,finish,(MOUTH,0.,Z),n=144,rule=profile)
    prof=[(0.,6.43),(TL,6.43)]+[(x,R0+rise+clear) for x in xs[::-1]]
    def profile(k,x,r,a):
        fade=np.clip(min(x,TL-x)/.53,0.,1.);return r-rise*fade*(1.-cusp(x,a)) if k>=2 else r
    return shell("Cap / female thread",prof,finish,(CAP_X,CAP_Y,Z),n=144,rule=profile)

def nib_width(s):return np.interp(s,[0.,2.2,6.,10.5,13.8,16.1,18.9,21.8,24.2,25.5,26.2],[2.38,2.64,3.52,4.08,4.46,4.31,3.15,1.78,.82,.47,.29])
def top_z(s,y):
    w=nib_width(s);centre=np.interp(s,[0.,6.,13.,18.,24.,26.2],[3.27,3.29,3.06,2.81,2.14,1.96])
    drop=np.interp(s,[0.,7.,13.,19.,26.2],[1.14,1.40,1.76,1.12,.10])
    return centre-drop*(abs(y)/w)**1.94
def nib(field):
    g=.052
    # Arc-parameterised vent: a shared seam before it, a continuous opening to the tip after it.
    ang=np.linspace(pi,np.arcsin(g/VR),42);arcx=VENT+VR*np.cos(ang)
    before=np.linspace(0.,VENT-VR,66)[:-1];after=np.linspace(arcx[-1],26.2,95)[1:]
    xs=np.r_[before,arcx,after];half=np.r_[0.*before,VR*np.sin(ang),np.interp(after,[arcx[-1],24.,26.2],[g,.044,.036])]
    u=np.linspace(0.,1.,21);v=[];idx={};faces=[];uv=[];border={}
    def get(s,y,h):
        key=(round(s,8),round(y,8),h)
        if key not in idx:
            idx[key]=len(v);v.append((s+NIB,y,Z+top_z(s,y)-h*(.245-.035*s/26.2)))
        return idx[key]
    def add(ids,coords):faces.append(tuple(ids));uv.extend(coords)
    for side in [1.,-1.]:
        grid=[]
        for s,ig in zip(xs,half):
            yy=side*(ig+(nib_width(s)-ig)*u)
            grid.append([[get(s,y,0),get(s,y,1)] for y in yy])
        for j in range(len(xs)-1):
            for k in range(len(u)-1):
                grp=[grid[j][k],grid[j+1][k],grid[j+1][k+1],grid[j][k+1]]
                if side<0:grp=grp[::-1]
                top=[i[0] for i in grp];bottom=[i[1] for i in grp];uv0=[(.02+.96*(v[h][0]-NIB)/27.6,.5+v[h][1]/12.) for h in top]
                add(top,uv0);add(bottom[::-1],uv0[::-1])
                for a,b in zip(grp,grp[1:]+grp[:1]):
                    if (b[0],a[0]) in border:del border[(b[0],a[0])]
                    else:border[(a[0],b[0])]=(a[1],b[1])
    for (a,b),(c,d) in border.items():
        L=np.linalg.norm(np.asarray(v[b])-v[a])/23.
        add([b,a,c,d],[(L,0.),(0.,0.),(0.,.012),(L,.012)])
    return surface("Chased nib / cut keyhole and slit",(.001*np.asarray(v)).tolist(),faces,uv,field)

def feed(finish):
    # Continuous dorsal feed with a true centre groove and a finned lower collector.
    xs=np.unique(np.r_[np.linspace(0.,21.,270),21.21,21.38]);a=np.arange(100)*2*pi/100.
    rings=[];f=[];uv=[];n=len(a)
    for x in xs:
        w=np.interp(x,[0.,5.,12.,15.,19.,21.38],[2.42,2.54,2.69,2.41,1.32,.20])
        d=np.interp(x,[0.,7.,13.,17.,21.38],[4.35,4.38,3.90,3.03,.32])
        sg=np.sin(a);fins=(.5+.5*np.cos(2*pi*(x-3.)/.83))**1.7
        ex=np.clip((x-2.5)*2.,0,1)*np.clip((14.8-x)*2.,0,1)
        cut=ex*(1.-fins)*np.clip((.67-sg)/.61,0.,1.)
        yy=(w-.45*cut)*np.cos(a)
        zz=top_z(x,yy)-.232+.012-(d-.93*cut)*((1.-sg)*.5)**.88
        zz-=.18*np.exp(-(yy/.113)**2)*np.clip((sg-.71)/.2,0.,1.)
        rings.append(np.c_[np.full(n,NIB+x),yy,Z+zz])
    co=np.vstack(rings)
    for k in range(len(xs)-1):
        for i in range(n):
            j=(i+1)%n;f.append([k*n+i,k*n+j,(k+1)*n+j,(k+1)*n+i]);uv.extend([(i/n,xs[k]/26.),((i+1)/n,xs[k]/26.),((i+1)/n,xs[k+1]/26.),(i/n,xs[k+1]/26.)])
    for k in [0,len(xs)-1]:
        c=len(co);co=np.vstack([co,rings[k].mean(axis=0)])
        for i in range(n):
            j=(i+1)%n;ids=[c,k*n+i,k*n+j];pts=[(.5,.5),(.5+.44*cos(a[i]),.5+.44*sin(a[i])),(.5+.44*cos(a[j]),.5+.44*sin(a[j]))]
            if k==0:ids=ids[::-1];pts=pts[::-1]
            f.append(ids);uv.extend(pts)
    return surface("Ebonite feed / fins and ink groove",(.001*co).tolist(),f,uv,finish)

def tip(name,side,mat):
    x=26.17;bx=NIB+x;by=side*.180;bz=Z+top_z(x,.18)-.095
    bpy.ops.mesh.primitive_uv_sphere_add(segments=34,ring_count=18,location=(.001*bx,.001*by,.001*bz))
    ob=bpy.context.object;ob.name=name;ob.scale=(.000435,.000159,.000208)
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.data.materials.append(mat)
    for p in ob.data.polygons:p.use_smooth=True
    return ob

def ink_lens(mat):
    # Horizontal static fill, with a narrow rise at the cartridge wall. No flow simulator.
    xs=[81.92,82.02,83.8,86.2,88.65,89.62,89.73];rings=[]
    for k,x in enumerate(xs):
        r=4.883-.041*int(k in (0,len(xs)-1))
        level=.82+.07*np.exp(-((x-81.9)/.35)**2)+.038*np.exp(-((x-89.73)/.36)**2)
        phi=np.arcsin(level/r);a=np.linspace(pi-phi,2*pi+phi,106)
        y=r*np.cos(a);z=r*np.sin(a);half=y[-1]
        chord=np.linspace(half,-half,53)[1:-1];q=np.abs(chord)/half
        top=level-.106*(1.-q**13)
        yy=np.r_[y,chord];zz=np.r_[z,top]
        rings.append(np.c_[np.full(len(yy),x),yy,Z+zz])
    from orbifolia import sweep
    return sweep("Reservoir / free ink surface",np.asarray(rings)*.001,mat)

def clip(mat):
    # Spring leaf at the crown; underside dome at the tip gives a visible return and paper gap.
    xs=np.array([7.1,7.32,7.94,9.,11.,15.,22.,31.,39.,45.,48.,50.,51.2,51.8])
    zs=np.array([8.06,8.06,8.07,8.16,8.49,8.71,8.67,8.52,8.39,8.33,8.16,7.91,7.49,7.28])
    ws=np.array([.39,.87,1.28,1.48,1.47,1.33,1.21,1.11,1.22,1.55,1.68,1.61,1.36,.77])
    a=np.arange(40)*2*pi/40.;rings=[]
    dense=np.linspace(xs[0],xs[-1],112)
    for x in dense:
        w=np.interp(x,xs,ws);h=np.interp(x,xs,zs);depth=.23+.28*np.exp(-((x-8.02)/1.10)**2)
        y=w*np.sign(np.cos(a))*np.abs(np.cos(a))**.80;z=depth*np.sign(np.sin(a))*np.abs(np.sin(a))**.66
        rings.append(np.c_[np.full(len(a),CAP_X+x),CAP_Y+y-.27*np.sin(pi*(x-xs[0])/(xs[-1]-xs[0])),Z+h+z])
    from orbifolia import sweep
    return sweep("Cap / bowed spring clip",np.asarray(rings)*.001,mat)

def main(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local-only")
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system="METRIC"
    resin=ebonite(out);stamp=engraving(out);gold=metal("Satin champagne trim",(.72,.456,.229),.267)
    white=metal("Pale polished tipping",(.628,.641,.630),.22)
    bronze=metal("Graphite bronze threads",(.274,.186,.104),.36)
    feedmat=plain("Dark ebonite feed",(.029,.035,.037),.437);grip=plain("Soft polish petrol section",(.013,.030,.032),.261)
    amber=crown("Honey resin window",(.925,.744,.399),.0082,.0011,.157)
    clear=crown("Clear cartridge shell",(.989,.986,.978),.16,.00011,.071)
    ink=plain("Blue black ink sample",(.010,.024,.035),.177)
    shell("Rear barrel",[(.42,2.52),(.66,3.66),(1.31,4.47),(2.73,5.16),(5.69,5.54),(15.,6.00),(35.,6.44),(56.,6.69),(73.,6.61),(81.8,6.38),(82.2,6.23)],resin,loop=False)
    collar("Window / rear band",81.74,82.63,6.41,4.76,gold)
    shell("Window / amber sleeve",[(82.26,6.16),(82.61,6.32),(89.16,6.29),(89.48,6.12),(89.48,5.10),(82.26,5.10)],amber)
    ink_lens(ink)
    shell("Reservoir / amber core",[(82.12,4.99),(89.67,4.99),(89.67,4.88),(82.12,4.88)],clear)
    collar("Window / front band",89.16,89.995,6.33,4.68,gold)
    shell("Section / sculpted grip",[(89.96,5.03),(95.35,5.22),(95.64,5.61),(97.05,5.55),(101.,5.01),(107.,4.66),(111.24,4.64),(113.03,4.84),(113.58,4.94),(114.22,4.89),(114.49,4.52),(114.49,3.59),(112.42,3.43),(112.16,.65),(89.96,.65)],grip)
    threads(False,bronze);nib(stamp);feed(feedmat)
    for sign in [-1,1]:tip("Nib tip / "+("left" if sign<0 else "right"),sign,white)
    org=(CAP_X,CAP_Y,Z)
    shell("Cap / hollow barrel",[(0.,7.01),(.19,7.35),(.55,7.52),(3.17,7.60),(10.,7.62),(26.,7.63),(39.,7.54),(48.6,7.43),(52.03,7.29),(53.38,6.98),(54.71,6.10),(55.48,4.68),(55.74,2.51),(55.75,.24),(53.72,.24),(53.67,2.43),(53.30,4.63),(52.81,5.66),(51.41,6.24),(5.23,6.29),(0.,6.32)],resin,org)
    # Blind finial bridges the small axial centre used to close the lathed cavity.
    shell("Cap / crown button",[(54.88,1.15),(55.54,2.69),(55.86,2.52),(56.09,1.98),(56.25,.39)],gold,org,loop=False)
    collar("Cap / narrow lip ring",.37,1.12,7.58,7.25,gold,org);collar("Cap / fine ruled band",2.67,3.01,7.69,7.413,gold,org)
    collar("Cap / crown collar",50.37,51.74,7.56,7.21,gold,org);threads(True,bronze);clip(gold)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",export_texcoords=True,
            export_normals=True,export_tangents=True,export_materials="EXPORT",export_image_format="AUTO")
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
