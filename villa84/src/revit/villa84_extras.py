#! python3
# -*- coding: utf-8 -*-
"""Villa 84 - add the furniture, the finishes and the site to the Revit model that villa84_build.py made.

Run it on the open model, after the build, on one of two hosts (the script detects which):
  pyRevit agent runtime (pyrevit agent run, or the MCP tool run_modify, engine cpython):
      inputs {"extras": "...villa84-revit-extras.json"} (optional); `result` is the report.
  Dynamo Python Script node (engine PythonNet3):  IN[0] the extras file; OUT is the report.
When no path is given, villa84-revit-extras.json is looked for next to the script and in the user's folders.

What it adds, from villa84-revit-extras.json:
  materials        "Villa84 - ..." with the colours of the renders
  wall finishes    the Villa84 wall types become plaster / block / plaster; the Villa84 floor types become concrete
  elements         furniture, plumbing fixtures, casework, floor finishes, roof finishes, parapets, glass guards, site walls,
                   paving, pool, pergola, utility pillars, parking bays, cars, trees: one DirectShape each, in its Revit category,
                   named, with the room in Comments. They move, copy, hide, schedule and take a material; their shape is fixed.
  ground           a native toposolid of the finished levels, with the buildings cut out; the surveyed one stays, hidden
                   everywhere but in the site plan
It is safe to run again: what a previous run added is removed first. The report lists what was made and every failure.
"""
import json
import os
import re
import sys
import traceback
import uuid

import clr
from System import Byte
from System.Collections.Generic import List

clr.AddReference("RevitAPI")
from Autodesk.Revit.DB import (BuiltInCategory, BuiltInParameter, Color, CompoundStructure, CompoundStructureLayer, CurveLoop, Dimension,
                               DirectShape, ElementId, FailureProcessingResult, FailureSeverity, FilteredElementCollector, FloorType,
                               GeometryCreationUtilities, GeometryObject, IFailuresPreprocessor, Level, Line, Material,
                               MaterialFunctionAssignment, PlanViewPlane, ShellLayerType, SolidOptions, TessellatedFace,
                               TessellatedShapeBuilder, TessellatedShapeBuilderFallback, TessellatedShapeBuilderTarget, Transaction,
                               TransactionGroup, View, ViewType, WallFunction, WallType, XYZ)


# ------------------------------------------------------------------ host: the pyRevit agent runtime or a Dynamo node
def _have(name):
    try:
        eval(name)
        return True
    except NameError:
        return False


if _have("IN"):
    HOST = "dynamo"
    clr.AddReference("RevitServices")
    from RevitServices.Persistence import DocumentManager
    from RevitServices.Transactions import TransactionManager
    doc = DocumentManager.Instance.CurrentDBDocument
    ARGS = {"extras": IN[0] if len(IN) > 0 else None}  # noqa: F821
    TransactionManager.Instance.ForceCloseTransaction()
elif _have("inputs") and _have("doc"):
    HOST = "agent"  # pyRevit agent runtime: doc and inputs are injected
    ARGS = dict(inputs or {})  # noqa: F821
elif _have("__revit__"):
    HOST = "pyrevit"
    try:
        ARGS = json.loads(__inputs__) if _have("__inputs__") else {}  # noqa: F821
    except Exception:
        ARGS = {}
    _uidoc = __revit__.ActiveUIDocument  # noqa: F821
    doc = _uidoc.Document if _uidoc is not None else None
else:
    raise RuntimeError("Run this script through the pyRevit agent runtime or in a Dynamo Python node, on the open Villa 84 model")
if doc is None:
    raise RuntimeError("Open the Villa 84 model first: this script adds to the model that villa84_build.py made")

FT = 1.0 / 0.3048
APP_ID = "Villa84-extras"
REPORT = {"created": {}, "notes": [], "errors": []}


def ft(m):
    return m * FT


