"""Finite crash/retry oracle, independent of SQLite implementation."""
STRATEGIES=('effect_first','receipt_first','atomic')
PHASES=('after_first','before_commit','after_commit')

def oracle(strategy,phase,retry_delta):
    if strategy not in STRATEGIES or phase not in PHASES or retry_delta not in (3,4):
        raise ValueError('unsupported case')
    effect=phase=='after_commit' or strategy=='effect_first'
    recorded=phase=='after_commit' or strategy=='receipt_first'
    count=3 if effect else 0
    receipt=[3,3] if recorded else None
    crash=[count,receipt]
    count+=10 # independently completed B
    if receipt is None:
        count+=retry_delta
        receipt=[retry_delta,count]
        outcome=['applied',count]
    elif receipt[0]==retry_delta:
        outcome=['replayed',receipt[1]]
    else:
        outcome=['conflict',None]
    return dict(crash=crash,final=[count,receipt],outcome=outcome)
