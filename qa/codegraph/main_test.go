package main

import (
	"encoding/csv"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func TestWholeGraphFixture(t *testing.T) {
	root := t.TempDir()
	write := func(name, text string) {
		t.Helper()
		if err := os.WriteFile(filepath.Join(root, name), []byte(text), 0600); err != nil {
			t.Fatal(err)
		}
	}
	write("go.mod", "module fixture\n\ngo 1.27.3\n")
	write("main.go", `package main
type I interface { Work(int) int }
type T struct{}
func (T) Work(x int) int { return add(x) }
func add(x int) int { return x+1 }
func run(i I, x int) int { return i.Work(add(x)) }
func main(){ _ = run(T{},2) }
`)
	out := filepath.Join(root, "out")
	cmd := exec.Command("go", "run", "-mod=readonly", ".", root, out)
	if b, err := cmd.CombinedOutput(); err != nil {
		t.Fatalf("%v: %s", err, b)
	}
	read := func(name string) [][]string {
		t.Helper()
		f, e := os.Open(filepath.Join(out, name+".csv"))
		if e != nil {
			t.Fatal(e)
		}
		defer f.Close()
		r, e := csv.NewReader(f).ReadAll()
		if e != nil {
			t.Fatal(e)
		}
		return r[1:]
	}
	found := false
	for _, r := range read("dynamic") {
		if r[0] == "fixture.run" && r[3] == "(fixture.T).Work" && r[4] == "local" {
			found = true
		}
	}
	if !found {
		t.Fatal("missing interface candidate")
	}
	kinds := map[string]bool{}
	for _, r := range read("boundary") {
		if r[0] == "fixture.run" && r[3] == "fixture.add" {
			kinds[r[4]] = true
		}
	}
	for _, k := range []string{"argument", "parameter", "return", "result", "call_kind"} {
		if !kinds[k] {
			t.Errorf("missing boundary %s", k)
		}
	}
}

func TestErrorFlowFixture(t *testing.T) {
	root := t.TempDir()
	if err := os.WriteFile(filepath.Join(root, "go.mod"), []byte("module errfixture\n\ngo 1.27.3\n"), 0600); err != nil {
		t.Fatal(err)
	}
	src := `package errfixture
func leaf() (int,error) { return 1,nil }
func wrap() error { _,err:=leaf();return err }
func relay() error { return wrap() }
func drop(){ _=relay() }
func checked() bool { return wrap()!=nil }
func ignoredTuple(){ _,_=leaf() }
`
	if err := os.WriteFile(filepath.Join(root, "source.go"), []byte(src), 0600); err != nil {
		t.Fatal(err)
	}
	out := filepath.Join(root, "out")
	if b, e := exec.Command("go", "run", "-mod=readonly", ".", root, out).CombinedOutput(); e != nil {
		t.Fatalf("%v %s", e, b)
	}
	f, e := os.Open(filepath.Join(out, "error_results.csv"))
	if e != nil {
		t.Fatal(e)
	}
	defer f.Close()
	rows, e := csv.NewReader(f).ReadAll()
	if e != nil {
		t.Fatal(e)
	}
	got := map[string]string{}
	for _, r := range rows[1:] {
		got[r[0]] = r[8]
	}
	for k, v := range map[string]string{"errfixture.wrap": "RETURNED", "errfixture.relay": "RETURNED", "errfixture.drop": "UNUSED", "errfixture.checked": "USED", "errfixture.ignoredTuple": "UNUSED"} {
		if got[k] != v {
			t.Errorf("%s got %q want %q", k, got[k], v)
		}
	}
	sql, e := os.ReadFile("error_flow.sql")
	if e != nil {
		t.Fatal(e)
	}
	cmd := exec.Command("duckdb", "-bail", "-csv", ":memory:")
	cmd.Dir = out
	cmd.Stdin = strings.NewReader(string(sql) + "\nSELECT origin_function,discard_function FROM forwarded_error_discards WHERE origin_function='errfixture.wrap' AND discard_function='errfixture.drop';")
	if b, e := cmd.CombinedOutput(); e != nil || !strings.Contains(string(b), "errfixture.wrap,errfixture.drop") {
		t.Fatalf("missing transitive discard: %v %s", e, b)
	}

}
