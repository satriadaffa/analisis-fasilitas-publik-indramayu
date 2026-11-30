"""
Analisis Fasilitas Publik di Kabupaten Indramayu (v2)
Data fasilitas: OpenStreetMap via Overpass API
Data batas kecamatan: GADM 4.1 level 3 (Kecamatan), difilter untuk Kab. Indramayu
"""
import json, time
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

BBOX = (-6.65, 107.85, -6.15, 108.55)  # south, west, north, east (perkiraan Kab. Indramayu)
GADM_URL = "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_IDN_3.json"
GADM_CACHE = DATA_DIR / "gadm41_IDN_3.json"
KEC_GEOJSON = DATA_DIR / "kecamatan_indramayu.geojson"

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

def fetch_osm():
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

def load_kecamatan():
    """Download GADM level 3 se-Indonesia (cache), filter Kab. Indramayu, simpan GeoJSON kecilnya."""
    if not GADM_CACHE.exists():
        print("[gadm] download batas kecamatan se-Indonesia dari GADM...")
        r = requests.get(GADM_URL, headers=HEADERS, timeout=300)
        r.raise_for_status()
        GADM_CACHE.write_bytes(r.content)
    gadm = json.loads(GADM_CACHE.read_text(encoding="utf-8"))
    feats = [f for f in gadm["features"] if f["properties"].get("NAME_2") == "Indramayu"]
    fc = {"type": "FeatureCollection", "features": feats}
    KEC_GEOJSON.write_text(json.dumps(fc), encoding="utf-8")
    print(f"[gadm] {len(feats)} kecamatan Indramayu tersimpan ke {KEC_GEOJSON}")
    return feats

