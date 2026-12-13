# Colour-border workflow: task assignments for Opus

Filed 2026-12-13 with [`PLAN.md`](PLAN.md). Fable plans and designs; Opus executes.

## How to read a task

Each task states: goal, inputs, outputs, acceptance (the gates from section 7 of the plan, with numbers), evidence to file, where it runs, what it depends on, and a sufficiency note on why Opus fits it.

Rules that apply to every task:

1. **No decimation, ever.** No decimate, simplify, remesh-to-target or polygon-reduction call, in any library or request. Face count never decreases. Do not use Bambu Studio's simplify.
2. **Texture survives untouched.** Any step that moves geometry proves it with V-TEXTURE.
3. **A gate is never relaxed to make a task pass.** If a gate cannot be met after the stated attempts, stop and return the task to the planner with the evidence.
4. **Evidence, not assertion.** A task is done when its acceptance checks are run by a test or by the verifier and the output is filed. Each task appends its result to the build ledger so it shows on the dashboard as completed, retried or verified accurate.
5. **The repository is public.** No account details, no paid add-on files, no owner models unless he says so.
6. **The probes are evidence, not a starting codebase.** Read them for the method and the numbers. Write the build fresh, with tests.
7. One pull request per task, conventional commit messages.

Where tasks run: "cloud" is a Linux cloud machine with headless Blender 5.2 LTS and no owner accounts. "Tower" is the owner's machine, with his accounts, presets and optional add-on.

## Order

```mermaid
flowchart TD
    T01[T01 Scaffold and ledger] --> T02[T02 Dashboard]
    T01 --> T03[T03 Mesh kernel and test bodies]
    T01 --> T04[T04 Generation]
    T03 --> T05[T05 Colour map]
    T05 --> T06[T06 Import and label]
    T06 --> T07[T07 Border cut]
    T07 --> T08[T08 Seams, ID texture, record]
    T03 --> T09[T09 Repair gate]
    T07 --> T10[T10 Split]
    T09 --> T10
    T03 --> T11[T11 Texture detector]
    T11 --> T12[T12 Constrained smoothing]
    T10 --> T12
    T10 --> T13[T13 3MF export]
    T12 --> T14[T14 Verifier and evidence]
    T13 --> T14
    T08 --> T15[T15 Add-on cross-check]
    T14 --> T16[T16 Orchestrator and runbook]
    T04 --> T16
    T16 --> T17[T17 Tower acceptance]
    T15 --> T17
    T17 --> T18[T18 First print and limits review]
```

T04, T09, T11 and T13 can start as soon as their single dependency is done and can run alongside the T05 to T08 chain.

---

## T01 Scaffold, job folder, ledger, no-decimation guard

- **Goal.** A Python package `cbw` with the command skeleton, the job folder layout from section 3.5 of the plan, the append-only ledger, and continuous integration.
- **Inputs.** Plan sections 3 and 9.
- **Outputs.** `cbw new`, `cbw status`; schemas for `job.json`, `colour_map.json`, `report.json` and ledger lines; a test workflow that installs headless Blender 5.2 LTS; a `.gitignore` that keeps `jobs/`, add-on files and account files out.
- **Acceptance.** Tests pass in the cloud. A static test fails the build if any source file or request template contains a decimation, simplify or remesh-to-target call (V-NODECIMATE, code part), with an explicit allow-list that starts empty. Writing a ledger line and reading it back is lossless.
- **Evidence.** Test run output; one sample ledger file.
- **Runs.** Cloud. **Depends on.** Nothing.
- **Sufficiency.** Opus fits: standard project scaffolding with a clear specification and no geometric judgement. A lighter model could also do it; Opus is kept so the schemas are consistent with the tasks that follow.

## T02 Dashboard

