package main

// Backend API (versi Go) untuk data Fasilitas Publik di Kabupaten Indramayu.
//
// Port dari api.py (FastAPI) memakai HANYA standard library Go:
// net/http, encoding/csv, encoding/json, strconv, strings, sort, math.
//
// Data dibaca dari data/fasilitas_indramayu.csv (hasil analisis.py,
// sumber: OpenStreetMap via Overpass API).
//
// Jalankan dari folder go-api:
//
//	go run .        (server di http://localhost:8080)
//	go build -o indramayu-go-api.exe .

import (
	"encoding/csv"
	"encoding/json"
	"fmt"
	"log"
	"math"
	"net/http"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
)

type Fasilitas struct {
	ID        int     `json:"id"`
	Nama      string  `json:"nama"`
	Amenity   string  `json:"amenity"`
	Kategori  string  `json:"kategori"`
	Grup      string  `json:"grup"`
	Kecamatan string  `json:"kecamatan"`
	Lat       float64 `json:"lat"`
	Lon       float64 `json:"lon"`
	Operator  string  `json:"operator"`
	Agama     string  `json:"agama"`
	OsmID     string  `json:"osm_id"`
}

var FASILITAS []Fasilitas

// cariCSVPath mencari file CSV data relatif terhadap working directory
// (saat dijalankan dari folder go-api maupun root repo) dan relatif
// terhadap lokasi file executable.
func cariCSVPath() string {
	kandidat := []string{
		filepath.Join("..", "data", "fasilitas_indramayu.csv"),
		filepath.Join("data", "fasilitas_indramayu.csv"),
	}
	if exe, err := os.Executable(); err == nil {
		dir := filepath.Dir(exe)
		kandidat = append(kandidat,
			filepath.Join(dir, "..", "data", "fasilitas_indramayu.csv"),
			filepath.Join(dir, "data", "fasilitas_indramayu.csv"),
		)
	}
	for _, p := range kandidat {
		if _, err := os.Stat(p); err == nil {
			return p
		}
	}
	return kandidat[0]
}

func loadFasilitas() ([]Fasilitas, error) {
	path := cariCSVPath()
	f, err := os.Open(path)
	if err != nil {
		return nil, err
	}
	defer f.Close()

	r := csv.NewReader(f)
	r.FieldsPerRecord = -1
	records, err := r.ReadAll()
	if err != nil {
		return nil, err
	}
	if len(records) < 1 {
		return nil, fmt.Errorf("csv kosong: %s", path)
	}

	kolom := map[string]int{}
	for i, nama := range records[0] {
		kolom[strings.TrimSpace(nama)] = i
	}
	ambil := func(row []string, nama string) string {
		idx, ok := kolom[nama]
		if !ok || idx >= len(row) {
			return ""
		}
		return row[idx]
	}

	hasil := make([]Fasilitas, 0, len(records)-1)
	for i, row := range records[1:] {
		lat, _ := strconv.ParseFloat(strings.TrimSpace(ambil(row, "lat")), 64)
		lon, _ := strconv.ParseFloat(strings.TrimSpace(ambil(row, "lon")), 64)
		hasil = append(hasil, Fasilitas{
			ID:        i,
			Nama:      ambil(row, "nama"),
			Amenity:   ambil(row, "amenity"),
			Kategori:  ambil(row, "kategori"),
			Grup:      ambil(row, "grup"),
			Kecamatan: ambil(row, "kecamatan"),
			Lat:       lat,
			Lon:       lon,
			Operator:  ambil(row, "operator"),
			Agama:     ambil(row, "agama"),
			OsmID:     ambil(row, "osm_id"),
		})
	}
	return hasil, nil
}

func tulisJSON(w http.ResponseWriter, status int, data interface{}) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(status)
	json.NewEncoder(w).Encode(data)
}

func root(w http.ResponseWriter, r *http.Request) {
	if r.URL.Path != "/" {
		tulisJSON(w, http.StatusNotFound, map[string]string{"detail": "Tidak ditemukan"})
		return
	}
	tulisJSON(w, http.StatusOK, map[string]interface{}{
		"nama":            "API Fasilitas Publik Indramayu",
		"deskripsi":       "Data fasilitas publik Kabupaten Indramayu dari OpenStreetMap.",
		"versi":           "go",
		"total_fasilitas": len(FASILITAS),
		"endpoints": map[string]string{
			"health":           "GET /health",
			"daftar_fasilitas": "GET /fasilitas?kategori=&grup=&amenity=&kecamatan=&search=&limit=50&offset=0",
			"detail_fasilitas": "GET /fasilitas/{id}",
			"statistik":        "GET /statistik",
			"kategori":         "GET /kategori",
			"dokumentasi":      "GET /docs (versi Python)",
		},
	})
}

func health(w http.ResponseWriter, r *http.Request) {
	tulisJSON(w, http.StatusOK, map[string]interface{}{
		"status":          "ok",
		"total_fasilitas": len(FASILITAS),
	})
}

