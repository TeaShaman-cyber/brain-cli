"""Coordinate-level comparison. Counts never substitute for identity."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

SOURCE='26c7465cf189a3cd6437c2a3e7d5ff3b729c6de3'
CALLS={'io.LimitReader','io.ReadAll','fmt.Fprint','fmt.Fprintf','fmt.Fprintln',
       'context.WithTimeout','encoding/json.Unmarshal',
       'github.com/icheer/brain-cli/internal/gateway.ReadAllLimited'}
DISCARD={x for x in CALLS if x.startswith('fmt.') or x.endswith(('ReadAll','ReadAllLimited'))}

def rows(path):
    with path.open(newline='') as h:return list(csv.DictReader(h))

def compare_multisets(left,right):
    a,b=Counter(left),Counter(right)
    def serial(c):return [list(k)+[v] for k,v in sorted(c.items())]
    return dict(left_count=sum(a.values()),right_count=sum(b.values()),
                matched=sum((a&b).values()),left_only=serial(a-b),
                right_only=serial(b-a),exact_match=a==b)

def coordinate(r):return r['path'],int(r['line']),r['callee']

def run(graph,evidence,out):
    assert f'source_commit={SOURCE}' in (graph/'provenance.txt').read_text().splitlines()
    assert f'source={SOURCE}' in (evidence/'provenance.txt').read_text().splitlines()
    src=rows(graph/'calls.csv')
    selected=[r for r in src if r['callee'] in CALLS and r['path'] and int(r['line'])>0]
    ql=rows(evidence/'source-calls.csv')
    summary={'source':SOURCE,'calls':compare_multisets(map(coordinate,selected),map(coordinate,ql))}
    assert summary['calls']['exact_match'],summary
    # Match the exact direct reader argument via SSA value ID, not text.
    ids={r['caller']+'|i:'+r['block']+':'+r['ordinal']:r for r in selected}
    left=[]
    for r in rows(graph/'provenance_operands.csv'):
        if r['slot']!='0':continue
        a,b=ids.get(r['site']),ids.get(r['value'])
        if a and b and a['callee']=='io.ReadAll' and b['callee']=='io.LimitReader':
            assert a['path']==b['path']
            left.append((a['path'],int(a['line']),int(b['line'])))
    right=[(r['path'],int(r['line']),int(r['limiterLine'])) for r in rows(evidence/'source-bounded.csv')]
    summary['bounded']=compare_multisets(left,right)
    assert summary['bounded']['exact_match'],summary
    fixture=rows(evidence/'fixture-bounded.csv')
    assert len(fixture)==2 and len({r['line'] for r in fixture})==2
    summary['fixture_bounded_pairs']=len(fixture)
    sarif=json.loads((evidence/'default.sarif').read_text())
    summary['default_sarif']={'findings':sum(len(r.get('results',[])) for r in sarif['runs']),
                              'rule_descriptors':sum(len(r['tool']['driver'].get('rules',[])) for r in sarif['runs']),
                              'execution_success':all(i['executionSuccessful'] for r in sarif['runs'] for i in r['invocations'])}
    assert summary['default_sarif']['execution_success']
    if (evidence/'source-discarded.csv').exists():
        expected=[r for r in rows(graph/'error_results.csv') if r['callee'] in DISCARD and r['slot']=='1' and r['status']=='UNUSED']
        summary['discarded']=compare_multisets(map(coordinate,expected),map(coordinate,rows(evidence/'source-discarded.csv')))
        instructions={(r['function_id'],r['block'],r['ordinal']):r for r in rows(graph/'instructions.csv')}
        muls=[]
        for r in rows(graph/'interval-field-flow/operations.csv'):
            if r['type']!='time.Duration' or r['op']!='mul':continue
            if r['rhs_lo']==r['rhs_hi']=='1000000000' or r['lhs_lo']==r['lhs_hi']=='1000000000':
                x=instructions[r['function'],r['block'],r['ordinal']]
                muls.append((x['path'],int(x['line'])))
        summary['duration_census']=compare_multisets(muls,[(r['path'],int(r['line'])) for r in rows(evidence/'source-duration.csv')])
        summary['duration_flow_rows']=len(rows(evidence/'source-duration-flow.csv'))
        # This is an exact fixture contract, not a proof of arbitrary
        # program reachability or proof of error propagation.
        assert {(r['path'],int(r['line']),r['callee']) for r in rows(evidence/'fixture-discarded.csv')}=={('fixture.go',66,'io.ReadAll'),('fixture.go',67,'fmt.Fprint')}
        assert {(r['path'],int(r['line'])) for r in rows(evidence/'fixture-duration.csv')}=={('fixture.go',69),('fixture.go',71)}
        assert {(int(r['line']),r['consumer'],int(r['consumerLine'])) for r in rows(evidence/'fixture-duration-flow.csv')}=={(69,'return',69),(71,'context.WithTimeout',72)}
    out.write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('graph',type=Path);p.add_argument('evidence',type=Path);p.add_argument('out',type=Path)
    a=p.parse_args();run(a.graph,a.evidence,a.out)
