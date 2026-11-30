"""
Backend API untuk data Fasilitas Publik di Kabupaten Indramayu.

Data dibaca dari data/fasilitas_indramayu.csv (hasil analisis.py,
sumber: OpenStreetMap via Overpass API).

Jalankan:
    uvicorn api:app --reload

Dokumentasi interaktif (Swagger UI) tersedia di /docs setelah server jalan.
"""
from collections import Counter
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Query

BASE = Path(__file__).resolve().parent
CSV_PATH = BASE / "data" / "fasilitas_indramayu.csv"


def load_fasilitas() -> list[dict]:
    """Baca CSV dan ubah jadi list of dict. id = nomor baris (0-based)."""
    df = pd.read_csv(CSV_PATH, keep_default_na=False)
    ada_kecamatan = "kecamatan" in df.columns
    records = []
    for idx, row in df.iterrows():
        records.append(
            {
                "id": int(idx),
                "nama": str(row["nama"]),
                "amenity": str(row["amenity"]),
                "kategori": str(row["kategori"]),
                "grup": str(row["grup"]),
                "kecamatan": str(row["kecamatan"]) if ada_kecamatan else "",
                "lat": float(row["lat"]),
                "lon": float(row["lon"]),
                "operator": str(row["operator"]),
                "agama": str(row["agama"]),
                "osm_id": str(row["osm_id"]),
            }
        )
    return records


FASILITAS = load_fasilitas()

app = FastAPI(
    title="API Fasilitas Publik Indramayu",
    description="Menyajikan data fasilitas publik Kabupaten Indramayu "
    "dari OpenStreetMap (dataset hasil project analisis-fasilitas-publik-indramayu).",
    version="1.0.0",
)


@app.get("/")
def root():
    return {
        "nama": "API Fasilitas Publik Indramayu",
        "deskripsi": "Data fasilitas publik Kabupaten Indramayu dari OpenStreetMap.",
        "total_fasilitas": len(FASILITAS),
        "endpoints": {
            "health": "GET /health",
            "daftar_fasilitas": "GET /fasilitas?kategori=&grup=&amenity=&kecamatan=&search=&limit=50&offset=0",
            "detail_fasilitas": "GET /fasilitas/{id}",
            "statistik": "GET /statistik",
            "dokumentasi": "GET /docs",
        },
    }


@app.get("/health")
def health():
    return {"status": "ok", "total_fasilitas": len(FASILITAS)}


@app.get("/fasilitas")
def daftar_fasilitas(
    kategori: str | None = None,
    grup: str | None = None,
    amenity: str | None = None,
    kecamatan: str | None = None,
    search: str | None = None,
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    hasil = FASILITAS
    if kategori:
        hasil = [f for f in hasil if f["kategori"].lower() == kategori.lower()]
    if grup:
        hasil = [f for f in hasil if f["grup"].lower() == grup.lower()]
    if amenity:
        hasil = [f for f in hasil if f["amenity"].lower() == amenity.lower()]
    if kecamatan:
        hasil = [f for f in hasil if f["kecamatan"].lower() == kecamatan.lower()]
    if search:
        hasil = [f for f in hasil if search.lower() in f["nama"].lower()]

    total = len(hasil)
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "data": hasil[offset : offset + limit],
    }


@app.get("/fasilitas/{fasilitas_id}")
def detail_fasilitas(fasilitas_id: int):
    for f in FASILITAS:
        if f["id"] == fasilitas_id:
            return f
    raise HTTPException(status_code=404, detail="Fasilitas tidak ditemukan")


@app.get("/statistik")
def statistik():
    per_kategori = Counter(f["kategori"] for f in FASILITAS)
    per_grup = Counter(f["grup"] for f in FASILITAS)
    per_amenity = Counter(f["amenity"] for f in FASILITAS)
    per_kecamatan = Counter(f["kecamatan"] for f in FASILITAS if f["kecamatan"])
    bernama = sum(1 for f in FASILITAS if f["nama"])
    total = len(FASILITAS)
    return {
        "total": total,
        "bernama": bernama,
        "persen_bernama": round(bernama / total * 100, 1) if total else 0,
        "per_kategori": dict(per_kategori.most_common()),
        "per_grup": dict(per_grup.most_common()),
        "per_amenity": dict(per_amenity.most_common()),
        "per_kecamatan": dict(per_kecamatan.most_common()),
    }

@app.get("/kategori")
def daftar_kategori():
    hitung = Counter(f["kategori"] for f in FASILITAS)
    return {"total_kategori": len(hitung), "data": dict(hitung.most_common())}