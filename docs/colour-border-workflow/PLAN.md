# Colour-border workflow: plan and design

Filed 2026-12-13. Planner: Fable. Executor: Opus. Status: plan only, nothing here is the build.

This plan covers the workflow that turns an AI-generated multicolour model into a print-ready 3MF with one solid per colour and clean colour borders. It does not reopen the mesh-smoothing app prompt or P002 Stage B v1.

Companion files in this folder:

- [`TASKS.md`](TASKS.md): the task assignments for Opus, each with a sufficiency note.
- [`RESEARCH_LOG.md`](RESEARCH_LOG.md): every researched answer with its source.
- [`probes/`](probes/README.md): five small feasibility probes, their scripts and their measured reports. They are evidence for this plan, not a start on the build.

## 1. Summary

**What gets built.** A set of small command-line stages on the tower, one per step of the workflow, each reading files and writing files plus a report. Claude sits on top as the operator: it runs generation, starts the stages, reads the reports, retries within fixed limits, and brings the owner the few decisions that are his. A dashboard shows every task as completed, retried or verified accurate.

**Where Blender runs.** A local, headless Blender 5.2 LTS on the tower, driven by script. Not a cloud service and not a manual session. Reasons are in section 3.3.

**What it costs to run.** No stage needs a paid API credit. Generation runs on the Meshy and Tripo subscriptions already paid for. Every stage after generation is local and free. Section 3.4 has the per-stage table.

**Four findings that change the brief.** Each is backed by a source or a measurement; details are in section 2.

1. The Meshy API, command-line tool and MCP server are paid from the plan's monthly credits, the same pool as the web app. No separate API credit is needed.
2. The add-on's Refine Borders subdivides the whole mesh (4x or 16x the faces). It is not a border-only tool, it stops at 16 colours, and it has no documented scripting interface.
3. Putting UV seams on the colour borders and then refining borders from that texture cannot tighten anything, because that texture contains no border detail finer than the mesh edges it was built from. The border has to be refined first. Section 5 gives the corrected order; every operation the brief asks for is still in it.
4. A model has far more colour regions than colours. The 4-colour tiger has 87 regions. One unique placeholder per region does not scale, so the scheme in section 4 has two levels.

**What the probes showed** on the Tripo tiger from PR #1, scaled to 100 mm tall:

| Question | Result |
|---|---|
| Can Blender, headless, put a seam on every colour border and author the colour texture? | Yes. 3,877 border edges, all 3,877 became seams and UV island edges, 0 mixed-colour islands, 4096 px texture, labels read back from the texture 100% identical, 12 s in total. |
| How tight can a border get with no vertex moved? | Border tooth height (95th percentile) went from 0.89 mm on raw per-face colours, and 0.70 mm after label cleanup, to 0.12 mm. Whole-mesh 16x refinement reached 0.21 mm with 827,000 faces; the border cut reached 0.12 mm with 67,500. |
| Does the border cut change the surface? | No. All 25,824 original vertices are bit-identical; surface area and volume are unchanged to the last printed digit. |
| Can smoothing leave texture and borders exactly alone? | Yes on a synthetic test body. Border and texture vertices bit-identical, face count unchanged, noise cut to a third, texture relief unchanged. Telling texture from noise on real models still needs calibration. |
| Can the mesh be split into one solid per colour without gaps or overlaps? | Partly. The probed method gives solids that share faces exactly and leaves the outer surface untouched, but only 75% of the coloured area reached 0.8 mm colour depth. This is the largest open technical risk (section 6). |
| Does Bambu Studio accept the result with one filament per part? | Yes. Bambu Studio 2.9.2, run from the command line, loaded the 4-part 3MF, kept filaments 1 to 4 on the parts, and sliced 500 layers using all four filaments. |

![Colour border before and after the border cut](probes/images/probe_b_border_before_after.png)

The picture uses placeholder colours. The lower row is the same 20 mm window before and after. The two panels were labelled by two different probe methods, which disagree on 7.2% of the surface, mostly between two near-identical dark greys. That disagreement is itself a finding: it is why the plan uses placeholder colours and an owner check of the colour map (section 4).

## 2. What changed from the brief, and why

### 2.1 Meshy API credits

The brief assumes the Meshy API runs on separately bought credit. Meshy's API pricing page says the plan's monthly credits pay for API requests, and that API, CLI and MCP access need Pro or above. The owner's Meshy Pro annual plan therefore covers scripted generation. See L-G1 in the research log.

### 2.2 What the add-on really does

"Texture to Filament Colors" (Superhive, Sonneblom Digitaal, 29 USD, GPL-3.0-or-later, v1.0.0, Blender 4.2 to 5.2 LTS). From its product page, documentation and FAQ:

- **Refine Borders** subdivides the whole painted copy once or twice. Faces multiply by 4 or 16 everywhere, not only at borders.
- **Smoothing** (0 to 10 passes) changes labels only, to "remove speckles and jagged borders". The exact rule is not documented.
- **2 to 16 colours**, one colour per face, palette from "My Filaments" as hex codes in slot order.
- It works on a copy and exports a painted 3MF (one colour code per triangle), an OBJ with one material per colour, and a filament list.
- No scripting or headless interface is documented. The code is GPL, so after purchase the operator names can be read from the source.

