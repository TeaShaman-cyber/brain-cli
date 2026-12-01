-- Inspect the read/remote/write sequence that motivated the independent repro.
SELECT f.name AS caller,c.block,c.ordinal,c.callee,c.resolution,c.path,c.line
FROM calls c JOIN functions f ON f.id=c.caller
WHERE f.name IN ('FetchModels','writeCache','readCache')
  AND (c.callee LIKE '%readCache%' OR c.callee LIKE '%ListModels%' OR c.callee LIKE '%writeCache%'
       OR c.callee LIKE '%ReadFile%' OR c.callee LIKE '%CreateTemp%' OR c.callee LIKE '%Rename%')
ORDER BY f.name,c.block,c.ordinal;
SELECT a.caller,a.callee,b.callee
FROM calls a JOIN calls b ON a.callee=b.caller
WHERE a.resolution='static_local' AND b.resolution='static_local'
  AND a.caller LIKE '%.runModels' AND a.callee LIKE '%.FetchModels' AND b.callee LIKE '%.writeCache';
