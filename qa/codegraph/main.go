// Extract compiler-derived SSA for the packages selected by the Go build.
package main

import (
	"encoding/csv"
	"fmt"
	"go/token"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"

	"golang.org/x/tools/go/packages"
	"golang.org/x/tools/go/ssa"
	"golang.org/x/tools/go/ssa/ssautil"
)

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func n(i int) string { return strconv.Itoa(i) }

type table struct {
	f *os.File
	w *csv.Writer
}

func openTable(dir, name string, header ...string) *table {
	f, err := os.Create(filepath.Join(dir, name+".csv"))
	check(err)
	t := &table{f, csv.NewWriter(f)}
	t.row(header...)
	return t
}
func (t *table) row(v ...string) { check(t.w.Write(v)) }
func (t *table) close()          { t.w.Flush(); check(t.w.Error()); check(t.f.Close()) }

func main() {
	if len(os.Args) != 3 {
		panic("usage: codegraph SOURCE_ROOT OUTPUT_DIR")
	}
	root, err := filepath.Abs(os.Args[1])
	check(err)
	out := os.Args[2]
	check(os.MkdirAll(out, 0755))
	pkgs, err := packages.Load(&packages.Config{Dir: root, Mode: packages.LoadSyntax}, "./...")
	check(err)
	if packages.PrintErrors(pkgs) > 0 {
		panic("package load failed")
	}
	prog, _ := ssautil.Packages(pkgs, ssa.InstantiateGenerics)
	prog.Build()
	selected := map[string]bool{}
	for _, p := range pkgs {
		selected[p.PkgPath] = true
	}
	all := ssautil.AllFunctions(prog)
	var funcs []*ssa.Function
	ids := map[*ssa.Function]string{}
	used := map[string]bool{}
	for f := range all {
		if f.Pkg == nil || !selected[f.Pkg.Pkg.Path()] || f.Syntax() == nil || len(f.Blocks) == 0 || f.Synthetic != "" {
			continue
		}
		id := f.String()
		if used[id] {
			panic("duplicate SSA function " + id)
		}
		used[id] = true
		ids[f] = id
		funcs = append(funcs, f)
	}
	sort.Slice(funcs, func(i, j int) bool { return ids[funcs[i]] < ids[funcs[j]] })
	pos := func(p token.Pos) (string, string) {
		x := prog.Fset.PositionFor(p, false)
		if !x.IsValid() {
			return "", "0"
		}
		rel, e := filepath.Rel(root, x.Filename)
		check(e)
		return filepath.ToSlash(rel), n(x.Line)
	}
	fn := openTable(out, "functions", "id", "package", "name", "path", "line", "blocks", "lexical_parent")
	blocks := openTable(out, "blocks", "function_id", "block", "comment")
	cfg := openTable(out, "cfg", "function_id", "src", "dst")
	inst := openTable(out, "instructions", "function_id", "block", "ordinal", "kind", "path", "line", "text")
	calls := openTable(out, "calls", "caller", "block", "ordinal", "callee", "resolution", "path", "line")
	uses := openTable(out, "defuse", "function_id", "def_block", "def_ordinal", "use_block", "use_ordinal", "operand")
	defer uses.close()
	defer fn.close()
	defer blocks.close()
	defer cfg.close()
	defer inst.close()
	defer calls.close()
	for _, f := range funcs {
		id := ids[f]
		p, start := pos(f.Syntax().Pos())
		fn.row(id, f.Pkg.Pkg.Path(), f.Name(), p, start, n(len(f.Blocks)), ids[f.Parent()])
		type coordinate struct{ block, ordinal int }
		defs := map[ssa.Instruction]coordinate{}
		for _, b := range f.Blocks {
			for i, x := range b.Instrs {
				defs[x] = coordinate{b.Index, i}
			}
		}
		for _, b := range f.Blocks {
			blocks.row(id, n(b.Index), b.Comment)
			for _, succ := range b.Succs {
				cfg.row(id, n(b.Index), n(succ.Index))
			}
			for i, x := range b.Instrs {
				p, l := pos(x.Pos())
				inst.row(id, n(b.Index), n(i), fmt.Sprintf("%T", x), p, l, x.String())
				for j, operand := range x.Operands(nil) {
					if operand == nil {
						continue
					}
					if def, ok := (*operand).(ssa.Instruction); ok {
						if d, ok := defs[def]; ok {
							uses.row(id, n(d.block), n(d.ordinal), n(b.Index), n(i), n(j))
						}
					}
				}
				if c, ok := x.(ssa.CallInstruction); ok {
					target := c.Common().StaticCallee()
					name, kind := "", "indirect"
					if target != nil {
						name = target.String()
						kind = "static_external"
						if target.Pkg != nil && selected[target.Pkg.Pkg.Path()] {
							kind = "static_unmodeled"
						}
						if v, ok := ids[target]; ok {
							name = v
							kind = "static_local"
						}
					} else if c.Common().IsInvoke() {
						name = c.Common().Method.FullName()
						kind = "interface"
					}
					if builtin, ok := c.Common().Value.(*ssa.Builtin); ok {
						name = builtin.Name()
						kind = "builtin"
					}
					calls.row(id, n(b.Index), n(i), strings.TrimSpace(name), kind, p, l)
				}
			}
		}
	}
	fmt.Printf("source functions=%d packages=%d\n", len(funcs), len(pkgs))
}