- **Goal.** The dashboard in section 9 of the plan, built from the ledgers.
- **Inputs.** T01 ledger format; this file as the list of build tasks.
- **Outputs.** `cbw dashboard build` (static HTML, no external assets) and `cbw dashboard serve` (binds to a chosen address, for Tailscale). Build board and run board. Statuses: completed, retried (with count and what changed), verified accurate, failed, needs owner.
- **Acceptance.** Given a fixture ledger covering every status, the page shows each correctly (tested by parsing the HTML). "Verified accurate" appears only for entries written by the verifier role. Page works offline. From T03 onwards every task's result appears on the build board.
- **Evidence.** Screenshot of the page from the fixture ledger.
- **Runs.** Cloud. **Depends on.** T01.
- **Sufficiency.** Opus fits: small, self-contained, testable against a fixture. The one place judgement matters, never showing "verified" for self-reported results, is written as a test.

## T03 Mesh kernel, invariants and test bodies

- **Goal.** The shared numpy kernel and the checks every later task relies on.
- **Inputs.** Probes B, C and D for the invariants they measured.
- **Outputs.** Mesh container with a shared vertex table and per-face class; adjacency; area, volume, hashing; the V-SURFACE and V-NODECIMATE (face count) checks as library functions; synthetic test bodies with known answers: a banded sphere with zigzag borders, a body with a textured patch and noise (as in probe C), a thin-walled body, a body with a concave groove, a body with a hole and a non-manifold edge, and a body with three classes meeting at a point.
- **Acceptance.** Each check detects a deliberately broken case (one vertex moved by one unit in the last place, one face removed, one new vertex off its edge). Test bodies are generated from a seed and are identical on every run.
- **Evidence.** Test output listing each broken case and the check that caught it.
- **Runs.** Cloud. **Depends on.** T01.
- **Sufficiency.** Opus fits: exact, well-defined numerical checks where the correctness test is "does it catch the planted fault". No open design questions.

## T04 Generation: Meshy adapter, Tripo runbook, tower spike

- **Goal.** Step 1 of the workflow under the ACCESS-ROUTE rule, with no paid API credit.
- **Inputs.** Research log entries L-G1 to L-G13. Plan sections 3.4 and 4.3.
- **Outputs.**
  - Meshy adapter around the Meshy CLI: geometry from the concept image, texture guided by the ID image, 2K to 4K texture, remesh off, always a dry run first, a hard credit cap from `job.json`, files saved into `10_generation/`, `provider.json` with task ids, settings and credits spent.
  - Tripo route as a written runbook for the agent using the Tripo Studio MCP tools, because the tool names may still change. Downloads happen immediately, since links are short-lived.
  - `cbw new --mesh` to bring in an existing model at step 3.
  - Tower spike report answering: does a flat ID image come back as placeholder colours on all sides (unknown-colour area, per-class hue error)? Does a multi-view ID image help? Do Meshy's separated-parts model or Tripo's segmentation give parts that follow colours?
- **Acceptance.** Cloud: adapter tested against recorded dry-run output; every request passes the V-NODECIMATE request check; the cap refuses a request that would exceed it. Tower: one model generated by each provider end to end within the cap, files on disk, credits recorded. The spike report gives measured numbers and a recommendation between route A and route B.
- **Evidence.** `provider.json` for each run; the spike report with the six-view colour sheets.
- **Runs.** Cloud for the adapter; tower for the spike (needs O2 and O5). **Depends on.** T01. The spike also needs T06 for the colour measurements.
- **Sufficiency.** Opus fits the adapter: it is a thin, well-documented command wrapper. Opus is sufficient for the spike only with the owner's signed-in accounts on the tower; it cannot be completed in the cloud. The spike spends credits, so it runs under the cap in O13 and stops to ask before exceeding it. The choice between route A and route B comes back to the planner with the numbers.

## T05 Colour map: classes, palette, ID image

