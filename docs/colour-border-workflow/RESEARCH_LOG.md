# Colour-border workflow: research log

Filed 2026-12-13 with [`PLAN.md`](PLAN.md). All pages were read on 2026-12-13.

Each entry says how the answer is known:

- **Documented**: stated on the vendor's own page or in its source code.
- **Measured**: run in a probe; the report is in [`probes/reports/`](probes/reports).
- **Community**: forum or third-party guide; treat as a starting value.
- **Not known**: could not be answered by research; says what would answer it.

The 55-source research of 2026-12-10 held by Allegra was not re-done. Its four findings are taken as given, except where an entry here corrects a detail.

## A. Texture to Filament Colors add-on

| Id | Question | Answer | Basis | Source |
|---|---|---|---|---|
| L-A1 | What is it? | Blender extension by Sonneblom Digitaal on Superhive. 29 USD. GPL-3.0-or-later. v1.0.0, first released December 2026. Blender 4.2 to 5.2 LTS. | Documented | [Product page](https://superhivemarket.com/products/texture-to-filament) |
| L-A2 | What does Refine Borders do? | Subdivides the whole painted copy once or twice before colouring. Faces multiply by 4 or 16 across the model. | Documented | [Docs](https://superhivemarket.com/products/texture-to-filament/docs) |
| L-A3 | Is its cleanup label-only? | Yes. Smoothing, 0 to 10 passes, to "remove speckles and jagged borders", and a minimum island percentage. The exact voting rule is not given. | Documented, rule not known | [Docs](https://superhivemarket.com/products/texture-to-filament/docs) |
| L-A4 | Colour limits? | 2 to 16 colours. One face, one colour. Palette from "My Filaments", hex codes in slot order. | Documented | [Docs](https://superhivemarket.com/products/texture-to-filament/docs), [FAQ](https://superhivemarket.com/products/texture-to-filament/faq) |
| L-A5 | What does it output? | Works on a copy of the object. Exports a painted 3MF (one paint code per triangle), an OBJ with one material per colour, and a filament list. Options to weld seams and fill holes. It does not output separate solids. | Documented | [Docs](https://superhivemarket.com/products/texture-to-filament/docs) |
| L-A6 | Can it be scripted or run headless? | No scripting or headless interface is documented. The code is GPL, so operator names can be read from the source after purchase. | Not known until the source is read (task T15) | [Docs](https://superhivemarket.com/products/texture-to-filament/docs), [FAQ](https://superhivemarket.com/products/texture-to-filament/faq) |
| L-A7 | Speed? | Live update "under a second" at about 100,000 faces, "a few seconds" at 300,000. | Documented | [Product page](https://superhivemarket.com/products/texture-to-filament) |
| L-A8 | Is there a public description of border-only refinement? | Yes. Mint's free browser tool cuts only the triangles a border passes through (into four, their neighbours into two), samples the texture at 4 points per triangle, compares colours in OKLab, and handles up to 500,000 triangles. | Documented | [Mint tool page](https://mint.gg/texture-to-filament-colors) |

## G. Generation: Meshy and Tripo

| Id | Question | Answer | Basis | Source |
|---|---|---|---|---|
| L-G1 | Does the Meshy API need separately bought credit? | No. "Your plan's monthly credits pay for API requests", the same pool as the web app. API, CLI and MCP need the Pro plan or above. This corrects the premise in the brief. | Documented | [API pricing](https://docs.meshy.ai/en/api/pricing), [Pricing](https://meshy.ai/pricing), [Help article](https://help.meshy.ai/en/articles/16815622) |
| L-G2 | What does the Meshy remote MCP server offer? | `https://mcp.meshy.ai/mcp`, sign-in by OAuth, no API key needed. Has upload, image-to-3D, retexture and download tools; the download tool returns a link. No print tools. | Documented | [Remote MCP](https://docs.meshy.ai/en/api/remote-mcp), [MCP page](https://meshy.ai/mcp) |
| L-G3 | Can Meshy be driven from a script and save files locally? | Yes, the Meshy CLI. `npm install -g meshy-cli`, `meshy auth login` with a device code in the browser, works over SSH, writes output files to a folder (`-o`), waits for jobs (`--wait`), has `--dry-run`, `--max-credits`, JSON output and exit codes. Includes print commands (multi-colour, analyse, repair). | Documented | [CLI docs](https://docs.meshy.ai/en/api/cli), [Repository](https://github.com/meshy-dev/meshy-cli) |
| L-G4 | Is anything in the Meshy tooling being retired? | Yes. The local MCP package `@meshy-ai/meshy-mcp-server` and API v1 stop working on 2027-03-15. Use the remote MCP server and CLI 1.0. | Documented | [Changelog](https://docs.meshy.ai/en/api/changelog) |
| L-G5 | What does Meshy generation cost in credits? | Image-to-3D: 20 for mesh only, 30 with a 2K to 4K texture, 35 with 8K. Ultra geometry +5. Retexture 10. Multi-Color Print 10. Repair 10. Analyse free. Pro plan: 1,000 credits a month. | Documented | [API pricing](https://docs.meshy.ai/en/api/pricing), [Pricing](https://meshy.ai/pricing) |
| L-G6 | Which image-to-3D settings matter here? | `texture_image_url` (an image that guides the texture: the route for the placeholder ID image), `texture_prompt`, `texture_resolution` 2k, 4k or 8k, `remove_lighting` (on by default, Meshy 6 texture model), `image_enhancement: false` to keep the exact look, `geometry_resolution`, `target_formats`. | Documented | [Image to 3D](https://docs.meshy.ai/en/api/image-to-3d) |
| L-G7 | Can Meshy decimate without being asked? | Yes. `should_remesh` reduces the mesh to `target_polycount`. It defaults to off for the Meshy 6 model and to on for other models. The docs say that for the highest-quality model it should be off. The adapter must always send it as off. | Documented | [Image to 3D](https://docs.meshy.ai/en/api/image-to-3d), [Changelog](https://docs.meshy.ai/en/api/changelog) |
| L-G8 | What is Meshy's Multi-Color Print? | Turns a textured model into a per-face painted 3MF. 1 to 16 colours, depth setting 3 to 6, realistic or cartoon style. It is a painted single mesh, so it serves as the "before" comparison, not as the solution. | Documented | [Multi-Color Print](https://docs.meshy.ai/en/api/v2/multi-color-print) |
| L-G9 | What does the Tripo Studio MCP server offer, and how is it paid? | `https://msapi.tripo3d.ai/mcp`, OAuth, personal accounts. Uses Studio subscription credits from the same pool as the web app. Free trial attempts and free retries do not apply through MCP. Results do not appear in the web asset library; they are fetched through the agent. Download links are short-lived. Sign-in lasts 30 days. Tools include image-to-model, segment, complete, texture and export. "Tool names and behavior can still change before launch." | Documented | [MCP guide](https://tripo3d.ai/product-doc/studio/mcp/mcp-guide), [Blog](https://tripo3d.ai/blog/tripo-studio-mcp) |
| L-G10 | Is the Tripo API the same thing as Tripo Studio? | No. The API is a separate pay-as-you-go developer product (1 credit = 0.01 USD; a textured image-to-3D model about 0.30 USD, segmentation about 0.40 USD). Studio credits cannot be used for it. It is the only route in this plan that would need paid API credit, and it is not needed. | Documented | [Studio and API](https://tripo3d.ai/help/api-plugins/tripo-studiotripo-api), [API pricing](https://developers.tripo3d.ai/en/pricing), [Billing](https://developers.tripo3d.ai/en/docs/billing) |
| L-G11 | What does Tripo Studio generation cost in credits? | Studio Pro: 20 USD a month, 3,000 credits. HD generation 15, texture 10, HD texture +10, Ultra mesh +15; an Ultra textured model is about 40. Segmentation is quoted as 5, 30 or 40 in different places. | Documented, segmentation figure inconsistent | [Pricing](https://tripo3d.ai/pricing), [Pricing and credits](https://tripo3d.ai/product-doc/studio/getting-started/pricing-credits) |
| L-G12 | Do the generators already give colour-separated parts? | Not confirmed. Tripo's segment tool takes a granularity setting only and splits by part, not by colour. Meshy lists a model with "natively separated parts"; whether parts follow colours is not stated. | Not known. A credit-spending test in task T04 answers it. | [MCP guide](https://tripo3d.ai/product-doc/studio/mcp/mcp-guide), [Image to 3D](https://docs.meshy.ai/en/api/image-to-3d) |
| L-G13 | Does a generator reproduce a flat placeholder image faithfully, including the unseen sides? | Not known. Needs an account and credits. | Not known. Task T04 spike. | none |

## B. Blender

| Id | Question | Answer | Basis | Source |
|---|---|---|---|---|
| L-B1 | Which Blender? | 5.2 LTS (5.2.5 at the time of writing). It is inside the add-on's supported range. Its bundled Python is 3.13. | Measured (`blender --version`, Python version printed by the probe build) | Blender 5.2.5 LTS binary |
| L-B2 | Can it run with no display and no user settings? | Yes. `blender -b --factory-startup -P script.py -- args`. `--python-exit-code` makes a script error a failed run. `BLENDER_USER_RESOURCES` moves all user files to a chosen folder. | Measured and documented in `blender --help` | Blender 5.2.5 LTS binary |
| L-B3 | Can an extension be installed from the command line? | Yes. `blender --command extension install-file -r user_default -e file.zip`. The module is then importable as `bl_ext.user_default.<id>`. | Documented | [Extension arguments](https://docs.blender.org/manual/en/latest/advanced/command_line/extension_arguments.html) |
| L-B4 | Can bpy put a seam on every colour border, unwrap, pack and author the texture, headless? | Yes. On the tiger: 3,877 border edges all marked and all island edges, 88 islands with 0 of mixed colour, no vertex moved by the unwrap, packing worked in background mode, 4096 px texture, labels read back 100% identical. 12 s. | Measured | [Probe A report](probes/reports/probe_a_report.json) |
| L-B5 | Is there a pip package of Blender for a quick test setup? | Not for Python 3.12 on the cloud machine used. The full Blender download was used. The main download site refused the cloud machine, so a university mirror was used and the checksum compared. | Measured | Note for the test setup in task T01 |

## S. Bambu Studio and the 3MF file

| Id | Question | Answer | Basis | Source |
|---|---|---|---|---|
| L-S1 | How is "one filament per part" stored? | One object made of components, plus `Metadata/model_settings.config` listing each part with an `extruder` value. Bambu Studio reads this file whoever wrote the 3MF. | Documented in source, measured | [bbs_3mf.cpp](https://github.com/bambulab/BambuStudio/blob/fda63da8/src/libslic3r/Format/bbs_3mf.cpp), [3MF anatomy notes](https://github.com/KeWang0622/creality-print-skill), [Slicer import notes](https://github.com/theatrus/toposaic), [Probe E report](probes/reports/probe_e_report.json) |
| L-S2 | When does Bambu Studio load the project settings in a 3MF? | Only when the file's Application field starts with `BambuStudio-` and the version is not newer than the program. Otherwise it loads geometry and colour data only. | Documented in source | [bbs_3mf.cpp](https://github.com/bambulab/BambuStudio/blob/fda63da8/src/libslic3r/Format/bbs_3mf.cpp) |
| L-S3 | What can silently reset a part's filament? | A part's filament number above the number of filaments in the project is reset to 1. Per-part filaments are kept only on objects with more than one part. | Documented in source | [bbs_3mf.cpp](https://github.com/bambulab/BambuStudio/blob/fda63da8/src/libslic3r/Format/bbs_3mf.cpp) |
| L-S4 | What happens where parts overlap? | Bambu Studio: parts later in the list win. OrcaSlicer: the reverse. Bambu Studio has an "order-independent overlap carving" option since 2.7.1. The plan's split has no overlaps, so none of this applies. | Documented | [Bambu wiki](https://wiki.bambulab.com/en/software/bambu-studio/object-list-order-explanation), [Issue 3517](https://github.com/bambulab/BambuStudio/issues/3517), [OrcaSlicer source](https://github.com/SoftFever/OrcaSlicer) |
| L-S5 | Can Bambu Studio be run without its window? | Yes. `--info`, `--slice 0`, `--export-3mf`, `--load-settings`, `--load-filaments`, `--arrange`. Latest release at the time of writing: 02.09.02.65. | Documented, measured | [Command line usage](https://github.com/bambulab/BambuStudio/wiki/Command-Line-Usage), [Printago notes](https://printago.io/slicer-cli/bambu) |
| L-S6 | Does the whole route work in the real slicer? | Yes, with one condition. Bambu Studio 2.9.2 loaded the plain 4-part 3MF and kept filaments 1 to 4 on the parts. Slicing that plain file failed ("grouping result does not cover filament 1"), because a file with no filament colours counts as one filament. After Bambu Studio converted the file to its own project format and four filament colours were set, it sliced 500 layers with all four filaments and 1,098 filament changes, with no presets on the command line. | Measured | [Probe E report](probes/reports/probe_e_report.json) |
| L-S7 | Do the stock presets work on the command line as shipped? | No. They are stored as inheritance chains and must be flattened first; unflattened, the slice ran with half-empty settings. The owner's own exported presets avoid this. | Measured | [Probe E script](probes/probe_e_bambu_cli.py) |

## M. Mesh processing

| Id | Question | Answer | Basis | Source |
|---|---|---|---|---|
| L-M1 | Which smoothing settings? | Taubin 1995: a shrinking pass and an inflating pass, lambda 0.6307, mu -0.6732, pass-band 0.1. | Documented | [Taubin 1995](https://dl.acm.org/doi/pdf/10.1145/218380.218473), [Smoothing theory notes](https://autotwin.github.io/automesh/theory/smoothing.html) |
| L-M2 | Does it hold volume, and does it drift sideways? | With movement limited to the normal: volume change +0.0055%, sideways movement 0.004 mm. Controls: plain Laplacian lost 0.19% of volume; without the normal limit, sideways movement was 0.037 mm. | Measured | [Probe C report](probes/reports/probe_c_report.json) |
| L-M3 | Can border and texture vertices be left exactly alone? | Yes. 1,580 border vertices and 14,715 protected vertices bit-identical; face count unchanged; noise 0.030 to 0.010 mm; texture relief 0.0810 to 0.0810 mm, against 0.0724 mm without the mask. | Measured, synthetic body | [Probe C report](probes/reports/probe_c_report.json) |
| L-M4 | Can texture be told from noise automatically? | On the synthetic body, yes: 98% found before the safety margin, 100% after. The margin between texture and non-texture was narrow (0.032 against 0.034 mm), so real models need calibration. | Measured, synthetic body | [Probe C report](probes/reports/probe_c_report.json) |
| L-M5 | Which label-only method gives the tightest border? | Border cut plus slide: tooth height 0.048 mean, 0.117 at the 95th percentile, 0.309 mm maximum, with 67,531 faces. Whole-mesh 16x refinement: 0.063, 0.209, 0.612 mm with 826,992 faces. No vertex moved in either. | Measured | [Probe B report](probes/reports/probe_b_report.json) |
| L-M6 | Does the border cut change the surface? | No. 25,824 original vertices bit-identical; 7,922 new vertices within 7e-15 mm of their host edges; area 19,465.983665 mm2 and volume 84,508.639822 mm3 identical before and after. | Measured | [Probe B report](probes/reports/probe_b_report.json) |
| L-M7 | Are generator meshes closed? | Not always. The tiger has 4 open edges and 3 non-manifold edges after welding. Bambu Studio reported the split file as not manifold for the same reason. | Measured | [Probe A report](probes/reports/probe_a_report.json), [Probe E report](probes/reports/probe_e_report.json) |
| L-M8 | Is an exact split by shared faces workable? | The construction is: outer surface identical, parts meet on identical triangles, volumes add up to 84,511.1 against 84,508.6 mm3 (the difference comes from the open edges). Depth is the problem: a single push along normals inverted 12,063 of 42,674 floor triangles; the stepped push inverted none but reached 0.8 mm on only 75% of coloured area. | Measured | [Probe D report](probes/reports/probe_d_report.json) |
| L-M9 | Which libraries are available for checks? | manifold3d 4 gives guaranteed-manifold booleans and rejects non-manifold input. pymeshlab's Taubin filter can be limited to a selection. Neither is used to reduce faces. | Documented | [manifold3d](https://pypi.org/project/manifold3d), [pymeshlab filters](https://pymeshlab.readthedocs.io) |
| L-M10 | How many regions does a real model have? | The 4-colour tiger: 87 regions, 123 touching pairs. With one unique colour per region, the closest pair of placeholders was 0.017 apart in sRGB. | Measured | [Probe A report](probes/reports/probe_a_report.json) |

## P. Printing

| Id | Question | Answer | Basis | Source |
|---|---|---|---|---|
| L-P1 | How deep must a colour be to hide what is under it? | Pale over dark needs about 0.8 to 1.0 mm, four to five layers at 0.2 mm. Inlays of 0.8 to 1.2 mm are typical. | Community | [Bambu forum, coloured layers](https://forum.bambulab.com/t/number-of-colored-layers/40644), [Bambu forum, show-through](https://forum.bambulab.com/t/preventing-black-filament-from-showing-through-white-walls/137099), [Guide](https://3dprintpad.com/guides/image-to-multicolor-3d-print-bambu-ams) |

## Not researched

- Aimia (Bambu MakerLab): the 2026-12-10 research found it has no segmentation engine of its own. Not re-checked, and not used in the plan.
- Prices paid, account tiers and balances: owner-only (O5, O13 in the plan).
