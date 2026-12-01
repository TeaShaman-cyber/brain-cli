package main

import (
	"encoding/csv"
	"os"
	"os/exec"
	"path/filepath"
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
