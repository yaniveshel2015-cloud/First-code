"""Check villa84_build.py against the real Revit API: every import must exist in its namespace, every Type.Member must exist.

The member list comes from RevitAPI.xml in the NuGet package Nice3point.Revit.Api.RevitAPI (version 2027.0.0):
  python -I -c "import re,json,sys; json.dump(re.findall(r'<member name="([^"]+)"', open(sys.argv[1],encoding='utf-8').read()), open(sys.argv[2],'w'))" RevitAPI.xml members.json
  python -I check_api.py members.json villa84_build.py
  python -I check_calls.py members.json villa84_build.py      (argument counts against the overloads)
  python mock_revit.py villa84_build.py villa84-revit-data.json --api members.json
BuiltInCategory values are not documented in the XML, so they show as MISSING; they are in RevitAPI.dll.
"""
import ast
import json
import re
import sys

members = json.load(open(sys.argv[1]))
code = open(sys.argv[2], encoding="utf-8").read()
mset = set(members)
types = {m[2:] for m in members if m.startswith("T:")}
by_short = {}
for m in members:
    if m[0] in "MPFE":
        body = m[2:].split("(")[0]
        by_short.setdefault(body.rsplit(".", 1)[-1].replace("#ctor", "__ctor__"), set()).add(m)

tree = ast.parse(code)
imported = {}
bad = []
for node in ast.walk(tree):
    if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("Autodesk"):
        for a in node.names:
            full = node.module + "." + a.name
            imported[a.asname or a.name] = full
            if full not in types:
                alt = [t for t in types if t.endswith("." + a.name)]
                bad.append("IMPORT %s not in API%s" % (full, (" (found as " + ", ".join(alt) + ")") if alt else ""))
print("\n".join(bad) or "imports ok: %d names" % len(imported))

# Type.Member uses on imported types (static members, enum values, constructors)
seen = set()
for node in ast.walk(tree):
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in imported:
        t = imported[node.value.id]
        key = (t, node.attr)
        if key in seen:
            continue
        seen.add(key)
        hits = [m for m in members if m[0] in "MPFE" and m[2:].split("(")[0] == t + "." + node.attr]
        if not hits:
            print("MISSING  %s.%s" % (t, node.attr))

# instance attributes: any Capitalised .Name used after a non-imported expression must exist somewhere in the API
PY_OK = {"Instance", "CurrentDBDocument", "ForceCloseTransaction", "Add", "Count", "Item", "Equals", "ToString", "GetType"}
names = set()
for node in ast.walk(tree):
    if isinstance(node, ast.Attribute) and node.attr[:1].isupper() and not (isinstance(node.value, ast.Name) and node.value.id in imported):
        names.add(node.attr)
for n in sorted(names - PY_OK):
    if n not in by_short:
        print("UNKNOWN member .%s (not in any Revit API type)" % n)
