"""Run villa84_extras.py against a small fake of the Revit API, on a fake model as villa84_build.py leaves it.

  python mock_extras.py villa84_extras.py villa84-revit-extras.json [--api members.json] [--host agent|dynamo]
                        [--refuse-layers] [--lose-dimensions] [--refuse-holes] [--again]
The fake checks what Revit checks about the geometry: closed loops, no short edges, a real extrusion height, colours as bytes.
  --refuse-layers     SetCompoundStructure refuses a layered wall structure
  --lose-dimensions   the layered structure costs a dimension, so the script must undo it
  --refuse-holes      Toposolid.Create refuses a profile with holes
  --again             run the script twice on the same model: the second run must replace the first
"""
import json
import sys
import types

import mock_revit as MR

TOL = 0.00256  # Revit's short-curve tolerance, feet
FLAGS = set(a for a in sys.argv if a.startswith("--"))


def install():
    MR.install(False)
    db = sys.modules["Autodesk.Revit.DB"]
    MR.EId.Value = property(lambda s: s.v)
    call, Element, REG = MR.call, MR.Element, MR.REG

    def byte(v):
        if not isinstance(v, int) or not 0 <= v <= 255:
            raise TypeError("Byte out of range: %r" % (v,))
        return ("byte", v)
    sysmod = sys.modules.get("System") or types.ModuleType("System")
    sysmod.Byte = byte
    sys.modules["System"] = sysmod

    def color(r, g, b):
        for c in (r, g, b):
            if not (isinstance(c, tuple) and c[0] == "byte"):
                raise TypeError("No method matches given arguments for Color..ctor")
        return ("color", r, g, b)
    db.Color = color
    db.Material = MR.cls_factory("Material", lambda doc, name: Element("Material", Name=name).Id)
    db.Dimension = MR.cls_factory("Dimension")
    db.DirectShape = MR.cls_factory("DirectShape")
    db.Level = MR.cls_factory("Level")
    db.View = MR.cls_factory("View")
    db.WallType = MR.cls_factory("WallType")
    db.FloorType = MR.cls_factory("FloorType")
    db.ToposolidType = MR.cls_factory("ToposolidType")
    db.GeometryObject = object
    for e in ("ViewType", "PlanViewPlane", "TessellatedShapeBuilderTarget", "TessellatedShapeBuilderFallback", "ShellLayerType",
              "MaterialFunctionAssignment", "WallFunction", "BuiltInCategory", "BuiltInParameter", "FailureSeverity", "FailureProcessingResult"):
        setattr(db, e, MR.EnumNS(e))

    class Structure:
        def __init__(self, layers):
            self.layers, self.EndCap = layers, "EndCapCondition.Exterior"

        def SetNumberOfShellLayers(self, side, n):
            call("CompoundStructure.SetNumberOfShellLayers")

        def SetMaterialId(self, i, mid):
            if not 0 <= i < self.layers:
                raise IndexError("layer index")
            call("CompoundStructure.SetMaterialId")

    def layer(width, fn, mid):
        if width <= 0:
            raise ValueError("layer width")
        return ("layer", width, fn, mid)
    db.CompoundStructureLayer = layer
    db.CompoundStructure = types.SimpleNamespace(
        CreateSimpleCompoundStructure=lambda rows: Structure(len(rows)),
        CreateSingleLayerCompoundStructure=lambda *a: Structure(1))

    def get_cs(self):
        return Structure(getattr(self, "_layers", 1))

    def set_cs(self, cs):
        if cs is None:
            raise ValueError("null structure")
        if self._cls == "WallType" and cs.layers > 1:
            if "--refuse-layers" in FLAGS:
                raise ValueError("The structure is not valid for this element type.")
            if "--lose-dimensions" in FLAGS:
                dims = [e for e in REG if e._cls == "Dimension" and not getattr(e, "_hidden", False)]
                if dims:
                    dims[0]._hidden = True
        self._layers = cs.layers
        call(self._cls + ".SetCompoundStructure")
    Element.GetCompoundStructure, Element.SetCompoundStructure = get_cs, set_cs
    Element.CanBeHidden = lambda self, v: True
    Element.HideElements = lambda self, ids: call("View.HideElements")
    Element.SetName = lambda self, n: setattr(self, "Name", n)

    class StoredParam:  # a parameter that remembers its value, so a second run can recognise what the first one marked
        IsReadOnly = False

        def __init__(self, el, key):
            self.el, self.key = el, "_p_" + str(key)

        def Set(self, v):
            setattr(self.el, self.key, v)
            call("Parameter.Set")
            return True

        def AsString(self):
            return getattr(self.el, self.key, None)
    Element.get_Parameter = lambda self, bip: StoredParam(self, bip)

    def type_id(self):
        t = getattr(self, "_type", None)
        return t.Id if t is not None else MR.EId()
    Element.GetTypeId = type_id
    Element.GetElementCount = None

    def shape_set(self, geo):
        if not len(geo):
            raise ValueError("empty shape")
        self._shape = list(geo)
        call("DirectShape.SetShape")
    Element.SetShape = shape_set
    db.DirectShape.CreateElement = staticmethod(lambda doc, cid: (call("DirectShape.CreateElement"), Element("DirectShape", ApplicationId="", ApplicationDataId="", Category_=cid))[1])
    db.DirectShape.IsValidCategoryId = staticmethod(lambda cid, doc: "OST_Entourage" not in str(cid.v))

    class SolidOptions:
        def __init__(self, mid, gid):
            self.mid = mid
    db.SolidOptions = SolidOptions

    def extrude(loops, direction, dist, opts=None):
        if dist < TOL:
            raise ValueError("extrusion distance too small: %g ft" % dist)
        if not len(loops):
            raise ValueError("no profile")
        for lp in loops:
            if len(lp) < 3:
                raise ValueError("loop with %d curves" % len(lp))
            for i, (_, a, b) in enumerate(lp):
                nxt = lp[(i + 1) % len(lp)][1]
                if abs(b.X - nxt.X) + abs(b.Y - nxt.Y) + abs(b.Z - nxt.Z) > 1e-9:
                    raise ValueError("loop is not closed")
                if ((a.X - b.X) ** 2 + (a.Y - b.Y) ** 2) ** 0.5 < TOL:
                    raise ValueError("curve shorter than the tolerance")
            area = sum(a.X * b.Y - b.X * a.Y for _, a, b in lp) / 2.0
            if abs(area) < 1e-6:
                raise ValueError("degenerate loop")
        call("CreateExtrusionGeometry")
        return ("solid", len(loops))
    db.GeometryCreationUtilities = types.SimpleNamespace(CreateExtrusionGeometry=extrude)

    class Builder:
        def __init__(self):
            self.faces, self.open, self.Target, self.Fallback = 0, False, None, None

        def OpenConnectedFaceSet(self, solid):
            self.open = True

        def AddFace(self, f):
            if not self.open:
                raise ValueError("no open face set")
            self.faces += 1

        def CloseConnectedFaceSet(self):
            self.open = False

        def Build(self):
            if not self.faces or self.Target is None:
                raise ValueError("nothing to build")
            call("TessellatedShapeBuilder.Build")

        def GetBuildResult(self):
            return types.SimpleNamespace(GetGeometricalObjects=lambda: MR.ListOf([("mesh", self.faces)]))
    db.TessellatedShapeBuilder = Builder

    def face(pts, mid):
        if len(pts) != 3:
            raise ValueError("face needs 3 points")
        a, b, c = pts
        if abs((b.X - a.X) * (c.Y - a.Y) - (b.Y - a.Y) * (c.X - a.X)) < 1e-9 and abs(a.Z - b.Z) + abs(a.Z - c.Z) < 1e-9:
            raise ValueError("degenerate face")
        return ("face",)
    db.TessellatedFace = face

    class TransactionGroup:
        def __init__(self, doc, name=""):
            self._snap = None

        def Start(self):
            self._snap = [(e, getattr(e, "_hidden", False), getattr(e, "_layers", 1)) for e in REG]
            self._n = len(REG)

        def Assimilate(self):
            call("TransactionGroup.Assimilate")

        def RollBack(self):
            del REG[self._n:]
            for e, hidden, layers in self._snap:
                e._hidden, e._layers = hidden, layers
            call("TransactionGroup.RollBack")
    db.TransactionGroup = TransactionGroup

    def topo_create(doc, *a):
        if len(a) == 4:  # profiles, points, type, level
            if "--refuse-holes" in FLAGS:
                raise ValueError("The profile is not valid.")
            call("Toposolid.Create(profile)")
        else:
            call("Toposolid.Create(points)")
        tid = a[-2]
        return Element("Toposolid", _type=next((e for e in REG if e.Id.Equals(tid)), None))
    db.Toposolid = MR.cls_factory("Toposolid", topo_create)
    MR.Collector.GetElementCount = lambda self: len(self._items)

    def delete(self, ids):
        gone = set(i.v for i in ids)
        REG[:] = [e for e in REG if e.Id.v not in gone]
        call("doc.Delete")
    MR.Doc.Delete = delete
    MR.Doc.PathName = ""