- **Goal.** Section 4 of the plan.
- **Inputs.** Palette table in section 4.2.
- **Outputs.** `colour_map.json` handling; deterministic palette assignment that puts touching classes furthest apart; hue-angle classifier with an "unknown" result for low chroma; ID image maker (flat fill from the concept image and the class list); mapping back to final filaments; six-view colour sheet renderer that needs no graphics card.
- **Acceptance.** For 2 to 16 classes, the smallest hue gap between any two assigned placeholders equals the best possible for that count. The classifier recovers the class from each placeholder after lightness is scaled between 0.5 and 1.2 and chroma is halved (simulated shading). Same input, same assignment. The two-class "same final filament" case keeps two classes.
- **Evidence.** Table of assignments for 2 to 16 classes; classifier robustness table.
- **Runs.** Cloud. **Depends on.** T03.
- **Sufficiency.** Opus fits: a small, fully specified colour-science module with numeric acceptance. The unresolved part, how to make an ID image when same-coloured areas touch, is deliberately not solved here; it waits for the T04 spike.

## T06 Blender stage B1 and B2: import and label

- **Goal.** Stages B1 and B2 in section 5.2 of the plan.
- **Inputs.** Probe A for the method. T05 classifier.
- **Outputs.** `cbw blender --to b2`. Headless import of GLB, OBJ and 3MF; join; weld of bit-identical duplicates only; scale to print height; mesh health report; texture sampling with per-vertex class weights; label-only cleanup; colour sheet; route B clustering.
- **Acceptance.** Weld changes no vertex position (bit-identical check). On the test bodies, labels match the known classes on at least 99.5% of area away from borders. Unknown-colour area is reported and the 2% rule triggers on a planted case. Runs with `--factory-startup` and its own settings folder; a test proves the default Blender settings folder is not written to.
- **Evidence.** Report and colour sheet for each test body and for the tiger.
- **Runs.** Cloud. **Depends on.** T05.
- **Sufficiency.** Opus fits: the Blender calls are proven in probe A, and correctness is measured against bodies with known labels. The risk is texture sampling across the generator's own UV seams; the acceptance test covers it by including a body whose texture has seams through a colour border.

## T07 Border cut and border metrics (B3)

- **Goal.** The native border engine and the V-BORDER metric.
- **Inputs.** Probe B, variants d and e, for the method and the numbers to match.
- **Outputs.** Border cut with new vertices only on existing edges; slide along host edges; handling of three classes in one face; tooth-height metric; nozzle-scale roughness metric that does not depend on mesh density; region enumeration and adjacency (section 4.4), including the small-region merge.
- **Acceptance.** V-SURFACE passes on every test body and on the tiger. On the tiger at 100 mm, tooth height 95th percentile at most 0.2 mm and maximum at most 0.4 mm (probe B reached 0.12 and 0.31). On the banded sphere, the border lies within 0.05 mm of the true border. The roughness metric gives the same value within 10% when the same border is meshed at two densities. V-REGIONS passes.
- **Evidence.** Metric table for every variant; before and after pictures.
- **Runs.** Cloud. **Depends on.** T06.
- **Sufficiency.** Opus fits: the method is already probed with measured targets, and the invariants are exact. This is the core of the workflow, so the acceptance numbers are fixed here and not left to the executor.

## T08 Seams, unwrap, ID texture, record and repaint re-entry (B4, B5, B7)

- **Goal.** Stages B4, B5 and B7, and the editable record in section 5.4.
- **Inputs.** Probe A.
- **Outputs.** Seams on every border edge; unwrap; pack; 4096 px ID texture with bleed margin; `model.blend` with one material per class; `cbw blender --from b5-import`, which reads labels back from an edited ID texture.
- **Acceptance.** No island with more than one class. Every border edge is an island edge. Read-back 100% (V-LABEL, first part). No vertex moves during unwrap. Repaint test: change one region's colour in the texture by script, re-enter, and the labels change for exactly that region.
- **Evidence.** Report; the ID texture image; the repaint test output.
- **Runs.** Cloud. **Depends on.** T07.
- **Sufficiency.** Opus fits: every step was run headless in probe A with the same checks passing. Remaining work is packaging and the re-entry path, both test-defined.

