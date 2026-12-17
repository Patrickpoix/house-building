"""Measure actual imported clock hand positions across the playable 60-second clip."""
from pathlib import Path
from math import atan2,pi
import sys,struct,bpy,bmesh,json,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from linden import ASSET,ROOT,ORIGIN,INITIAL,FPS
from linden_dial import LENGTHS,hands
from lookdev import load,studio,orient
def audit(out,sc,mode):
    objects={k:sc.objects['Independent '+k+' hand'] for k in ('hour','minute','second')}
    e=[];thicks={};r0={};touch=[]
    def bvh(ob):
        bm=bmesh.new();bm.from_mesh(ob.data);bm.transform(ob.matrix_world);k=BVHTree.FromBMesh(bm);bm.free();return k
    guards={name:bvh(sc.objects[name]) for name in ('Oiled ash turned case','Separate optical cover glass','Eggshell paper dial 60 indexed ticks')}
    for step in range(61):
        sc.frame_set(1+step*sc.render.fps);bpy.context.view_layer.update()
        expect=hands(INITIAL+step)
        if step%3==0:
            b={k:bvh(o) for k,o in objects.items()}
            touch.extend((step,a,z,len(c.overlap(f))) for a,c in b.items() for z,f in {**guards,**b}.items() if a!=z and c.overlap(f))
        for k,o in objects.items():
            delta=o.matrix_world@Vector((0,LENGTHS[k]*.001,0))-Vector(ORIGIN)
            a=atan2(delta.x,delta.z);d=(a-expect[k]+pi)%(2*pi)-pi
            e.append([step,k,d*180/pi])
            if step==0:
                world=[o.matrix_world@v.co for v in o.data.vertices];thicks[k]=[min(p.y for p in world)*1000.,max(p.y for p in world)*1000.]
                r0[k]=1000.*max(v.length for v in [Vector((a.x,0,a.z-ORIGIN[2])) for a in world])
    r=list(e)
    sta=dict(positions=len(r),max_degrees=max(abs(x[-1]) for x in r),
        case_clearance_depth_mm=thicks,actual_hand_reach_mm=r0,animation_fps=sc.render.fps,touch_tests=21,physical_intersections=touch)
    if mode=='glb':
        f=(out/(ASSET+'.glb')).open('rb')
        c=struct.unpack('<4sIIII',f.read(20))[3];g=json.loads(f.read(c));f.close()
        sta['portable_clips']=[len(a['channels']) for a in g['animations']]
    print('CLOCK FIT',mode,sta,flush=True);(out/('clock-fit-'+mode+'.json')).write_text(json.dumps(sta,indent=2))
    if touch or (mode=='glb' and sta['portable_clips']!=[3]) or sta['max_degrees']>.25 or any(not(-.05<r0[k]-LENGTHS[k]<.05) for k in r0):raise ValueError('Actual imported clock hands do not track')
def main(tag,mode,view='audit',w='960',spp='52'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    if view.startswith('pose-'):
        sec=int(view[5:]);sc.frame_set(1+sec*sc.render.fps);kind='face'
    else:
        sc.frame_set(1);kind=view
    c=studio(sc);P,A,S={'face':((0,-.350,.090),(0,0,.089),.172),'clock':((.177,-.240,.180),(0,0,.082),.198),
        'crown':((-.079,-.159,.106),(0,-.003,.089),.066),'full':((.177,-.240,.180),(0,0,.079),.254),'dial':((0,-.350,.090),(0,0,.088),.231),'foot':((.118,-.158,.057),(.036,0,.021),.089),
        'back':((-.155,.268,.155),(0,.024,.074),.197)}[kind]
    c.location=P;orient(c,A);c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