def P(x, y, z=0.0):
    return XYZ(ft(x), ft(y), ft(z))


def count(what, n=1):
    REPORT["created"][what] = REPORT["created"].get(what, 0) + n


def note(msg):
    REPORT["notes"].append(msg)


def fail(where):
    msg = where + ": " + traceback.format_exc(limit=2).strip().splitlines()[-1]
    if len(REPORT["errors"]) < 60:
        REPORT["errors"].append(msg)
    else:
        REPORT["more_errors"] = REPORT.get("more_errors", 0) + 1


# ------------------------------------------------------------------ quiet transactions (warnings are removed, errors stay)
QUIET = None
_NS = "Villa84Extras_" + uuid.uuid4().hex[:12]  # PythonNet3 cannot define the same .NET type name twice in one session
try:
    class _Quiet(IFailuresPreprocessor):
        __namespace__ = _NS

        def PreprocessFailures(self, accessor):
            resolved = False
            for f in list(accessor.GetFailureMessages()):
                sev = f.GetSeverity()
                if sev == FailureSeverity.Warning:
                    accessor.DeleteWarning(f)
                elif sev == FailureSeverity.Error and f.HasResolutions():
                    try:
                        accessor.ResolveFailure(f)
                        resolved = True
                    except Exception:
                        pass
            return FailureProcessingResult.ProceedWithCommit if resolved else FailureProcessingResult.Continue

    QUIET = _Quiet
except Exception:
    note("warnings will be shown by Revit (the failure handler could not be created)")


def transaction(name, fn):
    t = Transaction(doc, "Villa84: " + name)
    t.Start()
    if QUIET is not None:
        try:
            opts = t.GetFailureHandlingOptions()
            opts.SetFailuresPreprocessor(QUIET())
            t.SetFailureHandlingOptions(opts)
        except Exception:
            pass
    try:
        out = fn()
        t.Commit()
        return out
    except Exception:
        fail(name)
        try:
            t.RollBack()
        except Exception:
            pass
        return None


def param(el, bip, value):
    try:
        p = el.get_Parameter(bip)
        if p is not None and not p.IsReadOnly:
            p.Set(value)
            return True
    except Exception:
        pass
    return False


# ------------------------------------------------------------------ the extras file
DATA_NAME = "villa84-revit-extras.json"
DATA_RE = re.compile(r"^villa84-revit-extras( ?\(\d+\))?\.json$", re.I)  # also "villa84-revit-extras (1).json" from a browser download
SKIP_DIRS = {"appdata", "node_modules", "$recycle.bin", "windows", "program files", "program files (x86)", "programdata", "system volume information"}


def is_data(path):
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
        return isinstance(d, dict) and "elements" in d and "materials" in d
    except Exception:
        return False


def script_folder():
    try:
        return os.path.dirname(os.path.abspath(__file__))
    except NameError:
        return None


def matches_in(folder):
    try:
        return [os.path.join(folder, n) for n in os.listdir(folder) if DATA_RE.match(n)]
    except Exception:
        return []


def walk_for_data(root, depth, budget):
    found, queue = [], [(root, 0)]
    while queue and budget[0] > 0:
        folder, d = queue.pop(0)
        budget[0] -= 1
        try:
            names = os.listdir(folder)
        except Exception:
            continue
        for n in names:
            full = os.path.join(folder, n)
            if DATA_RE.match(n):
                found.append(full)
            elif d < depth and not n.startswith(".") and n.lower() not in SKIP_DIRS and os.path.isdir(full):
                queue.append((full, d + 1))
    return found


