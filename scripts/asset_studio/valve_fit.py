"""Reopen the two loose valves, trace their real relief, inspect ears and recomposed margins."""
import sys,json
from pathlib import Path
from math import pi,sin,cos,atan2
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/"scripts")]
from lookdev import load,studio,orient,seamless_backdrop,audit
from pallia import ASSET,ROOT,LABEL,XOFF,contour

def vertices(o):
    m=np.asarray(o.matrix_world);c=np.empty((len(o.data.vertices),3),np.float32);o.data.vertices.foreach_get("co",c.ravel());return c@m[:3,:3].T+m[:3,3]
def geo(o,right):
    v=vertices(o);x=XOFF[int(right)]*.001
    hinge=v[(np.abs(v[:,0]-x)<.000002)&(np.abs(v[:,1])<.000002)]
    if len(hinge)<2:raise ValueError(("dorsal vertices",right,len(hinge)))
    local=contour(np.array(0.),np.array(0.),right)[3]
    z=(hinge[:,2].max() if right else hinge[:,2].min())-local*.001
    return v,np.array([x,0.,z])
def from_vertices(ob,v):return BVHTree.FromPolygons(v.tolist(),[tuple(f.vertices) for f in ob.data.polygons])
def line(b,x,y):
    pos1=b.ray_cast(Vector((x*.001,y*.001,.088)),Vector((0,0,-1)),.160)[0]
    pos2=b.ray_cast(Vector((x*.001,y*.001,-.070)),Vector((0,0,1)),.16)[0]
    if pos1 is None or pos2 is None:return None
    return pos1.z*1000.,pos2.z*1000.
def extrema(a,z):
    # Remove the broad doming without assigning protrusions by the blueprint's phases.
    z=z-np.polyval(np.polyfit(a,z,5),a);z=np.convolve(np.pad(z,(6,6),mode="edge"),np.ones(13)/13,mode="valid")
    idx=np.flatnonzero((z[1:-1]>=z[:-2])&(z[1:-1]>z[2:]))+1
    sel=[]
    for i in idx:
        local=z[i]-max(z[max(0,i-30):i+1].min(),z[i:min(len(z),i+31)].min())
        if local>.24 and (not sel or a[i]-a[sel[-1]]>4.):sel.append(int(i))
    return a[sel].tolist()
def inspect(out,scene,mode):
    audit(scene,mode);b=[];result={}
    for right in [False,True]:
        ob=scene.objects[LABEL[int(right)]];v,off=geo(ob,right);v-=off
        bb=from_vertices(ob,v);b.append(bb);dims=(v.max(axis=0)-v.min(axis=0))*1000
        a=np.linspace(-71.9,71.9,1255);r=np.deg2rad(a)
        x,y,*_=contour(r,np.full_like(r,.735),right)
        zz=np.array([line(bb,float(px),float(py)) for px,py in zip(x,y)])
        peaks=extrema(a,-zz[:,1] if right else zz[:,0])
        thickness=[]
        for t in np.linspace(.06,.982,23):
            aa=np.linspace(-1.32,1.32,51);x,y,*_=contour(aa,np.full_like(aa,t),right)
            for xx,yy in zip(x,y):
                top,bot=line(bb,float(xx),float(yy));thickness.append(top-bot)
        def outline(deg):
            aa=deg*pi/180;rad0=0.;rad1=102.
            for _ in range(19):
                d=(rad0+rad1)/2.
                if line(bb,d*sin(aa),d*cos(aa)) is None:rad1=d
                else:rad0=d
            return (rad0+rad1)/2.
        scar=[]
        for px,py in [(9.5,48.3),(8.1,48.),(10.1,49.)]:scar.append(line(bb,px,py))
        result[LABEL[int(right)]]=dict(dims_mm=dims.tolist(),profile_crest_count=len(peaks),crest_degrees=peaks,
               sampled_vertical_gauge_mm=[min(thickness),max(thickness)],gauge_count=len(thickness),
               right_and_left_ear_recess_radii_mm=[outline(82.16),outline(-82.16)],
               inner_range_mm=[float(v[:,2].min())*1000.,float(v[:,2].max())*1000.])
    overlaps=b[0].overlap(b[1]);margin=[]
    for a in np.linspace(-1.19,1.19,121):
        x,y,*_=contour(np.asarray(a),np.asarray(.992),False)
        left=line(b[0],float(x),float(y));right=line(b[1],float(x),float(y))
        if left and right:margin.append(left[1]-right[0])
    dorsal=[]
    for x in np.r_[np.linspace(-24.,-4.,41),np.linspace(4.,24.,41)]:
        l=line(b[0],float(x),.18);r=line(b[1],float(x),.18)
        if l and r:dorsal.append(l[1]-r[0])
    stats=dict(dorsal_count=len(dorsal),dorsal_gap_mm=[min(dorsal),max(dorsal)],valves=result,closed_coincident_faces=len(overlaps),commissure_samples=len(margin),gap_mm=[min(margin),max(margin)])
    print("SCALLOP",mode,json.dumps(stats),flush=True)
    with (out/("shell-fit-"+mode+".json")).open("x") as f:json.dump(stats,f,indent=2)
    if len(dorsal)!=82 or min(dorsal)<=0 or max(dorsal)>.53:raise ValueError("dorsal ears do not nearly meet in the reference pose")
    if overlaps or min(margin)<=0 or len(margin)<110:raise ValueError("intersecting shell margins")
    if any(d["profile_crest_count"]!=16 for d in result.values()):raise ValueError("recheck number or prominence of actual ribs")
