"""Finite two-actor cache update schedules, distinct keys."""
from itertools import combinations,product
MODES=('stale','reread','serialized')

def schedules():
    for a in combinations(range(8),4):
        yield ''.join('A' if i in a else 'B' for i in range(8))

def simulate(schedule,mode):
    if mode not in MODES or len(schedule)!=8 or schedule.count('A')!=4 or schedule.count('B')!=4:
        raise ValueError('invalid schedule or mode')
    state={'seed'}; snap={}; counts=dict(A=0,B=0)
    for actor in schedule:
        i=counts[actor];counts[actor]+=1
        if i==0 or (i==2 and mode=='reread'):
            snap[actor]=state.copy()
        if i==3:
            state=(state if mode=='serialized' else snap[actor])|{actor}
    return sorted(state)

def verify(rows):
    expected=set(product(MODES,schedules()))
    ids=[(r['mode'],r['schedule']) for r in rows]
    if len(ids)!=len(expected) or set(ids)!=expected:raise ValueError('census')
    for r in rows:
        if r['keys']!=simulate(r['schedule'],r['mode']):raise ValueError('parity: '+str(r))
    return {m:sum(r['keys']!=['A','B','seed'] for r in rows if r['mode']==m) for m in MODES}
