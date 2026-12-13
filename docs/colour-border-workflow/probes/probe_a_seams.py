"""Feasibility probe A (research evidence, NOT the build).

Question: can a headless Blender script, with no human in the loop,
  1. derive per-face colour labels from a generator texture,
  2. enumerate colour regions and their adjacency,
  3. mark a UV seam on every colour border,
  4. re-unwrap so that every UV island holds exactly one region,
  5. author a flat placeholder-colour ID texture whose borders land on the seams,
  6. read the labels back from that texture without loss?

Run:  blender -b --factory-startup -P probe_a_seams.py -- <in.glb> <out_dir>
"""
import json
import os
import sys
import time

import bmesh
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]
K = int(argv[2]) if len(argv) > 2 else 4
TEX = int(argv[3]) if len(argv) > 3 else 4096
os.makedirs(OUT, exist_ok=True)
report = {"blender": bpy.app.version_string, "background": bpy.app.background, "source": os.path.basename(SRC)}
T0 = time.time()


def lap(name, t):
    report.setdefault("seconds", {})[name] = round(time.time() - t, 2)


# ---------------------------------------------------------------- import
t = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
obj = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
me = obj.data
report["input"] = {"objects": len(meshes), "verts": len(me.vertices), "faces": len(me.polygons)}

image = None
for mat in me.materials:
    if mat and mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image and any(
                l.to_socket.name == "Base Color" for l in node.outputs["Color"].links
            ):
                image = node.image
assert image is not None, "no base colour texture found"
W, H = image.size
pix = np.empty(W * H * 4, dtype=np.float32)
image.pixels.foreach_get(pix)
pix = pix.reshape(H, W, 4)[:, :, :3]
report["input"]["texture_px"] = [W, H]
lap("import", t)

# ---------------------------------------------------------------- weld (bit-identical duplicates only)
t = time.time()
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
before_pos = {v.co.to_tuple() for v in bm.verts}
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-9)
after_pos = {v.co.to_tuple() for v in bm.verts}
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.faces.ensure_lookup_table()
report["weld"] = {
    "verts": len(bm.verts),
    "faces": len(bm.faces),
    "distinct_positions_before": len(before_pos),
    "distinct_positions_after": len(after_pos),
    "positions_changed": len(before_pos ^ after_pos),
    "open_edges": sum(1 for e in bm.edges if len(e.link_faces) == 1),
    "non_manifold_edges": sum(1 for e in bm.edges if len(e.link_faces) > 2),
}
lap("weld", t)

# ---------------------------------------------------------------- per-face colour samples
t = time.time()
uv_layer = bm.loops.layers.uv.active
NF = len(bm.faces)
uv = np.array([[l[uv_layer].uv[:] for l in f.loops] for f in bm.faces], dtype=np.float64)  # NF,3,2
area = np.array([f.calc_area() for f in bm.faces])
cent = uv.mean(axis=1, keepdims=True)
samples_uv = np.concatenate([cent, cent + (uv - cent) * (2.0 / 3.0)], axis=1)  # NF,4,2
uv_generator = uv.copy()


def sample(img, uvs):
    h, w = img.shape[:2]
    x = np.clip((uvs[..., 0] % 1.0) * w, 0, w - 1).astype(int)
    y = np.clip((uvs[..., 1] % 1.0) * h, 0, h - 1).astype(int)
    return img[y, x]


def oklab(rgb_linear):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(np.clip(rgb_linear @ m1.T, 0, None))
    return lms @ m2.T


# image.pixels of an sRGB image are already scene-linear in Blender
lab = oklab(sample(pix, samples_uv))  # NF,4,3

# deterministic area-weighted k-means (farthest-point init)
flat = lab.reshape(-1, 3)
wts = np.repeat(area / 4.0, 4)
centres = [np.average(flat, axis=0, weights=wts)]
for _ in range(K - 1):
    d = np.min([((flat - c) ** 2).sum(1) for c in centres], axis=0)
    centres.append(flat[np.argmax(d * (wts > 0))])
centres = np.array(centres)
for _ in range(25):
    assign = np.argmin(((flat[:, None, :] - centres[None]) ** 2).sum(2), axis=1)
    for k in range(K):
        sel = assign == k
        if sel.any():
            centres[k] = np.average(flat[sel], axis=0, weights=wts[sel])
assign = assign.reshape(NF, 4)
votes = np.zeros((NF, K))
for s in range(4):
    np.add.at(votes, (np.arange(NF), assign[:, s]), 2.0 if s == 0 else 1.0)
labels = votes.argmax(1)
lap("label_from_texture", t)

# ---------------------------------------------------------------- label-only cleanup
t = time.time()
nbr = np.full((NF, 3), -1, dtype=np.int64)
for f in bm.faces:
    for i, e in enumerate(f.edges):
        for g in e.link_faces:
            if g is not f:
                nbr[f.index, i] = g.index


