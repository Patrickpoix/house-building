"""Audit the native/imported chamberstick and make actual inspection photographs."""
from pathlib import Path
import json,sys,numpy as np,bpy
from mathutils import Vector
sys.path[:0]=[str(Path(__file__).resolve().parent),str(Path.cwd()/'scripts')]
from mira import ROOT,ASSET
from studio_geometry import shell
from lookdev import load,studio,orient

CLAY='Continuous thrown chamberstick, cavity and drip dish'
EAR='Glazed ear with an actual open thumb loop'
WAX='Cold ivory wax taper with real concave snuffed top'

def ray(t,o,d,length):
    p,n,_,s=t.ray_cast(Vector(o),Vector(d),length)
    return p,n,s

def audit(out,sc,mode):
    mesh={o.name:shell(o) for o in sc.objects if o.type=='MESH'}
    c,e,w=[mesh[x][0] for x in (CLAY,EAR,WAX)]
    z=range(197,383,17)
    annular=[]
    for h in z:
        O=(.00415,0.,h*.0001)
        for phi in np.arange(72)*(2*np.pi/72.):
            d=(np.cos(phi),np.sin(phi),0.)
            first,_,_=ray(c,O,d,.048)
            second,_,_=ray(w,O,d,.040)
            if first is None or second is None:
                raise ValueError('Socket ray failed')
            annular.append(1000.*(first-second).dot(Vector(d)))
    # The small visible axial gap is deliberate; both separate solids may be repositioned.
    seat=ray(c,(.00415,0.,.025),(0.,0.,-1.),.010)[0]
    base=ray(w,(.00415,0.,.016),(0.,0.,1.),.009)[0]
    if seat is None or base is None:
        raise ValueError('Seat ray failed')
    W=[len(mesh['Snuffed braided cotton wick strand %s'%i][0].overlap(w)) for i in range(3)]
    eye=0
    for x in np.linspace(.0745,.0835,7):
        for zz in np.linspace(.015,.019,5):
            eye+=ray(e,(x,-.021,zz),(0.,1.,0.),.050)[0] is None
    m={'meshes':len(mesh),'radial_socket_samples':len(annular),
      'measured_radii_clearance_mm':[min(annular),max(annular)],
      'measured_axial_seat_gap_mm':1000.*(base.z-seat.z),'wax_touches_clay':len(c.overlap(w)),
      'thumb_ear_to_clay_contacts':len(c.overlap(e)),'open_thumb_rays':eye,
      'three_cotton_root_counts':W,'mesh_issues':[k for k,v in mesh.items() if v[3]['no_manifold_edges'] or v[3]['signed_volume']<=0.]}
    print('MIRA FIT',mode,m,flush=True)
    (out/('mira-fit-'+mode+'.json')).write_text(json.dumps(m,indent=2))
    if m['mesh_issues'] or min(annular)<.060 or m['measured_axial_seat_gap_mm']<.021 or m['wax_touches_clay']        or m['thumb_ear_to_clay_contacts']<1 or not all(W) or eye<20:
        raise ValueError('Joint, clearance or cavity check failed')

def main(tag,mode,view='audit',w='960',spp='66'):
    out=ROOT/tag;sc=load(out,ASSET,mode);bpy.context.view_layer.update()
    if view=='audit':
        return audit(out,sc,mode)
    data={'hero':((.189,-.295,.206),(.014,.0,.068),.235),
      'ear':((.191,-.156,.069),(.070,-.001,.018),.088),
      'wax':((.038,-.109,.239),(.00415,.0,.150),.057),
      'dish':((.091,-.102,.181),(.018,0.,.025),.136)}
    P,T,S=data[view];c=studio(sc);c.location=P;orient(c,T)
    c.data.type='ORTHO';c.data.ortho_scale=S;c.data.clip_start=.001
    sc.render.resolution_x=int(w);sc.render.resolution_y=int(w)*3//4;sc.cycles.samples=int(spp)
    dest=out/f'{mode}-{view}-{w}.png'
    if dest.exists():raise FileExistsError(dest)
    sc.render.filepath=str(dest);bpy.ops.render.render(write_still=True)

if __name__=='__main__':main(*sys.argv[sys.argv.index('--')+1:])
