"""Aurelia: fully open ginkgo-print folding fan. Dimensions in mm except at mesh emission."""
import sys,json
from pathlib import Path
from math import pi,sin,cos
import bpy
import numpy as np
PROJECT=Path.cwd()
sys.path[:0]=[str(Path(__file__).resolve().parent),str(PROJECT/"scripts")]
from lune import surface
from worsted import plain
from meridian import turn,metal
from fan_print import bamboo,print_sheet,pulp,reverse_sheet
ASSET="Aurelia-W04";ROOT=PROJECT/"assets"/"Studio"/ASSET
COUNT=17;OPEN=144.*pi/180.;THETA=np.linspace(-OPEN/2,OPEN/2,COUNT)
TH=np.array([.93]+[.53]*(COUNT-2)+[.93]);Z=.83+np.cumsum(TH)-TH/2.+.052*np.arange(COUNT)
HOLE=1.45;PIN=1.385;PAPER=.167
def angle(s):return THETA[0]+OPEN*s/(COUNT-1)
def radial(s,t):
    wave=np.sin(pi*np.asarray(s))**2
    return 84.+.37*wave+np.asarray(t)*(119.5+1.48*wave)
def bed(s,r):
    a=angle(s)
    return 10.4+.0062*(r-84.)+.95*np.sin(a+.29)+.31*np.cos(2.*a-.36)
def lift(s,r):
    f=2.*np.abs(np.asarray(s)-np.rint(s))
    plateau=np.clip(1.42/(np.asarray(r)*OPEN/(COUNT-1)*.5),.07,.24)
    q=np.clip((f-plateau)/(1.-plateau),0.,1.)
    # A flattened seat on each rib and a rounded ridge, not a sinusoidal sheet.
    soft=.08
    ramp=np.where(q<soft,q*q/(2*soft),np.where(q>1.-soft,1.-soft-(1.-q)**2/(2*soft),q-soft/2.))/(1.-soft)
    return (.023*r+.19)*ramp
def leaf_print(mat,reverse):
    nr=25;na=32*(COUNT-1)+1;ss=np.linspace(0.,COUNT-1,na);tt=np.linspace(0.,1.,nr)
    s,t=np.meshgrid(ss,tt);r=radial(s,t);a=angle(s);h=bed(s,r)+lift(s,r)
    xyz=np.stack((r*np.sin(a),r*np.cos(a),h),axis=-1)
    x=np.zeros((nr,na));x[:,1:]=np.cumsum(np.linalg.norm(np.diff(xyz,axis=1),axis=2),axis=1);x/=x[:,-1,None]
    uvgrid=np.stack([x,t],axis=-1).reshape(-1,2)
    bot=xyz.reshape(-1,3);top=bot.copy();top[:,2]+=PAPER
    v=np.vstack([top,bot]);K=len(top);f=[];uv=[];mats=[]
    def face(ids,coords,mi=0):
        f.append(tuple(ids));uv.extend(np.asarray(coords).tolist());mats.append(mi)
    for j in range(nr-1):
        for i in range(na-1):
            k=j*na+i;ids=np.array([k,k+1,k+na+1,k+na])
            face(ids,uvgrid[ids]);face(K+ids[::-1],uvgrid[ids[::-1]],1)
    boundary=list(range(na))+list(range(2*na-1,K,na))+list(range(K-2,K-na-1,-1))+list(range(K-2*na,0,-na))
    ar=0.
    for b,k in enumerate(boundary):
        n=boundary[(b+1)%len(boundary)];length=np.linalg.norm(top[n]-top[k]);new=ar+length/110.
        face([n,k,K+k,K+n],[(new,0.),(ar,0.),(ar,PAPER/110.),(new,PAPER/110.)],1);ar=new
    ob=surface("Continuous printed paper leaf",(.001*v).tolist(),f,uv,mat)
    ob.data.materials.append(reverse);ob.data.polygons.foreach_set("material_index",np.asarray(mats,np.int32))
    return ob

