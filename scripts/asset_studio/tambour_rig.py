"""Portable 28-joint tambour; one action deforms real canvas and carries individual rigid reeds."""
from math import pi,cos
import numpy as np,bpy
from mathutils import Matrix,Vector
from tambour_track import COUNT,PITCH,START,track
FRAMES=((1,61.),(24,178.),(33,178.),(70,0.),(79,0.),(96,61.))
def travel(frame):
    if frame<=FRAMES[0][0]:return FRAMES[0][1]
    for (lo,a),(hi,b) in zip(FRAMES,FRAMES[1:]):
        if frame<=hi:
            u=(frame-lo)/(hi-lo);return a+(b-a)*(.5-.5*cos(pi*u))
    return FRAMES[-1][1]
def rig(sc,home,rigid):
    data=bpy.data.armatures.new('Tambour articulated carrier');arm=bpy.data.objects.new('Tambour carrier',data)
    sc.collection.objects.link(arm);bpy.context.view_layer.objects.active=arm;arm.select_set(True);arm.show_in_front=False
    bpy.ops.object.mode_set(mode='EDIT')
    for i in range(COUNT):
        xy=track(START+home+(i+.5)*PITCH)[0]*.001;b=data.edit_bones.new(f'Rail_{i:02d}')
        b.head=(xy[0],xy[1],.012);b.tail=(xy[0],xy[1],.082)
    bpy.ops.object.mode_set(mode='OBJECT');data.display_type='STICK'
    cloth=sc.objects['Linen sail']
    for o in [sc.objects['Reed %02d'%i] for i in range(COUNT)]+[sc.objects['Turned brass finger pull'],cloth]:
        obj_world=o.matrix_world.copy();o.parent=arm;o.matrix_world=obj_world
        if o==cloth:
            groups=[o.vertex_groups.new(name=f'Rail_{i:02d}') for i in range(COUNT)]
            N=len(o.data.vertices)//4;ss=np.linspace(0.,COUNT*PITCH-.58,N)
            for j,s in enumerate(ss):
                f=float(np.clip(s/PITCH-.5,0.,COUNT-1));a=int(f);b=min(a+1,COUNT-1);w=f-a;ids=list(range(4*j,4*j+4))
                if 1.-w>1e-8:groups[a].add(ids,1.-w,'REPLACE')
                if b!=a and w>1e-8:groups[b].add(ids,w,'REPLACE')
        else:
            i=int(o.name[-2:]) if o.name.startswith('Reed ') else 0
            grp=o.vertex_groups.new(name=f'Rail_{i:02d}');grp.add(list(range(len(o.data.vertices))),1.,'REPLACE')
        mod=o.modifiers.new('Timber and linen rail','ARMATURE');mod.object=arm
    rest=[data.bones[f'Rail_{i:02d}'].matrix_local.copy() for i in range(COUNT)];previous={}
    for f in range(1,97):
        x=travel(f)
        for i in range(COUNT):
            s=START+(i+.5)*PITCH;delta=rigid(s+x)@rigid(s+home).inverted()
            B=rest[i];basis=B.inverted()@delta@B;q=basis.to_quaternion()
            if i in previous:q.make_compatible(previous[i])
            previous[i]=q.copy()
            b=arm.pose.bones[f'Rail_{i:02d}'];b.rotation_mode='QUATERNION';b.location=basis.to_translation();b.rotation_quaternion=q
            b.keyframe_insert('location',frame=f,group=b.name);b.keyframe_insert('rotation_quaternion',frame=f,group=b.name)
    if arm.animation_data and arm.animation_data.action:arm.animation_data.action.name='Rivo | Slide, reveal, close'
    sc.frame_start=1;sc.frame_end=96;sc.render.fps=24;sc.frame_set(1);bpy.context.view_layer.update()
    return arm
