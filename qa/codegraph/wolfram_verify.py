"""Verify graph queries and finite schedules using a separate Wolfram kernel."""
import json
import pathlib
import subprocess
import sys

source, output = map(pathlib.Path, sys.argv[1:])
data = json.loads(source.read_text())
# Only public-source-derived integer graph and synthetic operations leave the VM.
wl = lambda x: json.dumps(x, separators=(",", ":")).replace("[", "{").replace("]", "}")
code = """
g=Graph[Range[NVERT],DirectedEdge@@@EDGES];
checks=CHECKS;
check[{a_,b_,r_}]:=If[a==r||b==r,False,FindShortestPath[If[r==0,g,VertexDelete[g,r]],a,b]!={}];
step[s_,p_]:=Module[{x=s,k=p+3},x[[k]]++;Switch[x[[k]],1,x[[p+1]]=x[[1]],3,x[[1]]=BitOr[x[[p+1]],p];x[[6]]=BitOr[x[[6]],p]];x];
rows=SortBy[Map[Function[s,With[{f=Fold[step,{0,0,0,0,0,0},s]},{StringJoin[Replace[s,{1->"A",2->"B"},{1}]],f[[1]],f[[6]]}]],Permutations[{1,1,1,2,2,2}]],First];
ExportString[<|"checks"->(check/@checks),"rows"->rows,"vertices"->VertexCount[g],"edges"->EdgeCount[g]|>,"RawJSON"]
""".replace("NVERT",str(data["vertices"])).replace("EDGES",wl(data["edges"])).replace("CHECKS",wl(data["checks"]))
output.mkdir(exist_ok=False)
(output/"verify.wl").write_text(code)
cmd=[str(pathlib.Path.home()/".local/bin/theseus-mcporter"),"call","wolfram.WolframLanguageEvaluator","code="+code,"--output","json"]
raw=subprocess.check_output(cmd,text=True,timeout=100)
(output/"mcp-response.json").write_text(raw)
envelope=json.loads(raw)
assert not envelope.get("isError"),envelope
texts=[x["text"] for x in envelope["content"] if x.get("type")=="text"]
assert len(texts)==1,texts
payload=texts[0].split("=",1)[1].strip()
result=json.loads(json.loads(payload))
(output/"wolfram-result.json").write_text(json.dumps(result,indent=2)+"\n")
assert result["vertices"]==data["vertices"] and result["edges"]==len(data["edges"]),result
assert result["checks"]==data["expected"],result
assert result["rows"]==data["rows"],result
print("Wolfram graph checks",len(result["checks"]),"of",len(data["checks"]),"MATCH")
print("Wolfram schedule rows",len(result["rows"]),"of",len(data["rows"]),"EXACT MATCH")
print("snapshot replacement loses update",sum(r[1]!=3 for r in result["rows"]))
print("atomic merge preserves both keys",sum(r[2]==3 for r in result["rows"]))
