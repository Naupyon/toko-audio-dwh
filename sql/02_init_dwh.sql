-- ============================================================
-- 02_init_dwh.sql
-- Skema Data Warehouse (Kimball Star Schema) - PT Nada Nusantara Audio
-- ============================================================

CREATE SCHEMA IF NOT EXISTS dwh;

-- 1. Dimension: Date
CREATE TABLE IF NOT EXISTS dwh.dim_date (
    date_key INT PRIMARY KEY, -- Format YYYYMMDD
    full_date DATE UNIQUE NOT NULL,
    day_of_week VARCHAR(15) NOT NULL,
    day_num INT NOT NULL,
    month_num INT NOT NULL,
    month_name VARCHAR(15) NOT NULL,
    quarter_num INT NOT NULL,
    year_num INT NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

-- 2. Dimension: Product (Enriched with Category, Brand, & Supplier Cost)
CREATE TABLE IF NOT EXISTS dwh.dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id_src INT UNIQUE NOT NULL,
    sku VARCHAR(30) NOT NULL,
    product_name VARCHAR(120) NOT NULL,
    category_name VARCHAR(60) NOT NULL,
    brand_name VARCHAR(60) NOT NULL,
    brand_country VARCHAR(50),
    supplier_name VARCHAR(100),
    unit_price_idr NUMERIC(14, 2) NOT NULL,
    cost_price_idr NUMERIC(14, 2) NOT NULL,
    warranty_months INT NOT NULL,
    is_active BOOLEAN NOT NULL,
    etl_loaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. Dimension: Customer
CREATE TABLE IF NOT EXISTS dwh.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id_src INT UNIQUE NOT NULL,
    customer_code VARCHAR(30) NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    city VARCHAR(60),
    segment VARCHAR(30) NOT NULL,
    registered_at DATE NOT NULL,
    etl_loaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Dimension: Store / Channel
CREATE TABLE IF NOT EXISTS dwh.dim_store (
    store_key SERIAL PRIMARY KEY,
    store_id_src INT UNIQUE NOT NULL,
    store_code VARCHAR(20) NOT NULL,
    store_name VARCHAR(100) NOT NULL,
    city VARCHAR(60) NOT NULL,
    channel_type VARCHAR(30) NOT NULL,
    etl_loaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 5. Fact: Sales (Grain: 1 baris per item dalam setiap transaksi order)
CREATE TABLE IF NOT EXISTS dwh.fact_sales (
    sales_key SERIAL PRIMARY KEY,
    order_item_id_src INT UNIQUE NOT NULL,
    order_number VARCHAR(35) NOT NULL,
    date_key INT NOT NULL REFERENCES dwh.dim_date(date_key),
    product_key INT NOT NULL REFERENCES dwh.dim_product(product_key),
    customer_key INT NOT NULL REFERENCES dwh.dim_customer(customer_key),
    store_key INT NOT NULL REFERENCES dwh.dim_store(store_key),
    order_status VARCHAR(30) NOT NULL,
    payment_method VARCHAR(40) NOT NULL,
    quantity INT NOT NULL,
    unit_price_idr NUMERIC(14, 2) NOT NULL,
    discount_idr NUMERIC(14, 2) NOT NULL,
    gross_revenue_idr NUMERIC(14, 2) NOT NULL,
    net_revenue_idr NUMERIC(14, 2) NOT NULL,
    total_cost_idr NUMERIC(14, 2) NOT NULL,
    gross_margin_idr NUMERIC(14, 2) NOT NULL,
    usd_to_idr_rate NUMERIC(12, 2) NOT NULL,
    etl_loaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 6. Fact: Monthly Store Sales Target vs Actual (untuk Metabase KPI)
CREATE TABLE IF NOT EXISTS dwh.fact_sales_target (
    target_key SERIAL PRIMARY KEY,
    year_month VARCHAR(7) NOT NULL, -- Format YYYY-MM
    store_key INT NOT NULL REFERENCES dwh.dim_store(store_key),
    category_name VARCHAR(60) NOT NULL,
    target_revenue_idr NUMERIC(16, 2) NOT NULL,
    etl_loaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (year_month, store_key, category_name)
);

-- Index untuk mempercepat query analitik di Metabase
CREATE INDEX IF NOT EXISTS idx_fact_sales_date ON dwh.fact_sales(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_product ON dwh.fact_sales(product_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_store ON dwh.fact_sales(store_key);
CREATE INDEX IF NOT EXISTS idx_fact_sales_customer ON dwh.fact_sales(customer_key);
