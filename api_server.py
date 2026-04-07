#!/usr/bin/env python3

import os

import duckdb
from flask import Flask

from config import DEBUG, PARQUET_FILE, PORT, parquet_sql_path
from routes.analytics_patients import analytics_patients_bp
from routes.analytics_prestadores import analytics_prestadores_bp
from routes.analytics_summary import analytics_summary_bp
from routes.core import core_bp
from routes.exports import exports_bp


app = Flask(__name__)
app.register_blueprint(core_bp)
app.register_blueprint(analytics_summary_bp)
app.register_blueprint(analytics_patients_bp)
app.register_blueprint(analytics_prestadores_bp)
app.register_blueprint(exports_bp)


def run_server():
    print("Sistema de gestion de registros medicos")
    print("Verificando archivo de datos...")

    if os.path.exists(PARQUET_FILE):
        print("Archivo encontrado")

        # Verificar lectura del archivo de datos
        try:
            conn = duckdb.connect(":memory:")
            total = conn.execute(f"SELECT COUNT(*) FROM '{parquet_sql_path()}'").fetchone()[0]
            conn.close()
            print(f"{total:,} registros disponibles")
        except Exception as e:
            print(f"Error leyendo Parquet: {e}")
            exit(1)

        print(f"\nServidor iniciado en: http://localhost:{PORT}")
        print("Servicio listo")
        app.run(debug=DEBUG, host="0.0.0.0", port=PORT)
    else:
        print(f"Error: No se encuentra el archivo {PARQUET_FILE}")
