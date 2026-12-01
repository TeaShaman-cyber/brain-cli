"""Model and exact source transformation for cache failure research."""
def expected(kind,phase):
    if kind=='kill' and phase in ('locked','created','written','closed','renamed'):
        return ('new' if phase=='renamed' else 'old',int(phase in ('created','written','closed')))
    if kind=='error' and phase in ('write','close','rename'):return ('old',0)
    if kind=='normal' and phase=='none':return ('new',0)
    raise ValueError('unsupported case')

def generate(source):
    start=source.index('func writeCache(c modelsCache)')
    original=source[start:].strip()
    changes=[
      ('func writeCache(c modelsCache)', 'func researchWriteCache(c modelsCache, h *failureHook)'),
      ('tmp := f.Name()', 'tmp := f.Name()\n h.checkpoint("created")'),
      ('f.Write(data)', 'h.write(f,data)'),
      ('_ = f.Chmod(0o644)', 'h.checkpoint("written")\n _ = f.Chmod(0o644)'),
      ('if cerr := f.Close();', 'if cerr := h.close(f);'),
      ('if err := os.Rename(tmp, p);', 'h.checkpoint("closed")\n if err := h.rename(tmp, p);'),
      ('_ = os.Remove(tmp)\n\t}\n}', '_ = os.Remove(tmp)\n } else { h.checkpoint("renamed") }\n}'),
    ]
    body=original
    for old,new in changes:
        if body.count(old)!=1:raise ValueError('unexpected seam '+old)
        body=body.replace(old,new)
    check=body
    for old,new in reversed(changes):check=check.replace(new,old)
    if check!=original:raise ValueError('inverse seam mismatch')
    return 'package app\nimport ("encoding/json";"os";"path/filepath")\n'+body+'\n'
