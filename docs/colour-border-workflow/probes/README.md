# Feasibility probes

These five scripts were written while planning, to replace guesses with measurements. They are evidence for [`../PLAN.md`](../PLAN.md). They are not the build and are not a starting codebase: they have no tests, no error handling and fixed settings.

Test model: the Tripo tiger from PR #1 (`exports/694811f2-b684-4b77-8b83-4fd40bae1811_smoothed.glb` on branch `cursor/smooth-uploaded-glb-0635`), 51,689 faces, 2048 px texture, scaled to 100 mm tall. Probe C uses a synthetic body so that the right answer is known.

Run on 2026-12-13 on a 4-core Linux cloud machine with Blender 5.2.5 LTS, Python 3.12, numpy 2.5, scipy 1.18, trimesh 5.2 and Bambu Studio 02.09.02.65 (Linux AppImage, unpacked).

| Probe | Question | Result | Report |
|---|---|---|---|
| A [`probe_a_seams.py`](probe_a_seams.py) | Can headless Blender put a UV seam on every colour border, unwrap, pack, and author a placeholder texture whose borders lie on seams? | Yes. 3,877 border edges, all seams and all island edges. 88 islands, none of mixed colour. No vertex moved. Labels read back from the 4096 px texture: 100%. 12 s. Also: 87 regions from 4 colours. | [`probe_a_report.json`](reports/probe_a_report.json) |
| B [`probe_b_border.py`](probe_b_border.py) | Which label-only method gives the tightest border, at what cost in faces? | Border cut plus slide: 0.117 mm at the 95th percentile with 67,531 faces. Whole-mesh 16x refinement: 0.209 mm with 826,992 faces. Surface unchanged, bit for bit. | [`probe_b_report.json`](reports/probe_b_report.json) |
| C [`probe_c_taubin.py`](probe_c_taubin.py) | Can smoothing leave border and texture vertices exactly alone, without shrinking the model? | Yes on a synthetic body. Pinned and protected vertices bit-identical, face count unchanged, noise 0.030 to 0.010 mm, texture relief unchanged, volume +0.0055%. Texture detection worked but with a narrow margin. | [`probe_c_report.json`](reports/probe_c_report.json) |
| D [`probe_d_split.py`](probe_d_split.py) | Can the border-cut mesh become one solid per colour with shared faces and an untouched outer surface? | Partly. Shared faces and untouched surface: yes. Colour depth: only 75% of coloured area reached 0.8 mm. Two of four solids inherit the tiger's open edges. | [`probe_d_report.json`](reports/probe_d_report.json) |
| E [`probe_e_bambu_cli.py`](probe_e_bambu_cli.py) | Does the real Bambu Studio keep one filament per part and slice with several filaments, with nobody touching it? | Yes, after Bambu Studio converts the file to its own project format and filament colours are set. The plain file fails to slice, as expected. | [`probe_e_report.json`](reports/probe_e_report.json) |

Pictures:

- [`images/probe_b_border_before_after.png`](images/probe_b_border_before_after.png): the border before and after the cut, made by [`render_b.py`](render_b.py). Placeholder colours.
- [`images/probe_a_region_id_texture.png`](images/probe_a_region_id_texture.png): the placeholder texture authored in probe A. Its island outlines are visibly jagged, because it was authored before any border cut. This is the picture behind section 2.3 of the plan.

## Limits of this evidence

- One real model. The tiger has a coarse mesh (mean edge 0.98 mm at 100 mm) and four colours.
- The before and after panels in the picture were labelled by two different methods (per-face majority and per-vertex weights). They disagree on 7.2% of the surface, mostly between two near-identical dark greys. Neither was checked against a ground truth.
- Probe C's body is synthetic. Real texture and real noise will be less cleanly separated.
- Probe D does not check for the floor of one region passing through the floor of another across a thin feature, beyond limiting depth to 40% of the local thickness.
- Probe E used Bambu Studio's stock X1 Carbon 0.4 mm and PLA Basic presets, flattened by the script. The owner's presets were not available.
- The add-on was not bought or run. Everything said about it comes from its documentation.
- No generation was run. No account was available.

## Re-running

```
git show origin/cursor/smooth-uploaded-glb-0635:exports/694811f2-b684-4b77-8b83-4fd40bae1811_smoothed.glb > tiger.glb
blender -b --factory-startup -P probe_a_seams.py -- tiger.glb out_a 4 4096
python3 probe_b_border.py out_a/tiger_regions.npz out_b 100
python3 probe_c_taubin.py out_c
python3 probe_d_split.py out_b/tiger_cut.npz out_d 1.6
python3 probe_e_bambu_cli.py <unpacked Bambu Studio AppImage folder> out_d/tiger_split.3mf out_e
python3 render_b.py out_a/tiger_regions.npz out_b/tiger_cut.npz before_after.png
```

Probes B to D need numpy, scipy, trimesh, rtree and embreex. Probe E needs `xvfb-run` and the libraries Bambu Studio's AppImage expects.
