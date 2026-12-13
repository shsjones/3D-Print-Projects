"""Feasibility probe B (research evidence, NOT the build).

Question: which label-only operation makes a colour border tight, and at what cost in faces?
Compares, on the same real generator mesh and texture, with zero vertex movement in every variant:
  a. per-face labels straight from the texture                (what a painted 3MF gives)
  b. a + label-only cleanup (majority vote, speck merge)      (the add-on's "Smoothing")
  c. whole-mesh x4 and x16 subdivision, relabel, cleanup      (the add-on's "Refine Borders" 1 and 2, as documented)
  d. iso-contour border cut: new vertices only ON existing edges, placed where the colour changes
  e. d + sliding each border vertex along its own host edge to straighten the border

Metric, "tooth height": for every border vertex with two border neighbours, its distance to the chord
between those neighbours, in mm at print scale. A zigzag border has teeth of about half an edge length.

Run: python3 probe_b_border.py out_a/tiger_regions.npz out_b [print_height_mm]
"""
import json
import os
import sys
from collections import defaultdict

import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
HEIGHT_MM = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0
os.makedirs(OUT, exist_ok=True)
d = np.load(SRC)
V0, F0, UV0, TEX, CENTRES = d["verts"], d["tris"], d["uv_generator"], d["texture"], d["centres_oklab"]
K = len(CENTRES)
SCALE = HEIGHT_MM / (V0.max(0) - V0.min(0)).max()
V0 = V0 * SCALE

M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])


def classify(uv):
    h, w = TEX.shape[:2]
    x = np.clip((uv[..., 0] % 1.0) * w, 0, w - 1).astype(int)
    y = np.clip((uv[..., 1] % 1.0) * h, 0, h - 1).astype(int)
    lab = np.cbrt(np.clip(TEX[y, x] @ M1.T, 0, None)) @ M2.T
    return ((lab[..., None, :] - CENTRES) ** 2).sum(-1).argmin(-1)


def face_labels(uv):
    cent = uv.mean(1, keepdims=True)
    s = np.concatenate([cent, cent + (uv - cent) * (2 / 3)], 1)
    c = classify(s)
    votes = np.zeros((len(uv), K))
    for i in range(4):
        np.add.at(votes, (np.arange(len(uv)), c[:, i]), 2.0 if i == 0 else 1.0)
    return votes.argmax(1)


def face_neighbours(F):
    owner = defaultdict(list)
    for fi, (a, b, c) in enumerate(F):
        for e in ((a, b), (b, c), (c, a)):
            owner[(min(e), max(e))].append(fi)
    nbr = np.full((len(F), 3), -1, dtype=np.int64)
    for fi, (a, b, c) in enumerate(F):
        for k, e in enumerate(((a, b), (b, c), (c, a))):
            fs = owner[(min(e), max(e))]
            if len(fs) == 2:
                nbr[fi, k] = fs[0] if fs[1] == fi else fs[1]
    return nbr, owner


def areas(V, F):
    return 0.5 * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)


def cleanup(labels, nbr, area, passes=2, min_share=0.0005):
    labels = labels.copy()
    for _ in range(passes):
        nl = np.where(nbr >= 0, labels[np.clip(nbr, 0, None)], -1)
        new = labels.copy()
        for k in range(K):
            new[((nl == k).sum(1) >= 2) & (labels != k)] = k
        labels = new
    for _ in range(4):
        comp = np.full(len(labels), -1, dtype=np.int64)
        n = 0
        for seed in range(len(labels)):
            if comp[seed] >= 0:
                continue
            stack = [seed]
            comp[seed] = n
            while stack:
                a = stack.pop()
                for b in nbr[a]:
                    if b >= 0 and comp[b] < 0 and labels[b] == labels[a]:
                        comp[b] = n
                        stack.append(b)
            n += 1
        ca = np.bincount(comp, weights=area, minlength=n)
        small = np.where(ca < min_share * area.sum())[0]
        if not len(small):
            break
        for c in small:
            fs = np.where(comp == c)[0]
            nb = nbr[fs].ravel()
            nb = nb[nb >= 0]
            nb = nb[comp[nb] != c]
            if len(nb):
                labels[fs] = np.bincount(labels[nb], minlength=K).argmax()
    return labels