## T09 Repair gate

- **Goal.** Section 6.1 of the plan: make the mesh closed before the split without removing faces.
- **Inputs.** Test body with a hole and a non-manifold edge; the tiger (4 open edges, 3 non-manifold edges).
- **Outputs.** Detection and repair of small holes and non-manifold edges; a report of every change with its location; a stop with a picture when repair is not possible inside the rules.
- **Acceptance.** After repair the mesh is closed and every edge is shared by exactly two faces. Face count does not decrease. No vertex outside the patched spots changes (bit-identical). New faces inherit the class of their neighbours. The tiger passes.
- **Evidence.** Before and after edge counts; list of patches.
- **Runs.** Cloud. **Depends on.** T03.
- **Sufficiency.** Opus fits for small defects, which is what generator meshes show. Large self-intersections are out of scope: the task stops and reports them instead of attempting a rebuild, because a rebuild would break the no-decimation and surface rules.

## T10 Split into one solid per colour

- **Goal.** Step 4, section 6.2 of the plan.
- **Inputs.** Probe D for the construction and its shortfall. T07 output, T09 repair.
- **Outputs.** `cbw split`. Inlay construction with shared faces; colour depth with thin-wall limit; depth coverage map; the V-SPLIT checks; parts by class or by region.
- **Acceptance.** V-SPLIT on every test body and on the tiger: every part closed; volume sum within 1e-6 relative of the body; pairwise overlap zero (checked with manifold3d); outer faces identical to the labelled surface; colour depth at or above 0.8 mm on at least 98% of coloured area, with the remainder drawn on a picture. No inverted cells.
- **Method order.** First improve the stepped floor (probe D reached 75% at 0.8 mm). If 98% is not reached on the reference models after two design iterations, switch to the volumetric method: tetrahedra that keep the surface triangles exactly, each within the colour depth given the class of the nearest surface. Same gates. Check the licence of any tetrahedral library before adopting it and report it.
- **Evidence.** Depth coverage table and picture per model; overlap and volume numbers; a note on which method was chosen and why.
- **Runs.** Cloud. **Depends on.** T07, T09.
- **Sufficiency.** Opus fits with a guard. This is the hardest task and the one place where the method is not settled. The gates are exact and independent of the method, so Opus can iterate against them. It is not sufficient for Opus to pick a weaker gate: if neither method passes on a reference model, the task returns to the planner with the coverage maps.

## T11 Texture detector and mask

- **Goal.** The texture detector in section 6.3 of the plan, with a calibration harness.
- **Inputs.** Probe C for the method and its narrow margin. Owner reference models when available (O8).
- **Outputs.** Relief measure in millimetres (band between about one nozzle width and 2 mm, along the normal, over a 3 mm neighbourhood); threshold; mask growth; mask preview picture; calibration tool that takes owner-marked texture areas and reports the best threshold with its miss and false-alarm rates.
- **Acceptance.** On the synthetic textured body: no textured vertex left unprotected after growth; protected share within 1.5 times the true textured share. The detector gives the same mask within 5% when the same body is meshed at two densities. Works on a mesh of 2 million faces within the memory noted for the tower (O1).
- **Evidence.** Detector table; mask previews; calibration report on each owner model once supplied.
- **Runs.** Cloud for synthetic bodies; calibration on owner models can run in the cloud if he shares them, otherwise on the tower. **Depends on.** T03.
- **Sufficiency.** Opus fits the implementation. Opus alone is not sufficient to decide what counts as texture: that is the owner's judgement, captured through the marked reference models and the mask preview. Until O8 arrives, the threshold is marked provisional on the dashboard.

## T12 Constrained smoothing

