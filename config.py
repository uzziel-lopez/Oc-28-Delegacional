import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
PARQUET_FILE = os.getenv("PARQUET_FILE", str(BASE_DIR / "data" / "datos_consolidados.parquet"))
PORT = int(os.getenv("PORT", "8081"))
DEBUG = os.getenv("DEBUG", "true").lower() in ("1", "true", "yes", "on")


def parquet_sql_path() -> str:
    return PARQUET_FILE.replace("\\", "/").replace("'", "''")