Two consequences. First, it produces a painted single mesh, which is the second-best fix in the research, not separate solids. Second, its border refinement costs faces across the whole model: probe B measured 827,000 faces for a 0.21 mm border where a border-only cut reached 0.12 mm with 67,500.

### 2.3 The order of the Blender steps

The brief's order is: seams on borders, author the texture with borders on seams, run the add-on with Refine Borders. Once a border lies on mesh edges, the authored texture is a flat fill per UV island. Re-reading it gives back exactly the labels it was made from (probe A: 100% agreement). There is nothing left for Refine Borders to refine, and the jagged mesh edges are still the border.

The detail needed for a tight border exists in one place only: the generator's own high-resolution texture, which changes colour inside triangles. So the corrected order is:

1. Read colour from the generator's texture.
2. Cut the border into the mesh where the colour actually changes (label-only: no existing vertex moves).
3. Put seams on the cut border, unwrap, author the clean placeholder texture.
4. Run the add-on as a cross-check and as the baseline to beat.

Nothing the brief asked for is dropped. The seams, the 2K to 4K texture and the add-on run are all still there; they come after the cut, where they are useful as the editable record and as an independent check.

### 2.4 Border engine

**Owner decision, 2026-12-13: the engine of record is open.** The owner chooses between the native border cut and the add-on's Refine Borders after the first comparison report on his own models (O14). Both engines are built, and the choice is one setting, `border_engine`.

Until then the native border cut probed in probe B is the working engine, because the cloud tasks need an engine that runs without the paid add-on. The add-on's Refine Borders is `border_engine: t2fc_refine`. The planner's reasons for recommending the native cut:

- Measured tighter border at one twelfth of the faces.
- No 16-colour cap.
- Fully scripted today; the add-on's scripting route is unconfirmed.
- The paid add-on cannot be placed in this public repository, so automated tests cannot depend on it.

The comparison report comes from tasks T15 and T17. For each reference model it shows both engines side by side: the border metrics, the face count, the sliced-layer pictures of the worst border spots, and the run time. The report needs the add-on on the tower (O4). If the add-on is not bought, there is nothing to compare and the native cut stays.

### 2.5 Regions and colours

Probe A found 87 connected regions and 123 touching pairs on a model with 4 colours. With one unique colour per region the closest two placeholders were 0.017 apart in sRGB, far too close to tell apart after a generator has shaded them. Section 4 separates colour classes (few, each with its own placeholder) from regions (many, found by the software).

## 3. Architecture

### 3.1 Shape

Modular pipeline with an agent on top. Not agentic inside.

```mermaid
flowchart LR
    subgraph Agent["Claude on the tower: operator"]
        A1[Propose colour classes] --> A2[Run generation]
        A2 --> A3[Start stages, read reports, retry within limits]
        A3 --> A4[Bring owner decisions with evidence]
    end
    subgraph Pipeline["Deterministic stages: files in, files out"]
        S1[1 Generation] --> S2[2 Colour map]
        S2 --> S3[3 Blender stage]
        S3 --> S4[4 Split]
        S4 --> S5[5 Constrained smoothing]
        S5 --> S6[6 3MF export]
        S6 --> S7[7 Verification and evidence]
    end
    A3 -. runs .-> Pipeline
    Pipeline -- report.json per stage --> L[(Run ledger)]
    L --> D[Dashboard]
    S7 --> O["Owner: look in Bambu Studio, print"]
```

- Each stage is a command (`cbw generate`, `cbw blender`, `cbw split`, `cbw smooth`, `cbw export`, `cbw verify`, and `cbw run` for all of them). "cbw" stands for colour-border workflow.
- Each stage reads its inputs from the job folder, writes its outputs there, and writes a `report.json` with every gate value. The same inputs give the same outputs.
- No stage calls a language model. The agent is used only where judgement is needed: reading a concept image, choosing a retry, explaining a failure.
- A stage never marks its own work as verified. A separate verifier does (section 7).

Why this shape:

- The geometry work has exact right answers (vertices bit-identical, volumes equal). Code checks those; an agent's opinion adds nothing and costs usage.
- A failed stage can be re-run alone, which is what makes "retried" a meaningful dashboard state.
- The owner can run any stage by hand without Claude.
- Existing models, such as the tiger, can enter at step 3 with `cbw new --mesh model.glb`.

### 3.2 What supports it

| Component | Role | Notes |
|---|---|---|
| Python 3.11 or later, numpy, scipy | Geometry kernel | The border cut, split, smoothing and metrics are plain numpy so they run in tests without Blender. |
| trimesh, manifold3d | Checks | Ray casts for thickness; manifold3d for overlap and closed-solid checks. Used to verify, not to decimate. |
| Blender 5.2 LTS, headless | Step 3 | `blender -b --factory-startup -P stage.py -- job`. Own settings folder, so the owner's Blender setup is never touched. |
| Texture to Filament Colors add-on | Cross-check, baseline, optional engine | Optional. Tower only. Never in the repository. |
| Bambu Studio command line | Final file conversion and slice check | Already installed with Bambu Studio on the tower. |
| Meshy CLI, Meshy MCP, Tripo Studio MCP | Step 1 | Signed in once by the owner. |
| Tailscale | Reach the tower and the dashboard from the MacBook | Already set up. |
| Claude client on the tower | Operator | Which client is an owner-only question (O2). |

