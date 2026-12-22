"""Mira-C05 r02: keep all visible geometry and the original source/revision.

r01 actual native BVH reported 909 wax/clay overlaps. The hidden heel of the
candle clips the socket bottom fillet before the first normal audit slice
(19.7 mm). Reduce only two buried wax rings without moving the wax base or
altering the ceramic, wick, visible taper, photostudio, or acceptance criteria.

Pure verification: python -B mira_repair_r02.py -- r02 precheck
Blender in project cwd: -- r02 build | r02 blend audit | r02 glb audit
The original mira_fit.py remains compatible and its checks are not bypassed.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
from mira_form import clay_rings, wax_rings, WAX_FOOT


def repaired_wax_rings():
    rings = wax_rings()
    center = np.array((4.15, 0.))
    for k, height, before, after in ((3, 18.957, 11.48, 11.00),
                                     (4, 19.120, 11.63, 11.49)):
        src = rings[k, :, :2] - center
        if not (np.allclose(np.linalg.norm(src, axis=1), before, atol=1e-8, rtol=0.)
                and np.allclose(rings[k, :, 2], height, atol=1e-8, rtol=0.)):
            raise ValueError("Mira source heel changed; candidate not generated")
        rings[k, :, :2] = center + src * (after / before)
    return rings


def radial_crossings(profile, zlevels):
    r = np.linalg.norm(profile[:, :2] - (4.15, 0.), axis=1)
    a, b = profile[:-1, 2], profile[1:, 2]
    t = np.abs(a-b) > 1e-12
    aa, bb = a[t], b[t]
    z = zlevels[:, None]
    within = (np.minimum(aa, bb) <= z) & (z < np.maximum(aa, bb))
    hit = r[:-1][t] + (r[1:][t]-r[:-1][t]) * ((z-aa)/(bb-aa))
    return np.min(np.where(within, hit, np.inf), axis=1)


def precheck():
    clay, _ = clay_rings()
    old, new = wax_rings(), repaired_wax_rings()
    if not np.array_equal(old[:, :, 2], new[:, :, 2]):
        raise ValueError("Z height or wax seat changed")
    changed = np.where(np.any(old != new, axis=(1, 2)))[0].tolist()
    if changed != [3, 4]:
        raise ValueError("Only the two submerged heel rings may change")
    base = np.unique(np.concatenate((np.linspace(WAX_FOOT, 19.7, 381),
         np.linspace(19.7, 39.5, 201), [19.12, 19.30])))
    minima = []
    for i in range(0, clay.shape[1], 8):
        h = np.unique(np.concatenate((base,
             clay[(clay[:, i, 2] >= WAX_FOOT) & (clay[:, i, 2] < 39.5), i, 2],
             old[(old[:, i, 2] >= WAX_FOOT) & (old[:, i, 2] < 39.5), i, 2])))
        c, o, n = [radial_crossings(profile[:, i, :], h) for profile in (clay, old, new)]
        if not (np.isfinite(c).all() and np.isfinite(o).all() and np.isfinite(n).all()):
            raise ValueError("Invalid transverse section")
        minimum = np.argmin(c-n)
        minima.append((h.size, float(np.min(c-o)), float((c-n)[minimum]), float(h[minimum])))
    if min(x[1] for x in minima) >= -.22 or min(x[2] for x in minima) < .16:
        raise ValueError("Old collision or new clearance differs from expectation")
    tight = min(minima, key=lambda row: row[2])
    receipt = dict(mode="NumPy transverse sections only", samples=sum(x[0] for x in minima),
                   changed_hidden_rings=changed, old_min_clearance_mm=round(min(x[1] for x in minima),6),
                   new_min_clearance_mm=round(tight[2],6), new_min_height_mm=round(tight[3],6),
                   axial_gap_unchanged_mm=round(WAX_FOOT-18.92, 6))
    print(json.dumps(receipt, ensure_ascii=False), flush=True)


def main(tag, action, *args):
    if tag != "r02":
        raise ValueError("Repair writes only new Mira-C05 r02")
    if action == "precheck" and not args:
        return precheck()
    if not (Path.cwd() / "DOT_TASK.md").is_file():
        raise ValueError("Run from the main house-building project directory")
    if action == "build" and not args:
        precheck()
        import mira
        mira.wax_rings = repaired_wax_rings
        return mira.build(tag)
    if action in ("blend", "glb") and args:
        from mira_fit import main as fit
        return fit(tag, action, *args)
    raise ValueError("Mira repair expects precheck, build, or blend/glb and view")


if __name__ == "__main__":
    main(*sys.argv[sys.argv.index("--")+1:])
