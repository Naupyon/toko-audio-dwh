from typing import Dict
import pandas as pd


class DataTransformer:
    """Menjalankan standarisasi, cleansing, pengayaan data, dan kalkulasi metrik bisnis."""

    @staticmethod
    def build_dim_date(order_dates: pd.Series) -> pd.DataFrame:
        unique_dates = pd.to_datetime(order_dates).dt.normalize().drop_duplicates().sort_values()
        rows = []
        for dt in unique_dates:
            rows.append(
                {
                    "date_key": int(dt.strftime("%Y%m%d")),
                    "full_date": dt.date(),
                    "day_of_week": dt.strftime("%A"),
                    "day_num": int(dt.day),
                    "month_num": int(dt.month),
                    "month_name": dt.strftime("%B"),
                    "quarter_num": int((dt.month - 1) // 3 + 1),
                    "year_num": int(dt.year),
                    "is_weekend": bool(dt.weekday() >= 5),
                }
            )
        return pd.DataFrame(rows)

    @staticmethod
    def transform_dim_product(
        products_df: pd.DataFrame, supplier_df: pd.DataFrame, usd_to_idr: float
    ) -> pd.DataFrame:
        merged = products_df.merge(supplier_df, on="sku", how="left")
        merged["supplier_name"] = merged["supplier_name"].fillna("Unknown Supplier")
        merged["cost_currency"] = merged["cost_currency"].fillna("IDR")
        merged["cost_price"] = merged["cost_price"].fillna(merged["unit_price_idr"] * 0.70)

        def convert_cost(row: pd.Series) -> float:
            if str(row["cost_currency"]).upper() == "USD":
                return round(float(row["cost_price"]) * usd_to_idr, 2)
            return round(float(row["cost_price"]), 2)

        merged["cost_price_idr"] = merged.apply(convert_cost, axis=1)
        merged["product_name"] = merged["product_name"].str.strip()

        return merged[
            [
                "product_id",
                "sku",
                "product_name",
                "category_name",
                "brand_name",
                "brand_country",
                "supplier_name",
                "unit_price_idr",
                "cost_price_idr",
                "warranty_months",
                "is_active",
            ]
        ].rename(columns={"product_id": "product_id_src"})

    @staticmethod
    def transform_dim_customer(customers_df: pd.DataFrame) -> pd.DataFrame:
        df = customers_df.copy()
        df["full_name"] = df["full_name"].str.strip().str.title()
        df["city"] = df["city"].fillna("Unknown").str.strip().str.title()
        return df[
            ["customer_id", "customer_code", "full_name", "city", "segment", "registered_at"]
        ].rename(columns={"customer_id": "customer_id_src"})

    @staticmethod
    def transform_dim_store(stores_df: pd.DataFrame) -> pd.DataFrame:
        df = stores_df.copy()
        df["store_name"] = df["store_name"].str.strip()
        df["city"] = df["city"].str.strip().str.title()
        return df[
            ["store_id", "store_code", "store_name", "city", "channel_type"]
        ].rename(columns={"store_id": "store_id_src"})

    @staticmethod
    def transform_fact_sales(
        sales_df: pd.DataFrame,
        product_map: Dict[int, Dict[str, float]],
        customer_map: Dict[int, int],
        store_map: Dict[int, int],
        usd_to_idr: float,
    ) -> pd.DataFrame:
        df = sales_df.copy()
        df["date_key"] = pd.to_datetime(df["order_date"]).dt.strftime("%Y%m%d").astype(int)
        df["product_key"] = df["product_id"].map(lambda pid: product_map[pid]["product_key"])
        df["customer_key"] = df["customer_id"].map(customer_map)
        df["store_key"] = df["store_id"].map(store_map)

        df["unit_cost_idr"] = df["product_id"].map(lambda pid: product_map[pid]["cost_price_idr"])
        df["gross_revenue_idr"] = df["quantity"] * df["unit_price_idr"]
        df["discount_idr"] = df["line_discount_idr"].fillna(0)
        df["net_revenue_idr"] = df["gross_revenue_idr"] - df["discount_idr"]
        df["total_cost_idr"] = df["quantity"] * df["unit_cost_idr"]
        df["gross_margin_idr"] = df["net_revenue_idr"] - df["total_cost_idr"]
        df["usd_to_idr_rate"] = usd_to_idr

        return df[
            [
                "order_item_id",
                "order_number",
                "date_key",
                "product_key",
                "customer_key",
                "store_key",
                "order_status",
                "payment_method",
                "quantity",
                "unit_price_idr",
                "discount_idr",
                "gross_revenue_idr",
                "net_revenue_idr",
                "total_cost_idr",
                "gross_margin_idr",
                "usd_to_idr_rate",
            ]
        ].rename(columns={"order_item_id": "order_item_id_src"})

    @staticmethod
    def transform_fact_targets(
        targets_df: pd.DataFrame, store_code_map: Dict[str, int]
    ) -> pd.DataFrame:
        df = targets_df.copy()
        df["store_key"] = df["store_code"].map(store_code_map)
        df = df.dropna(subset=["store_key"]).copy()
        df["store_key"] = df["store_key"].astype(int)
        return df[["year_month", "store_key", "category_name", "target_revenue_idr"]]

    @staticmethod
    def transform_kaggle_sales(
        kaggle_df: pd.DataFrame, usd_to_idr: float
    ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """Membersihkan & mengubah dataset penjualan Kaggle (USD) menjadi format DWH (IDR)."""
        df = kaggle_df.copy()
        # Hapus baris kosong & header duplikat yang sering ada di dataset Kaggle
        df = df.dropna(subset=["Order ID", "Product", "Quantity Ordered", "Price Each", "Order Date"])
        df = df[df["Order ID"].astype(str) != "Order ID"].copy()

        # Filter khusus produk audio jika user memakai CSV Electronics Kaggle penuh
        audio_keywords = ("headphone", "airpods", "iem", "speaker", "mic", "dac", "amp", "earphone", "audio")
        mask_audio = df["Product"].str.lower().apply(lambda p: any(k in p for k in audio_keywords))
        df = df[mask_audio].copy()

        df["Quantity Ordered"] = pd.to_numeric(df["Quantity Ordered"], errors="coerce")
        df["Price Each"] = pd.to_numeric(df["Price Each"], errors="coerce")
        df["parsed_date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%y %H:%M", errors="coerce")
        # Fallback jika format tanggal Kaggle menggunakan 4 digit tahun (%m/%d/%Y %H:%M)
        missing_dt = df["parsed_date"].isna()
        if missing_dt.any():
            df.loc[missing_dt, "parsed_date"] = pd.to_datetime(
                df.loc[missing_dt, "Order Date"], errors="coerce"
            )
        df = df.dropna(subset=["Quantity Ordered", "Price Each", "parsed_date"]).copy()
        df["Quantity Ordered"] = df["Quantity Ordered"].astype(int)

        # Ekstrak kota dari Purchase Address ("917 1st St, Dallas, TX 75001")
        df["city"] = df["Purchase Address"].astype(str).apply(
            lambda addr: addr.split(",")[1].strip() if len(addr.split(",")) >= 2 else "Online"
        )

        # Inferensi kategori & brand dari nama produk Kaggle
        def infer_category(name: str) -> str:
            low = name.lower()
            if "iem" in low or "airpods" in low or "earphone" in low:
                return "IEM (In-Ear Monitor)"
            if "speaker" in low:
                return "Speaker"
            if "mic" in low:
                return "Microphone & Audio Interface"
            if "dac" in low or "amp" in low:
                return "DAC & Amplifier"
            return "Headphone"

        def infer_brand(name: str) -> str:
            first_word = name.strip().split()[0]
            return "Generic" if first_word.lower() == "wired" else first_word

        # 1. Dimensi Store & Customer khusus Kaggle Channel
        kaggle_store_df = pd.DataFrame(
            [
                {
                    "store_id_src": 9001,
                    "store_code": "STR-KGL01",
                    "store_name": "Kaggle Global Audio Dataset",
                    "city": "Global",
                    "channel_type": "Marketplace",
                }
            ]
        )
        kaggle_customer_df = pd.DataFrame(
            [
                {
                    "customer_id_src": 9001,
                    "customer_code": "CUST-KGL",
                    "full_name": "Kaggle Online Buyer",
                    "city": "Global",
                    "segment": "Regular",
                    "registered_at": df["parsed_date"].min().date(),
                }
            ]
        )

        # 2. Dimensi Produk unik dari Kaggle (product_id_src mulai dari 9001)
        unique_products = sorted(df["Product"].unique().tolist())
        prod_rows = []
        prod_name_to_src_id: Dict[str, int] = {}
        for idx, pname in enumerate(unique_products, start=9001):
            prod_name_to_src_id[pname] = idx
            avg_usd = float(df.loc[df["Product"] == pname, "Price Each"].mean())
            unit_idr = round(avg_usd * usd_to_idr, 2)
            prod_rows.append(
                {
                    "product_id_src": idx,
                    "sku": f"KGL-AUD-{idx}",
                    "product_name": pname.strip(),
                    "category_name": infer_category(pname),
                    "brand_name": infer_brand(pname),
                    "brand_country": "Global",
                    "supplier_name": "Kaggle Retail Dataset",
                    "unit_price_idr": unit_idr,
                    "cost_price_idr": round(unit_idr * 0.70, 2),
                    "warranty_months": 12,
                    "is_active": True,
                }
            )
        kaggle_product_df = pd.DataFrame(prod_rows)

        # 3. Siapkan baris mentah siap mapping ke fact_sales (order_item_id mulai dari 1_000_000)
        df = df.reset_index(drop=True)
        df["order_item_id"] = 1_000_000 + df.index
        df["order_number"] = "KGL-" + df["Order ID"].astype(str)
        df["order_date"] = df["parsed_date"]
        df["order_status"] = "Completed"
        df["payment_method"] = "Credit Card"
        df["customer_id"] = 9001
        df["store_id"] = 9001
        df["product_id"] = df["Product"].map(prod_name_to_src_id)
        df["quantity"] = df["Quantity Ordered"]
        df["unit_price_idr"] = (df["Price Each"] * usd_to_idr).round(2)
        df["line_discount_idr"] = 0.0

        kaggle_sales_ready = df[
            [
                "order_item_id",
                "order_number",
                "order_date",
                "order_status",
                "payment_method",
                "customer_id",
                "store_id",
                "product_id",
                "quantity",
                "unit_price_idr",
                "line_discount_idr",
            ]
        ]

        return kaggle_store_df, kaggle_customer_df, kaggle_product_df, kaggle_sales_ready
