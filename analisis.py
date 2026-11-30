"""
Analisis Fasilitas Publik di Kabupaten Indramayu
Data: OpenStreetMap via Overpass API (diambil ulang setiap script dijalankan)
"""
import json, time, sys
from pathlib import Path
import requests
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import folium
from folium.plugins import MarkerCluster

BASE = Path(__file__).resolve().parent
DATA_DIR = BASE / "data"
OUT_DIR = BASE / "output"
DATA_DIR.mkdir(exist_ok=True)
OUT_DIR.mkdir(exist_ok=True)

# Bounding box perkiraan wilayah Kabupaten Indramayu, Jawa Barat
BBOX = (-6.65, 107.85, -6.15, 108.55)  # south, west, north, east

AMENITIES = "school|university|college|hospital|clinic|doctors|pharmacy|place_of_worship|marketplace|police|fire_station|library"
QUERY = f"""
[out:json][timeout:120];
(
  node["amenity"~"{AMENITIES}"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["amenity"~"{AMENITIES}"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
);
out center tags;
"""
ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
HEADERS = {"User-Agent": "satriadaffa-portfolio/1.0 (portfolio analisis data fasilitas publik)"}

LABEL = {
    "school": "Sekolah", "university": "Universitas", "college": "Perguruan Tinggi / Akademi",
    "hospital": "Rumah Sakit", "clinic": "Klinik", "doctors": "Praktik Dokter", "pharmacy": "Apotek",
    "place_of_worship": "Tempat Ibadah", "marketplace": "Pasar", "police": "Kantor Polisi",
    "fire_station": "Pemadam Kebakaran", "library": "Perpustakaan",
}
GRUP = {
    "school": "Pendidikan", "university": "Pendidikan", "college": "Pendidikan",
    "hospital": "Kesehatan", "clinic": "Kesehatan", "doctors": "Kesehatan", "pharmacy": "Kesehatan",
    "place_of_worship": "Ibadah", "marketplace": "Ekonomi",
    "police": "Keamanan & Darurat", "fire_station": "Keamanan & Darurat", "library": "Layanan Publik",
}
WARNA = {"Pendidikan": "blue", "Kesehatan": "red", "Ibadah": "purple",
         "Ekonomi": "orange", "Keamanan & Darurat": "darkred", "Layanan Publik": "green"}

def fetch():
    last_err = None
    for attempt in range(1, 7):
        url = ENDPOINTS[(attempt - 1) % len(ENDPOINTS)]
        try:
            print(f"[fetch] percobaan {attempt} via {url}")
            r = requests.post(url, data={"data": QUERY}, headers=HEADERS, timeout=180)
            if r.status_code == 200 and r.text.strip().startswith("{"):
                return r.json()
            last_err = f"HTTP {r.status_code}: {r.text[:120]}"
            print(f"[fetch] gagal: {last_err}")
        except Exception as e:
            last_err = str(e)
            print(f"[fetch] error: {last_err}")
        time.sleep(10 * attempt)
    raise SystemExit(f"Semua percobaan Overpass gagal. Error terakhir: {last_err}")

