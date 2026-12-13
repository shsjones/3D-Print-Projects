"""Feasibility probe D (research evidence, NOT the build).

Question: can the border-cut mesh be turned into one closed solid per colour, constructively, so that
  (1) no outer-surface vertex moves,
  (2) every solid is closed and consistently oriented,
  (3) the solids fill the original volume exactly, with no gap and no overlap, and
  (4) the result can be written as one multi-part 3MF object with one filament per part?

Method ("inlay"): every non-base colour region becomes a slab between the outer surface and a copy of
it pushed inwards by the colour depth; a wall along each border joins the two. The base colour keeps
everything else. Faces where two solids meet are the same triangles, used once in each direction.

Run: python3 probe_d_split.py out_b/tiger_cut.npz out_d [depth_mm]
"""
import json
import os
import sys
import zipfile
from collections import defaultdict
from xml.etree import ElementTree

import numpy as np
import trimesh

SRC, OUT = sys.argv[1], sys.argv[2]
DEPTH = float(sys.argv[3]) if len(sys.argv) > 3 else 1.6
os.makedirs(OUT, exist_ok=True)
d = np.load(SRC)
V, F, CLS = d["verts"], d["tris"], d["cls"]
N_ORIG = int(d["n_original"])
K = int(CLS.max()) + 1
NV = len(V)


def tri_normals(P, T):
    return np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]])


def volume(P, T):
    return float(np.einsum("ij,ij->i", P[T[:, 0]], np.cross(P[T[:, 1]], P[T[:, 2]])).sum() / 6.0)


fn = tri_normals(V, F)
area = 0.5 * np.linalg.norm(fn, axis=1)
vn = np.zeros_like(V)
for c in range(3):
    np.add.at(vn, F[:, c], fn)
vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-30

class_area = np.bincount(CLS, weights=area, minlength=K)
BASE = int(class_area.argmax())
nonbase_face = CLS != BASE
nb_vert = np.zeros(NV, dtype=bool)
nb_vert[F[nonbase_face].ravel()] = True

# ---------------------------------------------------------------- local thickness -> per-vertex depth
mesh = trimesh.Trimesh(V, F, process=False)
idx = np.where(nb_vert)[0]
origins = V[idx] - vn[idx] * 1e-3
hits, ray_id, _ = mesh.ray.intersects_location(origins, -vn[idx], multiple_hits=False)
thick = np.full(len(idx), np.inf)
thick[ray_id] = np.linalg.norm(hits - origins[ray_id], axis=1)
depth = np.zeros(NV)
depth[idx] = np.minimum(DEPTH, 0.4 * thick)
thick_v = np.full(NV, np.inf)
thick_v[idx] = thick
clamped = int((depth[idx] < DEPTH - 1e-9).sum())
# even the depth out over neighbours so the inner floor has no steps (values only; taking the minimum keeps the clamp)
E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
for _ in range(10):
    acc = np.zeros(NV)
    cnt = np.zeros(NV)
    for a, b in ((0, 1), (1, 0)):
        np.add.at(acc, E[:, a], depth[E[:, b]] * nb_vert[E[:, b]])
        np.add.at(cnt, E[:, a], nb_vert[E[:, b]])
    depth = np.where(nb_vert, np.minimum(depth, 0.5 * depth + 0.5 * acc / np.maximum(cnt, 1)), 0.0)

OFF = NV  # offset copy of vertex v lives at index v + OFF
NAIVE = np.concatenate([V, V - vn * depth[:, None]])  # control: one push along the vertex normal

# Advancing layer: push the floor inwards in small steps along smoothed normals, and stop a vertex the
# moment one of its floor triangles would fold, flip or collapse. The floor is inside the model, so its
# exact shape is free; what matters is that every slab between a surface triangle and its floor
# triangle stays a proper, positive cell.
FNB = F[nonbase_face]
top_n = fn[nonbase_face]
top_len = np.linalg.norm(top_n, axis=1)
ENB = E[nb_vert[E[:, 0]] & nb_vert[E[:, 1]]]
STEPS = 32
delta = DEPTH / STEPS
floor = V.copy()
reached = np.zeros(NV)
alive = nb_vert.copy()


def tet(p, q, r, s_):
    return np.einsum("ij,ij->i", q - p, np.cross(r - p, s_ - p)) / 6.0


def cell_tets(Pc):
    """Signed volumes of the three tetrahedra of each slab cell; all positive in a proper cell."""
    ta, tb, tc = (V[FNB[:, i]] for i in range(3))
    fa, fb, fc = (Pc[FNB[:, i]] for i in range(3))
    return -tet(ta, tb, tc, fa), -tet(tb, tc, fa, fb), -tet(tc, fa, fb, fc)


