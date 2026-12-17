"""Lucca G02: original leather fielder's glove. Closed shell with five internal finger stalls."""
from pathlib import Path
from math import pi
import sys,bpy,bmesh,numpy as np
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from glove_web import webbing,laces
from glove_sewing import seams
from fielder_field import sample_field,extract,comps,layer,mid,guide,cuff_open
from camera_finish import material
from hide import lattice,cell_edges
from lune import surface
from worsted import plain
ASSET='Lucca-G02';ROOT=Path.cwd()/'assets'/'Studio'/ASSET
def hides(out):
    rng=np.random.default_rng(592);s=(np.arange(2048,dtype=np.float32)+.5)/2048;u=s[None,:];v=s[:,None]
    nub=cell_edges(rng);coarse=lattice(rng,23);fine=lattice(rng,598);cloud=lattice(rng,71);grain=np.exp(-(nub/.142)**1.7)
    crease=np.zeros_like(fine)
    for x,y,h,c,span in [(.41,.255,.083,.10,.34),(.42,.34,.113,-.31,.39),(.71,.27,.085,.30,.21),(.36,.47,.057,.65,.20),(.32,.52,.04,.66,.22)]:
        a=u-x;line=y+c*a+1.9*a*a+.007*np.sin(17*a)+.00073*cloud
        k=np.exp(-((v-line)/(.0020+.0019*h/.1))**2)*np.exp(-(a/(span*.55))**4);crease+=k
    attrs=[]
    for i,(nm,base,rough) in enumerate([('Broken-in saddle tan',(.339,.138,.059),.49),('Tobacco back hide',(.143,.068,.034),.52),('Sanded inner lining',(.259,.136,.087),.80)]):
        br=(.20 if i==0 else .065)*crease
        tone=1.+.048*coarse+.053*fine+.046*cloud-.099*grain-.37*br
        if i==2:tone=1.+.088*coarse+.148*fine+.065*cloud
        attrs.append(material(out,nm,tone[...,None]*np.array(base),rough+.065*grain+.029*cloud+.09*br,
              .009*cloud+.006*fine-.033*grain-.139*br if i<2 else .015*fine+.009*cloud,251.))
    return attrs
def main(tag):
    if not(tag.startswith('r') and tag[1:].isdigit()):raise ValueError('revision')
    ROOT.mkdir(parents=True,exist_ok=True);ig=ROOT/'.gitignore'
    if not ig.exists():ig.write_text('*\n',encoding='ascii')
    if ig.read_text().strip()!='*':raise ValueError('local-only folder')
    out=ROOT/tag;out.mkdir(exist_ok=False);bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.unit_settings.system='METRIC'
    mats=hides(out);ax,vol=sample_field(1.61);xyz,f=extract(ax,vol);del vol
    coords=xyz[f].mean(axis=1);x,y,z=coords.T;dout=layer(comps(x,y),z);din=layer(comps(x,y,True),z)
    cap=-np.maximum(cuff_open(x,y),z-(mid(x,y)-4.3))
    lab=np.where((-din>dout)|(y<.1)|(cap>np.maximum(dout,-din)-.15),2,np.where(z>mid(x,y),0,1))
    # Palm and back chart use physical planar scale; axis fold sides use a local projection.
    uv=np.clip((xyz[:,:2]+[150.,0.])/[252.,292.],-.2,1.2);chart=uv[f].copy()
    n=np.cross(xyz[f[:,1]]-xyz[f[:,0]],xyz[f[:,2]]-xyz[f[:,0]]);n/=np.maximum(np.linalg.norm(n,axis=1)[:,None],1.e-16)
    side=np.abs(n[:,2])<.35;xx=side&(np.abs(n[:,0])>np.abs(n[:,1]));yy=side&~xx
    for mask,dim in [(xx,1),(yy,0)]:
        chart[mask,:,0]=xyz[f[mask],dim]/252.+.39;chart[mask,:,1]=xyz[f[mask],2]/292.+.20
    ob=surface('Cupped hide shell and hand cavity',(xyz*.001).tolist(),f.tolist(),chart.reshape(-1,2),mats[0])
    for m in mats[1:]:ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index',lab.astype(np.int32));bm=bmesh.new();bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free();print('LUCCA shell',len(xyz),len(f),flush=True)
    lod=plain('Oxblood flat rawhide',(.101,.026,.016),.43)
    webpoint,topfun,thickness=webbing(ob,mats);laces(ob,webpoint,topfun,thickness,lod);seams(ob)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(ASSET+'.blend')),compress=True,relative_remap=False)
    bpy.ops.export_scene.gltf(filepath=str(out/(ASSET+'.glb')),export_format='GLB',export_image_format='AUTO',export_extras=True)
if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
