// Go: net/http + encoding/json, stdlib only. Go has no SQLite in its stdlib (needs mattn/go-sqlite3 with cgo or
// modernc.org/sqlite), so this server does the dense part only; the FTS cost is listed separately in RESULT.md.
package main

import (
	"encoding/binary"
	"encoding/json"
	"math"
	"net/http"
	"os"
	"sort"
)

const dim = 768

func load(p string) []float32 {
	b, _ := os.ReadFile(p)
	v := make([]float32, len(b)/4)
	for i := range v {
		v[i] = math.Float32frombits(binary.LittleEndian.Uint32(b[i*4:]))
	}
	return v
}

func main() {
	var m []float32
	novec := len(os.Args) > 2 && os.Args[2] == "--novec"
	if !novec {
		m = load("vectors.f32")
	}
	q := load("query.f32")[:dim]
	n := len(m) / dim
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("content-type", "application/json")
		w.Write([]byte(`{"ok":true}`))
	})
	http.HandleFunc("/search", func(w http.ResponseWriter, r *http.Request) {
		type hit struct {
			I int     `json:"i"`
			S float32 `json:"s"`
		}
		best := make([]hit, 0, 11)
		for i := 0; i < n; i++ {
			row := m[i*dim : (i+1)*dim]
			var s float32
			for d, x := range row {
				s += x * q[d]
			}
			if len(best) < 10 || s > best[len(best)-1].S {
				best = append(best, hit{i, s})
				sort.Slice(best, func(a, b int) bool { return best[a].S > best[b].S })
				if len(best) > 10 {
					best = best[:10]
				}
			}
		}
		w.Header().Set("content-type", "application/json")
		json.NewEncoder(w).Encode(map[string]any{"fts": []any{}, "dense": best})
	})
	http.ListenAndServe("127.0.0.1:"+os.Args[1], nil)
}
