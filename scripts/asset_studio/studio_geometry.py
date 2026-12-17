"""Geometric component and contact checks on actual exported deliverables."""
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree


def shell(ob):
    b=bmesh.new();b.from_mesh(ob.data);b.transform(ob.matrix_world)
    if any(not e.is_manifold for e in b.edges):bmesh.ops.remove_doubles(b,verts=list(b.verts),dist=1.e-9)
    b.faces.index_update();b.verts.index_update();b.faces.ensure_lookup_table()
    ids=np.zeros(len(b.faces),dtype=np.int32);highest=[];n=0
    for f in b.faces:f.tag=False
    for f in b.faces:
        if f.tag:continue
        f.tag=True;stack=[f];hi=-100.
        while stack:
            u=stack.pop();ids[u.index]=n;hi=max(hi,*[v.co.z*1000. for v in u.verts])
            for ed in u.edges:
                for v in ed.link_faces:
                    if not v.tag:v.tag=True;stack.append(v)
        highest.append(hi);n+=1
    metrics=dict(closed_parts=n,no_manifold_edges=sum(not e.is_manifold for e in b.edges),signed_volume=b.calc_volume(signed=True))
    tree=BVHTree.FromBMesh(b);b.free();return tree,ids,highest,metrics
def part_crossing(tree, labels):
    if tree is None:return 0
    return len({(int(labels[a]),int(labels[b])) for a,b in tree.overlap(tree) if labels[a]<labels[b]})