def border_metrics(V, F, labels, owner=None):
    if owner is None:
        _, owner = face_neighbours(F)
    graph = defaultdict(list)
    length = 0.0
    n_edges = 0
    for (a, b), fs in owner.items():
        if len(fs) == 2 and labels[fs[0]] != labels[fs[1]]:
            graph[a].append(b)
            graph[b].append(a)
            length += np.linalg.norm(V[a] - V[b])
            n_edges += 1
    teeth, turn = [], []
    for v, ns in graph.items():
        if len(ns) != 2:
            continue
        p, a, b = V[v], V[ns[0]], V[ns[1]]
        chord = b - a
        cl = np.linalg.norm(chord)
        if cl < 1e-12:
            continue
        teeth.append(np.linalg.norm(np.cross(p - a, chord)) / cl)
        u, w = p - a, b - p
        cosang = np.dot(u, w) / (np.linalg.norm(u) * np.linalg.norm(w) + 1e-30)
        turn.append(np.degrees(np.arccos(np.clip(cosang, -1, 1))))
    teeth, turn = np.array(teeth), np.array(turn)
    return {
        "faces": int(len(F)),
        "border_edges": n_edges,
        "border_length_mm": round(length, 2),
        "tooth_height_mm_mean": round(float(teeth.mean()), 4),
        "tooth_height_mm_p95": round(float(np.percentile(teeth, 95)), 4),
        "tooth_height_mm_max": round(float(teeth.max()), 4),
        "turning_angle_deg_mean": round(float(turn.mean()), 2),
        "turning_deg_per_mm": round(float(turn.sum() / length), 2),
    }


def subdivide(V, F, UV):
    """Flat 1->4 midpoint subdivision: new vertices are edge midpoints, so the surface is unchanged."""
    mid = {}
    Vn = list(V)

    def m(a, b):
        key = (min(a, b), max(a, b))
        if key not in mid:
            mid[key] = len(Vn)
            Vn.append((V[a] + V[b]) / 2)
        return mid[key]

    Fn, UVn = [], []
    for (a, b, c), (ua, ub, uc) in zip(F, UV):
        ab, bc, ca = m(a, b), m(b, c), m(c, a)
        uab, ubc, uca = (ua + ub) / 2, (ub + uc) / 2, (uc + ua) / 2
        Fn += [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        UVn += [(ua, uab, uca), (uab, ub, ubc), (uca, ubc, uc), (uab, ubc, uca)]
    return np.array(Vn), np.array(Fn), np.array(UVn)


def volume(V, F):
    return float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0)


results = {"print_height_mm": HEIGHT_MM, "mean_edge_mm": None, "variants": {}}
nbr0, owner0 = face_neighbours(F0)
A0 = areas(V0, F0)
edge_len = [np.linalg.norm(V0[a] - V0[b]) for (a, b) in owner0]
results["mean_edge_mm"] = round(float(np.mean(edge_len)), 3)

raw = face_labels(UV0)
results["variants"]["a_per_face_labels"] = border_metrics(V0, F0, raw, owner0)
clean0 = cleanup(raw, nbr0, A0)
results["variants"]["b_label_cleanup"] = border_metrics(V0, F0, clean0, owner0)

V1, F1, UV1 = subdivide(V0, F0, UV0)
n1, o1 = face_neighbours(F1)
results["variants"]["c1_whole_mesh_x4_refine"] = border_metrics(V1, F1, cleanup(face_labels(UV1), n1, areas(V1, F1)), o1)
V2, F2, UV2 = subdivide(V1, F1, UV1)
n2, o2 = face_neighbours(F2)
results["variants"]["c2_whole_mesh_x16_refine"] = border_metrics(V2, F2, cleanup(face_labels(UV2), n2, areas(V2, F2)), o2)
del V1, F1, UV1, V2, F2, UV2, n1, o1, n2, o2

# ------------------------------------------------------------------ d. iso-contour cut
# Per-vertex class shares: dense texture samples of every incident face, weighted by the vertex's hat function.
G = 6
bary = np.array([(i / G, j / G, 1 - i / G - j / G) for i in range(G + 1) for j in range(G + 1 - i)])
bary = bary * 0.94 + 0.02  # keep samples just inside the face, away from generator UV seams
samples = np.einsum("sb,fbu->fsu", bary, UV0)
cls = classify(samples)  # F,S
phi = np.zeros((len(V0), K))
wsum = np.zeros(len(V0))
for corner in range(3):
    w = bary[:, corner][None, :] * (A0[:, None] / len(bary))
    for k in range(K):
        np.add.at(phi[:, k], F0[:, corner], (w * (cls == k)).sum(1))
    np.add.at(wsum, F0[:, corner], w.sum(1))
phi /= wsum[:, None]
# two label-space diffusion steps (values only, never positions)
nb_v = defaultdict(set)
for a, b in owner0:
    nb_v[a].add(b)
    nb_v[b].add(a)
for _ in range(2):
    new = phi.copy()
    for v, ns in nb_v.items():
        new[v] = 0.5 * phi[v] + 0.5 * phi[list(ns)].mean(0)
    phi = new
vcls = phi.argmax(1)
# a vertex class that survives nowhere as a face majority would make specks: reuse the cleaned face labels as a guard
guard = np.zeros((len(V0), K))
for corner in range(3):
    np.add.at(guard, (F0[:, corner], clean0), A0)
