"""Counterfactual model at complete filesystem-operation boundaries."""
def variant(schedule,unique,no_replace):
    if len(schedule)!=6 or schedule.count('A')!=3 or schedule.count('B')!=3:
        raise ValueError('invalid schedule')
    count=dict(A=0,B=0); selected={}; final={}; temporary={}; paths={}
    for actor in schedule:
        stage=count[actor];count[actor]+=1
        if stage==0:
            selected[actor]='main/1' if 'main/0' in final else 'main/0'
        elif stage==1:
            temporary[actor if unique else selected[actor]]=actor
        else:
            p=selected[actor]
            key=actor if unique else p
            if key not in temporary:
                p='fallback/0'
                final[p]=actor
            else:
                if no_replace:
                    while p in final:
                        p='main/'+str(int(p.split('/')[1])+1)
                final[p]=temporary.pop(key)
            paths[actor]=p
    ordered=[paths[a] for a in 'AB']
    contents=[final[p] for p in ordered]
    return dict(paths=ordered,contents=contents,duplicates=2-len(set(ordered)),mismatches=sum(a!=b for a,b in zip('AB',contents)))
