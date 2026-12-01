"""Reconcile a manually reviewed capability map with an exact Sonar Go catalog."""
import hashlib
import json
import pathlib
import sys
import collections

# Primary analysis requirement, not a claim that one layer suffices.
GROUPS = {
 "source_ast": ("source tokens, comments, typed AST, configurable thresholds",
  "1451 8209 8205 8242 8213 8174 1116 8184 8159 8193 8196 138 1192 978 1125 1479 1314 1151 1067 134 1186 1135 1134 103 107 108 117 3776 131 104 2260 1940 122 2757 1821 1110 4663 126 100"),
 "structural_equivalence": ("typed AST plus normalized expressions, CFG, def-use and liveness",
  "8210 1862 1656 1764 1145 1871 3923 4144 1763"),
 "typed_api": ("typed call/operand identities, constant values, API semantics",
  "8206 8197 4036 2077 1313 2612 4830 5527 3330 2092"),
 "resource_protocol": ("resource identity, call/return, ownership, path-sensitive obligations and defer",
  "8208 8168 8188 8239"),
 "concurrency_filesystem": ("resource identity, ordering, aliases, synchronization and filesystem semantics",
  "8166 8259 8261 5445 5443"),
 "security_context": ("typed sources/sinks, interprocedural taint, sanitizers, threat model and trust boundaries",
  "6547 6549 5146 5135 5145 2076 6776 3649 5144 2083 6350 6096 2091 6173"),
 "crypto_policy": ("algorithm/parameter semantics, randomness and data provenance",
  "3329 5659 5547 5542 5344 4423 4426 2245 4790 2053"),
 "literal_config_policy": ("source literals, deployment/config context, credential/transport policy",
  "2068 5332 6437 6418 4507"),
}
ADAPTED={"S8261":"same SSA definition Stat -> Rename; candidate only",
         "S8208":"response-specific Close evidence; not all-path proof",
         "S5445":"fixed .tmp suffix WriteFile; candidate only",
         "S8188":"cancel tuple slot -> direct or bounded local store/load -> call/defer evidence; not all-path proof",
         "S8206":"exact deprecated method call candidate; build-scoped only"}
def build(names, full, active):
    ns={x["key"]:x["name"] for x in names["rules"]}
    desc={x["key"]:x for x in full["rules"]}
    act={x["key"] for x in active["rules"]}
    assert len(ns)==names["total"]==len(desc)==full["total"] and set(ns)==set(desc)
    assert len(act)==active["total"] and act<=set(ns)
    mapping={}
    for group,(needs,ids) in GROUPS.items():
        for number in ids.split():
            key="S"+number
            assert key not in mapping,key
            mapping[key]=(group,needs)
    assert set(mapping)=={k.split(":")[1] for k in ns},(set(mapping)-{k.split(":")[1] for k in ns},{k.split(":")[1] for k in ns}-set(mapping))
    result=[]
    for key in sorted(ns):
        code=key.split(":")[1]
        r=desc[key]
        group,needs=mapping[code]
        assert r["htmlDesc"]
        result.append(dict(key=key,name=ns[key],active=key in act,group=group,required_analysis=needs,
          description_sha256=hashlib.sha256(r["htmlDesc"].encode()).hexdigest(),
          status="BOUNDED_ADAPTATION" if code in ADAPTED else "NOT_IMPLEMENTED",
          adaptation=ADAPTED.get(code),type=r.get("type"),source="SonarCloud /api/rules/search"))
    return result

if __name__=="__main__":
    names,full,active=(json.loads(pathlib.Path(x).read_text()) for x in sys.argv[1:4])
    result=build(names,full,active)
    pathlib.Path(sys.argv[4]).write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("total",len(result),"active",sum(r["active"] for r in result))
    print("groups",dict(collections.Counter(r["group"] for r in result)))
    print("status",dict(collections.Counter(r["status"] for r in result)))