def model():
    """What villa84_build.py leaves: Villa84 wall and floor types, levels, plans, sections, a 3D view, dimensions, the surveyed ground."""
    E = MR.Element
    E("WallType", Name="Villa84 - חוץ 30", Width=0.30 / 0.3048, Function="WallFunction.Exterior")
    E("WallType", Name="Villa84 - פנים 15", Width=0.15 / 0.3048, Function="WallFunction.Interior")
    E("WallType", Name="Generic - 200mm", Width=0.2 / 0.3048, Function="WallFunction.Interior")
    for t in (25, 30, 35):
        E("FloorType", Name="Villa84 - תקרה %d" % t)
    E("ToposolidType", Name="Toposolid 1")
    E("Toposolid", Name="survey")
    lv = {}
    for name, z in (("קומת מרתף −3.50", -3.5), ("קומת קרקע ±0.00", 0.0), ("קומה א׳ +3.50", 3.5)):
        lv[z] = E("Level", Name=name, Elevation=z / 0.3048)
    for name, vt, z in (("תוכנית קומת מרתף −3.50", "FloorPlan", -3.5), ("תוכנית קומת קרקע ±0.00", "FloorPlan", 0.0), ("תוכנית מגרש", "FloorPlan", 0.0),
                        ("Site", "FloorPlan", 0.0), ("{3D}", "ThreeD", 0.0), ("חתך א–א", "Section", 0.0), ("טבלת חדרים", "Schedule", 0.0)):
        E("View", Name=name, ViewType="ViewType." + vt, IsTemplate=False, GenLevel=lv[z])
    for i in range(5):
        E("Dimension", Name="dim%d" % i)


