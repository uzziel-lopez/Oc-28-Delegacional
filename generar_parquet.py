import os
import csv
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from openpyxl import load_workbook
from pathlib import Path
import warnings
import re

warnings.filterwarnings("ignore")

BASE_DIR = Path(__file__).parent
EXCEL_DIR = BASE_DIR / "Consolidado_Excel"
TEMP_PARQUETS = BASE_DIR / "temp_parquets"
OUTPUT_FILE = BASE_DIR / "datos_consolidados.parquet"

TEMP_PARQUETS.mkdir(exist_ok=True)

# Orden de columnas según schema deseado (26 columnas totales)
COLUMNAS = [
    'CvePresup', 'Fecha', 'Descripcion_Servicio', 'Matricula', 'Nombre_Prestador',
    'NumSegSoc', 'Agregado', 'Nombre_Paciente', 'Descripcion_Consultorio_Adscrip',
    'Descripcion_Turno_Adscrip', 'Sexo', 'Grupo', 'Edad', 'Peso', 'Talla',
    'PSistolica', 'PDiastolica', 'Glucosa', 'Tipo_Atencion', 'Descripcion_Accion',
    'Clave_Accion', 'Id_Equipo', 'UMF', 'Periodo', 'Mes', 'Año'
]


def extraer_periodo(hoja_nombre):
    """Extrae Periodo, Mes y Año del nombre de la hoja: ej: 03-2025"""
    match = re.match(r"(\d{2})-(\d{4})$", hoja_nombre)
    if match:
        mes, año = match.group(1), match.group(2)
        periodo = f"{mes}-{año}"
        return periodo, mes, año
    return None, None, None


def extraer_umf_desde_nombre_archivo(excel_path):
    """
    Extrae el nombre completo del archivo Excel sin la extensión
    Ejemplos:
        - "HGSZMF 04 Tenosique.xlsx" -> "HGSZMF 04 Tenosique"
        - "HGSZMF 08 Balancán.xlsx" -> "HGSZMF 08 Balancán"
    """
    # Obtener el nombre del archivo sin la extensión
    nombre_umf = excel_path.stem  # .stem quita la extensión automáticamente
    return nombre_umf


def excel_to_parquet_temporal(excel_path):
    print(f"\nProcesando Excel: {excel_path.name}")
    # Extraer UMF del nombre del archivo
    umf_nombre = extraer_umf_desde_nombre_archivo(excel_path)
    print(f"   UMF extraida: '{umf_nombre}'")
    
    wb = load_workbook(excel_path, read_only=True, data_only=True)

    parquet_temp_path = TEMP_PARQUETS / (excel_path.stem + ".parquet")
    tables = []

    for hoja in wb.sheetnames:
        print(f"   -> Leyendo hoja: {hoja}")

        periodo, mes, año = extraer_periodo(hoja)
        if periodo is None:
            print("      Warning: La hoja no tiene formato de periodo válido")
            continue

        ws = wb[hoja]
        rows_gen = ws.values
        headers = next(rows_gen)

        if not headers:
            print("      Warning: Hoja vacía")
            continue

        # Crear CSV temporal
        temp_csv_path = TEMP_PARQUETS / f"{excel_path.stem}_{hoja}.csv"

        with open(temp_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(headers)

            for row in rows_gen:
                writer.writerow(["" if r is None else r for r in row])

        # Cargar CSV por partes
        for chunk in pd.read_csv(temp_csv_path, dtype=str, chunksize=25000):

            # Asegurar todas las columnas necesarias
            for col in COLUMNAS:
                if col not in chunk.columns:
                    chunk[col] = ""
            # Asignar UMF segun nombre del archivo
            chunk["UMF"] = umf_nombre
            
            # Insertar datos calculados del periodo
            chunk["Periodo"] = periodo
            chunk["Mes"] = mes
            chunk["Año"] = año

            # Reordenar
            chunk = chunk[COLUMNAS]

            # Convertir columnas numéricas a float64 (double)
            # PSistolica, PDiastolica, Glucosa deben ser double, no int64
            for col in ["Grupo", "Edad", "Peso", "Talla", "PSistolica", "PDiastolica", "Glucosa"]:
                chunk[col] = pd.to_numeric(chunk[col], errors="coerce").astype('float64')

            tables.append(pa.Table.from_pandas(chunk, preserve_index=False))

        # Borrar CSV temporal
        temp_csv_path.unlink(missing_ok=True)

    if not tables:
        print("    Warning: Este Excel no generó datos")
        return None

    table_final = pa.concat_tables(tables, promote=True)
    pq.write_table(table_final, parquet_temp_path, compression="snappy")

    print(f"     Parquet temporal generado: {parquet_temp_path.name}")
    print(f"      Registros: {table_final.num_rows:,}")
    print(f"      UMF asignada: '{umf_nombre}'")

    return parquet_temp_path


def consolidar_parquets():
    print("\nUnificando todos los parquets temporales...")

    parquets = sorted(TEMP_PARQUETS.glob("*.parquet"))
    if not parquets:
        print("Error: No hay parquets temporales")
        return

    tables = []
    for pq_file in parquets:
        print(f"   -> Importando: {pq_file.name}")
        tables.append(pq.read_table(pq_file))

    full = pa.concat_tables(tables, promote=True)
    pq.write_table(full, OUTPUT_FILE, compression="snappy")

    print("\nParquet consolidado generado")
    print(f"Archivo final: {OUTPUT_FILE}")
    print(f"Registros finales: {full.num_rows:,}")
    
    # Verificar la extracción de UMF
    print("\n Verificando extracción de UMF...")
    df_sample = pq.read_table(OUTPUT_FILE).to_pandas().head(100)
    if 'UMF' in df_sample.columns:
        print("\n Valores únicos de UMF encontrados:")
        print("-"*80)
        umf_counts = df_sample['UMF'].value_counts()
        for umf, count in umf_counts.items():
            print(f"   - {umf}: {count:,} registros")
        
        print("\n Muestra de primeros 5 registros:")
        print("-"*80)
        print(df_sample[['CvePresup', 'UMF', 'Periodo']].head(5).to_string(index=False))


def main():
    excels = sorted(EXCEL_DIR.glob("*.xlsx"))
    if not excels:
        print("Error: No hay Excels en Consolidado_Excel")
        return

    print(f" Excels encontrados: {len(excels)}")
    print("\n Archivos a procesar:")
    for i, excel in enumerate(excels, 1):
        umf_extraida = extraer_umf_desde_nombre_archivo(excel)
        print(f"   {i}. {excel.name} -> UMF: '{umf_extraida}'")

    for excel in excels:
        excel_to_parquet_temporal(excel)

    consolidar_parquets()


if __name__ == "__main__":
    main()
