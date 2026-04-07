#!/bin/bash
# Script para iniciar el dashboard web

echo "Iniciando dashboard web"
echo "Verificando entorno virtual y dependencias..."

if [ ! -d ".venv" ]; then
    echo "No existe .venv. Creando entorno virtual..."
    python3 -m venv .venv || exit 1
fi

./.venv/bin/python -c "import flask, pandas, pyarrow, duckdb, openpyxl" 2>/dev/null || {
    echo "Faltan dependencias en .venv. Instalando..."
    ./.venv/bin/pip install -r requirements.txt || exit 1
}

echo "Dependencias OK"
echo "Iniciando servidor Flask..."
echo "   URL: http://localhost:8081"
echo "Para detener el servidor presiona Ctrl+C"

# Iniciar servidor
./.venv/bin/python app.py