- **Goal.** Step 5, section 6.3 of the plan.
- **Inputs.** Probe C. T10 parts with a shared vertex table. T11 mask.
- **Outputs.** `cbw smooth`. Taubin smoothing along the normal with per-vertex weights; border pin (full by default, sideways-only as an option); the independent texture-band check; automatic mask extension and retry when the check fails; border ridge measurement; re-run of V-SPLIT after smoothing.
- **Acceptance.** V-TEXTURE on the synthetic body: masked and border vertices bit-identical; face count unchanged; sideways movement under 0.01 mm; volume change under 0.05%; noise reduced by at least half outside the mask (probe C: 0.030 to 0.010 mm). Planted-miss test: with the mask deliberately emptied, the independent check fails the stage, extends the mask and the retry passes. V-SPLIT still passes afterwards.
- **Evidence.** Displacement map with mask outline; relief before and after; the planted-miss test log.
- **Runs.** Cloud. **Depends on.** T10, T11.
- **Sufficiency.** Opus fits: the smoothing itself is proven in probe C with exact invariants. The planted-miss test is what makes the texture guarantee real, and it is specified here so it cannot be skipped.

## T13 3MF export and Bambu Studio check

- **Goal.** Step 6, section 6.4 of the plan, and the V-3MF gate.
- **Inputs.** Probe E for the exact sequence that worked with Bambu Studio 2.9.2. Research log L-S1 to L-S7.
- **Outputs.** `cbw export`. Plain multi-part 3MF writer; conversion to a Bambu project through the Bambu Studio command line; filament colours from `colour_map.json`; printer, process and filament presets from `job.json`; the placeholder-colour twin file; slice check and read-back.
- **Acceptance.** V-3MF: slice returns success; part count and filament slots match; filaments used are exactly the expected set. Negative test: the plain file without colours is expected to fail the slice, and the stage reports that correctly instead of passing. A model with two classes on one filament slices with one fewer filament and still has both parts.
- **Evidence.** Slice result; parts and filaments table; the two 3MF files for the tiger.
- **Runs.** Cloud with the Linux Bambu Studio; repeated on the tower in T17 with the owner's presets. **Depends on.** T10.
- **Sufficiency.** Opus fits: the working sequence is recorded step by step in probe E. The remaining risk is version drift in Bambu Studio's file handling, which the slice check catches on every run.

## T14 Verifier and evidence page

- **Goal.** Section 7 of the plan: the separate verifier, V-SLICE, and the before and after evidence.
- **Inputs.** All stage reports and outputs.
- **Outputs.** `cbw verify`, which recomputes every gate from the files, not from the stage reports; V-SLICE (outer-wall paths per filament from the G-code at sampled layers, tooth metric, compared with the baseline); `evidence.html` with the items in section 7.2; ledger entries with the verifier role.
- **Acceptance.** Tamper tests: editing a stage report to claim a pass does not produce "verified accurate" when the files fail. Moving one masked vertex in the output fails V-TEXTURE. Removing one face fails V-NODECIMATE. On the tiger, the evidence page shows the ten worst border spots before and after with numbers, and V-SLICE is at or below the V-BORDER limits.
- **Evidence.** The tiger's evidence page; tamper test output.
- **Runs.** Cloud. **Depends on.** T12, T13.
- **Sufficiency.** Opus fits, with one rule: the verifier is written without importing the stage code it checks, sharing only the T03 kernel. That separation is the reason "verified accurate" means something, and it is enforced by an import test.

## T15 Add-on cross-check (B6)

