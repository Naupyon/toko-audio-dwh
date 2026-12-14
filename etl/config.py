import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "localhost")
    POSTGRES_PORT: str = os.getenv("POSTGRES_PORT", "5432")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "toko_audio_db")
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "admin_audio")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "audio_secret_123")
    EXCHANGE_RATE_API_URL: str = os.getenv(
        "EXCHANGE_RATE_API_URL", "https://open.er-api.com/v6/latest/USD"
    )
    DEFAULT_USD_TO_IDR: float = 16000.0

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+psycopg2://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()