### 3.3 Where the Blender stage runs

A local script on the tower: a headless Blender 5.2 LTS, started by the pipeline as a child process.

- **Cost.** Zero per run. A hosted Blender service would add a bill for work that takes seconds locally.
- **Files stay put.** Meshes of several hundred megabytes do not travel anywhere.
- **Licensing.** The add-on is a paid GPL extension tied to the owner's purchase; it belongs on his machine.
- **Repeatable.** `--factory-startup` and a private settings folder mean a run does not depend on what the owner last did in Blender.
- **Proven.** Probe A ran the import, seams, unwrap, packing and texture authoring in Blender 5.2.5 LTS with no display.
- **Not a manual app.** The owner asked for scripted `bpy`. A manual session is used for one optional thing only: repainting the colour map when he disagrees with it (section 5.4).

Opus develops and tests in cloud machines on Linux, using the same headless Blender and synthetic test bodies. Anything that needs the owner's accounts, the paid add-on or his printer presets runs on the tower in the acceptance tasks.

The tower's operating system is not known to me (O1). Every tool named here exists for Windows, macOS and Linux, and the plan does not depend on which it is.

### 3.4 Usage cost per stage

| Stage | Runs on | Paid usage | Agent usage |
|---|---|---|---|
| 0 Colour classes | Claude | none | One look at the concept image, one short proposal. |
| 1 Generation, Meshy | Meshy via CLI or MCP | Plan credits: 30 for image-to-3D with a 2K to 4K texture, +5 for Ultra geometry, +10 if retextured. Pro plan has 1,000 a month. | A few tool calls. |
| 1 Generation, Tripo | Tripo Studio MCP | Studio credits: about 40 for an Ultra textured model. Studio Pro has 3,000 a month. No free retries through MCP. | A few tool calls. |
| 1 Baseline for comparison (optional) | Meshy Multi-Color Print | 10 plan credits | none |
| 2 Colour map | Tower | none | none |
| 3 Blender stage | Tower | none (add-on is a one-off 29 USD if wanted) | none |
| 4 Split | Tower | none | none |
| 5 Smoothing | Tower | none | none |
| 6 Export, Bambu Studio conversion and slice | Tower | none | none |
| 7 Verification | Tower | none | Reads reports of a few kilobytes; no mesh data passes through the model. |
| Dashboard | Tower | none | none |

**ACCESS-ROUTE result.** No stage genuinely requires a paid API credit. The only route that would is the Tripo developer API (pay-as-you-go, 1 credit = 0.01 USD, cannot use Studio credits), and it is not needed because the Tripo Studio MCP server runs on the Studio subscription.

Compute time measured on a 4-core cloud machine for the 52,000-face tiger: Blender stage 12 s, split 6 s, all Bambu Studio checks 17 s.

### 3.5 Job folder

```
jobs/<job-id>/
  job.json             print height, nozzle, colour depth, engine choices, credit cap
  colour_map.json      classes, placeholders, final filaments; later regions and adjacency
  00_concept/          concept image, placeholder ID image
  10_generation/       model.glb, texture, provider.json (task ids, settings, credits spent)
  30_blender/          model.blend, labelled mesh, ID texture, previews, report.json
  40_split/            parts, report.json
  50_smooth/           parts, mask preview, report.json
  60_export/           <name>.3mf, <name>_placeholder.3mf, report.json
  70_verify/           evidence.html, metrics.json, images
  ledger.jsonl         one line per stage attempt
```

Job folders are kept out of git. The repository is public (O12).

### 3.6 Step 1: generation

| Item | Design | Why |
|---|---|---|
| First provider | Meshy, through the Meshy CLI started by the pipeline | Scriptable, signs in once by device code, writes files straight to the job folder, has a dry run and a credit cap, and documents an image input that guides the texture. |
| Second provider | Tripo, through the Tripo Studio MCP server, driven by Claude | Runs on the Studio subscription. There is no command-line route on Studio credits, and the tool names may still change, so this is a runbook for the agent, not fixed code. |
| Geometry | From the original concept image, at the highest geometry setting the plan allows | The shaded concept gives better shape than a flat ID image would. |
| Texture | Guided by the placeholder ID image, 4K, lighting removal on, image enhancement off | The texture arrives in placeholder colours, ready for step 3. |
| Decimation | `should_remesh: false` is always sent. No polygon target is ever sent. | Meshy's default is on for some models (L-G7). |
| Retrieval | Meshy CLI writes into `10_generation/`. Through MCP, the download link is fetched at once. | Tripo links are short-lived and MCP results are not in the web library. |
| Record | `provider.json`: task ids, settings sent, credits spent, balance after | Dashboard and credit cap. |
| Owner check | He approves the model or asks for another | Taste, and retries cost credits. |
| Existing models | `cbw new --mesh model.glb` starts at step 3 | The tiger, and anything made in the web apps. |

Whether the ID-image route works well enough is the open question in R16. Until the T04 spike answers it, route B in section 4.3 is the working fallback.

## 4. Colour map: placeholder scheme and region enumeration

### 4.1 Two levels

