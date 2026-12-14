# Dokumen Desain Data Warehouse (UTS Business Intelligence)
## Studi Kasus: PT Nada Nusantara Audio (Toko Audio Omnichannel)

---

## Lembar Persetujuan
- **Mata Kuliah:** Business Intelligence (UTS)
- **Jenis Tugas:** Tugas Individu
- **Nama Mahasiswa:** [Isi Nama Anda]
- **NIM:** [Isi NIM Anda]
- **Dosen Pengampu:** [Isi Nama Dosen]
- **Status:** Menunggu Tanda Tangan Persetujuan

---

## BAB 1: Pendahuluan, Urgensi, dan Arsitektur Data Warehouse

### 1.1 Profil Singkat Perusahaan
**PT Nada Nusantara Audio** adalah perusahaan ritel perlengkapan audio (*audiophile & pro-audio*) yang menjual produk seperti In-Ear Monitor (IEM), Headphone, DAC & Amplifier, Speaker Studio/Portable, serta Mikrofon dari berbagai merek global (Sony, Sennheiser, Moondrop, Audio-Technica, JBL, FiiO, Shure). Penjualan dilakukan secara *omnichannel* melalui toko fisik (Jakarta, Bandung, Surabaya), situs web resmi (*E-Commerce*), dan *Marketplace*.

### 1.2 Urgensi Pembuatan Data Warehouse
Saat ini, data operasional perusahaan tersebar di beberapa sistem yang terpisah (*data silos*):
1. **Database OLTP** hanya dioptimalkan untuk transaksi cepat (*insert/update* pesanan harian), sehingga query analitik berat (misalnya agregasi margin multi-bulan per kategori dan cabang) berisiko memperlambat sistem kasir/POS.
2. **Data pengadaan dan target penjualan** masih disimpan oleh tim terkait dalam dokumen file terpisah (`CSV`/`Excel`), sehingga manajemen kesulitan membandingkan realisasi penjualan terhadap target secara otomatis.
3. **Fluktuasi kurs mata uang asing (USD ke IDR)** memengaruhi Harga Pokok Penjualan (HPP) barang audio impor, namun data kurs belum terintegrasi otomatis ke dalam laporan margin.

Oleh karena itu, dibutuhkan **Data Warehouse** terpusat dengan pendekatan **Kimball (Bottom-Up / Star Schema)** karena:
- Fokus langsung pada proses bisnis utama (penjualan dan pencapaian target).
- Struktur tabel fakta dan dimensi sangat mudah dipahami oleh divisi bisnis dan optimal untuk visualisasi di **Metabase**.
- Mendukung pengembangan bertahap dari UTS (desain) menuju UAS (implementasi penuh).

### 1.3 Arsitektur Keseluruhan Data Warehouse
```mermaid
flowchart LR
    subgraph Sources["Sumber Data (Data Sources)"]
        OLTP[("PostgreSQL OLTP\n(schema: oltp)")]
        CSV["Dokumen File\n(supplier_catalog.csv\nsales_targets.csv)"]
        API["API Pihak Ketiga\n(Exchange Rate API\nUSD -> IDR)"]
    end

    subgraph ETL["ETL Pipeline (Python 3.12 + Pandas)"]
        EXT["Extract\n(OLTP, File, REST API)"]
        TRF["Transform\n(Cleansing, Konversi Kurs,\nSurrogate Key, Margin)"]
        LOD["Load\n(Full Dim & Batch Fact)"]
        EXT --> TRF --> LOD
    end

    subgraph Storage["Data Warehouse Storage"]
        DWH[("PostgreSQL DWH\n(schema: dwh - Star Schema)")]
    end

    subgraph BI["Business Intelligence & Delivery"]
        MB["Metabase Dashboard\n(Port 3000)"]
    end

    OLTP --> EXT
    CSV --> EXT
    API --> EXT
    LOD --> DWH
    DWH --> MB
```

### 1.4 Teknologi yang Digunakan (Bab 1)
- **Containerization:** Docker & Docker Compose (menjalankan PostgreSQL dan Metabase secara terisolasi dan portabel).
- **IDE & Version Control:** Visual Studio Code (VS Code) dan GitHub untuk pengembangan serta kolaborasi kode.
- **Database Engine:** PostgreSQL 16 (memisahkan skema `oltp` dan `dwh`).

---

## BAB 2: Kebutuhan Bisnis, Divisi, dan Tata Kelola Data (Data Ownership)