func daftarFasilitas(w http.ResponseWriter, r *http.Request) {
	q := r.URL.Query()
	kategori := strings.ToLower(q.Get("kategori"))
	grup := strings.ToLower(q.Get("grup"))
	amenity := strings.ToLower(q.Get("amenity"))
	kecamatan := strings.ToLower(q.Get("kecamatan"))
	search := strings.ToLower(q.Get("search"))

	limit := 50
	if v, err := strconv.Atoi(q.Get("limit")); err == nil && v >= 1 {
		limit = v
	}
	if limit > 500 {
		limit = 500
	}
	offset := 0
	if v, err := strconv.Atoi(q.Get("offset")); err == nil && v >= 0 {
		offset = v
	}

	hasil := make([]Fasilitas, 0)
	for _, f := range FASILITAS {
		if kategori != "" && strings.ToLower(f.Kategori) != kategori {
			continue
		}
		if grup != "" && strings.ToLower(f.Grup) != grup {
			continue
		}
		if amenity != "" && strings.ToLower(f.Amenity) != amenity {
			continue
		}
		if kecamatan != "" && strings.ToLower(f.Kecamatan) != kecamatan {
			continue
		}
		if search != "" && !strings.Contains(strings.ToLower(f.Nama), search) {
			continue
		}
		hasil = append(hasil, f)
	}

	total := len(hasil)
	page := make([]Fasilitas, 0)
	if offset < total {
		end := offset + limit
		if end > total {
			end = total
		}
		page = hasil[offset:end]
	}

	tulisJSON(w, http.StatusOK, map[string]interface{}{
		"total":  total,
		"limit":  limit,
		"offset": offset,
		"data":   page,
	})
}

func detailFasilitas(w http.ResponseWriter, r *http.Request) {
	idStr := strings.TrimPrefix(r.URL.Path, "/fasilitas/")
	id, err := strconv.Atoi(idStr)
	if err != nil || id < 0 || id >= len(FASILITAS) {
		tulisJSON(w, http.StatusNotFound, map[string]string{"detail": "Fasilitas tidak ditemukan"})
		return
	}
	for _, f := range FASILITAS {
		if f.ID == id {
			tulisJSON(w, http.StatusOK, f)
			return
		}
	}
	tulisJSON(w, http.StatusNotFound, map[string]string{"detail": "Fasilitas tidak ditemukan"})
}

func hitungPer(key func(Fasilitas) string) map[string]int {
	hitung := map[string]int{}
	for _, f := range FASILITAS {
		k := key(f)
		if k == "" {
			continue
		}
		hitung[k]++
	}
	return hitung
}

// urutkanMap mengembalikan salinan map; JSON object tidak menjamin urutan,
// jadi ini hanya untuk konsistensi internal.
func urutkanMap(m map[string]int) map[string]int {
	keys := make([]string, 0, len(m))
	for k := range m {
		keys = append(keys, k)
	}
	sort.Slice(keys, func(i, j int) bool {
		if m[keys[i]] == m[keys[j]] {
			return keys[i] < keys[j]
		}
		return m[keys[i]] > m[keys[j]]
	})
	out := make(map[string]int, len(m))
	for _, k := range keys {
		out[k] = m[k]
	}
	return out
}

func statistik(w http.ResponseWriter, r *http.Request) {
	bernama := 0
	for _, f := range FASILITAS {
		if f.Nama != "" {
			bernama++
		}
	}
	total := len(FASILITAS)
	persen := 0.0
	if total > 0 {
		persen = math.Round(float64(bernama)/float64(total)*100*10) / 10
	}
	tulisJSON(w, http.StatusOK, map[string]interface{}{
		"total":          total,
		"bernama":        bernama,
		"persen_bernama": persen,
		"per_kategori":   urutkanMap(hitungPer(func(f Fasilitas) string { return f.Kategori })),
		"per_grup":       urutkanMap(hitungPer(func(f Fasilitas) string { return f.Grup })),
		"per_amenity":    urutkanMap(hitungPer(func(f Fasilitas) string { return f.Amenity })),
		"per_kecamatan":  urutkanMap(hitungPer(func(f Fasilitas) string { return f.Kecamatan })),
	})
}

func kategori(w http.ResponseWriter, r *http.Request) {
	hitung := hitungPer(func(f Fasilitas) string { return f.Kategori })
	tulisJSON(w, http.StatusOK, map[string]interface{}{
		"total_kategori": len(hitung),
		"data":           urutkanMap(hitung),
	})
}

func main() {
	data, err := loadFasilitas()
	if err != nil {
		log.Fatalf("gagal membaca data CSV: %v", err)
	}
	FASILITAS = data

	mux := http.NewServeMux()
	mux.HandleFunc("/", root)
	mux.HandleFunc("/health", health)
	mux.HandleFunc("/fasilitas", daftarFasilitas)
	mux.HandleFunc("/fasilitas/", detailFasilitas)
	mux.HandleFunc("/statistik", statistik)
	mux.HandleFunc("/kategori", kategori)

	port := "8080"
	if p := os.Getenv("PORT"); p != "" {
		port = p
	}
	log.Printf("API Fasilitas Publik Indramayu (Go) jalan di http://localhost:%s dengan %d fasilitas", port, len(FASILITAS))
	log.Fatal(http.ListenAndServe(":"+port, mux))
}
