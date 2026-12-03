# PasFoto Studio — Aplikasi Web Pembuat Pas Foto Self-Hosted

Aplikasi web self-hosted lengkap untuk membuat pas foto otomatis dari foto biasa:
- **Hapus background otomatis** dengan `rembg` (default `birefnet-portrait`, opsional `isnet-general-use`) + **Alpha Matting** & **Color Decontamination** untuk membersihkan halo di tepi rambut.
- **Pelurusan wajah otomatis** dengan **MediaPipe Face Landmarker** menggunakan transformasi geometris murni (rotate, crop, scale) tanpa AI generatif/diffusion sehingga wajah 100% asli, lengkap dengan slider manual (`-15°` s.d. `+15°`).
- **Auto-crop proporsional** (wajah di tengah, tinggi kepala ~70–80%, margin atas wajar) + kontrol **geser & zoom manual** di preview.
- **Ukuran & DPI fleksibel**: default `3×4 cm` @ `300 DPI` (`354 × 472 px`), preset `2×3`, `3×4`, `4×6 cm`, serta input kustom (`cm` / `mm` & DPI).
- **Ekspor siap cetak**: satu pas foto persis tanpa margin kertas/garis potong, format **JPG (kualitas 95)** atau **PNG**, metadata DPI tertanam, penamaan `pasfoto_{lebar}x{tinggi}cm_{warna}.{ext}`, serta **unduh batch ZIP**.
- **Privasi penuh**: semua pemrosesan berjalan di server lokal Anda; file sementara dihapus otomatis setelah selesai (dan pembersihan berkala maksimal 1 jam).

---

## Struktur Proyek

```text
pasfoto/
├── .env.example
├── docker-compose.yml          # Mode CPU (default)
├── docker-compose.gpu.yml      # Override NVIDIA GPU
├── backend/
│   ├── Dockerfile              # Image CPU
│   ├── Dockerfile.gpu          # Image NVIDIA CUDA GPU
│   ├── entrypoint.sh           # Cache model otomatis lalu jalankan uvicorn
│   ├── requirements.txt
│   ├── requirements-gpu.txt
│   ├── scripts/download_models.py
│   ├── app/
│   │   ├── main.py             # FastAPI app, CORS, cleanup sweeper
│   │   ├── config.py           # Environment settings
│   │   ├── schemas.py          # Pydantic schemas
│   │   ├── api/routes.py       # /api/health, /api/process, /api/process-batch
│   │   ├── core/
│   │   │   ├── geometry.py     # Konversi cm/mm -> px, roll angle, affine rotate
│   │   │   ├── face_detector.py# MediaPipe Face Landmarker
│   │   │   ├── bg_remover.py   # rembg + color decontamination & feathering
│   │   │   ├── cropper.py      # Auto-crop 70-80% + pan/zoom + komposit
│   │   │   └── pipeline.py     # Orkestrasi EXIF -> ekspor DPI
│   │   └── utils/
│   │       ├── errors.py       # Exception berbahasa Indonesia
│   │       └── files.py        # Validasi file, HEX, nama file, cleanup temp
│   └── tests/
│       ├── test_geometry.py    # Unit test konversi cm -> px & sudut kemiringan
│       └── test_files.py       # Unit test penamaan file & validasi HEX
└── frontend/
    ├── Dockerfile
    ├── package.json
    └── src/
        ├── app/                # Next.js App Router (layout, page, globals.css)
        ├── components/         # Header, StepIndicator, Upload, Editor, BeforeAfterSlider, Download
        ├── lib/                # API client & kalkulasi dimensi
        └── types/              # TypeScript interfaces
```

---

## Cara Menjalankan dengan Docker (Direkomendasikan)

### 1. Salin Konfigurasi Environment
```bash
cp .env.example .env
```

### 2. Jalankan Mode CPU (Default)
```bash
docker compose up --build
```
Saat pertama kali dijalankan, backend akan otomatis mengunduh dan menyimpan cache model (`birefnet-portrait`, `isnet-general-use`, `face_landmarker.task`) ke volume Docker `pasfoto_models`. Startup berikutnya langsung cepat tanpa unduh ulang.

### 3. Jalankan Mode NVIDIA GPU (Opsional)
Pastikan [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html) sudah terpasang di host, lalu jalankan:
```bash
docker compose -f docker-compose.yml -f docker-compose.gpu.yml up --build
```

### 4. Akses Aplikasi
- **Frontend UI**: http://localhost:3000
- **Backend API Docs (Swagger)**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/api/health

---

## Cara Menjalankan Lokal (Development Tanpa Docker)

### Backend (Python 3.11+)
```bash
cd backend
python -m venv .venv

# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt

# Pre-download & cache model sekali
python scripts/download_models.py

# Jalankan server FastAPI
uvicorn app.main:app --reload --port 8000
```

### Frontend (Node.js 20+)
```bash
cd frontend
npm install
npm run dev
```

---

## Menjalankan Unit Test

```bash
cd backend
pytest -v
```
Unit test memverifikasi:
- Konversi ukuran `cm` / `mm` ke piksel pada berbagai DPI (termasuk `3×4 cm @ 300 DPI = 354 × 472 px`).
- Perhitungan sudut kemiringan (*roll angle*) dari koordinat pusat kedua mata dan verifikasi bahwa rotasi meluruskan garis mata menjadi horizontal.
- Validasi warna HEX, batas ukuran file, dan format nama file ekspor `pasfoto_{lebar}x{tinggi}cm_{warna}.{ext}`.

---

## Contoh Penggunaan API

### Cek Kesehatan Server
```bash
curl http://localhost:8000/api/health
```

### Proses 1 Foto (`POST /api/process`)
```bash
curl -X POST http://localhost:8000/api/process \
  -F "file=@contoh.jpg" \
  -F "bg_color=#DC143C" \
  -F "width_mm=30" \
  -F "height_mm=40" \
  -F "dpi=300" \
  -F "auto_straighten=true" \
  -F "manual_angle=0" \
  -F "model=birefnet-portrait" \
  -F "alpha_matting=true" \
  -F "format=jpg" \
  --output pasfoto_3x4cm_DC143C.jpg
```

### Proses Banyak Foto (`POST /api/process-batch`)
```bash
curl -X POST http://localhost:8000/api/process-batch \
  -F "files=@foto1.jpg" \
  -F "files=@foto2.png" \
  -F "bg_color=#0000FF" \
  -F "width_mm=30" \
  -F "height_mm=40" \
  -F "dpi=300" \
  -F "format=jpg" \
  --output pasfoto_batch.zip
```