def stick(i,wood):
    guard=i in (0,COUNT-1);h=4.55 if guard else 4.14
    aa=THETA[i];width=TH[i];basez=Z[i]
    casing=203.95 if guard else 196.65
    # Polar bore -> shaped open-ended head; no hidden cylinder or boolean for the pin.
    theta=np.unique(np.round(np.r_[np.arange(84)*2*pi/84.,np.arctan2(7.1,h),np.arctan2(7.1,-h)],12))
    cs=np.cos(theta);sn=np.sin(theta)
    rr=np.where(sn<=0.,h,np.minimum(h/np.maximum(1e-12,np.abs(cs)),7.1/np.maximum(sn,1e-12)))
    out=np.c_[cs*rr,sn*rr];inside=np.c_[cs*HOLE,sn*HOLE];n=len(theta)
    xy=list(inside)+list(out)
    join=np.array([n+k for k,pp in enumerate(out) if abs(pp[1]-7.1)<.00001])
    join=join[np.argsort([xy[q][0] for q in join])]
    fractions=np.array([xy[q][0]/h for q in join]);pos=join.tolist();f2=[]
    for k in range(n):
        l=(k+1)%n;f2.append([k,n+k,n+l,l])
    # The broad shoulder narrows into a hidden slip glued under each fold.
    if guard:
        rows=[(11.,4.11),(18.,3.67),(32.,3.04),(55.,2.92),(75.,3.11),(84.,3.04),
              (101.,2.73),(127.,2.53),(155.,2.32),(183.,2.02),(casing-2.2,1.84),(casing-.56,1.48),(casing,.78)]
    else:
        rows=[(11.,3.82),(18.,3.40),(32.,2.88),(55.,3.24),(71.,3.65),(77.,3.50),(81.7,2.92),
              (84.,1.36),(89.,1.10),(103.,.98),(132.,.91),(163.,.83),(186.,.77),
              (casing-1.2,.70),(casing-.25,.49),(casing,.24)]
    for r,w in rows:
        nxt=[]
        for u in fractions:nxt.append(len(xy));xy.append([u*w,r])
        f2.extend([[pos[j],pos[j+1],nxt[j+1],nxt[j]] for j in range(len(pos)-1)])
        pos=nxt
    xy=np.asarray(xy);w0=xy[:,0];r=xy[:,1];q=np.clip((r-50.)/31.,0.,1.);q=q*q*(3.-2*q)
    # Upper rib surface meets sheet underside. The seat remains flat through 2.84 mm of width.
    high=(1.-q)*(basez+width/2.)+q*(bed(i,r)+.017)
    htip=.79 if guard else .42;thick=(1.-q)*width+q*htip
    x=w0*cos(aa)+r*sin(aa);y=-w0*sin(aa)+r*cos(aa)
    top=np.c_[x,y,high];bottom=np.c_[x,y,high-thick];v=np.vstack([top,bottom]);K=len(top)
    orig_uv=np.c_[.44+.083*i+w0/19.,r/165.+.081*i]
    f=[];uv=[];edges={}
    def face(ids,coords):f.append(tuple(ids));uv.extend(np.asarray(coords).tolist())
    for ids in f2:
        a=np.asarray(ids);face(a,orig_uv[a]);face(K+a[::-1],orig_uv[a[::-1]])
        for e,d in zip(ids,ids[1:]+ids[:1]):
            if (d,e) in edges:del edges[(d,e)]
            else:edges[(e,d)]=1
    for k,l in edges:
        L=np.linalg.norm(top[l]-top[k])/32.
        face([l,k,K+k,K+l],[(L,0.),(0.,0.),(0.,thick[k]/32.),(L,thick[l]/32.)])
    ob=surface(("Guard " if guard else "Slip ")+f"{i+1:02d}",(.001*v).tolist(),f,uv,wood)
    # Flat bamboo faces and softened cut edges. A small actual break catches light at the pin.
    bpy.context.view_layer.objects.active=ob;ob.select_set(True)
    mod=ob.modifiers.new("Cut edge","BEVEL");mod.width=.000068 if guard else .000038
    mod.segments=2;mod.limit_method="ANGLE";mod.angle_limit=.59;mod.affect="EDGES"
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Keep one smoothing convention through the small bevels for portable GLB topology.
    for pp in ob.data.polygons:pp.use_smooth=True
    ob.select_set(False)
    return ob

def assemble(tag):
    if not(tag.startswith("r") and tag[1:].isdigit()):raise ValueError("revision")
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/".gitignore"
    if not ig.exists():ig.write_text("*\n",encoding="ascii")
    if ig.read_text().strip()!="*":raise ValueError("local-only")
    out=ROOT/tag;out.mkdir(exist_ok=False)
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system="METRIC"
    grain=pulp(np.random.default_rng(59103));printed=print_sheet(out,grain);paper=reverse_sheet(out,grain)
    wood=bamboo(out);toast=bamboo(out,True)
    leaf_print(printed,paper)
    for i in range(COUNT):stick(i,toast if i in (0,COUNT-1) else wood)
    pin=metal("Warm satin bronze",(.54,.314,.147),.32)
    hub=metal("Aged collar",(.184,.126,.073),.36)
    lo=Z[0]-TH[0]/2.;hi=Z[-1]+TH[-1]/2.
    turn("Single pivot",[(PIN-.08,lo-.55),(PIN,lo-.48),(PIN,hi+.55),(PIN-.08,hi+.61)],pin)
    for sign,z in [(-1,lo),(1,hi)]:
        collar=[(1.399,-.012),(2.49,-.012),(2.63,.059),(2.55,.233),(1.399,.233)]
        pts=[(r,z+sign*h) for r,h in collar]
        turn(("Face" if sign==1 else "Back")+" washer",pts if sign==1 else pts[::-1],hub,hollow=True)
        cap=[(1.10,.207),(2.08,.206),(2.28,.283),(2.19,.398),(1.76,.508),(1.11,.591),(.28,.636)]
        pts=[(r,z+sign*h) for r,h in cap]
        turn(("Face" if sign==1 else "Back")+" pivot head",pts if sign==1 else pts[::-1],pin)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+".blend")),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+".glb")),export_format="GLB",
          export_texcoords=True,export_normals=True,export_tangents=True,export_materials="EXPORT",export_image_format="AUTO")
if __name__=="__main__":assemble(*sys.argv[sys.argv.index("--")+1:])
