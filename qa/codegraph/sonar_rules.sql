-- Research adaptations, NOT implementations of the Sonar analyzers.
-- Same-function SSA definitions and CFG path evidence (not feasible-path proof).
CREATE VIEW rule_block_reach AS
WITH RECURSIVE reach(function_id,src,dst) AS (
 SELECT function_id,src,dst FROM cfg
 UNION
 SELECT r.function_id,r.src,e.dst FROM reach r JOIN cfg e ON e.function_id=r.function_id AND e.src=r.dst
) SELECT * FROM reach;
CREATE VIEW sonar_stat_rename AS
SELECT DISTINCT a.caller AS function_id,a.block check_block,a.ordinal check_ordinal,a.line check_line,
 b.block rename_block,b.ordinal rename_ordinal,b.line rename_line,
 d.def_block,d.def_ordinal
FROM calls a JOIN calls b ON a.caller=b.caller
JOIN defuse d ON d.function_id=a.caller AND d.use_block=a.block AND d.use_ordinal=a.ordinal AND d.operand=1
JOIN defuse e ON e.function_id=b.caller AND e.use_block=b.block AND e.use_ordinal=b.ordinal AND e.operand=2
 AND e.def_block=d.def_block AND e.def_ordinal=d.def_ordinal
WHERE a.callee='os.Stat' AND b.callee='os.Rename'
AND ((a.block=b.block AND a.ordinal<b.ordinal) OR EXISTS (
 SELECT 1 FROM rule_block_reach r WHERE r.function_id=a.caller AND r.src=a.block AND r.dst=b.block));
-- Match response #0 -> Body address -> load -> Close receiver.
CREATE VIEW sonar_http_close_evidence AS
SELECT DISTINCT c.caller AS function_id,c.block request_block,c.ordinal request_ordinal,c.line request_line,
 k.block close_block,k.ordinal close_ordinal,k.line close_line,i.kind close_kind
FROM calls c
JOIN defuse d ON d.function_id=c.caller AND d.def_block=c.block AND d.def_ordinal=c.ordinal
JOIN instructions x ON x.function_id=d.function_id AND x.block=d.use_block AND x.ordinal=d.use_ordinal
JOIN defuse a ON a.function_id=x.function_id AND a.def_block=x.block AND a.def_ordinal=x.ordinal
JOIN instructions y ON y.function_id=a.function_id AND y.block=a.use_block AND y.ordinal=a.use_ordinal
JOIN defuse b ON b.function_id=y.function_id AND b.def_block=y.block AND b.def_ordinal=y.ordinal
JOIN instructions z ON z.function_id=b.function_id AND z.block=b.use_block AND z.ordinal=b.use_ordinal
JOIN defuse h ON h.function_id=z.function_id AND h.def_block=z.block AND h.def_ordinal=z.ordinal
JOIN calls k ON k.caller=h.function_id AND k.block=h.use_block AND k.ordinal=h.use_ordinal
JOIN instructions i ON i.function_id=k.caller AND i.block=k.block AND i.ordinal=k.ordinal
WHERE c.callee='(*net/http.Client).Do' AND x.kind='*ssa.Extract' AND ends_with(x.text,' #0')
 AND y.kind='*ssa.FieldAddr' AND contains(y.text,'.Body [#')
 AND z.kind='*ssa.UnOp' AND k.callee='(io.Closer).Close' AND h.operand=0
 AND ((c.block=k.block AND c.ordinal<k.ordinal) OR EXISTS (
 SELECT 1 FROM rule_block_reach r WHERE r.function_id=c.caller AND r.src=c.block AND r.dst=k.block));
CREATE VIEW sonar_http_audit AS
SELECT c.caller AS function_id,c.block,c.ordinal,c.line request_line,
 count(e.close_ordinal) AS matched_closes,
 CASE WHEN count(e.close_ordinal)=0 THEN 'REVIEW_UNMATCHED' ELSE 'CLOSE_EVIDENCE' END AS status
FROM calls c LEFT JOIN sonar_http_close_evidence e ON e.function_id=c.caller AND e.request_block=c.block AND e.request_ordinal=c.ordinal
WHERE c.callee='(*net/http.Client).Do' GROUP BY ALL;
SELECT * FROM sonar_stat_rename ORDER BY function_id,check_line,rename_line;
SELECT * FROM sonar_http_audit ORDER BY function_id,block,ordinal;
-- Lift local evidence to all statically reachable callers with risk context.
SELECT DISTINCT f.name,f.path,f.line,round(f.crap,2) crap,s.function_id AS source_function,s.check_line,s.rename_line
FROM sonar_stat_rename s JOIN static_reach r ON r.node=s.function_id
JOIN global_risk f ON f.id=r.root ORDER BY source_function,f.path,f.line;
-- S5445-inspired: literal .tmp suffix on a path flowing into non-exclusive WriteFile.
-- This is a review candidate, not proof of untrusted access or predictability in all contexts.
CREATE VIEW sonar_fixed_tmp_write AS
SELECT DISTINCT c.caller AS function_id,c.block,c.ordinal,c.line,i.text AS path_expr
FROM calls c JOIN defuse d ON d.function_id=c.caller AND d.use_block=c.block AND d.use_ordinal=c.ordinal AND d.operand=1
JOIN instructions i ON i.function_id=d.function_id AND i.block=d.def_block AND i.ordinal=d.def_ordinal
WHERE c.callee='os.WriteFile' AND i.kind='*ssa.BinOp' AND ends_with(i.text,' + ".tmp":string');
SELECT * FROM sonar_fixed_tmp_write ORDER BY function_id,block,ordinal;