def find_data(given):
    if given and os.path.isfile(str(given)) and is_data(str(given)):
        return str(given)
    near = []
    model_folder = os.path.dirname(str(doc.PathName)) if getattr(doc, "PathName", None) else None
    for f in [str(given) if given else None, script_folder(), model_folder, os.environ.get("VILLA84_DIR")] + [p for p in sys.path if p and os.path.isdir(p)]:
        if not f:
            continue
        for g in (f, os.path.dirname(f), os.path.join(f, "03-revit")):
            if os.path.isdir(g):
                near += matches_in(g)
    near = [p for p in near if is_data(p)]
    if near:
        return max(near, key=os.path.getmtime)
    budget, found = [40000], []
    for r in ("C:\\villa84", os.path.expanduser("~")):
        if os.path.isdir(r):
            found += walk_for_data(r, 7, budget)
    found = [p for p in found if is_data(p)]
    if found:
        return max(found, key=os.path.getmtime)
    raise IOError("Extras file not found (" + (str(given) if given else "empty") + "). Put " + DATA_NAME
                  + " in C:\\villa84\\03-revit. לא נמצא קובץ ההשלמות: שמים אותו בתיקייה C:\\villa84\\03-revit")


data_path = find_data(ARGS.get("extras") or ARGS.get("data"))
X = json.load(open(str(data_path), encoding="utf-8"))
INVALID = ElementId.InvalidElementId
MAT = {}


# ------------------------------------------------------------------ 0. is this the Villa 84 model?
def check_model():
    walls = [w for w in FilteredElementCollector(doc).OfClass(WallType) if w.Name.startswith("Villa84")]
    if not walls:
        note("no Villa84 wall types in this model: run villa84_build.py first, or the walls keep the template's finish")
    return len(walls)


# ------------------------------------------------------------------ 1. remove what an earlier run added
def is_our_ground(t):
    """A toposolid this script made: marked in Comments, or of the Villa84 ground type."""
    try:
        p = t.get_Parameter(BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS)
        if p is not None and (p.AsString() or "") == APP_ID:
            return True
    except Exception:
        pass
    try:
        return doc.GetElement(t.GetTypeId()).Name == X["ground"]["name"]
    except Exception:
        return False


def remove_old():
    old = List[ElementId]()
    for ds in FilteredElementCollector(doc).OfClass(DirectShape):
        try:
            if ds.ApplicationId == APP_ID:
                old.Add(ds.Id)
        except Exception:
            pass
    try:
        from Autodesk.Revit.DB import Toposolid
        for t in FilteredElementCollector(doc).OfClass(Toposolid):
            if is_our_ground(t):
                old.Add(t.Id)
    except Exception:
        pass
    if old.Count:
        doc.Delete(old)
        count("removed from an earlier run", old.Count)


# ------------------------------------------------------------------ 2. materials
def make_materials():
    have = {m.Name: m for m in FilteredElementCollector(doc).OfClass(Material)}
    for key, spec in X["materials"].items():
        try:
            m = have.get(spec["name"])
            if m is None:
                m = doc.GetElement(Material.Create(doc, spec["name"]))
                count("materials")
            r, g, b = spec["rgb"]
            m.Color = Color(Byte(r), Byte(g), Byte(b))
            m.Transparency = int(spec.get("transparency", 0))
            try:
                m.UseRenderAppearanceForShading = False
            except Exception:
                pass
            MAT[key] = m.Id
        except Exception:
            fail("material " + key)


def mat_id(key):
    return MAT.get(key, INVALID)


# ------------------------------------------------------------------ 3. finishes of the native wall and floor types
def layered(width, layers):
    """Finish / core / finish, outside to inside; the core takes what the finishes leave."""
    fixed = sum(t for t, _, _ in layers if t is not None)
    core = width - ft(fixed)
    if core < ft(0.04):
        return None
    rows = List[CompoundStructureLayer]()
    for t, key, fn in layers:
        rows.Add(CompoundStructureLayer(core if t is None else ft(t), getattr(MaterialFunctionAssignment, fn), mat_id(key)))
    cs = CompoundStructure.CreateSimpleCompoundStructure(rows)
    cs.SetNumberOfShellLayers(ShellLayerType.Exterior, 1)
    cs.SetNumberOfShellLayers(ShellLayerType.Interior, 1)
    return cs