### 2.1 Kebutuhan Bisnis yang Dipecahkan
1. **Analisis Penjualan & Margin Keuntungan:** Mengetahui total *gross revenue*, *net revenue*, dan *gross margin* per kategori audio, merek, dan toko setelah memperhitungkan kurs USD-IDR.
2. **Evaluasi Target vs Realisasi:** Memantau pencapaian target penjualan bulanan per cabang dan kategori produk.
3. **Analisis Performa Channel Penjualan:** Membandingkan kontribusi *Offline Store*, *E-Commerce*, dan *Marketplace*.
4. **Segmentasi Pelanggan & Garansi:** Memahami pola belanja segmen *Audiophile*, *Studio Pro*, dan *Regular*, serta melacak produk dengan tingkat pengembalian (*Returned*) tinggi.

### 2.2 Matriks Kebutuhan Data, Divisi, dan Data Owner

| No | Kebutuhan Bisnis | Data yang Dibutuhkan di DWH | Divisi Pengguna | Data Owner (Penanggung Jawab) | Tanggung Jawab Data Owner |
|---|---|---|---|---|---|
| 1 | Tren penjualan & performa channel | `fact_sales`, `dim_store`, `dim_date` | Sales & Marketing | **Head of Sales & Omnichannel** | Menjamin keakuratan data transaksi toko, status order, dan target penjualan cabang. |
| 2 | Analisis profitabilitas & HPP | `fact_sales`, `dim_product`, kurs API | Finance & Accounting | **Finance & Tax Manager** | Memvalidasi harga jual, diskon, HPP supplier, serta standar konversi kurs USD-IDR. |
| 3 | Evaluasi pemasok & stok kategori | `dim_product` (`supplier_name`, `cost_price_idr`) | Warehouse & Procurement | **Procurement & Inventory Lead** | Memperbarui katalog supplier (`supplier_catalog.csv`) dan *lead time* pengadaan. |
| 4 | Analisis segmen pelanggan & retur | `dim_customer`, `fact_sales` (`order_status`) | Customer Service & Warranty | **Customer Experience Manager** | Menjaga kualitas master data pelanggan, segmentasi, dan pencatatan status retur/garansi. |
| 5 | Ketersediaan, jadwal, & integritas ETL | Seluruh tabel `dwh.*` dan log ETL | IT / Data Engineering | **Data Engineering Lead** | Mengelola pipeline ETL, skema PostgreSQL, backup, serta hak akses Metabase. |

### 2.3 Teknologi yang Digunakan (Bab 2)
- **Metabase Collections & RBAC:** Mengelompokkan dashboard berdasarkan divisi (Sales, Finance, Procurement) dengan pembatasan akses sesuai *Data Owner*.
- **GitHub Markdown & Data Dictionary:** Dokumentasi definisi metrik, tabel, dan penanggung jawab data secara terstruktur.

---

## BAB 3: Sumber Data (OLTP, Dokumen File, dan API Pihak Ketiga)

### 3.1 Sumber Data OLTP (`schema: oltp` di PostgreSQL)
Sistem operasional toko menyimpan data transaksi ternormalisasi pada tabel:
- `oltp.stores`: Master toko fisik dan channel online (`store_id`, `store_code`, `store_name`, `city`, `channel_type`).
- `oltp.categories` & `oltp.brands`: Klasifikasi produk audio (IEM, Headphone, DAC & Amp, Speaker, Mic) dan merek (Sony, Sennheiser, Moondrop, dll.).
- `oltp.products`: Master SKU produk, harga jual IDR, stok, dan masa garansi.
- `oltp.customers`: Master pelanggan beserta segmen (`Regular`, `Audiophile`, `Studio Pro`).
- `oltp.orders` & `oltp.order_items`: Header transaksi dan detail item per transaksi.

### 3.2 Sumber Data Dokumen File (`CSV` / `Excel`)
1. `data/raw/supplier_catalog.csv`: Berisi pemetaan `sku`, `supplier_name`, `cost_currency` (`USD`/`IDR`), `cost_price`, `lead_time_days`, dan `last_restock_date`. File ini dikelola oleh tim Procurement.
2. `data/raw/sales_targets.csv`: Berisi target omzet bulanan (`year_month`, `store_code`, `category_name`, `target_revenue_idr`) dari tim Finance & Sales.

### 3.3 Sumber Data API Pihak Ketiga
- **Open Exchange Rates API (`https://open.er-api.com/v6/latest/USD`):** Digunakan untuk mengambil kurs konversi **USD ke IDR** secara dinamis saat proses ETL berjalan, karena sebagian besar produk audio impor dibeli dalam USD. Pipeline juga menyediakan *fallback rate* (`16000.0`) jika terjadi gangguan jaringan.

### 3.4 Teknologi yang Digunakan (Bab 3)
- **PostgreSQL 16 (`oltp` schema):** Penyimpanan relasional transaksional.
- **CSV / OpenPyXL (Excel):** Pertukaran data tabular dari divisi non-teknis.
- **REST API (HTTP/JSON via Python `requests`):** Integrasi data eksternal kurs mata uang.

---

## BAB 4: Desain ETL (Extract, Transform, Load), Jadwal, dan Tools

