import logging
from typing import Dict
import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


class PostgresDWHLoader:
    """Loader untuk memuat dimensi (Full Load/Upsert) dan fakta (Batch Incremental Upsert) ke DWH."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def load_dim_date(self, df: pd.DataFrame) -> None:
        stmt = text(
            """
            INSERT INTO dwh.dim_date (
                date_key, full_date, day_of_week, day_num, month_num,
                month_name, quarter_num, year_num, is_weekend
            ) VALUES (
                :date_key, :full_date, :day_of_week, :day_num, :month_num,
                :month_name, :quarter_num, :year_num, :is_weekend
            )
            ON CONFLICT (date_key) DO NOTHING;
            """
        )
        with self.engine.begin() as conn:
            conn.execute(stmt, df.to_dict(orient="records"))
        logger.info("Loaded dim_date: %d baris diproses.", len(df))

    def load_dim_store(self, df: pd.DataFrame) -> tuple[Dict[int, int], Dict[str, int]]:
        stmt = text(
            """
            INSERT INTO dwh.dim_store (store_id_src, store_code, store_name, city, channel_type)
            VALUES (:store_id_src, :store_code, :store_name, :city, :channel_type)
            ON CONFLICT (store_id_src) DO UPDATE SET
                store_code = EXCLUDED.store_code,
                store_name = EXCLUDED.store_name,
                city = EXCLUDED.city,
                channel_type = EXCLUDED.channel_type,
                etl_loaded_at = CURRENT_TIMESTAMP;
            """
        )
        with self.engine.begin() as conn:
            conn.execute(stmt, df.to_dict(orient="records"))
            rows = conn.execute(text("SELECT store_key, store_id_src, store_code FROM dwh.dim_store")).fetchall()

        id_map = {r.store_id_src: r.store_key for r in rows}
        code_map = {r.store_code: r.store_key for r in rows}
        logger.info("Loaded dim_store: %d baris.", len(df))
        return id_map, code_map

    def load_dim_customer(self, df: pd.DataFrame) -> Dict[int, int]:
        stmt = text(
            """
            INSERT INTO dwh.dim_customer (
                customer_id_src, customer_code, full_name, city, segment, registered_at
            ) VALUES (
                :customer_id_src, :customer_code, :full_name, :city, :segment, :registered_at
            )
            ON CONFLICT (customer_id_src) DO UPDATE SET
                full_name = EXCLUDED.full_name,
                city = EXCLUDED.city,
                segment = EXCLUDED.segment,
                etl_loaded_at = CURRENT_TIMESTAMP;
            """
        )
        with self.engine.begin() as conn:
            conn.execute(stmt, df.to_dict(orient="records"))
            rows = conn.execute(text("SELECT customer_key, customer_id_src FROM dwh.dim_customer")).fetchall()

        logger.info("Loaded dim_customer: %d baris.", len(df))
        return {r.customer_id_src: r.customer_key for r in rows}

    def load_dim_product(self, df: pd.DataFrame) -> Dict[int, Dict[str, float]]:
        stmt = text(
            """
            INSERT INTO dwh.dim_product (
                product_id_src, sku, product_name, category_name, brand_name,
                brand_country, supplier_name, unit_price_idr, cost_price_idr,
                warranty_months, is_active
            ) VALUES (
                :product_id_src, :sku, :product_name, :category_name, :brand_name,
                :brand_country, :supplier_name, :unit_price_idr, :cost_price_idr,
                :warranty_months, :is_active
            )
            ON CONFLICT (product_id_src) DO UPDATE SET
                product_name = EXCLUDED.product_name,
                category_name = EXCLUDED.category_name,
                brand_name = EXCLUDED.brand_name,
                supplier_name = EXCLUDED.supplier_name,
                unit_price_idr = EXCLUDED.unit_price_idr,
                cost_price_idr = EXCLUDED.cost_price_idr,
                is_active = EXCLUDED.is_active,
                etl_loaded_at = CURRENT_TIMESTAMP;
            """
        )
        with self.engine.begin() as conn:
            conn.execute(stmt, df.to_dict(orient="records"))
            rows = conn.execute(
                text("SELECT product_key, product_id_src, cost_price_idr FROM dwh.dim_product")
            ).fetchall()

        logger.info("Loaded dim_product: %d baris.", len(df))
        return {
            r.product_id_src: {"product_key": r.product_key, "cost_price_idr": float(r.cost_price_idr)}
            for r in rows
        }

    def load_fact_sales(self, df: pd.DataFrame) -> None:
        stmt = text(
            """
            INSERT INTO dwh.fact_sales (
                order_item_id_src, order_number, date_key, product_key, customer_key,
                store_key, order_status, payment_method, quantity, unit_price_idr,
                discount_idr, gross_revenue_idr, net_revenue_idr, total_cost_idr,
                gross_margin_idr, usd_to_idr_rate
            ) VALUES (
                :order_item_id_src, :order_number, :date_key, :product_key, :customer_key,
                :store_key, :order_status, :payment_method, :quantity, :unit_price_idr,
                :discount_idr, :gross_revenue_idr, :net_revenue_idr, :total_cost_idr,
                :gross_margin_idr, :usd_to_idr_rate
            )
            ON CONFLICT (order_item_id_src) DO UPDATE SET
                order_status = EXCLUDED.order_status,
                net_revenue_idr = EXCLUDED.net_revenue_idr,
                total_cost_idr = EXCLUDED.total_cost_idr,
                gross_margin_idr = EXCLUDED.gross_margin_idr,
                usd_to_idr_rate = EXCLUDED.usd_to_idr_rate,
                etl_loaded_at = CURRENT_TIMESTAMP;
            """
        )
        with self.engine.begin() as conn:
            conn.execute(stmt, df.to_dict(orient="records"))
        logger.info("Loaded fact_sales: %d baris.", len(df))

    def load_fact_targets(self, df: pd.DataFrame) -> None:
        stmt = text(
            """
            INSERT INTO dwh.fact_sales_target (
                year_month, store_key, category_name, target_revenue_idr
            ) VALUES (
                :year_month, :store_key, :category_name, :target_revenue_idr
            )
            ON CONFLICT (year_month, store_key, category_name) DO UPDATE SET
                target_revenue_idr = EXCLUDED.target_revenue_idr,
                etl_loaded_at = CURRENT_TIMESTAMP;
            """
        )
        with self.engine.begin() as conn:
            conn.execute(stmt, df.to_dict(orient="records"))
        logger.info("Loaded fact_sales_target: %d baris.", len(df))