def run(script, data, host):
    doc = sys.modules["RevitServices.Persistence"].DocumentManager.Instance.CurrentDBDocument
    if host == "dynamo":
        g = {"IN": [data], "__name__": "__dynamo__"}
    else:
        g = {"doc": doc, "uidoc": None, "app": doc.Application, "uiapp": None, "DB": sys.modules["Autodesk.Revit.DB"], "UI": None,
             "inputs": {"extras": data}, "__name__": "__agent__"}
    exec(compile(open(script, encoding="utf-8").read(), script, "exec"), g)
    return g


if __name__ == "__main__":
    script, data = sys.argv[1], sys.argv[2]
    install()
    if "--api" in sys.argv:
        api = {m[2:] for m in json.load(open(sys.argv[sys.argv.index("--api") + 1])) if m.startswith("T:")}
        mod = sys.modules["Autodesk.Revit.DB"]
        for attr in [a for a in vars(mod) if not a.startswith("_")]:
            if "Autodesk.Revit.DB." + attr not in api:
                delattr(mod, attr)
    model()
    host = sys.argv[sys.argv.index("--host") + 1] if "--host" in sys.argv else "agent"
    g = run(script, data, host)
    if "--again" in FLAGS:
        first = len([e for e in MR.REG if e._cls == "DirectShape"])
        g = run(script, data, host)
        print("DirectShapes after run 1: %d, after run 2: %d; toposolids: %d"
              % (first, len([e for e in MR.REG if e._cls == "DirectShape"]), len([e for e in MR.REG if e._cls == "Toposolid"])))
    print("\n".join(g["OUT"]))
    r = g.get("result")
    print("result:", "missing" if r is None else "host=%s errors=%d" % (r["host"], len(r["errors"])))
    walls = [(e.Name, getattr(e, "_layers", 1)) for e in MR.REG if e._cls == "WallType"]
    print("wall type layers:", walls, "| dimensions left:", len([e for e in MR.REG if e._cls == "Dimension" and not getattr(e, "_hidden", False)]))
    print("fake API calls:", sum(MR.CALLS.values()))
    for k in sorted(MR.CALLS, key=lambda k: -MR.CALLS[k])[:16]:
        print("  %-40s %d" % (k, MR.CALLS[k]))