### 4.1 Desain Proses Extract (Class Diagram & Object Diagram)
Proses Extract dirancang menggunakan pendekatan *Object-Oriented Programming (OOP)* agar modular dan mudah diperluas jika ada sumber data baru.

#### Class Diagram (Extract Architecture)
```mermaid
classDiagram
    class BaseExtractor {
        <<abstract>>
        +String source_name
        +extract(**kwargs)* DataFrame
        +validate_schema(df, required_cols) void
    }

    class PostgresOLTPExtractor {
        +Engine engine
        +extract(query, last_updated) DataFrame
    }

    class FileExtractor {
        +Path file_path
        +extract(sheet_name) DataFrame
    }

    class RestAPIExtractor {
        +String endpoint_url
        +float fallback_rate
        +extract(timeout_sec) DataFrame
    }

    class ETLPipeline {
        +run_pipeline() void
    }

    BaseExtractor <|-- PostgresOLTPExtractor
    BaseExtractor <|-- FileExtractor
    BaseExtractor <|-- RestAPIExtractor
    ETLPipeline ..> PostgresOLTPExtractor : uses
    ETLPipeline ..> FileExtractor : uses
    ETLPipeline ..> RestAPIExtractor : uses
```

#### Object Diagram (Runtime Instances saat Eksekusi ETL)
```mermaid
flowchart TB
    pipe["run_pipeline : ETLPipeline"]
    oltp_ext["oltp_ext : PostgresOLTPExtractor\nsource_name = 'PostgresOLTP'"]
    sup_ext["supplier_ext : FileExtractor\nfile_path = 'data/raw/supplier_catalog.csv'"]
    tgt_ext["target_ext : FileExtractor\nfile_path = 'data/raw/sales_targets.csv'"]
    api_ext["api_ext : RestAPIExtractor\nendpoint_url = 'https://open.er-api.com/v6/latest/USD'"]

    pipe --> oltp_ext
    pipe --> sup_ext
    pipe --> tgt_ext
    pipe --> api_ext
```

### 4.2 Proses dan Standar Transformasi (Transform)
Standar transformasi yang diterapkan pada `etl/transformer.py`:
1. **Data Cleansing & Standarisasi Teks:** Menghapus spasi berlebih (`.str.strip()`), menyeragamkan kapitalisasi nama kota dan pelanggan (`.str.title()`).
2. **Handling Missing Values:** Mengisi `supplier_name` kosong dengan `'Unknown Supplier'`, `line_discount_idr` kosong dengan `0`, dan estimasi HPP default `70%` dari harga jual jika SKU belum terdaftar di katalog supplier.
3. **Konversi Mata Uang (Currency Standardization):** Jika `cost_currency == 'USD'`, maka `cost_price_idr = round(cost_price * usd_to_idr, 2)`.
4. **Pembentukan Surrogate Key & Date Key:** Menghasilkan `date_key` berformat integer `YYYYMMDD` serta memetakan *natural key* (`product_id`, `customer_id`, `store_id`) ke *surrogate key* DWH.
5. **Kalkulasi Metrik Bisnis (Derived Metrics):**
   - `gross_revenue_idr = quantity * unit_price_idr`
   - `net_revenue_idr = gross_revenue_idr - discount_idr`
   - `total_cost_idr = quantity * cost_price_idr`
   - `gross_margin_idr = net_revenue_idr - total_cost_idr`

### 4.3 Strategi Load & Jadwal ETL
- **Strategi Load (Hybrid: Full Load + Batch Incremental Upsert):**
  - **Tabel Dimensi (`dim_date`, `dim_store`, `dim_customer`, `dim_product`):** Menggunakan strategi **Full Load / Upsert (`ON CONFLICT ... DO UPDATE`)** karena jumlah baris master relatif kecil dan perubahan atribut (seperti harga modal atau segmen pelanggan) perlu langsung diperbarui (SCD Type 1).
  - **Tabel Fakta (`fact_sales`, `fact_sales_target`):** Menggunakan strategi **Batch Incremental Upsert** berbasis kunci unik sumber (`order_item_id_src`) agar data transaksi baru masuk secara efisien tanpa duplikasi apabila pipeline dijalankan ulang (*idempotent*).
- **Jadwal ETL:** Dijalankan secara terjadwal setiap hari pukul **02:00 WIB** (*daily batch*) menggunakan *scheduler* (Cron / Windows Task Scheduler).
  - **Alasan:** Pukul 02:00 WIB merupakan jam *off-peak* (toko fisik tutup dan trafik e-commerce minimal), sehingga proses ETL tidak mengganggu performa transaksi OLTP dan laporan pagi di Metabase sudah mutakhir saat jam kerja dimulai.

