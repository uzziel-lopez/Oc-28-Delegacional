# Dashboard Delegacional (Flask + DuckDB)

Dashboard web para analisis de registros medicos con consultas sobre Parquet, filtros combinables y exportaciones a Excel.

## Stack

- Python
- Flask
- DuckDB
- Pandas / PyArrow
- OpenPyXL

## Configuracion

Variables de entorno opcionales:

- `PARQUET_FILE`: ruta absoluta o relativa del archivo parquet
- `PORT`: puerto del servidor (default `8081`)
- `DEBUG`: `true/false` (default `true`)

Ejemplo:

```bash
PARQUET_FILE="./data/datos_consolidados.parquet" PORT=8081 DEBUG=true python3 app.py
```

## Instalacion

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Ejecucion

```bash
./start.sh
```

o

```bash
python3 app.py
```

Abrir en navegador:

- `http://localhost:8081`

## Estructura

```text
OC28Delegacional/
├── app.py
├── api_server.py
├── config.py
├── db.py
├── query_filters.py
├── routes/
│   ├── core.py
│   ├── analytics_summary.py
│   ├── analytics_patients.py
│   ├── analytics_prestadores.py
│   └── exports.py
├── services/
│   └── exports/
│       ├── dashboard_estadistico_generator.py
│       ├── excel_prestador_generator.py
│       └── report_generator.py
├── static/
│   ├── css/
│   └── js/
├── templates/
├── data/
│   └── datos_consolidados.parquet
├── requirements.txt
└── start.sh
```