def face_ok(Pc):
    n = tri_normals(Pc, FNB)
    ln = np.linalg.norm(n, axis=1)
    cosang = np.einsum("ij,ij->i", n, top_n) / (ln * top_len + 1e-30)
    t1, t2, t3 = cell_tets(Pc)
    # a vertex that has stopped at the surface gives a flat (zero) tetrahedron, which is allowed;
    # a negative one means the cell has turned through itself, which is not
    proper = (t1 >= -1e-9) & (t2 >= -1e-9) & (t3 >= -1e-9)
    return (cosang > 0.5) & (ln > 0.15 * top_len) & proper


for _ in range(STEPS):
    n = np.zeros_like(V)
    fnf = tri_normals(floor, FNB)
    for c in range(3):
        np.add.at(n, FNB[:, c], fnf)
    for _s in range(8):  # smooth the push direction over the region
        acc = np.zeros_like(V)
        for a_, b_ in ((0, 1), (1, 0)):
            np.add.at(acc, ENB[:, a_], n[ENB[:, b_]])
        n = n + acc
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-30
    move = alive & (reached + delta <= depth + 1e-12)
    if not move.any():
        break
    cand = floor - n * (delta * move)[:, None]
    for _r in range(12):  # take back the step of any vertex whose triangle went bad, until all are good
        bad_faces = ~face_ok(cand)
        if not bad_faces.any():
            break
        bad_v = np.zeros(NV, dtype=bool)
        bad_v[FNB[bad_faces].ravel()] = True
        bad_v &= move
        if not bad_v.any():
            break
        cand[bad_v] = floor[bad_v]
        move &= ~bad_v
        alive &= ~bad_v
    still_bad = ~face_ok(cand)
    if still_bad.any():  # could not be repaired by taking steps back: do not advance this round at all
        break
    floor = cand
    reached = reached + delta * move
P = np.concatenate([V, floor])
# ---------------------------------------------------------------- build the solids
edge_faces = defaultdict(list)
for fi, (a, b, c) in enumerate(F):
    for e in ((a, b), (b, c), (c, a)):
        edge_faces[(min(e), max(e))].append((fi, e))

solids = {k: [] for k in range(K)}  # class -> list of triangles (indices into P)
for fi, (a, b, c) in enumerate(F):
    k = CLS[fi]
    solids[k].append((a, b, c))
    if k != BASE:
        solids[k].append((c + OFF, b + OFF, a + OFF))        # inlay floor, facing inwards
        solids[BASE].append((a + OFF, b + OFF, c + OFF))     # the same triangles close the body's pocket
walls = 0
for key, lst in edge_faces.items():
    if len(lst) != 2:
        continue
    (f1, e1), (f2, e2) = lst
    if CLS[f1] == CLS[f2]:
        continue
    # each side gets the wall, facing away from its own solid; the two copies are the same
    # triangles in opposite directions, so the solids touch without gap or overlap
    for fi, (a, b) in ((f1, e1), (f2, e2)):
        solids[CLS[fi]] += [(b, a, a + OFF), (b, a + OFF, b + OFF)]
    walls += 1

