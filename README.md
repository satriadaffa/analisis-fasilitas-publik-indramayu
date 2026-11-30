# Analisis Fasilitas Publik di Kabupaten Indramayu

Project portfolio Data Analyst: mengambil, membersihkan, menganalisis, dan memetakan data fasilitas publik di Kabupaten Indramayu, Jawa Barat, dari OpenStreetMap, lengkap dengan analisis spasial per kecamatan memakai batas wilayah resmi GADM.

## Hasil Utama

- Total fasilitas terpetakan yang dianalisis: **223**
- Fasilitas yang terbukti masuk wilayah resmi Kab. Indramayu hasil spatial join: **166 dari 223**. Sisanya 57 titik berada di kotak bounding box yang ternyata masuk wilayah kabupaten tetangga, ini menunjukkan kenapa analisis berbasis batas wilayah resmi jauh lebih akurat daripada bounding box saja.
- Kategori terbanyak: **Tempat Ibadah**
- Grup terbanyak: **Ibadah**
- Fasilitas yang memiliki nama di OSM: **124 (55.6%)**
- Kecamatan dengan fasilitas terpetakan terbanyak: **Anjatan (31)**
- Dari 31 kecamatan resmi, yang belum ada fasilitasnya terpetakan di OSM: **8 kecamatan** (Bongas, Cantigi, Pasekan, Kroya, Krangkeng, Losarang, Lohbener, Sukra)

## Jumlah per Kategori

| Kategori | Jumlah |
|---|---|
| Tempat Ibadah | 144 |
| Sekolah | 48 |
| Kantor Polisi | 7 |
| Klinik | 7 |
| Rumah Sakit | 5 |
| Perpustakaan | 4 |
| Pasar | 4 |
| Perguruan Tinggi / Akademi | 2 |
| Pemadam Kebakaran | 1 |
| Praktik Dokter | 1 |

## Jumlah per Grup

| Grup | Jumlah |
|---|---|
| Ibadah | 144 |
| Pendidikan | 50 |
| Kesehatan | 13 |
| Keamanan & Darurat | 8 |
| Layanan Publik | 4 |
| Ekonomi | 4 |

## Analisis per Kecamatan

Setiap titik fasilitas dipasangkan ke kecamatannya dengan uji point-in-polygon terhadap batas kecamatan GADM level 3. Tabel lengkap 31 kecamatan ada di `output/tabel_per_kecamatan.csv` (termasuk rincian per grup).

10 kecamatan dengan fasilitas terpetakan terbanyak:

| Kecamatan | Jumlah |
|---|---|
| Anjatan | 31 |
| Kandanghaur | 25 |
| Gabuswetan | 14 |
| KedokanBunder | 13 |
| Indramayu | 10 |
| Jatibarang | 9 |
| Arahan | 8 |
| Gantar | 7 |
| Balongan | 7 |
| Lelea | 5 |

![Chart per kecamatan](output/chart_per_kecamatan.png)

Catatan penting: angka 0 di sebuah kecamatan berarti **belum ada yang memetakan fasilitas di kecamatan itu di OpenStreetMap**, bukan berarti kecamatannya benar-benar tidak punya fasilitas. Justru kesenjangan cakupan pemetaan antar kecamatan ini adalah temuan kualitas data yang penting sebelum data dipakai mengambil keputusan.

## Output

- `data/fasilitas_indramayu.csv` : dataset bersih, sekarang dengan kolom kecamatan hasil spatial join
- `data/kecamatan_indramayu.geojson` : batas 31 kecamatan Kab. Indramayu (filter dari GADM)
- `output/chart_per_kategori.png`, `output/chart_per_grup.png`, `output/chart_per_kecamatan.png`
- `output/tabel_per_kecamatan.csv` : jumlah fasilitas per kecamatan per grup
- `output/peta_fasilitas.html` : peta interaktif choropleth per kecamatan plus titik fasilitas, buka di browser
- `output/ringkasan.json` : ringkasan statistik

![Chart per kategori](output/chart_per_kategori.png)

## Backend API

Dataset di project ini juga disajikan lewat backend API berbasis **FastAPI** (`api.py`), supaya data fasilitas bisa dipakai aplikasi lain, bukan cuma dibaca dari CSV.

Cara menjalankan:

```bash
pip install -r requirements.txt
uvicorn api:app --reload
```

Server jalan di http://127.0.0.1:8000 dan dokumentasi interaktif (Swagger UI) ada di http://127.0.0.1:8000/docs

Endpoint:

