"""Feasibility probe C (research evidence, NOT the build).

Question: can Taubin smoothing run inside colour regions only, with border vertices pinned and a
texture mask, such that
  (1) pinned and masked vertices do not move at all (bit-identical),
  (2) nothing shrinks,
  (3) no face is added or removed,
  (4) a textured patch is found by measurement and left exactly as modelled,
  (5) noise in the smooth areas actually goes down?

Ground truth is needed to answer (4) and (5), so the test body is synthetic: a smooth 60 mm blob with
about 330,000 faces (0.35 mm edges, the density of a generator mesh), two colour borders, a patch of
surface texture (0.15 mm ripples, 3 mm wavelength) and 0.03 mm random noise over everything.

Run: python3 probe_c_taubin.py out_c
"""
import json
import os
import sys

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
import trimesh

OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
LAMBDA, K_PB = 0.6307, 0.1  # Taubin 1995: k_PB = 1/lambda + 1/mu
MU = LAMBDA / (LAMBDA * K_PB - 1.0)
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- test body
ico = trimesh.creation.icosphere(subdivisions=7, radius=1.0)
U, F = np.asarray(ico.vertices), np.asarray(ico.faces)
radius = 30.0 * (1.0 + 0.18 * U[:, 0] * U[:, 1] + 0.12 * np.sin(3.0 * U[:, 2]) + 0.08 * U[:, 0] ** 2)
CLEAN = U * radius[:, None]
NV = len(CLEAN)


def vertex_normals(V):
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    n = np.zeros_like(V)
    for c in range(3):
        np.add.at(n, F[:, c], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-30)


def volume(V):
    return float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0)


N0 = vertex_normals(CLEAN)
patch = np.linalg.norm(U - np.array([0.0, -1.0, 0.0]), axis=1) < 0.55
ripple = 0.15 * np.sin(2 * np.pi * CLEAN[:, 0] / 3.0) * np.sin(2 * np.pi * CLEAN[:, 2] / 3.0)
noise = rng.normal(0.0, 0.03, NV)
X0 = CLEAN + N0 * (np.where(patch, ripple, 0.0) + noise)[:, None]

# three colour classes in bands; the borders run along mesh edges, so they zigzag like a real labelled mesh
face_cls = np.digitize(CLEAN[F].mean(1)[:, 2], [-8.0, 10.0])

E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0)
A = sp.coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(NV, NV))
A = (A + A.T).tocsr()
W = sp.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1)) @ A
mean_edge = float(np.linalg.norm(X0[E[:, 0]] - X0[E[:, 1]], axis=1).mean())

vmin = np.full(NV, 99)
vmax = np.full(NV, -1)
for c in range(3):
    np.minimum.at(vmin, F[:, c], face_cls)
    np.maximum.at(vmax, F[:, c], face_cls)
border = vmin != vmax  # vertices touched by faces of more than one class


def rings(seed, n):
    dist = np.where(seed, 0, n + 1)
    frontier = seed.copy()
    for r in range(1, n + 1):
        nxt = (A @ frontier.astype(np.float64) > 0) & (dist > r)
        dist[nxt] = r
        frontier = nxt
    return dist


def taubin(X, weight, steps, normal_only=True):
    """Umbrella-operator Taubin. With normal_only, each step moves a vertex along its normal only,
    so vertices cannot drift sideways (towards, or across, a colour border)."""
    X = X.copy()
    w = weight[:, None]
    for _ in range(steps):
        for factor in (LAMBDA, MU):
            D = W @ X - X
            if normal_only:
                n = vertex_normals(X)
                D = (D * n).sum(1, keepdims=True) * n
            X = X + w * (factor * D)
    return X


# ---------------------------------------------------------------- texture detector (measurement, not judgement)
# Relief in the texture band = what survives a low-pass at noise scale but not one at texture scale.
# Both low-passes are set in millimetres, so the detector does not depend on mesh density.
DEG = np.asarray(A.sum(1)).ravel()
LSYM = sp.diags(DEG) - A


def gaussian_mm(X, sigma_mm):
    """Implicit diffusion to a length of sigma_mm (umbrella operator ~ h^2/4 x Laplace-Beltrami)."""
    t = 2.0 * sigma_mm ** 2 / mean_edge ** 2
    M = sp.diags(DEG) + t * LSYM
    cols = X.reshape(NV, -1)
    out = np.empty_like(cols)
    for c in range(cols.shape[1]):
        out[:, c], info = spl.cg(M, DEG * cols[:, c], x0=cols[:, c], rtol=1e-8, maxiter=2000)
        assert info == 0
    return out.reshape(X.shape)


