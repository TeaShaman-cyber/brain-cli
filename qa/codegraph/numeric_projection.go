package main

import (
	"encoding/json"
	"fmt"
	"go/constant"
	"go/token"
	"go/types"
	"os"
	"path/filepath"
	"strconv"

	"golang.org/x/tools/go/ssa"
)

type numNode struct {
	Bits    int      `json:"bits"`
	Block   int      `json:"block"`
	Ordinal int      `json:"ordinal"`
	Line    int      `json:"line"`
	Type    string   `json:"type"`
	Op      string   `json:"op"`
	Args    []string `json:"args,omitempty"`
	Preds   []int    `json:"preds,omitempty"`
	Literal string   `json:"literal,omitempty"`
}
type numGuard struct {
	Block   int    `json:"block"`
	True    int    `json:"true"`
	False   int    `json:"false"`
	Value   string `json:"value"`
	Op      string `json:"op"`
	Literal string `json:"literal"`
}
type numSink struct {
	Block   int    `json:"block"`
	Ordinal int    `json:"ordinal"`
	Line    int    `json:"line"`
	Callee  string `json:"callee"`
	Slot    int    `json:"slot"`
	Value   string `json:"value"`
}
type numFunction struct {
	Function string             `json:"function"`
	Blocks   []int              `json:"blocks"`
	CFG      [][2]int           `json:"cfg"`
	Nodes    map[string]numNode `json:"nodes"`
	Guards   []numGuard         `json:"guards"`
	Sinks    []numSink          `json:"sinks"`
}