### 4.4 Tools yang Digunakan dan Alasannya (Bab 4)
| Komponen | Tools Pilihan | Alasan Pemilihan |
|---|---|---|
| Bahasa Pemrograman | **Python 3.12** | Kaya ekosistem data (*Pandas*, *SQLAlchemy*, *Requests*), sintaks bersih, dan mudah dipelihara. |
| Library Transformasi | **Pandas & OpenPyXL** | Cepat untuk manipulasi data tabular, penggabungan multi-sumber, dan membaca CSV/Excel. |
| Konektor Database | **SQLAlchemy + Psycopg2** | Mendukung eksekusi SQL terparameter dan *batch upsert* ke PostgreSQL dengan aman. |
| Container & Server | **Docker & Docker Compose** | Menjamin keseragaman lingkungan (*reproducible*) antara laptop pengembang dan server. |
| IDE & Repository | **VS Code & GitHub** | Memudahkan *debugging*, manajemen versi kode, serta dokumentasi proyek. |

---

## BAB 5: Desain Penyimpanan Data Warehouse (Star Schema)

### 5.1 Skema Star Schema (`schema: dwh`)
```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "date_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_STORE ||--o{ FACT_SALES : "store_key"
    DIM_STORE ||--o{ FACT_SALES_TARGET : "store_key"

    DIM_DATE {
        int date_key PK
        date full_date
        varchar day_of_week
        int month_num
        varchar month_name
        int quarter_num
        int year_num
        boolean is_weekend
    }

    DIM_PRODUCT {
        serial product_key PK
        int product_id_src
        varchar sku
        varchar product_name
        varchar category_name
        varchar brand_name
        varchar supplier_name
        numeric unit_price_idr
        numeric cost_price_idr
    }

    DIM_CUSTOMER {
        serial customer_key PK
        int customer_id_src
        varchar customer_code
        varchar full_name
        varchar city
        varchar segment
    }

    DIM_STORE {
        serial store_key PK
        int store_id_src
        varchar store_code
        varchar store_name
        varchar city
        varchar channel_type
    }

    FACT_SALES {
        serial sales_key PK
        int order_item_id_src
        int date_key FK
        int product_key FK
        int customer_key FK
        int store_key FK
        varchar order_status
        varchar payment_method
        int quantity
        numeric net_revenue_idr
        numeric total_cost_idr
        numeric gross_margin_idr
        numeric usd_to_idr_rate
    }

    FACT_SALES_TARGET {
        serial target_key PK
        varchar year_month
        int store_key FK
        varchar category_name
        numeric target_revenue_idr
    }
```

### 5.2 Pemetaan Tabel terhadap Kebutuhan Bisnis
- `dwh.fact_sales` (Grain: 1 baris per item transaksi): Menjawab kebutuhan analisis omzet, diskon, HPP, dan margin bersih.
- `dwh.fact_sales_target`: Menjawab perbandingan target bulanan vs realisasi aktual per toko dan kategori.
- `dwh.dim_product`: Menggabungkan data produk OLTP dengan supplier & harga modal dari CSV.
- `dwh.dim_store`, `dwh.dim_customer`, `dwh.dim_date`: Mendukung filter waktu, wilayah, channel, dan segmen pelanggan.

### 5.3 Teknologi yang Digunakan (Bab 5)
- **PostgreSQL 16 (`dwh` schema):** Mendukung tipe data presisi `NUMERIC(14,2)` untuk nilai Rupiah, *B-Tree Index* pada kolom `date_key`, `product_key`, `store_key`, `customer_key` untuk mempercepat *join* dan agregasi di Metabase.

---

## BAB 6: Visualisasi Data (Metabase) dan Deployment

### 6.1 Rancangan Dashboard Metabase
Dashboard **"NNA Audio Executive & Sales Overview"** dirancang menampilkan:
1. **KPI Scorecard:** Total Net Revenue, Total Gross Margin, Total Unit Terjual, dan Rata-rata Nilai Order.
2. **Tren Penjualan Bulanan (Line Chart):** Pergerakan *Net Revenue* vs *Gross Margin* dari `dim_date` dan `fact_sales`.
3. **Top Produk & Brand Audio (Bar Chart):** Peringkat merek dan SKU terlaris.
4. **Kontribusi Channel Penjualan (Pie/Donut Chart):** Perbandingan *Offline Store*, *E-Commerce*, dan *Marketplace*.
5. **Realisasi vs Target Penjualan (Table / Combo Chart):** Perbandingan `fact_sales` terhadap `fact_sales_target`.

### 6.2 Teknologi yang Digunakan (Bab 6)
- **Metabase (`metabase/metabase:latest`):** Platform BI *open-source* berbasis web di Docker (port `3000`) yang terhubung langsung ke skema `dwh` PostgreSQL.
- **Docker Compose & GitHub:** Orkestrasi *multi-container* dan penyimpanan repositori proyek secara publik/privat di GitHub.
