package fixture

import (
	"io"
	"math"
)

func SafeAdd(x int64) int64 {
	if x == math.MaxInt64 {
		return x
	}
	return x + 1
}
func UnsafeAdd(x int64) int64 { return x + 1 }
func AlwaysWrap() int64       { x := int64(math.MaxInt64); return x + 1 }
func SafeRange(a []int) int {
	n := 0
	for i := range a {
		n = i + 1
	}
	return n
}
func SafeLoop() int64 {
	i := int64(0)
	for i < 1000 {
		i++
	}
	return i
}
func UnsafeLoop(n int64) int64 {
	i := int64(0)
	for i <= n {
		i++
	}
	return i
}
func SafeNil(p *int) int {
	if p == nil {
		return 0
	}
	return *p
}
func AlwaysNil() int { var p *int; return *p }
func SafeDiv(x, y int) int {
	if y == 0 {
		return 0
	}
	return x / y
}
func UnsafeDiv(x, y int) int                    { return x / y }
func BoundedDirect(r io.Reader) ([]byte, error) { return io.ReadAll(io.LimitReader(r, 10)) }
func BoundedAlias(r io.Reader) ([]byte, error)  { x := io.LimitReader(r, 10); return io.ReadAll(x) }
func Unbounded(r io.Reader) ([]byte, error)     { return io.ReadAll(r) }