func signedBits(t types.Type) int {
	if t == nil {
		return 0
	}
	b, ok := t.Underlying().(*types.Basic)
	if !ok {
		return 0
	}
	switch b.Kind() {
	case types.Int:
		return strconv.IntSize
	case types.Int8:
		return 8
	case types.Int16:
		return 16
	case types.Int32:
		return 32
	case types.Int64:
		return 64
	}
	return 0
}
func intLiteral(v ssa.Value) (string, bool) {
	c, ok := v.(*ssa.Const)
	if !ok || c.Value == nil || signedBits(c.Type()) == 0 {
		return "", false
	}
	x, ok := constant.Int64Val(c.Value)
	return strconv.FormatInt(x, 10), ok
}
func exportNumeric(out string, funcs []*ssa.Function, ids map[*ssa.Function]string, pos func(token.Pos) (string, string)) {
	file, e := os.Create(filepath.Join(out, "numeric_projection.jsonl"))
	check(e)
	defer func() { check(file.Close()) }()
	enc := json.NewEncoder(file)
	sinkSlots := map[string]int{
		"io.LimitReader": 1, "context.WithTimeout": 1, "context.WithTimeoutCause": 1,
		"time.Sleep": 0, "time.After": 0,
		"github.com/icheer/brain-cli/internal/gateway.ReadAllLimited": 1,
		"github.com/icheer/brain-cli/internal/gateway.NewHTTPClient":  0,
		"github.com/icheer/brain-cli/internal/gateway.New":            2,
		"github.com/icheer/brain-cli/internal/decide.New":             2,
		"github.com/icheer/brain-cli/internal/draw.New":               3,
		"github.com/icheer/brain-cli/internal/app.FetchModels":        2,
	}
	arithmetic := map[token.Token]string{token.ADD: "add", token.SUB: "sub", token.MUL: "mul"}
	reverse := map[token.Token]string{token.LSS: ">", token.LEQ: ">=", token.GTR: "<", token.GEQ: "<=", token.EQL: "==", token.NEQ: "!="}
	for _, f := range funcs {
		row := numFunction{Function: ids[f], Blocks: []int{}, CFG: [][2]int{}, Nodes: map[string]numNode{}, Guards: []numGuard{}, Sinks: []numSink{}}
		names := map[ssa.Value]string{}
		register := func(v ssa.Value, id string, b, o, l int) string {
			if signedBits(v.Type()) == 0 {
				return ""
			}
			names[v] = id
			row.Nodes[id] = numNode{Bits: signedBits(v.Type()), Block: b, Ordinal: o, Line: l, Type: v.Type().String(), Op: "top"}
			return id
		}
		for i, p := range f.Params {
			register(p, fmt.Sprintf("p:%d", i), -1, -1, 0)
		}
		for i, p := range f.FreeVars {
			register(p, fmt.Sprintf("f:%d", i), -1, -1, 0)
		}
		for _, b := range f.Blocks {
			row.Blocks = append(row.Blocks, b.Index)
			for _, s := range b.Succs {
				row.CFG = append(row.CFG, [2]int{b.Index, s.Index})
			}
			for i, x := range b.Instrs {
				if v, ok := x.(ssa.Value); ok {
					_, l := pos(x.Pos())
					line, _ := strconv.Atoi(l)
					register(v, fmt.Sprintf("i:%d:%d", b.Index, i), b.Index, i, line)
				}
			}
		}
		get := func(v ssa.Value) string {
			if v == nil || signedBits(v.Type()) == 0 {
				return ""
			}
			if id := names[v]; id != "" {
				return id
			}
			if lit, ok := intLiteral(v); ok {
				id := fmt.Sprintf("c:%d:%s", signedBits(v.Type()), lit)
				if _, ok := row.Nodes[id]; !ok {
					row.Nodes[id] = numNode{Bits: signedBits(v.Type()), Block: -1, Ordinal: -1, Type: v.Type().String(), Op: "const", Literal: lit}
				}
				return id
			}
			return register(v, fmt.Sprintf("opaque:%d", len(names)), -1, -1, 0)
		}
		for _, b := range f.Blocks {
			for i, x := range b.Instrs {
				if v, ok := x.(ssa.Value); ok && names[v] != "" {
					id := names[v]
					n := row.Nodes[id]
					switch p := x.(type) {
					case *ssa.BinOp:
						if op := arithmetic[p.Op]; op != "" {
							a, c := get(p.X), get(p.Y)
							if a != "" && c != "" {
								n.Op = op
								n.Args = []string{a, c}
							}
						}
					case *ssa.Convert:
						if a := get(p.X); a != "" {
							n.Op = "convert"
							n.Args = []string{a}
						}
					case *ssa.ChangeType:
						if a := get(p.X); a != "" {
							n.Op = "convert"
							n.Args = []string{a}
						}
					case *ssa.Phi:
						args, preds := []string{}, []int{}
						for j, a := range p.Edges {
							if k := get(a); k != "" {
								args = append(args, k)
								preds = append(preds, b.Preds[j].Index)
							}
						}
						if len(args) == len(p.Edges) && len(args) > 0 {
							n.Op = "phi"
							n.Args = args
							n.Preds = preds
						}
					case *ssa.Call:
						if builtin, ok := p.Common().Value.(*ssa.Builtin); ok && builtin.Name() == "len" {
							n.Op = "len"
						}
					}
					row.Nodes[id] = n
				}
				if branch, ok := x.(*ssa.If); ok && len(b.Succs) == 2 {
					if comp, ok := branch.Cond.(*ssa.BinOp); ok && reverse[comp.Op] != "" {
						var id, lit, op string
						if c, ok := intLiteral(comp.Y); ok {
							id, lit, op = get(comp.X), c, comp.Op.String()
						} else if c, ok := intLiteral(comp.X); ok {
							id, lit, op = get(comp.Y), c, reverse[comp.Op]
						}
						if id != "" {
							row.Guards = append(row.Guards, numGuard{b.Index, b.Succs[0].Index, b.Succs[1].Index, id, op, lit})
						}
					}
				}
				if c, ok := x.(*ssa.Call); ok {
					if target := c.Common().StaticCallee(); target != nil {
						if slot, ok := sinkSlots[target.String()]; ok && slot < len(c.Common().Args) {
							if v := get(c.Common().Args[slot]); v != "" {
								_, l := pos(x.Pos())
								line, _ := strconv.Atoi(l)
								row.Sinks = append(row.Sinks, numSink{b.Index, i, line, target.String(), slot, v})
							}
						}
					}
				}
			}
		}
		check(enc.Encode(row))
	}
}
