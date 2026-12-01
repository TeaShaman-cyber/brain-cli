"""Reviewed application adapters for exact SSA sites, not automatic path solving.

Select concrete values from the computed boundary table. Bind each adapter
to the exact function, coordinate, operation, width and fixed operand; fail
closed on missing/ambiguous sites or on a changed template.
"""
import argparse
import csv
import json
from pathlib import Path
from arithmetic_witnesses import fixed_boundary

def select(rows,fn,line,op,fixed):
    found=[r for r in rows if r['function'].endswith(fn) and int(r['line'])==line
           and r['op']==op and int(r['bits'])==64 and r['fixed_side']=='rhs'
           and int(r['fixed'])==fixed and int(r['safe'])>=0 and int(r['unsafe'])==int(r['safe'])+1]
    if len(found)!=1:raise ValueError((fn,line,op,fixed,len(found)))
    return found[0]

def generate(boundary,fixtures,out):
    with boundary.open(newline='') as f:rows=list(csv.DictReader(f))
    ask=select(rows,'/cmd.runAsk',284,'mul',10**9)
    retry=select(rows,'/gateway.RetryAfter',195,'mul',10**9)
    ttl=select(rows,'/cmd.runModels',72,'mul',10**9)
    margin=select(rows,'AskEngine).backoff',150,'add',10**8)
    prefix=select(rows,'/cmd.cmpVersion$1',390,'mul',10)
    # Convert the safe prefix to a decimal final-digit boundary, solving
    # the subsequent addition exactly. Adapter assumes ASCII decimal.
    product=int(prefix['safe'])*int(prefix['fixed'])
    pair=fixed_boundary('add','lhs',product,(0,9),64)['adjacent']
    if len(pair)!=1:raise ValueError('decimal carry boundary')
    version_safe=product+pair[0]['safe'];version_unsafe=product+pair[0]['unsafe']
    assert (ask['safe'],ask['unsafe'])==(retry['safe'],retry['unsafe'])==(ttl['safe'],ttl['unsafe'])
    out.mkdir()
    outputs={}
    for name,row in [('duration_boundary_test.go.txt',ask),('cache_ttl_boundary_test.go.txt',ttl)]:
        template=(fixtures/name).read_text()
        # Existing reviewed fixtures are deliberately used as application
        # adapters; only exact old boundary literals may be replaced.
        if template.count('9223372036')<1 or template.count('9223372037')<1:raise ValueError(name)
        code=template.replace('9223372036','@SAFE@').replace('9223372037','@UNSAFE@')
        code=code.replace('@SAFE@',row['safe']).replace('@UNSAFE@',row['unsafe'])
        outputs['cmd/research_'+name.removesuffix('.txt')]=code
    for template,path,safe,unsafe in [
        ('backoff_boundary_test.go.in','internal/app/research_backoff_boundary_test.go',margin['safe'],margin['unsafe']),
        ('version_boundary_test.go.in','cmd/research_version_boundary_test.go',version_safe,version_unsafe)]:
        code=(fixtures/template).read_text()
        assert code.count('@SAFE@')==1 and code.count('@UNSAFE@')==1
        outputs[path]=code.replace('@SAFE@',str(safe)).replace('@UNSAFE@',str(unsafe))
    for path,code in outputs.items():
        p=out/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(code)
    record=dict(ask=ask,retry_after=retry,ttl=ttl,backoff_margin=margin,
        version_prefix=prefix,version_safe=str(version_safe),version_unsafe=str(version_unsafe),
        adapter_scope='REVIEWED_SOURCE_BOUND_APPLICATION_ADAPTERS')
    (out/'bindings.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('boundary',type=Path);p.add_argument('fixtures',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();generate(a.boundary,a.fixtures,a.out)
