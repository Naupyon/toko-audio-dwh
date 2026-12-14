import logging
from pathlib import Path
from sqlalchemy import create_engine

from config import settings
from extractors import PostgresOLTPExtractor, FileExtractor, RestAPIExtractor
from transformer import DataTransformer
from loader import PostgresDWHLoader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("ETLPipeline")

BASE_DIR = Path(__file__).resolve().parent.parent


def run_pipeline() -> None:
    logger.info("=== Memulai Pipeline ETL Toko Audio ===")
    engine = create_engine(settings.db_url)

    # 1. EXTRACT
    oltp_ext = PostgresOLTPExtractor(engine)
    supplier_ext = FileExtractor(str(BASE_DIR / "data" / "raw" / "supplier_catalog.csv"))
    target_ext = FileExtractor(str(BASE_DIR / "data" / "raw" / "sales_targets.csv"))
    kaggle_path = BASE_DIR / "data" / "raw" / "kaggle_audio_sales.csv"
    api_ext = RestAPIExtractor(settings.EXCHANGE_RATE_API_URL, settings.DEFAULT_USD_TO_IDR)

    stores_df = oltp_ext.extract(
        "SELECT store_id, store_code, store_name, city, channel_type FROM oltp.stores"
    )
    customers_df = oltp_ext.extract(
        "SELECT customer_id, customer_code, full_name, city, segment, registered_at FROM oltp.customers"
    )
    products_df = oltp_ext.extract(
        """
        SELECT p.product_id, p.sku, p.product_name, c.category_name,
               b.brand_name, b.country_origin AS brand_country,
               p.unit_price_idr, p.warranty_months, p.is_active
        FROM oltp.products p
        JOIN oltp.categories c ON p.category_id = c.category_id
        JOIN oltp.brands b ON p.brand_id = b.brand_id
        """
    )
    sales_df = oltp_ext.extract(
        """
        SELECT oi.order_item_id, o.order_number, o.order_date, o.order_status,
               o.payment_method, o.customer_id, o.store_id,
               oi.product_id, oi.quantity, oi.unit_price_idr, oi.line_discount_idr
        FROM oltp.order_items oi
        JOIN oltp.orders o ON oi.order_id = o.order_id
        """
    )

    supplier_df = supplier_ext.extract()
    targets_df = target_ext.extract()
    rate_df = api_ext.extract()
    usd_to_idr = float(rate_df.iloc[0]["rate"])

    # 2. TRANSFORM & LOAD DIMENSIONS
    transformer = DataTransformer()
    loader = PostgresDWHLoader(engine)

    dim_date_df = transformer.build_dim_date(sales_df["order_date"])
    loader.load_dim_date(dim_date_df)

    dim_store_df = transformer.transform_dim_store(stores_df)
    store_id_map, store_code_map = loader.load_dim_store(dim_store_df)

    dim_customer_df = transformer.transform_dim_customer(customers_df)
    customer_map = loader.load_dim_customer(dim_customer_df)

    dim_product_df = transformer.transform_dim_product(products_df, supplier_df, usd_to_idr)
    product_map = loader.load_dim_product(dim_product_df)

    # 3. TRANSFORM & LOAD FACTS
    fact_sales_df = transformer.transform_fact_sales(
        sales_df, product_map, customer_map, store_id_map, usd_to_idr
    )
    loader.load_fact_sales(fact_sales_df)

    fact_targets_df = transformer.transform_fact_targets(targets_df, store_code_map)
    loader.load_fact_targets(fact_targets_df)

    # 4. EXTRACT, TRANSFORM & LOAD DATA PENJUALAN KAGGLE (jika file tersedia)
    if kaggle_path.exists():
        kaggle_ext = FileExtractor(str(kaggle_path))
        kaggle_raw_df = kaggle_ext.extract()
        k_store_df, k_cust_df, k_prod_df, k_sales_df = transformer.transform_kaggle_sales(
            kaggle_raw_df, usd_to_idr
        )
        if not k_sales_df.empty:
            k_date_df = transformer.build_dim_date(k_sales_df["order_date"])
            loader.load_dim_date(k_date_df)
            k_store_map, _ = loader.load_dim_store(k_store_df)
            k_cust_map = loader.load_dim_customer(k_cust_df)
            k_prod_map = loader.load_dim_product(k_prod_df)
            k_fact_sales_df = transformer.transform_fact_sales(
                k_sales_df, k_prod_map, k_cust_map, k_store_map, usd_to_idr
            )
            loader.load_fact_sales(k_fact_sales_df)

    logger.info("=== Pipeline ETL Selesai dengan Sukses ===")


if __name__ == "__main__":
    run_pipeline()
