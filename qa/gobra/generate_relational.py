"""Generate conditional arithmetic obligations for already checked relations.
The mandatory edge and SSA identities are verified by the graph checker,
not by this translation. No claims of whole-program verification.
"""
import json,sys
from pathlib import Path

def generate(cs,anchors):
    chunks=['package relations'];rows=[]
    for i,c in enumerate(cs):
        a=next(a for a in anchors if (a['function'],a['header'],a['phi'],a['value'])==(c['function'],c['header'],c['y'],c['anchor']))
        k=c['offset'];lo=c['lower'];yl=a['lower'];yh=a['upper'];mx=2**63-1
        if not (c['bits']==a['bits']==64 and 0<=k and yh+k<=mx and yh<mx and lo>=0):raise ValueError('unsupported interval')
        def emit(kind,j,body):
            name=f'r{i:03d}_{kind}_{j:02d}'
            chunks.append(body.replace('FUNCTION',name))
            rows.append(dict(name=name,kind=kind,certificate=i,part=j,function=c['function']))
        for j,b in enumerate(c['bases']):
            emit('base',j,f'ensures {lo} <= xnext && xnext <= ynext + {k}\nfunc FUNCTION() (xnext int64, ynext int64) {{ return {b["x"]}, {b["y"]} }}')
        ts={t['value']:t for t in c['targets']}
        for j,l in enumerate(c['latches']):
            d=l['delta']
            if d not in (0,1):raise ValueError('unsupported increment')
            g=next(q['post'] for q in a['latches'] if q['pred']==l['pred'])
            cap=min(g['upper'],ts[l['x_value']]['guard']['upper']) if d else g['upper']
            if cap+k>mx:raise ValueError('unrepresentable bound')
            pre=f'requires {yl} <= y && y <= {yh}\nrequires {lo} <= x && x <= y + {k}\nrequires y <= {cap-1}\n'
            post=f'ensures {lo} <= xnext\nensures xnext <= ynext + {k}\n'
            emit('latch',j,pre+post+f'func FUNCTION(x int64, y int64) (xnext int64, ynext int64) {{\n ynext = y + 1\n xnext = x + {d}\n return\n}}')
        for j,t in enumerate(c['targets']):
            pre=f'requires {yl} <= y && y <= {yh}\nrequires {lo} <= x && x <= y + {k}\nrequires y <= {t["guard"]["upper"]-1}\n'
            emit('target',j,pre+f'ensures {t["result_lo"]} <= z && z <= {t["result_hi"]}\nfunc FUNCTION(x int64, y int64) (z int64) {{ return x + 1 }}')
    return '\n\n'.join(chunks)+'\n',rows

def main():
    cs,aa=[list(map(json.loads,Path(p).read_text().splitlines())) for p in sys.argv[1:3]]
    out=Path(sys.argv[3]);out.mkdir(parents=True,exist_ok=True)
    s,r=generate(cs,aa)
    (out/'relations.gobra').write_text(s)
    (out/'relations.json').write_text(json.dumps(r,indent=2)+'\n')
    print(f'Generated {len(r)} obligations')
if __name__=='__main__':main()
