"""Feasibility probe E (research evidence, NOT the build).

Question: does the real Bambu Studio accept the multi-part 3MF from probe D, keep one filament per part,
and slice it with several filaments, with no person touching the slicer?

Method: run the Bambu Studio command line (Linux AppImage, unpacked) three ways and read what it wrote.
  1. --info on the plain 3MF                        -> does it load, what does Bambu Studio see?
  2. slice the plain 3MF with 4 filaments loaded    -> expected to FAIL: no filament colours in the file
  3. have Bambu Studio itself save the plain 3MF as a Bambu project (no slicing), set the four
     filament colours in that project's settings, and slice it with nothing else on the command
     line                                            -> expected to slice with 4 filaments

The stock presets shipped with Bambu Studio are stored as inheritance chains; the command line wants
them flattened, so this script flattens them first.

Run: python3 probe_e_bambu_cli.py <unpacked AppImage dir> out_d/tiger_split.3mf out_e
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from xml.etree import ElementTree

APP, SRC, OUT = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
os.makedirs(OUT, exist_ok=True)
BIN = os.path.join(APP, "AppRun")
PROFILES = os.path.join(APP, "resources", "profiles", "BBL")
MACHINE, PROCESS, FILAMENT = "Bambu Lab X1 Carbon 0.4 nozzle", "0.20mm Standard @BBL X1C", "Bambu PLA Basic @BBL X1C"
COLOURS = ["#F2F2F2", "#101010", "#F08A1C", "#C8102E"]  # stand-in final colours for the four parts
report = {}


def run(args, cwd=None):
    p = subprocess.run(["xvfb-run", "-a", BIN] + args, capture_output=True, text=True, cwd=cwd, timeout=900)
    return p.returncode, p.stdout + p.stderr


# ---------------------------------------------------------------- flatten the stock presets
index = {}
for sub in ("machine", "process", "filament"):
    for f in glob.glob(os.path.join(PROFILES, sub, "**", "*.json"), recursive=True):
        try:
            d = json.load(open(f))
        except Exception:
            continue
        if "name" in d:
            index[(sub, d["name"])] = d


def flatten(sub, name):
    d = index[(sub, name)]
    out = {}
    if d.get("inherits"):
        out.update(flatten(sub, d["inherits"]))
    for inc in d.get("include", []):
        if (sub, inc) in index:
            out.update(flatten(sub, inc))
    out.update(d)
    out["inherits"] = ""
    return out


presets = {}
for sub, name in (("machine", MACHINE), ("process", PROCESS), ("filament", FILAMENT)):
    d = flatten(sub, name)
    d["from"] = "system"
    presets[sub] = os.path.join(OUT, sub + ".json")
    json.dump(d, open(presets[sub], "w"), indent=1)
SETTINGS = ["--load-settings", presets["machine"] + ";" + presets["process"],
            "--load-filaments", ";".join([presets["filament"]] * len(COLOURS))]

# ---------------------------------------------------------------- 1. what Bambu Studio sees
code, text = run(["--info", SRC])
info = dict(re.findall(r"^(\w+) = +(\S+)$", text, flags=re.M))
report["1_info"] = {"exit_code": code, **info}


def slice_file(src, tag):
    out = os.path.join(OUT, tag)
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    code, text = run(["--debug", "2"] + SETTINGS + ["--arrange", "1", "--ensure-on-bed", "--slice", "0",
                                                     "--outputdir", out, "--export-3mf", "sliced.3mf", src])
    res = {"exit_code": code}
    rj = os.path.join(out, "result.json")
    if os.path.exists(rj):
        r = json.load(open(rj))
        res["bambu_studio_result"] = {"return_code": r.get("return_code"), "error_string": r.get("error_string")}
    errors = [ln.split("] ", 2)[-1] for ln in text.splitlines()
              if "grouping result" in ln or "Nothing to be sliced" in ln or "run found error" in ln]
    if errors:
        res["messages"] = errors
    sliced = os.path.join(out, "sliced.3mf")
    if os.path.exists(sliced):
        with zipfile.ZipFile(sliced) as z:
            ms = ElementTree.fromstring(z.read("Metadata/model_settings.config"))
            res["parts_after_bambu_studio_saved_the_file"] = {
                p.find("metadata[@key='name']").get("value"): int(p.find("metadata[@key='extruder']").get("value"))
                for p in ms.iter("part")}
            si = ElementTree.fromstring(z.read("Metadata/slice_info.config"))
            res["filaments_used"] = [{"id": int(f.get("id")), "colour": f.get("color"), "metres": float(f.get("used_m"))}
                                     for f in si.iter("filament")]
            res["layer_ranges_by_filament_set"] = {e.get("filament_list"): e.get("layer_ranges")
                                                   for e in si.iter("layer_filament_list")}
            gcode = z.read("Metadata/plate_1.gcode").decode("utf-8", "replace")
        res["layers"] = int(re.search(r"total layer number: (\d+)", gcode).group(1))
        res["filament_change_commands_in_gcode"] = len(re.findall(r"^M620 S\d+A", gcode, flags=re.M))
    return res


# ---------------------------------------------------------------- 2. plain 3MF
report["2_slice_plain_3mf"] = slice_file(SRC, "slice_plain")

# ---------------------------------------------------------------- 3. let Bambu Studio write its own project file, then set the colours
conv = os.path.join(OUT, "convert")
shutil.rmtree(conv, ignore_errors=True)
os.makedirs(conv)
code, text = run(["--debug", "2"] + SETTINGS + ["--arrange", "1", "--ensure-on-bed", "--outputdir", conv,
                                                 "--export-3mf", "native.3mf", SRC])
native = os.path.join(conv, "native.3mf")
project = os.path.join(OUT, "tiger_split_project.3mf")
with zipfile.ZipFile(native) as zin, zipfile.ZipFile(project, "w", zipfile.ZIP_DEFLATED) as zout:
    names = zin.namelist()
    app = re.search(rb'<metadata name="Application">([^<]*)</metadata>', zin.read("3D/3dmodel.model")).group(1).decode()
    for item in zin.infolist():
        data = zin.read(item.filename)
        if item.filename == "Metadata/project_settings.config":
            settings = json.loads(data)
            keys = len(settings)
            settings["filament_colour"] = COLOURS
            data = json.dumps(settings, indent=4).encode()
        zout.writestr(item, data)
report["3a_bambu_studio_converts_plain_3mf_to_its_own_project"] = {
    "exit_code": code, "application_stamp": app, "files_in_package": names, "project_setting_keys": keys,
    "filament_colours_set_by_probe": COLOURS}


def slice_project(src, tag):
    global SETTINGS
    keep, SETTINGS = SETTINGS, []  # no presets on the command line: the file must carry everything
    try:
        return slice_file(src, tag)
    finally:
        SETTINGS = keep


report["3b_slice_project_3mf_with_no_presets_on_the_command_line"] = slice_project(project, "slice_project")

with open(os.path.join(OUT, "probe_e_report.json"), "w") as fh:
    json.dump(report, fh, indent=2)
print(json.dumps(report, indent=2))
