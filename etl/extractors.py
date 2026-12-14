from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Optional
import logging

import pandas as pd
import requests
from sqlalchemy.engine import Engine

logger = logging.getLogger(__name__)


class BaseExtractor(ABC):
    """Abstract base class untuk seluruh komponen Extract pada pipeline ETL."""

    def __init__(self, source_name: str) -> None:
        self.source_name = source_name

    @abstractmethod
    def extract(self, **kwargs) -> pd.DataFrame:
        """Mengambil data mentah dari sumber menjadi DataFrame."""

    def validate_schema(self, df: pd.DataFrame, required_cols: List[str]) -> None:
        missing = [col for col in required_cols if col not in df.columns]
        if missing:
            raise ValueError(
                f"[{self.source_name}] Kolom wajib tidak ditemukan: {missing}"
            )


class PostgresOLTPExtractor(BaseExtractor):
    """Extractor untuk mengambil data transaksional dari skema OLTP PostgreSQL."""

    def __init__(self, engine: Engine) -> None:
        super().__init__("PostgresOLTP")
        self.engine = engine

    def extract(self, query: str = "", last_updated: Optional[str] = None) -> pd.DataFrame:
        if not query:
            raise ValueError("Parameter 'query' wajib diisi untuk PostgresOLTPExtractor.")
        logger.info("[%s] Menjalankan query ekstraksi OLTP...", self.source_name)
        params = {"last_updated": last_updated} if last_updated else None
        df = pd.read_sql_query(query, self.engine, params=params)
        logger.info("[%s] Berhasil ekstrak %d baris.", self.source_name, len(df))
        return df


class FileExtractor(BaseExtractor):
    """Extractor untuk dokumen file datar (CSV dan Excel .xlsx)."""

    def __init__(self, file_path: str) -> None:
        super().__init__(f"File:{Path(file_path).name}")
        self.file_path = Path(file_path)

    def extract(self, sheet_name: Optional[str] = None) -> pd.DataFrame:
        if not self.file_path.exists():
            raise FileNotFoundError(f"File sumber tidak ditemukan: {self.file_path}")

        suffix = self.file_path.suffix.lower()
        if suffix == ".csv":
            df = pd.read_csv(self.file_path)
        elif suffix in (".xlsx", ".xls"):
            df = pd.read_excel(self.file_path, sheet_name=sheet_name or 0)
        else:
            raise ValueError(f"Format file tidak didukung: {suffix}")

        logger.info("[%s] Berhasil ekstrak %d baris.", self.source_name, len(df))
        return df


class RestAPIExtractor(BaseExtractor):
    """Extractor untuk mengambil data kurs mata uang dari API pihak ketiga."""

    def __init__(self, endpoint_url: str, fallback_rate: float = 16000.0) -> None:
        super().__init__("RestAPI:ExchangeRate")
        self.endpoint_url = endpoint_url
        self.fallback_rate = fallback_rate

    def extract(self, timeout_sec: int = 10) -> pd.DataFrame:
        rate_idr = self.fallback_rate
        source_status = "fallback_offline"
        try:
            resp = requests.get(self.endpoint_url, timeout=timeout_sec)
            resp.raise_for_status()
            payload = resp.json()
            rates = payload.get("rates", {})
            if "IDR" in rates:
                rate_idr = float(rates["IDR"])
                source_status = "live_api"
                logger.info("[%s] Kurs live USD->IDR: %.2f", self.source_name, rate_idr)
        except Exception as exc:
            logger.warning(
                "[%s] Gagal mengakses API (%s). Menggunakan fallback rate: %.2f",
                self.source_name,
                exc,
                self.fallback_rate,
            )

        return pd.DataFrame(
            [{"base_currency": "USD", "target_currency": "IDR", "rate": rate_idr, "status": source_status}]
        )
