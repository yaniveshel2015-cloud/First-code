"""For every call .Name(args) in the script, compare the number of arguments with the Revit API overloads of that name."""
import ast
import json
import sys

members = json.load(open(sys.argv[1]))
code = open(sys.argv[2], encoding="utf-8").read()
tree = ast.parse(code)
imported = {}
for node in ast.walk(tree):
    if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("Autodesk"):
        for a in node.names:
            imported[a.name] = node.module + "." + a.name
imported["StairsEditScope"] = "Autodesk.Revit.DB.StairsEditScope"


def split_params(sig):
    if "(" not in sig:
        return []
    inner = sig[sig.index("(") + 1:sig.rindex(")")]
    out, depth, cur = [], 0, ""
    for ch in inner:
        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


over = {}
for m in members:
    if m.startswith("M:"):
        body = m[2:].split("(")[0]
        if "." not in body:
            continue
        typ, name = body.rsplit(".", 1)
        ps = split_params(m)
        n_in = sum(1 for p in ps if not p.endswith("@"))
        over.setdefault(name, []).append((typ, len(ps), n_in, m))

done = set()
for node in ast.walk(tree):
    if isinstance(node, ast.Call):
        f = node.func
        if isinstance(f, ast.Attribute) and f.attr[:1].isupper():
            n = len(node.args)
            tname = imported.get(f.value.id) if isinstance(f.value, ast.Name) else None
            name = "#ctor" if False else f.attr
            cands = over.get(name, [])
            if tname:
                cands = [c for c in cands if c[0] == tname]
            ok = [c for c in cands if c[1] == n or c[2] == n]
            key = (tname or "", name, n)
            if key in done:
                continue
            done.add(key)
            if not ok and cands:
                print("line %d: %s%s(%d args) — API overloads: %s" % (node.lineno, (tname + ".") if tname else ".", name, n,
                      "; ".join(sorted({"%d" % c[1] + ("/%din" % c[2] if c[2] != c[1] else "") for c in cands}))))
        elif isinstance(f, ast.Name) and f.id in imported:
            t = imported[f.id]
            ctors = [m for m in members if m.startswith("M:" + t + ".#ctor")]
            n = len(node.args)
            counts = sorted({len(split_params(c)) for c in ctors}) or [0]
            if ctors and n not in counts and (t, n) not in done:
                done.add((t, n))
                print("line %d: new %s(%d args) — ctor overloads take %s" % (node.lineno, t, n, counts))