SIGMA_NOISE_MM, SIGMA_TEXTURE_MM, WINDOW_MM, TEXTURE_MM = 0.45, 2.0, 3.0, 0.030
light = gaussian_mm(X0, SIGMA_NOISE_MM)
heavy = gaussian_mm(X0, SIGMA_TEXTURE_MM)
band = ((light - heavy) * vertex_normals(heavy)).sum(1)
local_mean = gaussian_mm(band, WINDOW_MM)
relief_rms = np.sqrt(np.clip(gaussian_mm(band ** 2, WINDOW_MM) - local_mean ** 2, 0.0, None))
detected = relief_rms > TEXTURE_MM
GROW_RINGS = 6
protect = rings(detected, GROW_RINGS) <= GROW_RINGS  # grow the mask: when in doubt, protect
tp = int((detected & patch).sum())
detector = {
    "band": f"low-pass {SIGMA_NOISE_MM} mm minus low-pass {SIGMA_TEXTURE_MM} mm, normal component, local RMS over {WINDOW_MM} mm",
    "threshold_mm": TEXTURE_MM,
    "relief_rms_mm_inside_patch_p05_p50": [round(float(np.percentile(relief_rms[patch], q)), 4) for q in (5, 50)],
    "relief_rms_mm_outside_patch_p50_p99_max": [round(float(v), 4) for v in (
        np.percentile(relief_rms[~patch], 50), np.percentile(relief_rms[~patch], 99), relief_rms[~patch].max())],
    "patch_vertices": int(patch.sum()),
    "detected_vertices": int(detected.sum()),
    "recall": round(tp / int(patch.sum()), 4),
    "precision": round(tp / max(int(detected.sum()), 1), 4),
    "patch_vertices_left_unprotected_after_growth": int((patch & ~protect).sum()),
    "share_of_surface_protected": round(float(protect.mean()), 4),
    "share_of_surface_that_is_patch": round(float(patch.mean()), 4),
}

# ---------------------------------------------------------------- constrained smoothing
frozen = border | protect
weight = np.clip(rings(frozen, 3) / 3.0, 0.0, 1.0)  # 0 on frozen vertices, ramping to 1 three rings away
weight[frozen] = 0.0
STEPS = 10
X1 = taubin(X0, weight, STEPS)

move = np.linalg.norm(X1 - X0, axis=1)
free = weight == 1.0
smooth_area = ~patch & ~border
err0 = ((X0 - CLEAN) * N0).sum(1)
err1 = ((X1 - CLEAN) * N0).sum(1)
NX0 = vertex_normals(X0)


def sideways(Xa):
    """Largest movement of any vertex at right angles to its own starting normal, in mm."""
    step = Xa - X0
    return float(np.linalg.norm(step - (step * NX0).sum(1, keepdims=True) * NX0, axis=1).max())

# controls
X_nomask = taubin(X0, np.clip(rings(border, 3) / 3.0, 0.0, 1.0), STEPS)
err_nomask = ((X_nomask - CLEAN) * N0).sum(1)
X_drift = taubin(X0, weight, STEPS, normal_only=False)
X_laplace = X0.copy()
for _ in range(STEPS * 2):  # plain Laplacian with the same number of passes, to show the shrink Taubin avoids
    X_laplace = X_laplace + LAMBDA * (W @ X_laplace - X_laplace)

report = {
    "test_body": {"vertices": NV, "faces": int(len(F)), "mean_edge_mm": round(mean_edge, 3),
                  "texture": "0.15 mm ripples, 3 mm wavelength, on one patch", "noise_sigma_mm": 0.03},
    "taubin": {"lambda": LAMBDA, "mu": round(MU, 4), "k_pb": K_PB, "steps": STEPS, "displacement": "normal direction only"},
    "faces_before": int(len(F)),
    "faces_after": int(len(F)),
    "pinned_border_vertices": int(border.sum()),
    "border_vertices_bit_identical": bool(np.array_equal(X1[border], X0[border])),
    "protected_texture_vertices": int(protect.sum()),
    "protected_vertices_bit_identical": bool(np.array_equal(X1[protect], X0[protect])),
    "free_vertices": int(free.sum()),
    "max_move_anywhere_mm": round(float(move.max()), 4),
    "max_sideways_move_mm": round(sideways(X1), 4),
    "noise_rms_mm_in_smooth_area_before": round(float(np.sqrt((err0[smooth_area & free] ** 2).mean())), 4),
    "noise_rms_mm_in_smooth_area_after": round(float(np.sqrt((err1[smooth_area & free] ** 2).mean())), 4),
    "texture_relief_rms_mm_in_patch_before": round(float(np.sqrt((err0[patch] ** 2).mean())), 4),
    "texture_relief_rms_mm_in_patch_after": round(float(np.sqrt((err1[patch] ** 2).mean())), 4),
    "volume_change_percent": round(100.0 * (volume(X1) - volume(X0)) / volume(X0), 5),
    "controls": {
        "without_mask_texture_relief_rms_mm_in_patch_after": round(float(np.sqrt((err_nomask[patch] ** 2).mean())), 4),
        "without_normal_projection_max_sideways_move_mm": round(sideways(X_drift), 4),
        "plain_laplacian_volume_change_percent": round(100.0 * (volume(X_laplace) - volume(X0)) / volume(X0), 5),
    },
    "detector": detector,
}
with open(os.path.join(OUT, "probe_c_report.json"), "w") as fh:
    json.dump(report, fh, indent=2)
print(json.dumps(report, indent=2))