vcls = np.where(guard[np.arange(len(V0)), vcls] > 0, vcls, guard.argmax(1))

Vc = list(V0)
cut = {}  # edge -> (new vertex index, host edge endpoints)
host = {}
T_MIN = 0.12
for (a, b) in owner0:
    ca, cb = vcls[a], vcls[b]
    if ca == cb:
        continue
    da = phi[a, ca] - phi[a, cb]
    db = phi[b, ca] - phi[b, cb]
    t = 0.5 if (da - db) <= 1e-12 else da / (da - db)
    t = float(np.clip(t, T_MIN, 1 - T_MIN))
    cut[(a, b)] = len(Vc)
    host[len(Vc)] = (a, b, t)
    Vc.append(V0[a] + t * (V0[b] - V0[a]))


def cv(a, b):
    return cut[(min(a, b), max(a, b))]


Fc, Lc = [], []
for (a, b, c) in F0:
    ca, cb, cc = vcls[a], vcls[b], vcls[c]
    if ca == cb == cc:
        Fc.append((a, b, c)); Lc.append(ca)
    elif len({ca, cb, cc}) == 3:
        cen = len(Vc)
        Vc.append((V0[a] + V0[b] + V0[c]) / 3)
        for v, n1_, n2_, cl in ((a, b, c, ca), (b, c, a, cb), (c, a, b, cc)):
            p, q = cv(v, n1_), cv(v, n2_)
            Fc += [(v, p, cen), (v, cen, q)]; Lc += [cl, cl]
    else:
        # rotate so that `a` is the lone vertex
        if ca == cb:
            a, b, c, ca, cb, cc = c, a, b, cc, ca, cb
        elif ca == cc:
            a, b, c, ca, cb, cc = b, c, a, cb, cc, ca
        p, q = cv(a, b), cv(a, c)
        Fc.append((a, p, q)); Lc.append(ca)
        Fc += [(p, b, c), (p, c, q)]; Lc += [cb, cb]
Vc, Fc, Lc = np.array(Vc), np.array(Fc), np.array(Lc)
nbc, oc = face_neighbours(Fc)
results["variants"]["d_iso_contour_cut"] = border_metrics(Vc, Fc, Lc, oc)

# ------------------------------------------------------------------ e. slide border vertices along their host edges
graph = defaultdict(list)
for (a, b), fs in oc.items():
    if len(fs) == 2 and Lc[fs[0]] != Lc[fs[1]]:
        graph[a].append(b)
        graph[b].append(a)
Ve = Vc.copy()
for _ in range(30):
    upd = {}
    for v, (a, b, t) in host.items():
        ns = graph.get(v, [])
        if len(ns) != 2:
            continue
        target = 0.5 * (Ve[ns[0]] + Ve[ns[1]])
        e = V0[b] - V0[a]
        tn = float(np.clip(np.dot(target - V0[a], e) / np.dot(e, e), T_MIN, 1 - T_MIN))
        upd[v] = t + 0.5 * (tn - t)
    for v, tn in upd.items():
        a, b, _ = host[v]
        host[v] = (a, b, tn)
        Ve[v] = V0[a] + tn * (V0[b] - V0[a])
results["variants"]["e_iso_cut_plus_slide"] = border_metrics(Ve, Fc, Lc, oc)

# ------------------------------------------------------------------ proof that the surface did not move
orig_set = {tuple(p) for p in V0}
kept = sum(1 for p in Ve[: len(V0)] if tuple(p) in orig_set)
on_edge = max(
    np.linalg.norm(np.cross(Ve[v] - V0[a], V0[b] - V0[a])) / np.linalg.norm(V0[b] - V0[a]) for v, (a, b, t) in host.items()
)
results["surface_invariance"] = {
    "original_vertices": int(len(V0)),
    "original_vertices_bit_identical_after_cut": int(kept),
    "inserted_vertices": int(len(Ve) - len(V0)),
    "max_distance_of_inserted_vertex_from_its_host_edge_mm": float(on_edge),
    "area_mm2_before": round(float(A0.sum()), 6),
    "area_mm2_after": round(float(areas(Ve, Fc).sum()), 6),
    "volume_mm3_before": round(volume(V0, F0), 6),
    "volume_mm3_after": round(volume(Ve, Fc), 6),
    "faces_before": int(len(F0)),
    "faces_after": int(len(Fc)),
}
np.savez_compressed(os.path.join(OUT, "tiger_cut.npz"), verts=Ve, tris=Fc, cls=Lc, n_original=len(V0))
with open(os.path.join(OUT, "probe_b_report.json"), "w") as fh:
    json.dump(results, fh, indent=2)
print(json.dumps(results, indent=2))