def border_edge_count(lab_):
    return sum(1 for e in bm.edges if len(e.link_faces) == 2
               and lab_[e.link_faces[0].index] != lab_[e.link_faces[1].index])


raw_border = border_edge_count(labels)
for _ in range(2):  # flip only when at least 2 of 3 neighbours agree on another label
    nl = np.where(nbr >= 0, labels[np.clip(nbr, 0, None)], -1)
    new = labels.copy()
    for k in range(K):
        agree = (nl == k).sum(1)
        new[(agree >= 2) & (labels != k)] = k
    labels = new


def components(lab_):
    comp = np.full(NF, -1, dtype=np.int64)
    n = 0
    for seed in range(NF):
        if comp[seed] >= 0:
            continue
        stack = [seed]
        comp[seed] = n
        while stack:
            a = stack.pop()
            for b in nbr[a]:
                if b >= 0 and comp[b] < 0 and lab_[b] == lab_[a]:
                    comp[b] = n
                    stack.append(b)
        n += 1
    return comp, n


MIN_ISLAND = 0.0005 * area.sum()
for _ in range(4):  # merge specks into the neighbour they share the most faces with
    comp, n = components(labels)
    comp_area = np.bincount(comp, weights=area, minlength=n)
    small = np.where(comp_area < MIN_ISLAND)[0]
    if len(small) == 0:
        break
    for c in small:
        faces = np.where(comp == c)[0]
        nb = nbr[faces].ravel()
        nb = nb[(nb >= 0)]
        nb = nb[comp[nb] != c]
        if len(nb):
            labels[faces] = np.bincount(labels[nb], minlength=K).argmax()
comp, n_regions = components(labels)
comp_area = np.bincount(comp, weights=area, minlength=n_regions)
lap("label_cleanup", t)

# ---------------------------------------------------------------- regions + adjacency + seams
t = time.time()
adjacency = set()
border_edges = []
for e in bm.edges:
    e.seam = False
    if len(e.link_faces) == 2:
        a, b = (comp[f.index] for f in e.link_faces)
        if a != b:
            e.seam = True
            border_edges.append(e.index)
            adjacency.add((min(a, b), max(a, b)))
report["regions"] = {
    "palette_colours": K,
    "regions": int(n_regions),
    "region_area_share": [round(float(x), 4) for x in sorted(comp_area / area.sum(), reverse=True)],
    "adjacent_pairs": len(adjacency),
    "border_edges_raw_labels": int(raw_border),
    "border_edges_after_label_cleanup": len(border_edges),
    "seams_marked": sum(1 for e in bm.edges if e.seam),
}
positions_before_unwrap = np.array([v.co[:] for v in bm.verts])
bm.to_mesh(me)
bm.free()
lap("regions_and_seams", t)

# ---------------------------------------------------------------- scripted unwrap along the seams
t = time.time()
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
try:
    bpy.ops.uv.pack_islands(margin=0.004)
    report["pack_islands_in_background"] = "ok"
except Exception as exc:  # report, do not hide
    report["pack_islands_in_background"] = f"failed: {exc}"
bpy.ops.object.mode_set(mode="OBJECT")
lap("unwrap_pack", t)

# ---------------------------------------------------------------- verify: island purity
t = time.time()
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
uv_layer = bm.loops.layers.uv.active
positions_after_unwrap = np.array([v.co[:] for v in bm.verts])
parent = list(range(NF))


def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]
        a = parent[a]
    return a


uv_split_on_border = 0
uv_joined_on_border = 0
for e in bm.edges:
    if len(e.link_faces) != 2:
        continue
    la, lb = e.link_loops[0], e.link_loops[1]
    a0, a1 = la[uv_layer].uv, la.link_loop_next[uv_layer].uv
    b0, b1 = lb[uv_layer].uv, lb.link_loop_next[uv_layer].uv
    same = (a0 - b1).length < 1e-7 and (a1 - b0).length < 1e-7
    if same:
        parent[find(la.face.index)] = find(lb.face.index)
    if e.seam:
        if same:
            uv_joined_on_border += 1
        else:
            uv_split_on_border += 1
roots = np.array([find(i) for i in range(NF)])
islands = np.unique(roots)
impure = 0
for r in islands:
    if len(np.unique(comp[roots == r])) > 1:
        impure += 1
report["unwrap"] = {
    "uv_islands": int(len(islands)),
    "impure_islands": int(impure),
    "border_edges_that_are_island_boundaries": int(uv_split_on_border),
    "border_edges_still_joined_in_uv": int(uv_joined_on_border),
    "max_vertex_move_during_unwrap": float(np.abs(positions_after_unwrap - positions_before_unwrap).max()),
}
lap("verify_islands", t)

# ---------------------------------------------------------------- author flat ID texture + read it back
t = time.time()


