# Dashboard Web - Analisis de Registros Medicos

Aplicacion web para analisis operativo de volumen alto de registros medicos usando Parquet, DuckDB y Flask. El sistema permite filtrar, visualizar indicadores delegacionales y exportar resultados a Excel.

Este repositorio es una version de ejemplo para mostrar como se desarrollo la solucion. Por privacidad no se publica el dataset real de 21 millones de registros, ya que contiene informacion sensible. El archivo Parquet incluido aqui es un dataset demo con datos de muestra.

## Caracteristicas

- Procesamiento de volumen alto de registros en archivo Parquet.
- Filtros combinables por UMF, periodo, servicio, equipo, turno, sexo y rangos clinicos.
- Vista delegacional con graficas por UMF, equipo y evolucion mensual.
- Tabla paginada para consulta de registros detallados.
- Exportaciones a Excel para reportes filtrados y dashboards estadisticos.

## Stack

- Python
- Flask
- DuckDB
- Pandas / PyArrow
- OpenPyXL
- Chart.js

## Requisitos

```bash
pip install -r requirements.txt
```

## Configuracion

Variables de entorno opcionales:

- `PARQUET_FILE`: ruta del archivo parquet (default: `./data/datos_consolidados.parquet`)
- `PORT`: puerto del servidor (default: `8081`)
- `DEBUG`: `true` o `false` (default: `true`)

Ejemplo:

```bash
PARQUET_FILE="./data/datos_consolidados.parquet" PORT=8081 DEBUG=true python3 app.py
```

## Uso

1) Crear entorno virtual e instalar dependencias:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) Iniciar la aplicacion:

```bash
./start.sh
```

o

```bash
python3 app.py
```

3) Abrir en navegador:

`http://localhost:8081`

## Estructura del proyecto

```text
OC28Delegacional/
├── app.py
├── api_server.py
├── config.py
├── db.py
├── query_filters.py
├── data/
│   └── datos_consolidados.parquet
├── routes/
│   ├── core.py
│   ├── analytics_summary.py
│   ├── analytics_patients.py
│   ├── analytics_prestadores.py
│   └── exports.py
├── services/
│   └── exports/
│       ├── report_generator.py
│       ├── excel_prestador_generator.py
│       └── dashboard_estadistico_generator.py
├── static/
├── templates/
├── requirements.txt
└── start.sh
```

## Endpoints principales

- `GET /api/info`
- `GET /api/estadisticas`
- `GET /api/registros`
- `GET /api/umf_por_equipo`
- `GET /api/acciones_mensuales`
- `POST /api/generar_reporte`
- `POST /api/dashboard_estadistico`

## Notas

- Este repositorio esta preparado para uso tecnico y demostracion funcional.
- El dataset real de produccion no se incluye por privacidad y confidencialidad.
- El parquet de este repositorio es de ejemplo y contiene datos demo.