def villa_wall_types():
    out = []
    for wt in FilteredElementCollector(doc).OfClass(WallType):
        if not wt.Name.startswith("Villa84"):
            continue
        ext = "חוץ" in wt.Name
        try:
            ext = ext or wt.Function == WallFunction.Exterior
        except Exception:
            pass
        out.append((wt, X["wall_finish"]["exterior"] if ext else X["wall_finish"]["interior"]))
    return out


def layer_walls():
    """Plaster / block / plaster. True when every Villa84 wall type took the layers."""
    ok = True
    for wt, layers in villa_wall_types():
        try:
            wt.SetCompoundStructure(layered(wt.Width, layers))
            count("wall types with plaster layers")
        except Exception:
            fail("plaster layers on wall type " + wt.Name)
            ok = False
    return ok


def colour_walls():
    """The one layer of each wall type in the plaster colour: the walls look right, the section shows no layers."""
    for wt, layers in villa_wall_types():
        try:
            cs = wt.GetCompoundStructure()
            cs.SetMaterialId(0, mat_id(layers[0][1]))
            wt.SetCompoundStructure(cs)
            count("wall types in plaster colour")
        except Exception:
            fail("colour of wall type " + wt.Name)


def dimension_count():
    return FilteredElementCollector(doc).OfClass(Dimension).GetElementCount()


def finish_walls():
    """Layers change the faces of the walls. If a dimension bound to a wall is lost on the way, the layers are undone."""
    before = dimension_count()
    group = TransactionGroup(doc, "Villa84: wall finishes")
    group.Start()
    try:
        ok = transaction("plaster layers", layer_walls)
        after = dimension_count()
        if ok and after >= before:
            group.Assimilate()
            return
        group.RollBack()
        REPORT["created"].pop("wall types with plaster layers", None)
        note("plaster layers were undone (%s); the walls get the plaster colour only"
             % ("%d dimensions would be lost" % (before - after) if ok else "Revit refused them"))
    except Exception:
        fail("wall finishes")
        try:
            group.RollBack()
        except Exception:
            pass
    transaction("wall colour", colour_walls)


def finish_floors():
    for ft_ in FilteredElementCollector(doc).OfClass(FloorType):
        if not ft_.Name.startswith("Villa84"):
            continue
        try:
            cs = ft_.GetCompoundStructure()
            cs.SetMaterialId(0, mat_id(X["wall_finish"]["floors"]))
            ft_.SetCompoundStructure(cs)
            count("floor types in concrete")
        except Exception:
            fail("material of floor type " + ft_.Name)


# ------------------------------------------------------------------ 4. solids and DirectShapes
CAT_OK = {}
KIND_HE = {"OST_Furniture": "furniture", "OST_Casework": "casework (kitchens, wardrobes, shelves)", "OST_PlumbingFixtures": "plumbing fixtures",
           "OST_SpecialityEquipment": "equipment (gym, laundry, sauna)", "OST_MechanicalEquipment": "water tanks", "OST_Floors": "floor finishes",
           "OST_Roofs": "roof finishes", "OST_Walls": "site walls and parapets", "OST_GenericModel": "guards, pergola, pillars, planters",
           "OST_Site": "paving, pool and yards", "OST_StructuralFoundation": "foundations", "OST_Parking": "parking bays and markings",
           "OST_Entourage": "cars", "OST_Planting": "trees, hedges and plants"}


def category(name):
    """The id of a category DirectShape accepts; Generic Models when it does not accept the one asked for."""
    if name not in CAT_OK:
        cid = None
        try:
            c = ElementId(getattr(BuiltInCategory, name))
            if DirectShape.IsValidCategoryId(c, doc):
                cid = c
        except Exception:
            pass
        if cid is None:
            note("category " + name + " is not open to DirectShape: Generic Models is used")
            cid = ElementId(BuiltInCategory.OST_GenericModel)
        CAT_OK[name] = cid
    return CAT_OK[name]