def placeholder_palette(n):
    """n maximally separated hues at fixed OKLCH lightness/chroma, as sRGB 0..1."""
    out = []
    for i in range(n):
        hdeg = (360.0 * i / n + 20.0) % 360.0
        L, C = 0.70, 0.17
        a, b = C * np.cos(np.radians(hdeg)), C * np.sin(np.radians(hdeg))
        l_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m_ = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s_ = (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
        rgb = np.array([4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
                        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
                        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_])
        rgb = np.clip(rgb, 0, 1)
        out.append(np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055))
    return np.array(out)


pal = placeholder_palette(n_regions)
uv2 = np.array([[l[uv_layer].uv[:] for l in f.loops] for f in bm.faces], dtype=np.float64)
idmap = np.full((TEX, TEX), -1, dtype=np.int32)
px = uv2 * TEX
for fi in range(NF):
    (x0, y0), (x1, y1), (x2, y2) = px[fi]
    xmin, xmax = int(np.floor(min(x0, x1, x2))) - 1, int(np.ceil(max(x0, x1, x2))) + 1
    ymin, ymax = int(np.floor(min(y0, y1, y2))) - 1, int(np.ceil(max(y0, y1, y2))) + 1
    xmin, ymin, xmax, ymax = max(xmin, 0), max(ymin, 0), min(xmax, TEX - 1), min(ymax, TEX - 1)
    if xmax < xmin or ymax < ymin:
        continue
    xs, ys = np.meshgrid(np.arange(xmin, xmax + 1) + 0.5, np.arange(ymin, ymax + 1) + 0.5)
    d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(d) < 1e-12:
        continue
    w0 = ((y1 - y2) * (xs - x2) + (x2 - x1) * (ys - y2)) / d
    w1 = ((y2 - y0) * (xs - x2) + (x0 - x2) * (ys - y2)) / d
    w2 = 1 - w0 - w1
    inside = (w0 >= -0.75 / max(abs(d) ** 0.5, 1e-9)) & (w1 >= -0.75 / max(abs(d) ** 0.5, 1e-9)) & (w2 >= -0.75 / max(abs(d) ** 0.5, 1e-9))
    sub = idmap[ymin:ymax + 1, xmin:xmax + 1]
    sub[inside & (sub < 0)] = comp[fi]
covered = float((idmap >= 0).mean())
# bleed margin: grow each island's own colour outwards into the empty gutter
for _ in range(6):
    empty = idmap < 0
    if not empty.any():
        break
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        shifted = np.roll(idmap, (dy, dx), axis=(0, 1))
        take = empty & (shifted >= 0)
        idmap[take] = shifted[take]
        empty = idmap < 0
rgb = np.zeros((TEX, TEX, 4), dtype=np.float32)
rgb[..., 3] = 1.0
rgb[..., :3] = np.where(idmap[..., None] >= 0, pal[np.clip(idmap, 0, None)], 0.5)
img = bpy.data.images.new("region_id", TEX, TEX, alpha=False)
img.pixels.foreach_set(rgb.ravel())
img.filepath_raw = os.path.join(OUT, "region_id_texture.png")
img.file_format = "PNG"
img.save()

cent2 = uv2.mean(axis=1, keepdims=True)
s_uv = np.concatenate([cent2, cent2 + (uv2 - cent2) * (2.0 / 3.0)], axis=1)
x = np.clip((s_uv[..., 0] * TEX).astype(int), 0, TEX - 1)
y = np.clip((s_uv[..., 1] * TEX).astype(int), 0, TEX - 1)
read = pal[np.clip(idmap[y, x], 0, None)]  # NF,4,3 colours as stored in the texture
dist = ((read[:, :, None, :] - pal[None, None]) ** 2).sum(3)
back = dist.argmin(2)
v2 = np.zeros((NF, n_regions))
for s in range(4):
    np.add.at(v2, (np.arange(NF), back[:, s]), 2.0 if s == 0 else 1.0)
back_label = v2.argmax(1)
report["id_texture"] = {
    "size_px": TEX,
    "uv_coverage": round(covered, 4),
    "faces_whose_label_survives_round_trip": int((back_label == comp).sum()),
    "faces_total": int(NF),
    "round_trip_agreement": round(float((back_label == comp).mean()), 6),
    "min_pairwise_srgb_distance_between_placeholders": round(float(
        min(np.linalg.norm(pal[i] - pal[j]) for i in range(len(pal)) for j in range(i))) if len(pal) > 1 else 0.0, 4),
}
lap("id_texture", t)

# ---------------------------------------------------------------- hand-off for probes B and C
verts = np.array([v.co[:] for v in bm.verts], dtype=np.float64)
tris = np.array([[v.index for v in f.verts] for f in bm.faces], dtype=np.int64)
np.savez_compressed(os.path.join(OUT, "tiger_regions.npz"), verts=verts, tris=tris, region=comp, label=labels,
                    uv_generator=uv_generator, texture=pix, centres_oklab=centres)
bm.free()
report["seconds"]["total"] = round(time.time() - T0, 2)
with open(os.path.join(OUT, "probe_a_report.json"), "w") as fh:
    json.dump(report, fh, indent=2)
print("PROBE_A_REPORT " + json.dumps(report))