| Method | Endpoint | Keterangan |
|---|---|---|
| GET | `/` | Info API dan daftar endpoint |
| GET | `/health` | Cek status server, balikin `{"status": "ok", "total_fasilitas": 223}` |
| GET | `/fasilitas` | Daftar fasilitas. Query opsional: `kategori`, `grup`, `amenity`, `kecamatan`, `search` (cari di nama), `limit` (default 50), `offset` (default 0) |
| GET | `/fasilitas/{id}` | Detail satu fasilitas berdasarkan id (nomor baris di CSV, mulai dari 0) |
| GET | `/statistik` | Ringkasan: total, jumlah bernama, dan jumlah per kategori, per grup, per amenity, dan per kecamatan |

Contoh:

```bash
curl http://127.0.0.1:8000/health
curl "http://127.0.0.1:8000/fasilitas?grup=Pendidikan&limit=5"
curl "http://127.0.0.1:8000/fasilitas?kecamatan=Indramayu"
curl "http://127.0.0.1:8000/fasilitas?search=pasar"
curl http://127.0.0.1:8000/fasilitas/0
curl http://127.0.0.1:8000/statistik
```

Setiap fasilitas memiliki field: `id`, `nama`, `amenity`, `kategori`, `grup`, `kecamatan`, `lat`, `lon`, `operator`, `agama`, `osm_id`.

Catatan: section ini ditambahkan manual. Kalau `analisis.py` dijalankan ulang, README akan dibuat ulang oleh script dan section Backend API ini perlu ditambahkan lagi.

## Cara Menjalankan Ulang

```bash
pip install -r requirements.txt
python analisis.py
```

Script mengambil data fasilitas terbaru dari Overpass API, mengunduh batas kecamatan GADM (dicache di folder data), melakukan spatial join, lalu memperbarui semua output dan README ini.

## Sumber dan Catatan Data

- Fasilitas: OpenStreetMap (lisensi ODbL), via Overpass API, bounding box perkiraan Kab. Indramayu (-6.65, 107.85) sampai (-6.15, 108.55).
- Batas kecamatan: GADM versi 4.1 level 3, difilter untuk NAME_2 = Indramayu, menghasilkan 31 kecamatan.
- Keterbatasan: OSM adalah data kontribusi sukarelawan, jadi angka di sini adalah fasilitas yang **terpetakan**, bukan jumlah resmi. Kelengkapan nama 55.6%, dan cakupan antar kecamatan sangat timpang seperti terlihat di analisis per kecamatan.

## Kaitan dengan Kota Cerdas

Analisis spasial per kecamatan seperti ini adalah fondasi perencanaan kota cerdas berbasis bukti: sebaran layanan pendidikan, kesehatan, dan darurat bisa dibandingkan antar wilayah administratif, dan wilayah dengan data atau layanan yang masih tipis bisa diprioritaskan, baik untuk pemetaan maupun pembangunan.

---
Dibuat oleh Satria Daffa (satriadaffa), mahasiswa Sistem Informasi Kota Cerdas, Politeknik Negeri Indramayu.

---

## Backend API — Versi Go

Selain versi Python (`api.py`, FastAPI, port 8000), API yang sama juga
dibangun ulang memakai **Go dengan standard library saja** (`net/http`,
`encoding/csv`, `encoding/json`) tanpa framework eksternal. Kodenya ada di
folder `go-api/` dan datanya tetap dibaca dari
`data/fasilitas_indramayu.csv`.

Cara menjalankan (dari folder `go-api/`):

```bash
cd go-api
go run .
# atau build dulu:
go build -o indramayu-go-api.exe .
./indramayu-go-api.exe
```

Server versi Go berjalan di **port 8080** (`http://localhost:8080`),
jadi bisa jalan bersamaan dengan versi Python di port 8000.

Endpointnya sama persis dengan versi Python:

| Endpoint | Keterangan |
|---|---|
| `GET /` | Info API dan daftar endpoint |
| `GET /health` | Status server dan total fasilitas |
| `GET /fasilitas` | Daftar fasilitas, filter `kategori`, `grup`, `amenity`, `kecamatan`, `search`, plus `limit`/`offset` |
| `GET /fasilitas/{id}` | Detail satu fasilitas berdasarkan nomor baris (0-based) |
| `GET /statistik` | Ringkasan jumlah per kategori, grup, amenity, dan kecamatan |
| `GET /kategori` | Daftar kategori dan jumlah fasilitas per kategori |

Contoh:

```bash
curl http://localhost:8080/health
curl "http://localhost:8080/fasilitas?kecamatan=Indramayu&limit=5"
curl http://localhost:8080/kategori
```