def loop(pts, z):
    lp = CurveLoop()
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        lp.Append(Line.CreateBound(P(a[0], a[1], z), P(b[0], b[1], z)))
    return lp


def solid(s):
    loops = List[CurveLoop]()
    loops.Add(loop(s["pts"], s["z0"]))
    for h in s.get("holes") or []:
        loops.Add(loop(h, s["z0"]))
    return GeometryCreationUtilities.CreateExtrusionGeometry(loops, XYZ.BasisZ, ft(s["z1"] - s["z0"]), SolidOptions(mat_id(s["mat"]), INVALID))


def shape(e, geometry):
    ds = DirectShape.CreateElement(doc, category(e["cat"]))
    ds.ApplicationId = APP_ID
    ds.ApplicationDataId = e["id"]
    ds.SetShape(geometry)
    try:
        ds.SetName(e["name"])
    except Exception:
        pass
    param(ds, BuiltInParameter.ALL_MODEL_MARK, e["id"])
    param(ds, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS, (e["name"] + " | " + e["room"]) if e.get("room") else e["name"])
    return ds


def make_elements(chunk):
    for e in chunk:
        try:
            geo = List[GeometryObject]()
            for s in e["solids"]:
                try:
                    geo.Add(solid(s))
                except Exception:
                    fail("a solid of " + e["id"] + " " + e["name"])
            if geo.Count == 0:
                continue
            shape(e, geo)
            count(KIND_HE.get(e["cat"], e["cat"]))
            count("elements")
        except Exception:
            fail("element " + e["id"] + " " + e["name"])


def make_meshes():
    for m in X.get("meshes", []):
        try:
            b = TessellatedShapeBuilder()
            b.OpenConnectedFaceSet(False)
            v = m["verts"]
            mid = mat_id(m["mat"])
            for t in m["tris"]:
                face = List[XYZ]()
                for i in t:
                    face.Add(P(v[i][0], v[i][1], v[i][2]))
                b.AddFace(TessellatedFace(face, mid))
            b.CloseConnectedFaceSet()
            b.Target = TessellatedShapeBuilderTarget.Mesh
            b.Fallback = TessellatedShapeBuilderFallback.Salvage
            b.Build()
            shape(dict(id=m["id"], name=m["name"], cat=m["cat"], room=""), b.GetBuildResult().GetGeometricalObjects())
            count("sloped surfaces")
        except Exception:
            fail("surface " + m["name"])


# ------------------------------------------------------------------ 5. the finished ground
NEW_GROUND = []


def ground_level():
    levels = list(FilteredElementCollector(doc).OfClass(Level))
    return min(levels, key=lambda lv: abs(lv.Elevation)) if levels else None


def make_ground():
    G = X.get("ground")
    if not G:
        return
    from Autodesk.Revit.DB import Toposolid, ToposolidType
    lv = ground_level()
    base = next(iter(FilteredElementCollector(doc).OfClass(ToposolidType)), None)
    tt = base
    try:
        tt = next((t for t in FilteredElementCollector(doc).OfClass(ToposolidType) if t.Name == G["name"]), None) or base.Duplicate(G["name"])
        cs = tt.GetCompoundStructure()
        cs.SetMaterialId(0, mat_id(G["material"]))
        tt.SetCompoundStructure(cs)
    except Exception:
        fail("ground type (the template's toposolid type is used)")
        tt = tt or base
    pts = List[XYZ]()
    for x, y, z in G["points"]:
        pts.Add(P(x, y, z))
    topo = None
    try:
        loops = List[CurveLoop]()
        loops.Add(loop(G["boundary"], 0.0))
        for h in G["holes"]:
            loops.Add(loop(h, 0.0))
        topo = Toposolid.Create(doc, loops, pts, tt.Id, lv.Id)
        count("finished ground (toposolid with the buildings cut out)")
    except Exception:
        fail("finished ground with the buildings cut out (made without the cut)")
        topo = Toposolid.Create(doc, pts, tt.Id, lv.Id)
        count("finished ground (toposolid)")
    param(topo, BuiltInParameter.ALL_MODEL_INSTANCE_COMMENTS, APP_ID)
    NEW_GROUND.append(topo.Id)