def point_in_ring(lon, lat, ring):
    inside = False
    n = len(ring)
    j = n - 1
    for i in range(n):
        xi, yi = ring[i][0], ring[i][1]
        xj, yj = ring[j][0], ring[j][1]
        if ((yi > lat) != (yj > lat)) and (lon < (xj - xi) * (lat - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside

def point_in_polygon(lon, lat, polygon):
    # polygon: list of rings, ring pertama batas luar, sisanya lubang
    if not point_in_ring(lon, lat, polygon[0]):
        return False
    for hole in polygon[1:]:
        if point_in_ring(lon, lat, hole):
            return False
    return True

def cari_kecamatan(lon, lat, feats):
    for f in feats:
        geom = f["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polys:
            if point_in_polygon(lon, lat, poly):
                return f["properties"].get("NAME_3")
    return ""

def warna_choropleth(total):
    if total >= 20: return "#08306b"
    if total >= 10: return "#2171b5"
    if total >= 5: return "#6baed6"
    if total >= 1: return "#c6dbef"
    return "#f1f1f1"

def main():
    raw = fetch_osm()
    feats_kec = load_kecamatan()
    nama_kec_resmi = sorted(f["properties"]["NAME_3"] for f in feats_kec)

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
            "kecamatan": cari_kecamatan(lon, lat, feats_kec),
            "lat": lat, "lon": lon,
            "operator": tags.get("operator", ""),
            "agama": tags.get("religion", ""),
            "osm_id": f"{el['type']}/{el['id']}",
        })
    df = pd.DataFrame(rows).sort_values(["kecamatan", "grup", "kategori", "nama"]).reset_index(drop=True)
    csv_path = DATA_DIR / "fasilitas_indramayu.csv"
    df.to_csv(csv_path, index=False)
    print(f"[data] {len(df)} fasilitas tersimpan ke {csv_path}")

    per_kategori = df["kategori"].value_counts()
    per_grup = df["grup"].value_counts()

    # Analisis per kecamatan: semua 31 kecamatan resmi, termasuk yang 0 terpetakan
    hitung_kec = df[df["kecamatan"] != ""]["kecamatan"].value_counts()
    per_kecamatan = pd.Series({k: int(hitung_kec.get(k, 0)) for k in nama_kec_resmi}).sort_values(ascending=False)
    tabel_kec = pd.crosstab(df[df["kecamatan"] != ""]["kecamatan"], df[df["kecamatan"] != ""]["grup"])
    tabel_kec = tabel_kec.reindex(nama_kec_resmi).fillna(0).astype(int)
    tabel_kec["Total"] = tabel_kec.sum(axis=1)
    tabel_kec = tabel_kec.sort_values("Total", ascending=False)
    tabel_kec.to_csv(OUT_DIR / "tabel_per_kecamatan.csv")
    print("[kecamatan] tabel per kecamatan tersimpan")

    # Chart 1 dan 2 (kategori dan grup)
    plt.figure(figsize=(10, 5))
    per_kategori.sort_values().plot.barh(color="#2b7bbb")
    plt.xlabel("Jumlah fasilitas terpetakan")
    plt.title("Fasilitas Publik Terpetakan per Kategori, Kab. Indramayu (OSM)")
    plt.tight_layout(); plt.savefig(OUT_DIR / "chart_per_kategori.png", dpi=150); plt.close()

    plt.figure(figsize=(8, 5))
    per_grup.sort_values().plot.barh(color="#e67e22")
    plt.xlabel("Jumlah fasilitas terpetakan")
    plt.title("Fasilitas Publik Terpetakan per Grup, Kab. Indramayu (OSM)")
    plt.tight_layout(); plt.savefig(OUT_DIR / "chart_per_grup.png", dpi=150); plt.close()

    # Chart 3: per kecamatan
    plt.figure(figsize=(10, 9))
    per_kecamatan.sort_values().plot.barh(color="#238b45")
    plt.xlabel("Jumlah fasilitas terpetakan di OSM")
    plt.title("Fasilitas Terpetakan per Kecamatan, Kab. Indramayu (dari 31 kecamatan)")
    plt.tight_layout(); plt.savefig(OUT_DIR / "chart_per_kecamatan.png", dpi=150); plt.close()

    # Peta: choropleth kecamatan + marker fasilitas
    center = [df["lat"].mean(), df["lon"].mean()]
    m = folium.Map(location=center, zoom_start=10)
    geojson_kec = json.loads(KEC_GEOJSON.read_text(encoding="utf-8"))
    for feat in geojson_kec["features"]:
        nama = feat["properties"]["NAME_3"]
        feat["properties"]["total_fasilitas"] = int(per_kecamatan.get(nama, 0))
    folium.GeoJson(
        geojson_kec,
        name="Batas Kecamatan (warna = jumlah fasilitas terpetakan)",
        style_function=lambda f: {
            "fillColor": warna_choropleth(f["properties"]["total_fasilitas"]),
            "color": "#333333", "weight": 1, "fillOpacity": 0.55,
        },
        tooltip=folium.GeoJsonTooltip(fields=["NAME_3", "total_fasilitas"], aliases=["Kecamatan:", "Fasilitas terpetakan:"]),
    ).add_to(m)
    cluster = MarkerCluster(name="Titik Fasilitas").add_to(m)
    for _, row in df.iterrows():
        nama = row["nama"] if row["nama"] else "(tanpa nama di OSM)"
        folium.CircleMarker(
            location=[row["lat"], row["lon"]], radius=5,
            color=WARNA.get(row["grup"], "gray"), fill=True, fill_opacity=0.8,
            popup=f"<b>{nama}</b><br>{row['kategori']} ({row['grup']})<br>Kec. {row['kecamatan'] or '-'}",
            tooltip=f"{row['kategori']}: {nama}",
        ).add_to(cluster)
    folium.LayerControl().add_to(m)
    m.save(OUT_DIR / "peta_fasilitas.html")
    print(f"[peta] tersimpan ke {OUT_DIR / 'peta_fasilitas.html'}")

    bernama = int((df["nama"] != "").sum())
    masuk_kec = int((df["kecamatan"] != "").sum())
    kec_kosong = [k for k, v in per_kecamatan.items() if v == 0]
    ringkasan = {
        "total": int(len(df)),
        "bernama": bernama,
        "persen_bernama": round(bernama / len(df) * 100, 1) if len(df) else 0,
        "per_kategori": {k: int(v) for k, v in per_kategori.items()},
        "per_grup": {k: int(v) for k, v in per_grup.items()},
        "kategori_terbanyak": per_kategori.index[0] if len(per_kategori) else "",
        "grup_terbanyak": per_grup.index[0] if len(per_grup) else "",
        "jumlah_kecamatan_resmi": len(nama_kec_resmi),
        "fasilitas_masuk_wilayah_kecamatan": masuk_kec,
        "per_kecamatan": {k: int(v) for k, v in per_kecamatan.items()},
        "kecamatan_terbanyak": per_kecamatan.index[0] if len(per_kecamatan) else "",
        "kecamatan_kosong_di_osm": kec_kosong,
        "lat_min": float(df["lat"].min()), "lat_max": float(df["lat"].max()),
        "lon_min": float(df["lon"].min()), "lon_max": float(df["lon"].max()),
    }
    (OUT_DIR / "ringkasan.json").write_text(json.dumps(ringkasan, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(ringkasan, indent=2, ensure_ascii=False))

    kat_lines = "\n".join(f"| {k} | {v} |" for k, v in per_kategori.items())
    grup_lines = "\n".join(f"| {k} | {v} |" for k, v in per_grup.items())
    kec_top = per_kecamatan.head(10)
    kec_lines = "\n".join(f"| {k} | {v} |" for k, v in kec_top.items())
    kosong_str = ", ".join(kec_kosong) if kec_kosong else "tidak ada"
    readme = f"""# Analisis Fasilitas Publik di Kabupaten Indramayu

Project portfolio Data Analyst: mengambil, membersihkan, menganalisis, dan memetakan data fasilitas publik di Kabupaten Indramayu, Jawa Barat, dari OpenStreetMap, lengkap dengan analisis spasial per kecamatan memakai batas wilayah resmi GADM.

## Hasil Utama

- Total fasilitas terpetakan yang dianalisis: **{ringkasan['total']}**
- Fasilitas yang terbukti masuk wilayah resmi Kab. Indramayu hasil spatial join: **{masuk_kec} dari {ringkasan['total']}**. Sisanya berada di kotak bounding box yang ternyata masuk wilayah kabupaten tetangga, ini menunjukkan kenapa analisis berbasis batas wilayah resmi jauh lebih akurat daripada bounding box saja.
- Kategori terbanyak: **{ringkasan['kategori_terbanyak']}**
- Grup terbanyak: **{ringkasan['grup_terbanyak']}**
- Fasilitas yang memiliki nama di OSM: **{bernama} ({ringkasan['persen_bernama']}%)**
- Kecamatan dengan fasilitas terpetakan terbanyak: **{ringkasan['kecamatan_terbanyak']} ({int(per_kecamatan.iloc[0])})**
- Dari {len(nama_kec_resmi)} kecamatan resmi, yang belum ada fasilitasnya terpetakan di OSM: **{len(kec_kosong)} kecamatan** ({kosong_str})

## Jumlah per Kategori

| Kategori | Jumlah |
|---|---|
{kat_lines}

## Jumlah per Grup

| Grup | Jumlah |
|---|---|
{grup_lines}

## Analisis per Kecamatan

Setiap titik fasilitas dipasangkan ke kecamatannya dengan uji point-in-polygon terhadap batas kecamatan GADM level 3. Tabel lengkap 31 kecamatan ada di `output/tabel_per_kecamatan.csv` (termasuk rincian per grup).

10 kecamatan dengan fasilitas terpetakan terbanyak:

| Kecamatan | Jumlah |
|---|---|
{kec_lines}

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

## Cara Menjalankan Ulang

```bash
pip install -r requirements.txt
python analisis.py
```

Script mengambil data fasilitas terbaru dari Overpass API, mengunduh batas kecamatan GADM (dicache di folder data), melakukan spatial join, lalu memperbarui semua output dan README ini.

## Sumber dan Catatan Data

- Fasilitas: OpenStreetMap (lisensi ODbL), via Overpass API, bounding box perkiraan Kab. Indramayu ({BBOX[0]}, {BBOX[1]}) sampai ({BBOX[2]}, {BBOX[3]}).
- Batas kecamatan: GADM versi 4.1 level 3, difilter untuk NAME_2 = Indramayu, menghasilkan {len(nama_kec_resmi)} kecamatan.
- Keterbatasan: OSM adalah data kontribusi sukarelawan, jadi angka di sini adalah fasilitas yang **terpetakan**, bukan jumlah resmi. Kelengkapan nama {ringkasan['persen_bernama']}%, dan cakupan antar kecamatan sangat timpang seperti terlihat di analisis per kecamatan.

## Kaitan dengan Kota Cerdas

Analisis spasial per kecamatan seperti ini adalah fondasi perencanaan kota cerdas berbasis bukti: sebaran layanan pendidikan, kesehatan, dan darurat bisa dibandingkan antar wilayah administratif, dan wilayah dengan data atau layanan yang masih tipis bisa diprioritaskan, baik untuk pemetaan maupun pembangunan.

---
Dibuat oleh Satria Daffa (satriadaffa), mahasiswa Sistem Informasi Kota Cerdas, Politeknik Negeri Indramayu.
"""
    (BASE / "README.md").write_text(readme, encoding="utf-8")
    print("[readme] README.md diperbarui")

if __name__ == "__main__":
    main()