- **Goal.** Stage B6: run Texture to Filament Colors as cross-check, baseline and second border engine. The owner has deferred the choice of engine of record (O14) until he sees both on his own models, so the add-on engine must be complete enough to run a whole job, not only a comparison.
- **Inputs.** The owner's copy of the add-on (O4). Research log L-A1 to L-A8.
- **Outputs.** Install into the stage's own Blender settings; operator names found by reading the add-on's source; palette set to the placeholders; the two runs in section 5.2; label agreement report; baseline painted 3MF for T14; `border_engine: t2fc_refine` setting; manual checklist as fallback if no scripting entry point exists.
- **Acceptance.** With the add-on: agreement on the cut mesh at least 99% of area away from borders (V-LABEL, second part); the Refine Borders baseline is measured with the same border metric and face count and shown beside the native engine; a full job on the tiger completes with `border_engine: t2fc_refine`, with every gate reported as passed or failed and none skipped. Without the add-on: the stage records "not run" and the pipeline still completes.
- **Evidence.** Agreement report; comparison table for the tiger and one owner model.
- **Runs.** Tower only. **Depends on.** T08.
- **Sufficiency.** Opus fits, but only on the tower and only once the add-on is bought. It cannot be done in the cloud because the add-on cannot be placed in a public repository. Whether a scripted route exists is unknown until the source is read; the fallback keeps the task completable either way.

## T16 Orchestrator, retry policy and agent runbook

- **Goal.** `cbw run`, the retry rules, and the instructions Claude follows as operator.
- **Inputs.** All stages. Section 8 of the plan.
- **Outputs.** One command that runs the stages in order and stops at owner decisions; retry policy (two retries per stage by default, each with one changed setting from an allowed list, each logged with what changed); "needs owner" hand-off with the evidence attached; a runbook for the agent covering generation, credit cap, decision points, and what it must never do (relax a gate, exceed the cap, decimate).
- **Acceptance.** Planted failures in each stage lead to the right outcome: retried then passed, or stopped as needs owner after the limit, never passed with a relaxed gate. A full run on the tiger from `cbw new --mesh` to a verified job completes with no agent involvement. The dashboard shows the attempts.
- **Evidence.** Ledger and dashboard for the planted-failure runs and the tiger run.
- **Runs.** Cloud. **Depends on.** T04, T14.
- **Sufficiency.** Opus fits: orchestration over stages that already report in one format. The retry lists are short and explicit, so there is no room for improvised fixes.

## T17 Tower install and acceptance

- **Goal.** The workflow running on the owner's tower, end to end, on his reference models.
- **Inputs.** O1 to O9. Reference models from O8.
- **Outputs.** Install script and check command for the tower's operating system; sign-ins done by the owner; dashboard reachable over Tailscale from the MacBook; one new model through all seven steps by each available provider; the reference models through steps 3 to 7; the engine comparison report for O14: each reference model run with both border engines, shown side by side with border metrics, face count, sliced-layer pictures of the worst border spots and run time.
- **Acceptance.** Every gate passes on every reference model, or the failure is filed with evidence and returned to the planner. The owner opens each 3MF in Bambu Studio on the tower and on the MacBook and sees one part per colour with the right filaments. Credits spent are within the cap.
- **Evidence.** Dashboard run board; evidence page per model; the engine comparison report; the owner's confirmation and his engine choice (O14), which the planner then writes into `PLAN.md` and the defaults.
- **Runs.** Tower. **Depends on.** T15, T16.
- **Sufficiency.** Opus fits as the installer and operator, working through the owner's Claude client on the tower. It depends on owner inputs that no model can supply. Problems found here that touch the design, not the install, come back to the planner.

## T18 First prints and limits review

- **Goal.** Close the loop between the numbers and the printed result.
- **Inputs.** T17 outputs; printed reference models; the owner's photographs and comments.
- **Outputs.** A short report per print: border quality by eye against the V-BORDER numbers, any show-through against the depth map, texture against the relief maps, any border ridge. Proposed changes to limits or defaults (nozzle-scale limits, colour depth, border pin choice O10), each with its evidence.
- **Acceptance.** Each proposed change is backed by a print and a measurement. Limits are changed only by the planner and the owner, and are then written into `PLAN.md` and the defaults.
- **Evidence.** The print reports and photographs.
- **Runs.** Tower and printer. **Depends on.** T17.
- **Sufficiency.** Opus fits for collecting measurements and drafting the report. It is not sufficient on its own for the conclusions: how a border looks on a print is the owner's call, and changing a limit is a planning decision.