def main():
    raw = fetch()
    rows = []
    for el in raw.get("elements", []):
        tags = el.get("tags", {})
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        if lat is None or lon is None:
            continue
        amenity = tags.get("amenity")
        rows.append({
            "nama": tags.get("name", ""),
            "amenity": amenity,
            "kategori": LABEL.get(amenity, amenity),
            "grup": GRUP.get(amenity, "Lainnya"),
            "lat": lat, "lon": lon,
            "operator": tags.get("operator", ""),
            "agama": tags.get("religion", ""),
            "osm_id": f"{el['type']}/{el['id']}",
        })
    df = pd.DataFrame(rows).sort_values(["grup", "kategori", "nama"]).reset_index(drop=True)
    csv_path = DATA_DIR / "fasilitas_indramayu.csv"
    df.to_csv(csv_path, index=False)
    print(f"[data] {len(df)} fasilitas tersimpan ke {csv_path}")

    per_kategori = df["kategori"].value_counts()
    per_grup = df["grup"].value_counts()

    # Chart 1: jumlah per kategori
    plt.figure(figsize=(10, 5))
    per_kategori.sort_values().plot.barh(color="#2b7bbb")
    plt.xlabel("Jumlah fasilitas terpetakan")
    plt.title("Fasilitas Publik Terpetakan per Kategori, Kab. Indramayu (OSM)")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "chart_per_kategori.png", dpi=150)
    plt.close()

    # Chart 2: jumlah per grup
    plt.figure(figsize=(8, 5))
    per_grup.sort_values().plot.barh(color="#e67e22")
    plt.xlabel("Jumlah fasilitas terpetakan")
    plt.title("Fasilitas Publik Terpetakan per Grup, Kab. Indramayu (OSM)")
    plt.tight_layout()
    plt.savefig(OUT_DIR / "chart_per_grup.png", dpi=150)
    plt.close()

    # Peta interaktif
    center = [df["lat"].mean(), df["lon"].mean()]
    m = folium.Map(location=center, zoom_start=10)
    cluster = MarkerCluster().add_to(m)
    for _, row in df.iterrows():
        nama = row["nama"] if row["nama"] else "(tanpa nama di OSM)"
        folium.CircleMarker(
            location=[row["lat"], row["lon"]], radius=5,
            color=WARNA.get(row["grup"], "gray"), fill=True, fill_opacity=0.8,
            popup=f"<b>{nama}</b><br>{row['kategori']} ({row['grup']})",
            tooltip=f"{row['kategori']}: {nama}",
        ).add_to(cluster)
    m.save(OUT_DIR / "peta_fasilitas.html")
    print(f"[peta] tersimpan ke {OUT_DIR / 'peta_fasilitas.html'}")

    bernama = int((df["nama"] != "").sum())
    ringkasan = {
        "total": int(len(df)),
        "bernama": bernama,
        "persen_bernama": round(bernama / len(df) * 100, 1) if len(df) else 0,
        "per_kategori": {k: int(v) for k, v in per_kategori.items()},
        "per_grup": {k: int(v) for k, v in per_grup.items()},
        "kategori_terbanyak": per_kategori.index[0] if len(per_kategori) else "",
        "grup_terbanyak": per_grup.index[0] if len(per_grup) else "",
        "lat_min": float(df["lat"].min()), "lat_max": float(df["lat"].max()),
        "lon_min": float(df["lon"].min()), "lon_max": float(df["lon"].max()),
    }
    (OUT_DIR / "ringkasan.json").write_text(json.dumps(ringkasan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(ringkasan, indent=2, ensure_ascii=False))

    # README otomatis dengan angka asli hasil analisis
    kat_lines = "\n".join(f"| {k} | {v} |" for k, v in per_kategori.items())
    grup_lines = "\n".join(f"| {k} | {v} |" for k, v in per_grup.items())
    readme = f"""# Analisis Fasilitas Publik di Kabupaten Indramayu

Project portfolio Data Analyst: mengambil, membersihkan, menganalisis, dan memetakan data fasilitas publik di Kabupaten Indramayu, Jawa Barat, dari OpenStreetMap.

## Hasil Utama

- Total fasilitas terpetakan yang dianalisis: **{ringkasan['total']}**
- Kategori terbanyak: **{ringkasan['kategori_terbanyak']}**
- Grup terbanyak: **{ringkasan['grup_terbanyak']}**
- Fasilitas yang memiliki nama di OSM: **{bernama} ({ringkasan['persen_bernama']}%)**

## Jumlah per Kategori

| Kategori | Jumlah |
|---|---|
{kat_lines}

## Jumlah per Grup

| Grup | Jumlah |
|---|---|
{grup_lines}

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
- Wilayah: bounding box perkiraan Kab. Indramayu ({BBOX[0]}, {BBOX[1]}) sampai ({BBOX[2]}, {BBOX[3]}).
- Keterbatasan: OSM adalah data hasil kontribusi sukarelawan, jadi jumlah di sini adalah fasilitas yang **terpetakan di OSM**, bukan jumlah resmi seluruh fasilitas di Indramayu. Kelengkapan nama baru {ringkasan['persen_bernama']}%, dan cakupan pemetaan bisa berbeda antar wilayah. Analisis ini menunjukkan pola dari data yang tersedia, bukan sensus resmi.

## Kaitan dengan Kota Cerdas

Pemetaan fasilitas publik berbasis data terbuka seperti ini adalah fondasi layanan kota cerdas: pemerintah dan warga bisa melihat sebaran pendidikan, kesehatan, dan layanan darurat, lalu mengidentifikasi wilayah yang cakupannya masih tipis.

---
Dibuat oleh Satria Daffa (satriadaffa), mahasiswa Sistem Informasi Kota Cerdas, Politeknik Negeri Indramayu.
"""
    (BASE / "README.md").write_text(readme, encoding="utf-8")
    print("[readme] README.md diperbarui")

if __name__ == "__main__":
    main()