def main(tag,mode,view,w="960",spp="42"):
    out=ROOT/tag;scene=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=="audit":return inspect(out,scene,mode)
    obj=[scene.objects[n] for n in LABEL]
    if view in ('white','notch','outer-pair'):
        o=obj[1];_,ctr=geo(o,True);m=Matrix.Translation(ctr)@Matrix.Rotation(pi,4,'Y')@Matrix.Translation(-ctr)
        o.matrix_world=m@o.matrix_world;bpy.context.view_layer.update()
        o.matrix_world=Matrix.Translation((0,0,-vertices(o)[:,2].min()+.000004))@o.matrix_world
    if view=='closed':
        info=[geo(o,int(i)) for i,o in enumerate(obj)]
        anchor=info[1][1].copy();anchor[0]=0.
        for i,o in enumerate(obj):o.matrix_world=Matrix.Translation(anchor-info[i][1])@o.matrix_world
    bpy.context.view_layer.update();cam=studio(scene);c=seamless_backdrop();pos,aim,sc={
      "pair":((.040,-.217,.298),(.0,.049,.009),.253),
      "outer-pair":((-.021,-.025,.301),(.0,.048,.01),.258),
      "white":((.127,.007,.198),(.062,.045,.014),.137),
      "notch":((.070,-.037,.103),(.040,.008,.007),.039),
      "russet":((-.114,.006,.168),(-.062,.044,.005),.134),
      "growth":((-.067,.126,.082),(-.054,.072,.005),.043),
      "interior":((.087,.007,.244),(.073,.045,.012),.092),
      "lip":((.097,.151,.077),(.074,.084,.022),.047),
      "closed":((.086,-.178,.116),(.0,.045,.018),.146),
    }[view]
    c.rotation_euler.z=atan2(aim[1]-pos[1],aim[0]-pos[0]);cam.location=pos;orient(cam,aim);cam.data.type="ORTHO";cam.data.ortho_scale=sc;cam.data.clip_start=.001
    scene.render.resolution_x=int(w);scene.render.resolution_y=int(w)*3//4;scene.cycles.samples=int(spp)
    dst=out/f"{mode}-{view}-{w}.png"
    if dst.exists():raise FileExistsError(dst)
    scene.render.filepath=str(dst);bpy.ops.render.render(write_still=True)
if __name__=="__main__":main(*sys.argv[sys.argv.index("--")+1:])
