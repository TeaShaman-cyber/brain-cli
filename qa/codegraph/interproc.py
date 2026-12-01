"""Bounded call/return-expanded cache slice plus independent schedule oracle."""
import collections
import itertools
import json
import pathlib
import subprocess
import sys

db, output = sys.argv[1:]
out = pathlib.Path(output)
out.mkdir(exist_ok=False)
def query(sql):
    return json.loads(subprocess.check_output(["duckdb", "-readonly", "-json", db, "-c", sql], text=True))
names = ("FetchModels", "readCache", "ListModels", "writeCache")
fs = query("SELECT id,name,path,line FROM functions WHERE name IN ('FetchModels','readCache','ListModels','writeCache') ORDER BY id")
assert sorted(x["name"] for x in fs) == sorted(names)
ids = {f["id"]: f["name"] for f in fs}
def coord(row):
    return (row["function_id"],row["block"],row["ordinal"])
ins = [r for r in query("SELECT * FROM instructions ORDER BY function_id,block,ordinal") if r["function_id"] in ids]
nodes = {coord(r):i+1 for i,r in enumerate(ins)}
byblock = collections.defaultdict(list)
for r in ins:
    byblock[(r["function_id"],r["block"])].append(nodes[coord(r)])
edges = set()
for b in byblock.values():
    edges.update(zip(b,b[1:]))
for r in query("SELECT * FROM cfg"):
    if r["function_id"] in ids:
        edges.add((byblock[(r["function_id"],r["src"])][-1],byblock[(r["function_id"],r["dst"])][0]))
sites = [r for r in query("SELECT * FROM calls ORDER BY caller,block,ordinal") if r["caller"] in ids]
returns = collections.defaultdict(list)
for r in ins:
    if r["kind"] == "*ssa.Return":
        returns[r["function_id"]].append(nodes[coord(r)])
# Each expanded callee occurs at exactly one callsite in this slice.
# Other calls are opaque normal-return summaries, not modeled side effects.
expanded = [r for r in sites if r["resolution"]=="static_local" and r["callee"] in ids]
assert len(expanded)==3 and len({r["callee"] for r in expanded})==3
for r in expanded:
    key=(r["caller"],r["block"],r["ordinal"])
    call=nodes[key]
    nxt=nodes[(key[0],key[1],key[2]+1)]
    edges.remove((call,nxt))
    edges.add((call,byblock[(r["callee"],0)][0]))
    assert returns[r["callee"]]
    edges.update((ret,nxt) for ret in returns[r["callee"]])
def pick(pred):
    matches=[nodes[coord(r)] for r in ins if pred(r)]
    assert len(matches)==1,matches
    return matches[0]
def site(caller, suffix):
    matches=[nodes[(r["caller"],r["block"],r["ordinal"])] for r in sites if ids[r["caller"]]==caller and r["callee"].endswith(suffix)]
    assert len(matches)==1,matches
    return matches[0]
labels={"entry":byblock[(next(k for k,v in ids.items() if v=="FetchModels"),0)][0],
        "snapshot":site("FetchModels",".readCache"), "remote":site("FetchModels",".ListModels"),
        "update":pick(lambda r:ids[r["function_id"]]=="FetchModels" and r["kind"]=="*ssa.MapUpdate"),
        "commit":site("writeCache","os.Rename")}
def reachable(start,target,removed=0):
    if start==removed or target==removed:return False
    seen={start}
    q=[start]
    adj=collections.defaultdict(list)
    for a,b in edges:
        if a!=removed and b!=removed:adj[a].append(b)
    while q:
        for b in adj[q.pop()]:
            if b not in seen:seen.add(b);q.append(b)
    return target in seen
checks=[(labels["entry"],labels["commit"],0)]
checks += [(labels["entry"],labels["commit"],labels[k]) for k in ("snapshot","remote","update")]
checks += [(labels[a],labels[b],0) for a,b in (("snapshot","remote"),("remote","update"),("update","commit"),("commit","snapshot"))]
expected=[reachable(*c) for c in checks]
assert expected==[True,False,False,False,True,True,True,False],expected
# Independent Python enumeration: A/B each perform read, fetch, commit in order.
# Two successful writes of distinct keys; snapshot replacement vs atomic merge.
rows=[]
for a_indices in itertools.combinations(range(6),3):
    schedule="".join("A" if i in a_indices else "B" for i in range(6))
    counts={"A":0,"B":0}; snapshots={}; stale=set(); merged=set()
    for p in schedule:
        counts[p]+=1
        if counts[p]==1:snapshots[p]=stale.copy()
        if counts[p]==3:
            stale=snapshots[p]|{p}
            merged.add(p)
    mask=lambda s:sum(1 if p=="A" else 2 for p in s)
    rows.append([schedule,mask(stale),mask(merged)])
rows.sort()
assert len(rows)==20 and sum(r[1]==3 for r in rows)==2 and all(r[2]==3 for r in rows)
data={"vertices":len(nodes),"edges":sorted(edges),"labels":labels,"checks":checks,"expected":expected,"rows":rows,
      "positions":{str(nodes[coord(r)]):{"function":ids[r["function_id"]],"path":r["path"],"line":r["line"],"text":r["text"]} for r in ins if nodes[coord(r)] in labels.values()}}
(out/"slice.json").write_text(json.dumps(data,indent=2)+"\n")
print(json.dumps({k:data[k] for k in ("vertices","labels","expected","positions")},indent=2))
print("edges",len(edges),"schedules",len(rows),"lost",sum(r[1]!=3 for r in rows))