def is_site_plan(v):
    return ("מגרש" in v.Name) or (v.Name.lower() == "site")


def ground_views():
    """The finished ground takes the place of the surveyed one, which stays in the model, hidden (the light bulb reveals it).
    Floor plans show no ground at all; the site plan looks down from above the roof."""
    from Autodesk.Revit.DB import Toposolid
    new = set(i.Value for i in NEW_GROUND)
    old = [t for t in FilteredElementCollector(doc).OfClass(Toposolid) if t.Id.Value not in new]
    g = ground_level()
    for v in FilteredElementCollector(doc).OfClass(View):
        try:
            if v.IsTemplate or v.ViewType not in (ViewType.ThreeD, ViewType.Section, ViewType.Elevation, ViewType.FloorPlan):
                continue
            if new and old:
                ids = List[ElementId]()
                for t in old:
                    if t.CanBeHidden(v):
                        ids.Add(t.Id)
                if ids.Count:
                    v.HideElements(ids)
                    count("views where the surveyed ground is hidden")
            if v.ViewType != ViewType.FloorPlan:
                continue
            if is_site_plan(v):
                rng = v.GetViewRange()
                for plane, off in ((PlanViewPlane.TopClipPlane, 40.0), (PlanViewPlane.BottomClipPlane, -15.0), (PlanViewPlane.ViewDepthPlane, -15.0)):
                    rng.SetLevelId(plane, g.Id)
                    rng.SetOffset(plane, ft(off))
                rng.SetOffset(PlanViewPlane.CutPlane, ft(30.0) - (v.GenLevel.Elevation - g.Elevation))
                v.SetViewRange(rng)
                count("site plans seen from above")
            else:
                for cat in (BuiltInCategory.OST_Toposolid, BuiltInCategory.OST_Topography):
                    cid = ElementId(cat)
                    if v.CanCategoryBeHidden(cid):
                        v.SetCategoryHidden(cid, True)
                count("floor plans without the ground")
        except Exception:
            fail("ground in view " + v.Name)


# ------------------------------------------------------------------ run
check_model()
transaction("remove earlier extras", remove_old)
transaction("materials", make_materials)
finish_walls()
transaction("floor finishes", finish_floors)
ELEMENTS = X["elements"]
for i in range(0, len(ELEMENTS), 40):
    transaction("elements %d-%d" % (i + 1, min(i + 40, len(ELEMENTS))), lambda part=ELEMENTS[i:i + 40]: make_elements(part))
transaction("sloped surfaces", make_meshes)
transaction("finished ground", make_ground)
transaction("ground in the views", ground_views)

lines = ["Villa 84 - extras added from %s (host: %s)" % (data_path, HOST)]
lines += ["%-52s %d" % (k, v) for k, v in sorted(REPORT["created"].items())]
lines += ["note: " + n for n in REPORT["notes"]]
lines += ["failed: " + e for e in REPORT["errors"]]
if REPORT.get("more_errors"):
    lines.append("failed: and %d more" % REPORT["more_errors"])
if not REPORT["errors"]:
    lines.append("no failures")
try:
    with open(os.path.join(os.path.dirname(str(data_path)), "villa84-extras-report.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
except Exception:
    pass
result = {"host": HOST, "extras_file": str(data_path), "created": REPORT["created"], "notes": REPORT["notes"], "errors": REPORT["errors"],
          "report": "\n".join(lines)}
OUT = lines
