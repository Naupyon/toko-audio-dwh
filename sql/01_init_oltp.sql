-- ============================================================
-- 01_init_oltp.sql
-- Skema OLTP (Operational Database) - PT Nada Nusantara Audio
-- ============================================================

CREATE SCHEMA IF NOT EXISTS oltp;

CREATE TABLE IF NOT EXISTS oltp.stores (
    store_id SERIAL PRIMARY KEY,
    store_code VARCHAR(20) UNIQUE NOT NULL,
    store_name VARCHAR(100) NOT NULL,
    city VARCHAR(60) NOT NULL,
    channel_type VARCHAR(30) NOT NULL, -- 'Offline Store', 'E-Commerce', 'Marketplace'
    opened_date DATE NOT NULL
);

CREATE TABLE IF NOT EXISTS oltp.categories (
    category_id SERIAL PRIMARY KEY,
    category_name VARCHAR(60) UNIQUE NOT NULL,
    description TEXT
);

CREATE TABLE IF NOT EXISTS oltp.brands (
    brand_id SERIAL PRIMARY KEY,
    brand_name VARCHAR(60) UNIQUE NOT NULL,
    country_origin VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS oltp.products (
    product_id SERIAL PRIMARY KEY,
    sku VARCHAR(30) UNIQUE NOT NULL,
    product_name VARCHAR(120) NOT NULL,
    category_id INT NOT NULL REFERENCES oltp.categories(category_id),
    brand_id INT NOT NULL REFERENCES oltp.brands(brand_id),
    unit_price_idr NUMERIC(14, 2) NOT NULL,
    stock_qty INT NOT NULL DEFAULT 0,
    warranty_months INT NOT NULL DEFAULT 12,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS oltp.customers (
    customer_id SERIAL PRIMARY KEY,
    customer_code VARCHAR(30) UNIQUE NOT NULL,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    phone VARCHAR(25),
    city VARCHAR(60),
    segment VARCHAR(30) NOT NULL DEFAULT 'Regular', -- 'Regular', 'Audiophile', 'Studio Pro'
    registered_at DATE NOT NULL,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS oltp.orders (
    order_id SERIAL PRIMARY KEY,
    order_number VARCHAR(35) UNIQUE NOT NULL,
    customer_id INT NOT NULL REFERENCES oltp.customers(customer_id),
    store_id INT NOT NULL REFERENCES oltp.stores(store_id),
    order_date TIMESTAMP NOT NULL,
    order_status VARCHAR(30) NOT NULL, -- 'Completed', 'Cancelled', 'Returned'
    payment_method VARCHAR(40) NOT NULL, -- 'QRIS', 'Credit Card', 'Bank Transfer', 'E-Wallet', 'Cash'
    shipping_cost_idr NUMERIC(12, 2) NOT NULL DEFAULT 0,
    discount_idr NUMERIC(12, 2) NOT NULL DEFAULT 0,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS oltp.order_items (
    order_item_id SERIAL PRIMARY KEY,
    order_id INT NOT NULL REFERENCES oltp.orders(order_id) ON DELETE CASCADE,
    product_id INT NOT NULL REFERENCES oltp.products(product_id),
    quantity INT NOT NULL CHECK (quantity > 0),
    unit_price_idr NUMERIC(14, 2) NOT NULL,
    line_discount_idr NUMERIC(12, 2) NOT NULL DEFAULT 0
);

-- ============================================================
-- SEED DATA REALISTIS TOKO AUDIO
-- ============================================================

INSERT INTO oltp.stores (store_code, store_name, city, channel_type, opened_date) VALUES
('STR-JKT01', 'Nada Audio Flagship Senayan', 'Jakarta', 'Offline Store', '2022-03-15'),
('STR-BDG01', 'Nada Audio Dago', 'Bandung', 'Offline Store', '2023-01-10'),
('STR-SBY01', 'Nada Audio Tunjungan', 'Surabaya', 'Offline Store', '2023-07-20'),
('STR-WEB01', 'Nada Audio Official Web', 'Jakarta', 'E-Commerce', '2022-05-01'),
('STR-MKT01', 'Tokopedia Official Store', 'Jakarta', 'Marketplace', '2022-06-12')
ON CONFLICT (store_code) DO NOTHING;

INSERT INTO oltp.categories (category_name, description) VALUES
('IEM (In-Ear Monitor)', 'Earphone monitor resolusi tinggi untuk audiophile dan panggung'),
('Headphone', 'Over-ear dan on-ear headphone open-back maupun closed-back'),
('DAC & Amplifier', 'Digital-to-Analog Converter dan headphone/speaker amplifier'),
('Speaker', 'Active studio monitor, bookshelf speaker, dan bluetooth speaker'),
('Microphone & Audio Interface', 'Mikrofon kondensor/dinamis dan USB audio interface')
ON CONFLICT (category_name) DO NOTHING;

INSERT INTO oltp.brands (brand_name, country_origin) VALUES
('Sony', 'Japan'),
('Sennheiser', 'Germany'),
('Moondrop', 'China'),
('Audio-Technica', 'Japan'),
('JBL', 'USA'),
('FiiO', 'China'),
('Shure', 'USA')
ON CONFLICT (brand_name) DO NOTHING;

INSERT INTO oltp.products (sku, product_name, category_id, brand_id, unit_price_idr, stock_qty, warranty_months) VALUES
('AUD-IEM-001', 'Moondrop Aria 2 IEM', 1, 3, 1350000, 42, 12),
('AUD-IEM-002', 'Shure SE215 Pro Clear', 1, 7, 1650000, 28, 24),
('AUD-HDP-001', 'Sony WH-1000XM5 Wireless', 2, 1, 5499000, 19, 12),
('AUD-HDP-002', 'Sennheiser HD 600 Open-Back', 2, 2, 6200000, 11, 24),
('AUD-HDP-003', 'Audio-Technica ATH-M50x', 2, 4, 2350000, 35, 12),
('AUD-DAC-001', 'FiiO K7 Desktop DAC/Amp', 3, 6, 3290000, 16, 12),
('AUD-DAC-002', 'Moondrop Dawn Pro Portable DAC', 3, 3, 850000, 50, 12),
('AUD-SPK-001', 'JBL Charge 5 Portable Speaker', 4, 5, 2499000, 30, 12),
('AUD-SPK-002', 'JBL 305P MkII Studio Monitor (Pair)', 4, 5, 4800000, 14, 12),
('AUD-MIC-001', 'Shure SM7B Dynamic Vocal Mic', 5, 7, 6450000, 9, 24),
('AUD-MIC-002', 'Audio-Technica AT2020 Condenser', 5, 4, 1590000, 27, 12)
ON CONFLICT (sku) DO NOTHING;

INSERT INTO oltp.customers (customer_code, full_name, email, phone, city, segment, registered_at) VALUES
('CUST-0001', 'Andi Pratama', 'andi.pratama@example.com', '081234567801', 'Jakarta', 'Audiophile', '2024-01-12'),
('CUST-0002', 'Budi Santoso', 'budi.santoso@example.com', '081234567802', 'Bandung', 'Studio Pro', '2024-02-05'),
('CUST-0003', 'Citra Lestari', 'citra.lestari@example.com', '081234567803', 'Surabaya', 'Regular', '2024-03-19'),
('CUST-0004', 'Dimas Wijaya', 'dimas.wijaya@example.com', '081234567804', 'Jakarta', 'Audiophile', '2024-04-22'),
('CUST-0005', 'Eka Putri', 'eka.putri@example.com', '081234567805', 'Yogyakarta', 'Regular', '2024-05-11'),
('CUST-0006', 'Fajar Nugroho', 'fajar.nugroho@example.com', '081234567806', 'Bandung', 'Studio Pro', '2024-06-30'),
('CUST-0007', 'Gita Permata', 'gita.permata@example.com', '081234567807', 'Jakarta', 'Regular', '2024-07-15'),
('CUST-0008', 'Hendra Kusuma', 'hendra.kusuma@example.com', '081234567808', 'Surabaya', 'Audiophile', '2024-08-03')
ON CONFLICT (customer_code) DO NOTHING;

-- Transaksi Penjualan (Multi-bulan untuk tren Metabase)
INSERT INTO oltp.orders (order_number, customer_id, store_id, order_date, order_status, payment_method, shipping_cost_idr, discount_idr) VALUES
('ORD-2026-0001', 1, 1, '2026-09-05 14:20:00', 'Completed', 'Credit Card', 0, 100000),
('ORD-2026-0002', 2, 2, '2026-09-12 16:45:00', 'Completed', 'QRIS', 0, 0),
('ORD-2026-0003', 3, 5, '2026-09-18 10:15:00', 'Completed', 'E-Wallet', 25000, 50000),
('ORD-2026-0004', 4, 4, '2026-10-02 19:30:00', 'Completed', 'Bank Transfer', 35000, 150000),
('ORD-2026-0005', 5, 5, '2026-10-14 11:05:00', 'Completed', 'E-Wallet', 20000, 0),
('ORD-2026-0006', 6, 2, '2026-10-25 15:50:00', 'Completed', 'Credit Card', 0, 200000),
('ORD-2026-0007', 7, 3, '2026-11-03 13:10:00', 'Returned', 'QRIS', 0, 0),
('ORD-2026-0008', 8, 4, '2026-11-11 20:00:00', 'Completed', 'Bank Transfer', 30000, 250000),
('ORD-2026-0009', 1, 1, '2026-11-22 17:40:00', 'Completed', 'Credit Card', 0, 0),
('ORD-2026-0010', 2, 5, '2026-12-01 09:30:00', 'Completed', 'E-Wallet', 25000, 100000),
('ORD-2026-0011', 4, 1, '2026-12-06 18:15:00', 'Completed', 'QRIS', 0, 0),
('ORD-2026-0012', 3, 3, '2026-12-10 12:25:00', 'Completed', 'Cash', 0, 50000)
ON CONFLICT (order_number) DO NOTHING;

INSERT INTO oltp.order_items (order_id, product_id, quantity, unit_price_idr, line_discount_idr) VALUES
(1, 4, 1, 6200000, 0),
(1, 6, 1, 3290000, 100000),
(2, 5, 2, 2350000, 0),
(3, 1, 1, 1350000, 50000),
(3, 7, 1, 850000, 0),
(4, 3, 1, 5499000, 150000),
(5, 8, 1, 2499000, 0),
(6, 10, 1, 6450000, 200000),
(6, 11, 2, 1590000, 0),
(7, 2, 1, 1650000, 0),
(8, 9, 1, 4800000, 250000),
(8, 5, 1, 2350000, 0),
(9, 1, 2, 1350000, 0),
(10, 7, 2, 850000, 100000),
(11, 6, 1, 3290000, 0),
(11, 4, 1, 6200000, 0),
(12, 8, 1, 2499000, 50000);
