import duckdb

from config import parquet_sql_path


def get_connection():
    """Crea conexion y registra el Parquet como vista"""
    conn = duckdb.connect(":memory:")
    conn.execute(f"CREATE VIEW datos AS SELECT * FROM '{parquet_sql_path()}'")
    return conn
