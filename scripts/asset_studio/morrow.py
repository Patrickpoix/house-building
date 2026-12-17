"""Morrow-L02, pale ash and individually woven oat-linen table lamp."""
from pathlib import Path
from math import cos,sin,pi
import sys,bpy,bmesh,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from oat_flax import linen,weave,blonde_ash,R_BOTTOM,R_TOP,BOTTOM,TOP
from isola import sweepyarn
from ocellus import Batch
from lune import surface
from worsted import plain
ASSET='Morrow-L02';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def turned(name,rows,mat,oval=(1.,1.),N=176):
    a=np.array(rows,float);p=[];ix=[];faces=[];uv=[];group=[]
    for radius,z,k in a:
        idx=len(p)
        if radius==0:p.append((0,0,z*.001));ix.append([idx]);continue
        p.extend((radius*cos(t)*.001*oval[0],radius*sin(t)*.001*oval[1],z*.001) for t in np.arange(N)*2*pi/N);ix.append(list(range(idx,idx+N)))
    for k,(aa,bb) in enumerate(zip(ix,ix[1:])):
        A=a[k];B=a[k+1]
        for j in range(N):
            d=(j+1)%N;t=j/N;s=(j+1)/N
            if len(aa)==1:
                fs=[aa[0],bb[d],bb[j]];st=[(.5,.5),(s,B[1]/175.),(t,B[1]/175.)]
            elif len(bb)==1:
                fs=[aa[j],aa[d],bb[0]];st=[(t,A[1]/175.),(s,A[1]/175.),(.5,.5)]
            else:
                fs=[aa[j],aa[d],bb[d],bb[j]];st=[(t,A[1]/175.),(s,A[1]/175.),(s,B[1]/175.),(t,B[1]/175.)]
            if A[2]==1:st=[(p[i][0]*1000./142.+.5,p[i][1]*1000./142.+.5) for i in fs]
            faces.append(fs);uv.extend(st);group.append(A[2])
    o=surface(name,p,faces,uv,mat[0])
    if len(mat)>1:o.data.materials.append(mat[1]);o.data.polygons.foreach_set('material_index',np.array(group,np.int32))
    return o
def band(name,R,z,width,sp,mat):
    f=[];v=[];uv=[];J=256;M=16
    for j in range(J):
        theta=2*pi*j/J
        for i in range(M):
            a=2*pi*i/M;r=R+width*cos(a)+.14*sin(3*theta+.63)
            v.append((.001*r*cos(theta),.001*r*sin(theta),.001*(z+sp*sin(a))))
    for i in range(J):
        for j in range(M):
            k=(i+1)%J;l=(j+1)%M;f.append([i*M+j,k*M+j,k*M+l,i*M+l])
            uv.extend([(i/J,j/M),((i+1)/J,j/M),((i+1)/J,(j+1)/M),(i/J,(j+1)/M)])
    return surface(name,v,f,uv,mat)
def stand(wood,satin,body,por,glow):
    a=[(0.,1.6,1),(44,1.6,1),(56.5,1.6,1),(61.7,2.64,1),(64.88,4.4,0),(66.19,6.5,0),
     (66.28,8.23,0),(65.82,9.87,0),(64.1,11.9,0),(61.80,13.45,0),(57.82,15.2,0),(52.60,16.51,0),
     (44.19,18.15,0),(32.33,19.82,0),(18.44,20.77,0),(0.,21.10,1)]
    o=turned('Soft oval plinth, ring-porous ash',a,wood,(1.13,.90))
    a=[(0.,20.49,1),(14.30,20.50,1),(14.70,22.,0),(14.15,25.44,0),(13.21,29.42,0),(12.13,36.12,0),(10.86,46.44,0),
      (9.69,60.43,0),(8.63,77.14,0),(8.14,94.44,0),(7.75,117.4,0),(8.03,143.28,0),(8.56,163.33,0),
      (9.63,175.62,0),(11.76,185.41,0),(11.93,194.,0),(11.00,196.7,1),(0,196.7,1)]
    turned('Pale ash turned stem',a,wood)
    a=[(0.,190.,0),(11.46,190.,0),(14.33,191.24,0),(13.95,195.2,0),(11.65,199.9,0),(11.65,212.8,0),
      (10.67,214.33,0),(0.,214.33,0)]
    turned('Satin copper socket shell',a,[satin])
    # Closed independent opal diffuser wall and internally emissive light body.
    rings=[(75.3,326.3,0),(75.52,326.9,0),(76.04,326.9,0),(76.14,326.20,0),(97.64,181.43,0),
           (97.52,180.76,0),(96.91,180.76,0),(96.81,181.42,0),(75.3,326.3,0)]
    # The annulus has no end caps. Reverse to match geometric orientation, then
    # explicitly close its duplicate seam during native build without touching output.
    diffus=turned('Continuous opal liner inside weave',rings,[por],N=220)
    b=bmesh.new();b.from_mesh(diffus.data);bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1e-8);bmesh.ops.recalc_face_normals(b,faces=list(b.faces));b.to_mesh(diffus.data);b.free()
    v=[(0,213.6,0),(11.3,213.6,0),(12.0,218.1,0),(14.16,223.22,0),(19.54,229.51,0),(21.33,234.81,0),(21.69,246.32,0),
        (20.32,255.4,0),(17.74,262.91,0),(12.33,268.0,0),(6.15,269.84,0),(0.,270.01,0)]
    turned('Portable warm luminous bulb',v,[glow])
    for z,r in [(BOTTOM+.25,R_BOTTOM),(TOP-.22,R_TOP)]:
        band('Bound lower rim' if z<200 else 'Bound upper rim',r,z,1.52,2.34,body)
    for j in range(3):
        a=j*2*pi/3+pi/13;g=np.linspace(0,1,77);radius=11.+87.2*g;theta=a+.11*np.sin(pi*g)
        p=np.c_[radius*np.cos(theta),radius*np.sin(theta),196.-15.8*g**1.26]
        b=Batch();sweepyarn(b,p,np.full(len(g),.87));b.finish('Independent copper saddle support '+str(j+1),[satin])
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local-only')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    ash=blonde_ash(out);m=linen(out);trim=plain('Natural flax binding',(.638,.514,.367),.76)
    satin=plain('Satin warm red brass',(.496,.263,.114),.40);satin.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value=.70
    por=plain('Opal translucent cellulose lining',(.847,.754,.592),.68)
    bs=por.node_tree.nodes['Principled BSDF'];bs.inputs['IOR'].default_value=1.43;bs.inputs['Transmission Weight'].default_value=.67
    light=plain('Warm opal emitter',(.930,.821,.647),.32);bs=light.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(1.,.704,.444,1.);bs.inputs['Emission Strength'].default_value=12.4
    stand(ash,satin,trim,por,light);weave(m)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    # Blender's static glTF sheen omits the separate native weight. Carry the
    # product as the portable tint after the original .blend has been saved.
    for yarnmat in m:
        bs=yarnmat.node_tree.nodes['Principled BSDF'];weight=bs.inputs['Sheen Weight'].default_value
        tint=bs.inputs['Sheen Tint'];tint.default_value=(*[c*weight for c in tint.default_value[:3]],1.)
        bs.inputs['Sheen Weight'].default_value=1.
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
