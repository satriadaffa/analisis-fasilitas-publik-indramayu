# Analisis Fasilitas Publik di Kabupaten Indramayu

Project portfolio Data Analyst: mengambil, membersihkan, menganalisis, dan memetakan data fasilitas publik di Kabupaten Indramayu, Jawa Barat, dari OpenStreetMap.

## Hasil Utama

- Total fasilitas terpetakan yang dianalisis: **223**
- Kategori terbanyak: **Tempat Ibadah**
- Grup terbanyak: **Ibadah**
- Fasilitas yang memiliki nama di OSM: **124 (55.6%)**

## Jumlah per Kategori

| Kategori | Jumlah |
|---|---|
| Tempat Ibadah | 144 |
| Sekolah | 48 |
| Kantor Polisi | 7 |
| Klinik | 7 |
| Rumah Sakit | 5 |
| Pasar | 4 |
| Perpustakaan | 4 |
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
| Ekonomi | 4 |
| Layanan Publik | 4 |

## Output

- `data/fasilitas_indramayu.csv` : dataset bersih hasil pengambilan data
- `output/chart_per_kategori.png` : grafik jumlah fasilitas per kategori
- `output/chart_per_grup.png` : grafik jumlah fasilitas per grup
- `output/peta_fasilitas.html` : peta interaktif, buka di browser
- `output/ringkasan.json` : ringkasan statistik

![Chart per kategori](output/chart_per_kategori.png)

## Cara Menjalankan Ulang

```bash
pip install -r requirements.txt
python analisis.py
```

Script akan mengambil data terbaru dari Overpass API, memperbarui dataset, grafik, peta, dan README ini.

## Sumber dan Catatan Data

- Sumber: OpenStreetMap (lisensi ODbL), diambil via Overpass API.
- Wilayah: bounding box perkiraan Kab. Indramayu (-6.65, 107.85) sampai (-6.15, 108.55).
- Keterbatasan: OSM adalah data hasil kontribusi sukarelawan, jadi jumlah di sini adalah fasilitas yang **terpetakan di OSM**, bukan jumlah resmi seluruh fasilitas di Indramayu. Kelengkapan nama baru 55.6%, dan cakupan pemetaan bisa berbeda antar wilayah. Analisis ini menunjukkan pola dari data yang tersedia, bukan sensus resmi.

## Kaitan dengan Kota Cerdas

Pemetaan fasilitas publik berbasis data terbuka seperti ini adalah fondasi layanan kota cerdas: pemerintah dan warga bisa melihat sebaran pendidikan, kesehatan, dan layanan darurat, lalu mengidentifikasi wilayah yang cakupannya masih tipis.

---
Dibuat oleh Satria Daffa (satriadaffa), mahasiswa Sistem Informasi Kota Cerdas, Politeknik Negeri Indramayu.
