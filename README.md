# Toko Audio Data Warehouse (PT Nada Nusantara Audio)

Proyek **Data Warehouse & Business Intelligence** untuk studi kasus **Toko Audio Omnichannel** menggunakan **PostgreSQL**, **Python ETL**, **Docker**, dan **Metabase**.

## Arsitektur Singkat
- **OLTP (`oltp` schema):** Data operasional toko audio (produk IEM, Headphone, DAC/Amp, Speaker, Mic, pelanggan, toko, dan transaksi penjualan).
- **File Sumber (`data/raw/`):** `supplier_catalog.csv` (harga modal USD/IDR & supplier), `sales_targets.csv` (target penjualan bulanan), dan `kaggle_audio_sales.csv` (dataset penjualan audio format Kaggle *Electronics Store Sales / Sales Product Data* yang otomatis dikonversi dari USD ke IDR).
- **Third-Party API:** Mengambil kurs live `USD -> IDR` dari `https://open.er-api.com/v6/latest/USD` (dengan fallback otomatis jika offline).
- **ETL Pipeline (`etl/`):** Extract (OOP) -> Transform (Cleansing, Konversi Kurs, Margin) -> Load (Star Schema ke `dwh` schema).
- **Visualisasi:** **Metabase** pada `http://localhost:3000` dan **Streamlit Dashboard** (`dashboard/app.py`) pada `http://localhost:8501`.
- **Dokumen Desain UTS:** Tersedia lengkap di [`docs/DOKUMEN_DESAIN_DWH_UTS.md`](docs/DOKUMEN_DESAIN_DWH_UTS.md).

## Struktur Folder
```text
toko-audio-dwh/
├── data/raw/
│   ├── kaggle_audio_sales.csv
│   ├── sales_targets.csv
│   └── supplier_catalog.csv
├── docs/
│   └── DOKUMEN_DESAIN_DWH_UTS.md
├── etl/
│   ├── config.py
│   ├── extractors.py
│   ├── transformer.py
│   ├── loader.py
│   └── run_etl.py
├── sql/
│   ├── 01_init_oltp.sql
│   └── 02_init_dwh.sql
├── .env.example
├── .gitignore
├── docker-compose.yml
└── requirements.txt
```

## Cara Menjalankan Proyek

### 1. Jalankan Docker
File `.env` sudah dikonfigurasi dengan port `5433` agar tidak bentrok dengan PostgreSQL lokal di port `5432` (jika mengkloning dari GitHub, salin `.env.example` menjadi `.env` terlebih dahulu):
```powershell
docker compose up -d
```
Tunggu hingga container `toko_audio_postgres` berstatus *healthy* dan `toko_audio_metabase` aktif di `http://localhost:3000`.

### 2. Cek Database dari pgAdmin di Laptop (Opsional)
Gunakan **Register Server** di pgAdmin dengan detail berikut:
- **Host:** `localhost`
- **Port:** `5433`
- **Database:** `toko_audio_db`
- **Username:** `admin_audio`
- **Password:** `audio_secret_123`

### 2. Jalankan Pipeline ETL (Python)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python etl\run_etl.py
```

### 3. Hubungkan ke Metabase
1. Buka `http://localhost:3000` di browser.
2. Selesaikan setup awal Metabase.
3. Tambahkan koneksi database **PostgreSQL**:
   - **Host:** `postgres` (nama service di Docker Compose)
   - **Port:** `5432`
   - **Database name:** `toko_audio_db`
   - **Username:** `admin_audio`
   - **Password:** `audio_secret_123`
4. Gunakan tabel pada skema **`dwh`** (`fact_sales`, `fact_sales_target`, `dim_product`, `dim_store`, `dim_customer`, `dim_date`) untuk membuat dashboard.

### 5. Jalankan Dashboard Streamlit (Lokal & Deploy via GitHub)
**Lokal:**
```powershell
streamlit run dashboard\app.py
```
Dashboard terbuka di `http://localhost:8501`.

**Deploy ke Streamlit Community Cloud (via GitHub):**
1. Push seluruh repositori ini ke GitHub.
2. Buka [share.streamlit.io](https://share.streamlit.io) → **Create app** → pilih repositori GitHub Anda.
3. Isi **Main file path** dengan: `dashboard/app.py`.
4. *(Opsional untuk koneksi database live di cloud)*: Pada menu **Advanced settings → Secrets**, masukkan `DATABASE_URL` dari PostgreSQL Cloud (seperti Neon / Supabase / Railway) sesuai contoh di `.streamlit/secrets.toml.example`. Jika belum diisi, dashboard otomatis berjalan dalam **Mode Demo** menggunakan snapshot data proyek.