# ---------------------------------------------------------------- checks
report = {
    "input": {"vertices": NV, "faces": int(len(F)), "classes": K, "base_class": BASE,
              "class_area_share": [round(float(x), 4) for x in class_area / class_area.sum()]},
    "colour_depth_mm": DEPTH,
    "nonbase_vertices": int(len(idx)),
    "vertices_with_depth_reduced_for_thin_walls": clamped,
    "border_edges_walled": walls,
    "solids": {},
}
total = 0.0
parts = {}
for k, tris in solids.items():
    T = np.array(tris)
    used = np.unique(T)
    remap = np.full(len(P), -1)
    remap[used] = np.arange(len(used))
    m = trimesh.Trimesh(P[used], remap[T], process=False)
    edges = np.sort(m.edges, axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    vol = volume(P, T)
    total += vol
    outer = T[(T < OFF).all(1)]
    parts[k] = (P[used], remap[T])
    report["solids"][f"class_{k}" + ("_base" if k == BASE else "")] = {
        "triangles": int(len(T)),
        "shells": int(len(m.split(only_watertight=False))) if len(T) < 400000 else None,
        "edges_not_shared_by_exactly_two_faces": int((counts != 2).sum()),
        "watertight": bool(m.is_watertight),
        "winding_consistent": bool(m.is_winding_consistent),
        "volume_mm3": round(vol, 3),
        "outer_surface_triangles": int(len(outer)),
    }

def turned(Pc):
    return int((np.einsum("ij,ij->i", tri_normals(Pc, F[nonbase_face] + OFF), fn[nonbase_face]) <= 0).sum())


t1, t2, t3 = cell_tets(floor)
cell = t1 + t2 + t3
nb_area = area[nonbase_face]
face_depth = reached[FNB].mean(1)
report["floor"] = {
    "triangles": int(nonbase_face.sum()),
    "turned_inside_out_with_one_push_along_vertex_normals": turned(NAIVE),
    "turned_inside_out_with_advancing_layer": turned(P),
    "slab_cells_with_negative_volume": int((cell < -1e-9).sum()),
    "slab_cells_with_any_negative_tetrahedron": int(((t1 < -1e-9) | (t2 < -1e-9) | (t3 < -1e-9)).sum()),
    "slab_cells_with_zero_depth": int((reached[FNB].max(1) == 0).sum()),
    "zero_depth_cells_at_thin_walls_under_1mm": int(((reached[FNB].max(1) == 0) & (thick_v[FNB].min(1) < 1.0)).sum()),
    "depth_mm_area_weighted_mean": round(float((face_depth * nb_area).sum() / nb_area.sum()), 3),
    "share_of_coloured_area_with_depth_at_least_0.8_mm": round(float(nb_area[face_depth >= 0.8].sum() / nb_area.sum()), 4),
    "share_of_coloured_area_with_depth_under_0.4_mm": round(float(nb_area[face_depth < 0.4].sum() / nb_area.sum()), 4),
}
report["volume_mm3_original"] = round(volume(V, F), 3)
report["volume_mm3_sum_of_solids"] = round(total, 3)
report["outer_surface"] = {
    "vertices_bit_identical_to_input": bool(np.array_equal(P[:NV], V)),
    "outer_triangles_in_solids": int(sum(s["outer_surface_triangles"] for s in report["solids"].values())),
    "triangles_in_input": int(len(F)),
}

# ---------------------------------------------------------------- 3MF: one object, one part per class, one filament per part
order = [BASE] + [k for k in range(K) if k != BASE]
buf = ['<?xml version="1.0" encoding="UTF-8"?>\n',
       '<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">\n',
       ' <metadata name="Application">colour-border-probe</metadata>\n <resources>\n']
for pid, k in enumerate(order, start=1):
    pv, pt = parts[k]
    buf.append(f'  <object id="{pid}" type="model">\n   <mesh>\n    <vertices>\n')
    buf += [f'     <vertex x="{x:.6f}" y="{y:.6f}" z="{z:.6f}"/>\n' for x, y, z in pv]
    buf.append('    </vertices>\n    <triangles>\n')
    buf += [f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in pt]
    buf.append('    </triangles>\n   </mesh>\n  </object>\n')
ASSEMBLY = len(order) + 1
buf.append(f'  <object id="{ASSEMBLY}" type="model">\n   <components>\n')
buf += [f'    <component objectid="{pid}"/>\n' for pid in range(1, len(order) + 1)]
buf.append('   </components>\n  </object>\n </resources>\n')
buf.append(f' <build>\n  <item objectid="{ASSEMBLY}"/>\n </build>\n</model>\n')
IDENT = "1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"
cfg = ['<?xml version="1.0" encoding="UTF-8"?>\n<config>\n', f' <object id="{ASSEMBLY}">\n',
       '  <metadata key="name" value="tiger"/>\n  <metadata key="extruder" value="1"/>\n']
for pid, k in enumerate(order, start=1):
    cfg.append(f'  <part id="{pid}" subtype="normal_part">\n   <metadata key="name" value="colour_{k}"/>\n'
               f'   <metadata key="matrix" value="{IDENT}"/>\n   <metadata key="extruder" value="{pid}"/>\n  </part>\n')
cfg.append(' </object>\n</config>\n')
path = os.path.join(OUT, "tiger_split.3mf")
with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
               '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
    z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               '<Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    z.writestr("3D/3dmodel.model", "".join(buf))
    z.writestr("Metadata/model_settings.config", "".join(cfg))

# read the package back, as a slicer would
with zipfile.ZipFile(path) as z:
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    root = ElementTree.fromstring(z.read("3D/3dmodel.model"))
    objs = root.findall("m:resources/m:object", ns)
    comps = root.findall("m:resources/m:object/m:components/m:component", ns)
    conf = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
    report["threemf"] = {
        "file": os.path.basename(path),
        "bytes": os.path.getsize(path),
        "mesh_objects": sum(1 for o in objs if o.find("m:mesh", ns) is not None),
        "components_in_assembly": len(comps),
        "build_items": len(root.findall("m:build/m:item", ns)),
        "parts_with_extruder": {p.get("id"): p.find("metadata[@key='extruder']").get("value") for p in conf.iter("part")},
    }
with open(os.path.join(OUT, "probe_d_report.json"), "w") as fh:
    json.dump(report, fh, indent=2)
print(json.dumps(report, indent=2))
