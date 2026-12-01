"""Finite two-actor filesystem-call model; not a probability estimator."""
from itertools import combinations

def schedules():
    for positions in combinations(range(6),3):
        yield ''.join('A' if i in positions else 'B' for i in range(6))

def simulate(schedule):
    if len(schedule)!=6 or schedule.count('A')!=3 or schedule.count('B')!=3:
        raise ValueError('invalid schedule')
    count={'A':0,'B':0}; selected={}; final={}; temporary={}; paths={}
    for actor in schedule:
        stage=count[actor];count[actor]+=1
        if stage==0:
            selected[actor]='main/1' if 'main/0' in final else 'main/0'
        elif stage==1:
            temporary[selected[actor]]=actor
        else:
            p=selected[actor]
            if p in temporary:
                final[p]=temporary.pop(p)
            else:
                p='fallback/0'
                final[p]=actor
            paths[actor]=p
    ordered=[paths[a] for a in 'AB']
    contents=[final[p] for p in ordered]
    return dict(paths=ordered,contents=contents,duplicates=2-len(set(ordered)),mismatches=sum(a!=b for a,b in zip('AB',contents)))
