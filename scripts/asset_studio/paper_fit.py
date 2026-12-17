"""Reopen paper-cord stool and test real crossing phase, frame contact, and close-up surfaces."""
from pathlib import Path
import sys,json,bmesh,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from tarn import ASSET,ROOT
from paper_seat import X,Y,NX,NY
from lookdev import load,studio,orient
def body(o,parts=False):
    b=bmesh.new();b.from_mesh(o.data);b.transform(o.matrix_world)
    if any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
    bb=BVHTree.FromBMesh(b);op=sum(not e.is_manifold for e in b.edges);v=b.calc_volume(signed=True);n=0
    if parts:
        for vtx in b.verts:vtx.tag=False
        for vtx in b.verts:
            if vtx.tag:continue
            n+=1;vtx.tag=True;todo=[vtx]
            while todo:
                u=todo.pop()
                for ed in u.link_edges:
                    a=ed.other_vert(u)
                    if not a.tag:a.tag=True;todo.append(a)
    b.free();return bb,dict(open_edges=op,volume=v,closed_pieces=n)
def audit(out,sc,mode):
    warp={};weft={};rs={};ls={}
    for o in sc.objects:
        if o.type!='MESH':continue
        name=o.name
        if name.startswith('Paper cord warp'):warp[int(name.split()[-1])]=body(o,True)
        elif name.startswith('Paper cord weft'):weft[int(name.split()[-1])]=body(o,True)
        elif name.startswith('Splayed ash support'):ls[name]=body(o)[0]
        elif 'rail' in name.lower() or name.startswith('Low stabilizer'):rs[name]=body(o)[0]
    z0=[np.linspace(-X+11,X-11,NX),np.linspace(-Y+11,Y-11,NY)];test=[]
    for ii in range(1,NX-1,3):
        for jj in range(1,NY-1,3):
            x=z0[0][ii]*.001;y=z0[1][jj]*.001;o=Vector((x,y,.51));d=Vector((0,0,-1))
            a=warp[ii//10*10][0].ray_cast(o,d,.18)[0];b=weft[jj//10*10][0].ray_cast(o,d,.18)[0]
            test.append(((a.z-b.z)*1000*(1 if (ii+jj)%2==0 else -1)) if a and b else None)
    ends=[];rails=['Wrapped long rail -1','Wrapped long rail 1','Wrapped end rail -1','Wrapped end rail 1']
    for mats,group in [(warp,rails[:2]),(weft,rails[2:])]:
        for k,(bb,_) in mats.items():
            ends.append([k,*[len(bb.overlap(rs[r])) for r in group]])
    links={n:[key for key,c in rs.items() if len(x.overlap(c))] for n,x in ls.items()}
    overlap=[]
    for i,(a,_) in warp.items():
        for j,(b,_) in weft.items():
            ab=a.overlap(b)
            if ab:overlap.append([i,j,len(ab)])
    outd=dict(cross_thread_surface_overlaps=overlap,warp=sum(r['closed_pieces'] for _,r in warp.values()),weft=sum(r['closed_pieces'] for _,r in weft.values()),
        ordered=[sum(n is not None and n>.05 for n in test),len(test)],gap_mm=[min(v for v in test if v is not None),max(v for v in test if v is not None)],
        carrier_wrap_contacts=ends,foot_side_contacts=links)
    print('TARN FIT',mode,outd,flush=True);(out/('paper-fit-'+mode+'.json')).write_text(json.dumps(outd,indent=2))
    if overlap or outd['warp']!=NX or outd['weft']!=NY or not all(v is not None and v>.05 for v in test) or any(not a1 or not a2 for _,a1,a2 in ends) or any(len(v)!=3 for v in links.values()):raise ValueError('Actual seat crossing or mount failed')
def main(tag,mode,view='audit',w='960',spp='56'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':return audit(out,sc,mode)
    cam=studio(sc);P,A,S={'stool':((.361,-.525,.498),(0,-.012,.205),.656),'volume':((.361,-.525,.498),(0,-.012,.206),.881),'full':((.361,-.525,.498),(0,-.012,.206),.758),'seat':((.282,-.413,.654),(0.,0.,.407),.525),
      'warp':((.093,-.178,.495),(.025,-.124,.412),.079),'tenon':((.364,-.275,.440),(.193,-.142,.388),.095),
      'bottom':((.381,-.440,.114),(.017,-.024,.345),.530)}[view]
    cam.location=P;orient(cam,A);cam.data.type='ORTHO';cam.data.ortho_scale=S;cam.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp);f=out/f'{mode}-{view}-{w}.png'
    if f.exists():raise FileExistsError(f)
    sc.render.filepath=str(f);bpy.ops.render.render(write_still=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