- **Colour class.** A named area of the design that must be its own colour or must be kept apart from its neighbours: "body orange", "stripes", "eye white", "outline". A class is a concept-level thing. There are few of them.
- **Region.** One connected patch of a single class on the mesh. Found by the software. There can be many per class (the tiger's stripes are one class and dozens of regions).

Each class gets one placeholder colour. Two regions that touch are always of different classes, because touching faces of the same class are by definition the same region. So every touching pair of regions is distinguishable as long as every class has a distinct placeholder.

**The black-touching-black case.** If two areas will be printed in the same filament but must stay separate parts (a black outline against black hair), they are two classes with two placeholders that map to the same final filament. They stay two parts in the 3MF, so either can be given a different filament later.

### 4.2 Placeholder palette

Placeholders are spread by hue at one fixed lightness (OKLCH lightness 0.72), each at 92% of the strongest chroma an sRGB screen can show at that hue. Reasons:

- A generator bakes shading into the texture, which changes lightness far more than hue. Classifying by hue angle survives that.
- Black, white and grey are never placeholders. A low-chroma texel is treated as "unknown", not as a class.
- Sixteen slots, 22.5 degrees apart, match the add-on's 16-colour limit.

| Slot | Name | Hue (deg) | Chroma | sRGB |
|---|---|---|---|---|
| P01 | rose | 0 | 0.175 | `#F96FA0` |
| P02 | red | 22.5 | 0.160 | `#F97775` |
| P03 | orange | 45 | 0.169 | `#F87C3E` |
| P04 | amber | 67.5 | 0.145 | `#E0912A` |
| P05 | yellow | 90 | 0.135 | `#C5A029` |
| P06 | lime | 112.5 | 0.146 | `#A7AD2B` |
| P07 | green | 135 | 0.193 | `#6BBE2A` |
| P08 | mint | 157.5 | 0.155 | `#31C17D` |
| P09 | teal | 180 | 0.120 | `#2FBDA7` |
| P10 | cyan | 202.5 | 0.112 | `#30B9C3` |
| P11 | sky | 225 | 0.125 | `#2FB4DF` |
| P12 | blue | 247.5 | 0.141 | `#52ABF8` |
| P13 | indigo | 270 | 0.132 | `#859FF7` |
| P14 | violet | 292.5 | 0.146 | `#A892F7` |
| P15 | purple | 315 | 0.198 | `#D278F8` |
| P16 | magenta | 337.5 | 0.229 | `#F95DD6` |

Assignment rule: a model with n classes uses n slots spread as evenly as possible round the wheel (4 classes use P01, P05, P09, P13, which are 90 degrees apart), and classes that touch each other are given the slots furthest apart. The assignment is a small search over the class adjacency list and is deterministic.

More than 16 classes: the native engine has no cap, and a second lightness tier doubles the palette to 32. The add-on cross-check is then run in batches of 16. This case is expected to be rare and is flagged on the dashboard when it happens.

### 4.3 How classes are defined (two routes, same output)

**Route A, placeholder ID image (new models).**

1. Claude looks at the concept image and proposes the class list: name, where it is, likely final filament.
2. The owner confirms or edits the list. This is his decision; it takes about a minute.
3. A flat "ID image" is made from the concept image: each class filled with its placeholder, no shading.
4. Geometry is generated from the original concept image. The texture is guided by the ID image (Meshy's `texture_image_url`). So the generator's texture arrives already in placeholder colours.

**Route B, clustering (existing models, or when route A fails).** Colours in the generator's texture are grouped by similarity, the groups are shown to the owner on a six-view sheet, and he merges or renames them. Probe A did this for the tiger.

Route A is preferred because clustering natural colours is unreliable for close shades. On the tiger, two probe labellers disagreed on 7.2% of the surface, mostly between two dark greys.

Not yet known, because it needs credits and an account to test: how faithfully Meshy and Tripo reproduce a flat ID image on the sides of the model the image does not show, and how to make the ID image when two same-coloured areas touch in the concept image. Both are in task T04 as a tower spike with a fallback (the owner paints flat colours over the concept image in any paint program, about five minutes).

### 4.4 Region enumeration

Runs after the border cut in step 3.

1. Every face has one class.
2. Regions are the connected groups of faces of one class, connected through shared edges.
3. Regions are numbered in a stable order: by class, then by area, largest first.
4. For every pair of regions that share an edge, the adjacency list records the pair and the shared border length in mm.
5. A region too small to print (narrower than two nozzle widths, 0.8 mm for a 0.4 mm nozzle, or under a set area) is merged into the neighbour it shares the longest border with. This changes labels only. Every merge is listed in the report.
6. Checks: every touching pair differs in class; every class has at least one region; no placeholder pair is closer than the hue limit; unknown-colour area is under 2% of the surface.

### 4.5 Mapping back to final colours

`colour_map.json` holds, per class: id, name, placeholder slot and hex, final filament (slot number, name, hex), and whether it is the base. Per region: id, class, area, neighbours.

- Step 4 produces parts by class (default) or by region (option O11).
- Step 6 writes each part's filament slot from the class's final filament, and the project's filament colours from the final hex values.
- Placeholders never reach the print file. A second file, `<name>_placeholder.3mf`, keeps the placeholder colours for checking in the slicer.
- Changing a final colour later means editing `colour_map.json` and re-running step 6 only.

## 5. Blender automation design (step 3)

### 5.1 How it is run

```
blender -b --factory-startup --python-exit-code 1 -P cbw/blender/stage.py -- --job jobs/<id> [--from b1 --to b7]
```

- `BLENDER_USER_RESOURCES` points at the tool's own folder, so the stage has its own settings and add-ons.
- The add-on, when owned, is installed once with `blender --command extension install-file -r user_default -e <zip>`.
- Blender is used for what it is good at: import, seams, unwrap, packing, the `.blend` record, and hosting the add-on. The numerical work is the shared numpy kernel, called from inside Blender.

### 5.2 Script stages

| Stage | What it does | Inputs | Outputs | Failure modes and response |
|---|---|---|---|---|
| B1 Import | Import GLB, OBJ or 3MF. Join objects. Weld vertices that are bit-identical duplicates only. Scale to print height. Report mesh health. | Model file, `job.json` | Mesh arrays, health report | Weld would move a vertex: stop. No texture and no vertex colours: stop, needs owner. Texture under 2K: continue with a warning and the texel size in mm. Open or non-manifold edges: recorded for the repair gate before step 4, not fixed here. |
| B2 Label | Read the generator's texture at several points per face and densely near colour changes. Assign classes by placeholder hue (route A) or clustering (route B). Clean labels only: majority vote, speck merge. Render the six-view colour sheet. | Mesh, texture, `colour_map.json` | Per-face and per-vertex class weights, preview sheet | Unknown colour over 2% of area: retry generation once, then route B, then owner. A class with zero area: flag. Speck count over limit: raise cleanup passes within the allowed range, report. |
| B3 Border cut | Cut the border into the mesh where the colour changes: new vertices only on existing edges, then slide each new vertex along its own edge to straighten the border. | Mesh, class weights | Cut mesh with per-face class, border metrics | Any original vertex not bit-identical, or area or volume changed: stop, this is a bug. Sliver triangles: cut positions are kept away from edge ends (0.12 to 0.88 of the edge); minimum angle reported. Three classes in one face: handled by a centre point. Border metric over the limit: more slide passes, then flag. |
| B4 Seams and unwrap | Mark every border edge as a UV seam. Unwrap. Pack islands with a margin. | Cut mesh | UV map | An island with more than one class, or a border edge that is not an island edge: stop. Stretched or self-overlapping islands are acceptable, because every island is one flat colour. |
| B5 ID texture | Author the placeholder texture at 4096 px (2048 to 8192 allowed), flat colour per island, with a bleed margin. Read every face's class back from the texture. | UV map, classes | `id_texture.png` | Read-back under 100%: raise resolution or margin once, then stop. |
| B6 Add-on cross-check | With the add-on: palette set to the placeholders; run once on the cut mesh with the ID texture (expects the same labels), and once on the uncut mesh with the generator's texture and Refine Borders (the route in the brief, as baseline). Export its painted 3MF and OBJ. Compare. | Mesh, textures, palette | Agreement report, baseline files | Add-on not installed: recorded as "not run", never as passed. No scripting entry point: one-time manual run with a written checklist. More than 16 classes: run in batches. |
| B7 Record | Save `model.blend` with seams, UVs, ID texture and one material per class. Save the labelled mesh for step 4. | All of the above | `model.blend`, labelled mesh, `report.json` | Save fails: stop. |

### 5.3 What is automated and what is a human decision in this stage

Fully automated: B1 to B7. Human decision: approving the colour sheet after B2 (is each area the class it should be). Optional human action: repainting the colour map (5.4).

### 5.4 The editable record

The seams and the ID texture are not needed by the later steps, which read the labelled mesh directly. Their job is to be the human-editable record of the colour map. If the owner disagrees with a region, he opens `model.blend`, paints the ID texture or reassigns faces, saves, and the pipeline re-reads the labels from the texture and continues from B5. Probe A showed that reading labels back from the texture is exact.

## 6. Steps 4 to 6

### 6.1 Repair gate (before the split)

Generator meshes are not always closed. The tiger has 4 open edges and 3 non-manifold edges, and they carried through to two of the four solids in probe D. Before the split, a repair gate closes small holes and separates non-manifold edges. It may add faces. It may not remove faces or move existing vertices outside the patched spot. If the mesh cannot be made closed within those rules, the job stops for the owner with a picture of the spot.

### 6.2 Step 4: split into one solid per colour

**Method ("inlay").** The base class (largest area by default) keeps the body. Every other region becomes a slab between the outer surface and a floor pushed inwards by the colour depth, with a wall along each border. Where two solids meet, they use the same triangles facing opposite ways, so there is no gap and no overlap, and the result does not depend on the slicer's overlap rules.

- Colour depth: default 1.6 mm (four walls at a 0.4 mm nozzle), reduced where the model is thinner. Minimum useful depth 0.8 mm, from the research on show-through. The owner sets the preference (O7).
- All parts share one vertex table. The outer surface is the border-cut surface, unchanged.

**What the probe found.** Pushing the floor in along the vertex normals in one go turned 12,063 of 42,674 floor triangles inside out. Pushing in small steps and stopping each vertex before its cell folds gave no inverted cells and exact shared faces, but only 75% of the coloured area reached 0.8 mm and 9% stayed under 0.4 mm. Thin colour lets the base show through, so this version is not good enough.

**Plan.** Task T10 improves the stepped method (smoother floor, relaxed floor vertices between steps) and measures depth coverage on the reference models. The gate is 98% of coloured area at or above the minimum depth, with the remainder shown on a picture. If the stepped method cannot reach it, T10 switches to a volumetric method: fill the body with tetrahedra that keep the surface triangles exactly, and give each tetrahedron within the colour depth the class of the nearest surface. The gates are the same either way. If neither passes on a reference model, the task returns to the planner; it does not relax a gate.

### 6.3 Step 5: constrained smoothing

- Taubin smoothing (lambda 0.6307, mu -0.6732, from Taubin's 1995 paper), 10 passes by default, with each vertex allowed to move along its own normal only.
- Weight 0 on border vertices and on protected texture, rising to 1 over three rings of neighbours.
- No decimation, no remeshing. The face list is not touched.
- Step 5 runs after step 4, as the brief orders. Because all parts share one vertex table, a surface vertex moves in every part at once and parts cannot come apart. The split gates are re-run after smoothing.

**Texture detection.** Relief at the scale of surface texture is measured in millimetres: the surface smoothed at about one nozzle width minus the surface smoothed at about 2 mm, along the normal, averaged over a 3 mm neighbourhood. Above a threshold it is texture and is masked, with the mask grown by a safety margin. On the synthetic body the detector found 98% of the textured patch before the margin and 100% after, and protected 9.0% of the surface where 7.5% was truly textured. The gap between "texture" and "not texture" was narrow, so the threshold must be calibrated on real models the owner supplies (O8).

**Two protections, not one.** The mask can miss. So after smoothing, an independent check compares texture-scale relief before and after in every 3 mm window of the whole surface, masked or not. If any window lost more than the allowed share of its texture-scale relief, the stage fails, that window is added to the mask, and the stage is retried. Smoothing is allowed to remove only what is finer than the texture band.

**Border pin.** The brief's rule is that border vertices are pinned, and that is the default. One side effect to watch: on a noisy surface a fully pinned border can remain as a faint ridge while its neighbours smooth. The report measures it. An alternative, pinning the border sideways but letting it settle along its normal, keeps the colour border in the same place; it is offered to the owner as a choice once there is evidence to look at (O10).

The interface of this step is: surface, pin set and mask in; surface and report out. This plan does not decide what sits behind that interface in relation to the existing Mesh Smoother work, which is not reopened here.

### 6.4 Step 6: reassembly and 3MF export

1. Write a plain 3MF: one assembly object, one mesh part per class, and `Metadata/model_settings.config` with the filament slot of each part.
2. Have Bambu Studio itself convert that file into its own project format from the command line. The printer, process and filament presets come from the owner's choices (O6).
3. Set the project's filament colours to the final colours from `colour_map.json`.
4. Slice it once from the command line as a check, and read back which filaments were used.

Probe E did exactly this with Bambu Studio 2.9.2. It also showed why step 2 and 3 are needed: slicing the plain 3MF failed, because a file with no filament colours is treated as having one filament. After conversion and setting four colours, the same parts sliced with four filaments and 1,098 filament changes over 500 layers.

One assembly object is used, not separate objects, because Bambu Studio arranges separate objects apart on the plate.

## 7. Verification: proof that borders are tight and texture is preserved

A stage is "completed" when it ran. It is "verified accurate" only when the verifier, which is separate code from the stage, has recomputed the gates from the files on disk and they pass. All lengths are in millimetres at print size.

### 7.1 Gates

| Gate | Applies to | What is measured | Pass |
|---|---|---|---|
| V-NODECIMATE | Every stage | Face count before and after. Scan of the code for decimation, simplify and remesh calls. Check of every generation request for remesh or polygon-target settings. | Face count never decreases. No forbidden call exists. Requests have remesh off. |
| V-SURFACE | Steps 3 and 4 | Original vertices compared bit for bit. Distance of each new vertex from its host edge. Area and volume before and after. | All identical; new vertices within 1e-9 mm; area and volume equal within 1e-9 relative. |
| V-BORDER | Step 3 | Tooth height: for each border vertex, its distance from the straight line between its two border neighbours. Also roughness at nozzle scale: border resampled at fixed spacing, deviation from the same border smoothed at one nozzle width. | 95th percentile at most half a nozzle width (0.2 mm), maximum at most one nozzle width (0.4 mm). The improvement over the baseline is reported. |
| V-LABEL | Step 3 | Labels read back from the ID texture. Labels compared with the add-on's when it is installed. | Read-back 100%. Add-on agreement at least 99% of area away from borders. |
| V-REGIONS | Step 2 and 3 | Touching pairs, class coverage, unknown-colour area, merged specks. | Every touching pair differs in class; unknown area under 2%. |
| V-SPLIT | Step 4, again after step 5 | Each part: closed, every edge shared by exactly two faces, consistent facing, positive volume. All parts: volumes add up to the body; pairwise overlap volume; outer faces equal the labelled surface; colour depth coverage. | All closed; volume sum within 1e-6 relative; overlap zero; depth at or above minimum on 98% of coloured area. |
| V-TEXTURE | Step 5 | Masked vertices and border vertices compared bit for bit. Movement of free vertices, along the normal and sideways. Volume change. Texture-scale relief before and after in every 3 mm window. | Masked and border vertices identical. Sideways movement under 0.01 mm. Volume change under 0.05%. No window loses more than the allowed share of its texture-scale relief. |
| V-3MF | Step 6 | Package re-read. Bambu Studio conversion and slice from the command line. | Slice succeeds. Part count and filament slots match `colour_map.json`. The filaments used are exactly the expected set. |
| V-SLICE | Step 7 | The border as the printer will draw it: outer-wall paths per filament, read from the sliced G-code at sampled layers, measured with the same tooth metric. Compared with the baseline file. | At or below the V-BORDER limits. |

The limits are proposals tied to nozzle width. Probe B's best variant meets V-BORDER (0.12 mm and 0.31 mm); the whole-mesh 16x refinement does not (maximum 0.61 mm).

### 7.2 Before and after evidence

Each job produces `70_verify/evidence.html`:

- **Before.** The same model as a per-face painted file with no border cut: the add-on's painted 3MF, or Meshy's Multi-Color Print output (10 credits), or the pipeline's own uncut labels.
- **After.** The pipeline's output.
- Side-by-side close-ups of the ten worst border spots, chosen by tooth height in the "before".
- Sliced-layer pictures of the same spots, before and after.
- A displacement map of step 5 with the mask outline, showing zero movement inside the mask.
- Relief maps of the textured areas before and after, with the numbers.
- The gate table with values and limits.

### 7.3 What stays human

The owner opens the 3MF in Bambu Studio and looks at the sliced preview before printing. The first print of each reference model is the final check of the limits themselves.

## 8. Automated and manual steps

| Step | Automated | Human | Why |
|---|---|---|---|
| One-time setup | Installers, checks | Sign in to Meshy and Tripo. Buy the add-on if wanted. Name the printer and filaments. | Accounts and purchases are the owner's. |
| 0 Colour classes | Claude proposes | Owner confirms the class list and final filaments | It is a design choice. About a minute per model. |
| 1 Generation | Submit, wait, download, record credits, stay under the credit cap | Owner approves the generated model, or asks for another | Whether the model looks right is taste. Retries cost credits. |
| 2 Colour map | Palette assignment, ID image | Fallback only: paint the ID image by hand if automatic fill cannot separate same-coloured areas | Rare; depends on the T04 spike. |
| 3 Blender stage | B1 to B7 | Approve the colour sheet. Optional repaint. | Only the owner knows what each area should be. |
| 4 Split | All | None | Exact gates decide. |
| 5 Smoothing | All | Approve the texture mask preview on the first models, optional later | The texture threshold is a judgement until calibrated on his models. |
| 6 Export | All | None | Exact gates decide. |
| 7 Verification | All gates, evidence page | Look at the preview in Bambu Studio, print | Final responsibility for a print stays with the owner. |
| Failures | Bounded retries (two per stage by default, with a changed setting each time, logged) | Anything still failing arrives with its evidence | A gate is never relaxed automatically. |

## 9. Dashboard

- A static HTML page, rebuilt from the ledgers by `cbw dashboard build`, served on the tower and reachable over Tailscale. No cloud service.
- **Build board.** One row per task in `TASKS.md`: status, attempts, link to evidence, date.
- **Run board.** One row per job, one cell per stage.
- Statuses, in the owner's words: **completed** (ran, outputs written), **retried** (failed a gate and was run again, with the count and what was changed), **verified accurate** (the separate verifier passed every gate). Two more are needed to be honest: **failed** and **needs owner**.
- Each cell links to the stage report and, for verified jobs, the evidence page.
- The ledger is append-only: one JSON line per attempt with time, stage, attempt number, status, gate values and limits, file hashes, tool versions and credits spent.
- It is built first (task T02), so the build itself is tracked on it from the second task onwards.

## 10. Risks and open questions

### 10.1 Researched

Sources are in [`RESEARCH_LOG.md`](RESEARCH_LOG.md). Probe reports are in [`probes/reports/`](probes/reports).

| Id | Question | Answer | Remaining risk and mitigation |
|---|---|---|---|
| R1 | Is a paid API credit needed for generation? | No. Meshy plan credits cover API, CLI and MCP. Tripo Studio MCP uses Studio credits. | Tripo MCP tool names "can still change before launch"; the Tripo adapter is a runbook for the agent, not hard-coded calls. |
| R2 | Can the Meshy route save files locally without a browser? | Yes. The Meshy CLI saves outputs to disk, signs in by device code, works over SSH, and has a dry run and a credit cap. | Meshy's local MCP package retires 2027-03-15; use the CLI and the remote MCP. |
| R3 | Could generation decimate the mesh? | Yes, if left to defaults. Meshy's `should_remesh` reduces polygons to a target. It defaults to off for the Meshy 6 model only and to on for other models. | The adapter always sends `should_remesh: false` explicitly and never sends a polygon target. V-NODECIMATE checks every request. |
| R4 | What does Refine Borders do? | Whole-mesh subdivision, 1 or 2 levels. | Used as cross-check and baseline, not as the default engine. |
| R5 | Can the add-on be scripted? | Not documented. The code is GPL and can be read once bought. | Fallback: one-time manual run with a checklist. The pipeline does not depend on it. |
| R6 | Can bpy place seams on colour borders, headless? | Yes, measured (probe A). | None found. |
| R7 | Does the border cut alter the surface? | No, measured (probe B). | The slide step keeps vertices on their own edges; V-SURFACE checks every run. |
| R8 | Are generator meshes closed? | Not always. The tiger has 7 defective edges. | Repair gate before the split (6.1). |
| R9 | Is an exact, gap-free split possible? | Shared-face construction works; depth coverage is short (75% at 0.8 mm). | Highest technical risk. T10 has an improvement path, a second method, and a return-to-planner rule. |
| R10 | Can smoothing leave texture exactly alone? | Yes when the mask is right (probe C). | Mask quality on real models. Two protections (6.3) and owner calibration. |
| R11 | Does Bambu Studio honour one filament per part from a generated 3MF? | Yes, measured (probe E), provided the file is converted to a Bambu project and has filament colours. | The owner's printer presets replace the stock ones used in the probe. |
| R12 | Do overlapping parts matter? | Bambu Studio and OrcaSlicer resolve overlaps in opposite orders. | The split produces no overlaps, so the rule never applies. |
| R13 | How deep must colour be? | About 0.8 to 1.0 mm for pale over dark, per forum and guide sources. | Default 1.6 mm, minimum 0.8 mm, owner preference O7. |
| R14 | Do Meshy or Tripo already give colour-separated parts? | Not confirmed. Tripo's segmentation is by part, set by granularity. Meshy lists a model with "natively separated parts". | Cheap to test with credits in T04. If it works for some models it becomes a shortcut into step 4, not a replacement for the gates. |
| R15 | Is clustering natural colours reliable? | No. Two probe labellers disagreed on 7.2% of the tiger. | Placeholder route A; owner approves the colour sheet; V-LABEL. |
| R16 | Does a generator reproduce a flat ID image faithfully, including unseen sides? | Unknown. Cannot be tested without spending credits on an account. | T04 spike on the tower. Fallbacks: route B; multi-view ID images. |

### 10.2 Owner-only

These are the inputs only the owner can give. None blocks the tasks that run in the cloud (T01 to T03, T05 to T14, T16). The tower tasks (the T04 spike, T15, T17, T18) need O1 to O6 and O8.

| Id | Question | Why it matters | Default if unanswered |
|---|---|---|---|
| O1 | Tower: operating system and version, processor, memory, graphics card, free disk space | Install method; mesh size limits | Cross-platform build; decide at T17 |
| O2 | Which Claude client runs on the tower, and how you start it from the MacBook | Where the MCP sign-ins live; how a run is started | Claude Code over Tailscale SSH |
| O3 | Is Blender installed on the tower, and which version? May a separate 5.2 LTS be installed beside it? | The stage uses its own copy and settings | Install a separate portable 5.2 LTS |
| O4 | Do you own Texture to Filament Colors? If not, do you want it (29 USD)? | Cross-check and baseline. Needed for the engine comparison in O14; the pipeline runs without it. | Run without it; B6 shows "not run" |
| O5 | Confirm Meshy Pro (annual) and that Tripo Pro is a Tripo Studio subscription on a personal account. Will you sign in to both on the tower? | Tripo's MCP is for personal Studio accounts; the developer API is a different product | Meshy only until confirmed |
| O6 | Printer model, nozzle size, how many filaments at once, and the filaments you keep loaded (brand, type, colour) | Presets, limits tied to nozzle width, final colour list | 0.4 mm nozzle, four filaments |
| O7 | Colour depth: 1.6 mm shell by default, or deeper? | Show-through against filament use and purge | 1.6 mm, minimum 0.8 mm |
| O8 | Two or three reference models, including one with surface texture you want kept and one where a colour touches itself. Mark what counts as texture. | Calibration of the texture detector; acceptance tests | The tiger only; texture threshold stays provisional |
| O9 | Typical print height | All limits are in mm at print size | 100 mm |
| O10 | Border pin: fully pinned (your rule) or pinned sideways only | Possible faint ridge along borders | Fully pinned; revisit with evidence |
| O11 | One part per colour class, or one part per region? | Size of the parts list in Bambu Studio | Per class |
| O12 | The repository is public. Should the build live here? | The paid add-on, account details and your models must stay out either way | Code here; job folders and add-on kept out of git |
| O13 | Credit cap per model before Claude must ask | Retries cost credits | 60 Meshy credits or 80 Tripo credits |
| O14 | Border engine of record: native border cut or the add-on's Refine Borders. Deferred by the owner on 2026-12-13 until the comparison report on his models (T17). | Border quality, face count, and whether the add-on is required on the tower | Native cut as the working engine until decided |

## 11. Task assignments

The tasks for Opus are in [`TASKS.md`](TASKS.md): eighteen tasks, each with goal, inputs, outputs, acceptance gates, evidence to file, where it runs, and a sufficiency note on why Opus fits it.

I could not read the Stage D template from this repository, so the task format is my reading of "Stage D-style". If the house format differs, the content maps across one to one.
