#!/usr/bin/env python3
"""
Dashboard Estadístico REDISEÑADO - 6 Hojas Poderosas
Tablas anchas (10-20 columnas) aprovechando 23M registros y 26 columnas
"""

import duckdb
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os
# ESTILOS
def aplicar_estilo_header(cell):
    """Header verde IMSS"""
    cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    cell.fill = PatternFill(start_color="006341", end_color="006341", fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )


def aplicar_estilo_titulo(cell, size=14):
    """Título verde"""
    cell.font = Font(name="Calibri", size=size, bold=True, color="006341")
    cell.alignment = Alignment(horizontal="center", vertical="center")
# GENERADOR PRINCIPAL
def generar_dashboard_estadistico_completo(db_path, filtros, output_dir="static"):
    """Genera dashboard de 6 hojas densas y poderosas"""

    print("Generando Dashboard Estadistico (6 hojas)")
    print(f"   Archivo: {db_path}")
    print(f"   Filtros: {filtros}")

    # Conectar a DuckDB
    conn = duckdb.connect(":memory:")

    # Construir WHERE clause
    where_clauses = []
    if filtros.get("codigo"):
        where_clauses.append(
            f"Clave_Accion = '{filtros['codigo'].replace(chr(39), chr(39) + chr(39))}'"
        )
    if filtros.get("umf"):
        where_clauses.append(
            f"UMF LIKE '%{filtros['umf'].replace(chr(39), chr(39) + chr(39))}%'"
        )
    if filtros.get("servicio"):
        where_clauses.append(
            f"Descripcion_Servicio LIKE '%{filtros['servicio'].replace(chr(39), chr(39) + chr(39))}%'"
        )
    if filtros.get("periodo"):
        where_clauses.append(
            f"Periodo = '{filtros['periodo'].replace(chr(39), chr(39) + chr(39))}'"
        )
    if filtros.get("mes"):
        where_clauses.append(f"CAST(Mes AS INTEGER) = {int(filtros['mes'])}")
    if filtros.get("anio"):
        where_clauses.append(
            f"Año = '{filtros['anio'].replace(chr(39), chr(39) + chr(39))}'"
        )
    if filtros.get("nss"):
        where_clauses.append(
            f"NumSegSoc = '{filtros['nss'].replace(chr(39), chr(39) + chr(39))}'"
        )
    if filtros.get("agregado"):
        where_clauses.append(
            f"Agregado = '{filtros['agregado'].replace(chr(39), chr(39) + chr(39))}'"
        )

    where_clause = " AND ".join(where_clauses) if where_clauses else "1=1"

    print(f"   WHERE: {where_clause[:100]}...")

    # Crear workbook
    wb = Workbook()
    wb.remove(wb.active)

    # HOJA 1: Dashboard Ejecutivo
    print("   [1/6] Dashboard Ejecutivo...")
    crear_hoja_dashboard_ejecutivo(wb, conn, db_path, where_clause, filtros)

    # HOJA 2: Análisis Temporal Completo
    print("   [2/6] Análisis Temporal Completo...")
    crear_hoja_analisis_temporal(wb, conn, db_path, where_clause)

    # HOJA 3: Mapa de Atención
    print("   [3/6] Mapa de Atención (UMF x Servicios)...")
    crear_hoja_mapa_atencion(wb, conn, db_path, where_clause)

    # HOJA 4: Perfil de Prestadores
    print("   [4/6] Perfil de Prestadores...")
    crear_hoja_perfil_prestadores(wb, conn, db_path, where_clause)

    # HOJA 5: Indicadores de Salud
    print("   [5/6] Indicadores de Salud y Calidad...")
    crear_hoja_indicadores_salud(wb, conn, db_path, where_clause)

    # HOJA 6: Datos Maestros
    print("   [6/6] Datos Maestros y Catálogos...")
    crear_hoja_datos_maestros(wb, conn, db_path, where_clause, filtros)

    conn.close()

    # Guardar
    filename = f"Dashboard_Estadistico_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(output_dir, filename)
    wb.save(filepath)

    print(f"Dashboard generado: {filepath}")
    return filepath
# HOJA 1: DASHBOARD EJECUTIVO
def crear_hoja_dashboard_ejecutivo(wb, conn, db_path, where_clause, filtros):
    """Hoja 1: Panel de control con KPIs y métricas principales"""
    ws = wb.create_sheet("Dashboard Ejecutivo")

    # Título
    ws.merge_cells("A1:P1")
    titulo = ws["A1"]
    titulo.value = "DASHBOARD EJECUTIVO - METRICAS CLAVE"
    aplicar_estilo_titulo(titulo, 16)
    ws.row_dimensions[1].height = 30

    # KPIs Principales
    ws.merge_cells("A3:P3")
    ws["A3"].value = "INDICADORES PRINCIPALES"
    aplicar_estilo_header(ws["A3"])

    # Query de KPIs
    query_kpis = f"""
        SELECT 
            COUNT(*) as total_registros,
            COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes_unicos,
            COUNT(DISTINCT Matricula) as prestadores,
            COUNT(DISTINCT UMF) as umfs,
            COUNT(DISTINCT Id_Equipo) as equipos,
            COUNT(DISTINCT Descripcion_Servicio) as servicios,
            COUNT(DISTINCT Clave_Accion) as acciones,
            COUNT(DISTINCT Periodo) as periodos,
            AVG(CAST(Edad AS DOUBLE)) as edad_prom,
            AVG(CAST(Peso AS DOUBLE)) as peso_prom,
            AVG(CAST(PSistolica AS DOUBLE)) as presion_prom
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
    """

    kpis = conn.execute(query_kpis).fetchone()

    headers_kpis = [
        "Total Registros",
        "Pacientes Únicos",
        "Prestadores",
        "UMFs",
        "Equipos",
        "Servicios",
        "Acciones",
        "Periodos",
        "Edad Prom",
        "Peso Prom",
        "Presión Prom",
    ]

    for col_idx, header in enumerate(headers_kpis, start=1):
        cell = ws.cell(row=4, column=col_idx)
        cell.value = header
        aplicar_estilo_header(cell)

    for col_idx, val in enumerate(kpis, start=1):
        cell = ws.cell(row=5, column=col_idx)
        if col_idx <= 8:
            cell.value = int(val) if val else 0
        else:
            cell.value = f"{val:.2f}" if val else "N/A"

    # TOP 50 PRESTADORES con todas sus métricas
    row = 7
    ws.merge_cells(f"A{row}:P{row}")
    ws[f"A{row}"].value = "TOP 50 PRESTADORES - PERFIL COMPLETO"
    aplicar_estilo_header(ws.cell(row=row, column=1))

    headers_prest = [
        "Matrícula",
        "Nombre",
        "Total Reg",
        "Pacientes",
        "UMF Principal",
        "Servicio Principal",
        "Equipo",
        "Acciones Únicas",
        "Turnos",
        "Meses Activos",
        "Prom/Día",
        "% del Total",
    ]

    row += 1
    for col_idx, header in enumerate(headers_prest, start=1):
        cell = ws.cell(row=row, column=col_idx)
        cell.value = header
        aplicar_estilo_header(cell)

    query_prestadores = f"""
        SELECT 
            Matricula,
            Nombre_Prestador,
            COUNT(*) as total,
            COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes,
            MODE() WITHIN GROUP (ORDER BY UMF) as umf_principal,
            MODE() WITHIN GROUP (ORDER BY Descripcion_Servicio) as servicio_principal,
            MODE() WITHIN GROUP (ORDER BY Id_Equipo) as equipo,
            COUNT(DISTINCT Clave_Accion) as acciones_unicas,
            COUNT(DISTINCT Descripcion_Turno_Adscrip) as turnos,
            COUNT(DISTINCT Periodo) as meses_activos,
            COUNT(*) / NULLIF(COUNT(DISTINCT Periodo), 0) as prom_por_mes
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY Matricula, Nombre_Prestador
        ORDER BY total DESC
        LIMIT 50
    """

    total_query = f"SELECT COUNT(*) FROM read_parquet('{db_path}') WHERE {where_clause}"
    total_registros = conn.execute(total_query).fetchone()[0]

    row += 1
    for prest_data in conn.execute(query_prestadores).fetchall():
        for col_idx, val in enumerate(prest_data, start=1):
            cell = ws.cell(row=row, column=col_idx)
            # Col 1-2: Texto (Matricula, Nombre)
            # Col 3-4: Números (Total, Pacientes)
            # Col 5-7: Texto (UMF, Servicio, Equipo)
            # Col 8-10: Números (Acciones, Turnos, Meses)
            # Col 11: Decimal (Prom/Mes)
            if col_idx in [1, 2, 5, 6, 7]:  # Texto
                cell.value = val
            elif col_idx in [3, 4, 8, 9, 10]:  # Enteros
                cell.value = int(val) if val else 0
            elif col_idx == 11:  # Decimal
                cell.value = f"{val:.2f}" if val else "0"
        # % del total
        ws.cell(
            row=row, column=12
        ).value = f"{100 * prest_data[2] / total_registros:.2f}%"
        row += 1

    # Ajustar anchos
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 30
    for col in ["C", "D", "E", "F", "G", "H", "I", "J", "K", "L"]:
        ws.column_dimensions[col].width = 12

    ws.freeze_panes = "A9"
# HOJA 2: ANÁLISIS TEMPORAL COMPLETO
def crear_hoja_analisis_temporal(wb, conn, db_path, where_clause):
    """Hoja 2: Todas las métricas por periodo/mes/año"""
    ws = wb.create_sheet("Análisis Temporal")

    ws.merge_cells("A1:O1")
    ws["A1"].value = "ANALISIS TEMPORAL COMPLETO - EVOLUCION POR PERIODO"
    aplicar_estilo_titulo(ws["A1"], 16)
    ws.row_dimensions[1].height = 30

    headers = [
        "Periodo",
        "Mes",
        "Año",
        "Total Registros",
        "Pacientes Únicos",
        "Prestadores Activos",
        "UMFs Activas",
        "Servicios",
        "Acciones Únicas",
        "Edad Prom",
        "Peso Prom",
        "Presión Sist",
        "Presión Diast",
        "Glucosa Prom",
        "Variación %",
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx)
        cell.value = header
        aplicar_estilo_header(cell)

    query = f"""
        SELECT 
            Periodo,
            Mes,
            Año,
            COUNT(*) as total,
            COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes,
            COUNT(DISTINCT Matricula) as prestadores,
            COUNT(DISTINCT UMF) as umfs,
            COUNT(DISTINCT Descripcion_Servicio) as servicios,
            COUNT(DISTINCT Clave_Accion) as acciones,
            AVG(CAST(Edad AS DOUBLE)) as edad_prom,
            AVG(CAST(Peso AS DOUBLE)) as peso_prom,
            AVG(CAST(PSistolica AS DOUBLE)) as presion_sist,
            AVG(CAST(PDiastolica AS DOUBLE)) as presion_diast,
            AVG(CAST(Glucosa AS DOUBLE)) as glucosa_prom
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY Periodo, Mes, Año
        ORDER BY Año, CAST(Mes AS INTEGER)
    """

    resultados = list(conn.execute(query).fetchall())

    row = 4
    for idx, temp_data in enumerate(resultados):
        for col_idx, val in enumerate(temp_data, start=1):
            cell = ws.cell(row=row, column=col_idx)
            if col_idx <= 3:
                cell.value = val
            elif col_idx <= 9:
                cell.value = int(val) if val else 0
            else:
                cell.value = f"{val:.2f}" if val else "N/A"

        # Calcular variación %
        if idx > 0:
            variacion = (
                (temp_data[3] - resultados[idx - 1][3]) / resultados[idx - 1][3]
            ) * 100
            ws.cell(row=row, column=15).value = f"{variacion:+.2f}%"
        else:
            ws.cell(row=row, column=15).value = "N/A"

        row += 1

    for col_letter in [
        "A",
        "B",
        "C",
        "D",
        "E",
        "F",
        "G",
        "H",
        "I",
        "J",
        "K",
        "L",
        "M",
        "N",
        "O",
    ]:
        ws.column_dimensions[col_letter].width = 12

    ws.freeze_panes = "A4"
# HOJA 3: MAPA DE ATENCIÓN
def crear_hoja_mapa_atencion(wb, conn, db_path, where_clause):
    """Hoja 3: UMF x Servicios con métricas completas"""
    ws = wb.create_sheet("Mapa de Atención")

    ws.merge_cells("A1:R1")
    ws["A1"].value = "MAPA DE ATENCION - UMF x SERVICIOS COMPLETO"
    aplicar_estilo_titulo(ws["A1"], 16)
    ws.row_dimensions[1].height = 30

    headers = [
        "UMF",
        "Registros",
        "Pacientes",
        "Prestadores",
        "Servicio Principal",
        "Acciones Únicas",
        "SIMF",
        "RAIS",
        "Otros Equipos",
        "Turno MAT",
        "Turno VESP",
        "Consultorio Principal",
        "Edad Prom",
        "Masculino",
        "Femenino",
        "% Total",
        "Periodo Más Activo",
        "Meses Activos",
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx)
        cell.value = header
        aplicar_estilo_header(cell)

    query = f"""
        SELECT 
            UMF,
            COUNT(*) as total,
            COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes,
            COUNT(DISTINCT Matricula) as prestadores,
            MODE() WITHIN GROUP (ORDER BY Descripcion_Servicio) as servicio_principal,
            COUNT(DISTINCT Clave_Accion) as acciones,
            SUM(CASE WHEN Id_Equipo = 'SIMF' THEN 1 ELSE 0 END) as simf,
            SUM(CASE WHEN Id_Equipo = 'RAIS' THEN 1 ELSE 0 END) as rais,
            SUM(CASE WHEN Id_Equipo NOT IN ('SIMF', 'RAIS') THEN 1 ELSE 0 END) as otros,
            SUM(CASE WHEN Descripcion_Turno_Adscrip LIKE '%MAT%' THEN 1 ELSE 0 END) as turno_mat,
            SUM(CASE WHEN Descripcion_Turno_Adscrip LIKE '%VESP%' THEN 1 ELSE 0 END) as turno_vesp,
            MODE() WITHIN GROUP (ORDER BY Descripcion_Consultorio_Adscrip) as consultorio_principal,
            AVG(CAST(Edad AS DOUBLE)) as edad_prom,
            SUM(CASE WHEN Sexo = 'M' THEN 1 ELSE 0 END) as masculino,
            SUM(CASE WHEN Sexo = 'F' THEN 1 ELSE 0 END) as femenino,
            MODE() WITHIN GROUP (ORDER BY Periodo) as periodo_mas_activo,
            COUNT(DISTINCT Periodo) as meses_activos
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY UMF
        ORDER BY total DESC
    """

    total_global = conn.execute(
        f"SELECT COUNT(*) FROM read_parquet('{db_path}') WHERE {where_clause}"
    ).fetchone()[0]

    row = 4
    for umf_data in conn.execute(query).fetchall():
        # umf_data tiene 17 elementos (índices 0-16)
        # 0:UMF, 1:total, 2:pacientes, 3:prestadores, 4:servicio_principal, 5:acciones,
        # 6:simf, 7:rais, 8:otros, 9:turno_mat, 10:turno_vesp, 11:consultorio_principal,
        # 12:edad_prom, 13:masculino, 14:femenino, 15:periodo_mas_activo, 16:meses_activos

        for idx, val in enumerate(umf_data):
            col_idx = idx + 1  # Columna Excel (1-based)
            cell = ws.cell(row=row, column=col_idx)

            if idx in [0, 4, 11, 15]:  # Texto: UMF, Servicio, Consultorio, Periodo
                cell.value = val
            elif idx == 12:  # Edad promedio (decimal)
                cell.value = f"{val:.2f}" if val else "N/A"
            else:  # Números enteros
                cell.value = int(val) if val else 0

        # % del total en col 16
        ws.cell(row=row, column=16).value = f"{100 * umf_data[1] / total_global:.2f}%"
        row += 1

    # Anchos
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["E"].width = 25
    ws.column_dimensions["L"].width = 25
    ws.column_dimensions["Q"].width = 12
    for col in ["B", "C", "D", "F", "G", "H", "I", "J", "K", "M", "N", "O", "P", "R"]:
        ws.column_dimensions[col].width = 10

    ws.freeze_panes = "A4"
# HOJA 4: PERFIL DE PRESTADORES
def crear_hoja_perfil_prestadores(wb, conn, db_path, where_clause):
    """Hoja 4: Tabla ancha con todas las métricas de prestadores"""
    ws = wb.create_sheet("Perfil Prestadores")

    ws.merge_cells("A1:T1")
    ws["A1"].value = "PERFIL COMPLETO DE PRESTADORES"
    aplicar_estilo_titulo(ws["A1"], 16)

    headers = [
        "Matrícula",
        "Nombre",
        "UMF",
        "Total Registros",
        "Pacientes Únicos",
        "Ene",
        "Feb",
        "Mar",
        "Abr",
        "May",
        "Jun",
        "Jul",
        "Ago",
        "Sep",
        "Oct",
        "Nov",
        "Dic",
        "Acciones Diferentes",
        "Servicio Principal",
        "Prom/Mes",
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=3, column=col_idx)
        cell.value = header
        aplicar_estilo_header(cell)

    # Query base prestadores
    query = f"""
        SELECT 
            Matricula,
            Nombre_Prestador,
            MODE() WITHIN GROUP (ORDER BY UMF) as umf_principal,
            COUNT(*) as total,
            COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 1 THEN 1 ELSE 0 END) as ene,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 2 THEN 1 ELSE 0 END) as feb,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 3 THEN 1 ELSE 0 END) as mar,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 4 THEN 1 ELSE 0 END) as abr,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 5 THEN 1 ELSE 0 END) as may,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 6 THEN 1 ELSE 0 END) as jun,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 7 THEN 1 ELSE 0 END) as jul,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 8 THEN 1 ELSE 0 END) as ago,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 9 THEN 1 ELSE 0 END) as sep,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 10 THEN 1 ELSE 0 END) as oct,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 11 THEN 1 ELSE 0 END) as nov,
            SUM(CASE WHEN CAST(Mes AS INTEGER) = 12 THEN 1 ELSE 0 END) as dic,
            COUNT(DISTINCT Clave_Accion) as acciones_diferentes,
            MODE() WITHIN GROUP (ORDER BY Descripcion_Servicio) as servicio_principal
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY Matricula, Nombre_Prestador
        ORDER BY total DESC
        LIMIT 500
    """

    row = 4
    for prest_data in conn.execute(query).fetchall():
        for col_idx, val in enumerate(prest_data, start=1):
            cell = ws.cell(row=row, column=col_idx)
            if col_idx in [1, 2, 3, 19]:  # Texto
                cell.value = val
            else:
                cell.value = int(val) if val else 0

        # Prom/Mes
        meses_activos = sum(1 for i in range(5, 17) if prest_data[i] > 0)
        prom_mes = prest_data[3] / meses_activos if meses_activos > 0 else 0
        ws.cell(row=row, column=20).value = f"{prom_mes:.2f}"
        row += 1

    # Anchos
    ws.column_dimensions["A"].width = 12
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 25
    ws.column_dimensions["S"].width = 25
    for col in [
        "D",
        "E",
        "F",
        "G",
        "H",
        "I",
        "J",
        "K",
        "L",
        "M",
        "N",
        "O",
        "P",
        "Q",
        "R",
        "T",
    ]:
        ws.column_dimensions[col].width = 8

    ws.freeze_panes = "A4"
# HOJA 5: INDICADORES DE SALUD
def crear_hoja_indicadores_salud(wb, conn, db_path, where_clause):
    """Hoja 5: Indicadores de salud por dimensiones + alertas"""
    ws = wb.create_sheet("Indicadores Salud")

    ws.merge_cells("A1:M1")
    ws["A1"].value = "INDICADORES DE SALUD Y CALIDAD"
    aplicar_estilo_titulo(ws["A1"], 16)

    # Promedios por UMF
    ws.merge_cells("A3:M3")
    ws["A3"].value = "PROMEDIOS DE SALUD POR UMF"
    aplicar_estilo_header(ws["A3"])

    headers = [
        "UMF",
        "Total Pacientes",
        "Edad Prom",
        "Peso Prom",
        "Talla Prom",
        "IMC Prom",
        "P.Sist Prom",
        "P.Diast Prom",
        "Glucosa Prom",
        "Alerta Presión",
        "Alerta Glucosa",
        "Alerta IMC",
        "% Datos Completos",
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx)
        cell.value = header
        aplicar_estilo_header(cell)

    query = f"""
        SELECT 
            UMF,
            COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes,
            AVG(CAST(Edad AS DOUBLE)) as edad_prom,
            AVG(CAST(Peso AS DOUBLE)) as peso_prom,
            AVG(CAST(Talla AS DOUBLE)) as talla_prom,
            AVG(CAST(PSistolica AS DOUBLE)) as presion_sist,
            AVG(CAST(PDiastolica AS DOUBLE)) as presion_diast,
            AVG(CAST(Glucosa AS DOUBLE)) as glucosa_prom,
            SUM(CASE WHEN CAST(PSistolica AS DOUBLE) > 140 OR CAST(PDiastolica AS DOUBLE) > 90 THEN 1 ELSE 0 END) as alerta_presion,
            SUM(CASE WHEN CAST(Glucosa AS DOUBLE) > 125 THEN 1 ELSE 0 END) as alerta_glucosa,
            SUM(CASE WHEN (CAST(Peso AS DOUBLE) / (CAST(Talla AS DOUBLE) * CAST(Talla AS DOUBLE))) > 30 THEN 1 ELSE 0 END) as alerta_imc,
            (COUNT(CASE WHEN CAST(Peso AS DOUBLE) > 0 AND CAST(Talla AS DOUBLE) > 0 THEN 1 END) * 100.0 / COUNT(*)) as pct_completo
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY UMF
        ORDER BY pacientes DESC
    """

    row = 5
    for umf_data in conn.execute(query).fetchall():
        ws.cell(row=row, column=1).value = umf_data[0]
        ws.cell(row=row, column=2).value = int(umf_data[1])

        # Promedios
        for col_idx in range(2, 8):
            val = umf_data[col_idx]
            cell = ws.cell(row=row, column=col_idx + 1)
            cell.value = f"{val:.2f}" if val else "N/A"

        # IMC calculado
        if umf_data[3] and umf_data[4] and umf_data[4] > 0:
            imc = umf_data[3] / (umf_data[4] * umf_data[4])
            ws.cell(row=row, column=6).value = f"{imc:.2f}"
        else:
            ws.cell(row=row, column=6).value = "N/A"

        # Alertas
        ws.cell(row=row, column=10).value = int(umf_data[8])
        ws.cell(row=row, column=11).value = int(umf_data[9])
        ws.cell(row=row, column=12).value = int(umf_data[10])
        ws.cell(row=row, column=13).value = f"{umf_data[11]:.2f}%"
        row += 1

    for col in ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M"]:
        ws.column_dimensions[col].width = 12
    ws.column_dimensions["A"].width = 30

    ws.freeze_panes = "A5"
# HOJA 6: DATOS MAESTROS
def crear_hoja_datos_maestros(wb, conn, db_path, where_clause, filtros):
    """Hoja 6: Catálogos y metadatos"""
    ws = wb.create_sheet("Datos Maestros")

    ws.merge_cells("A1:H1")
    ws["A1"].value = "CATALOGOS Y DATOS MAESTROS"
    aplicar_estilo_titulo(ws["A1"], 16)

    # Catálogo UMFs
    row = 3
    ws[f"A{row}"] = "UMFs REGISTRADAS"
    aplicar_estilo_header(ws.cell(row=row, column=1))
    ws[f"B{row}"] = "Total"
    aplicar_estilo_header(ws.cell(row=row, column=2))
    row += 1

    query_umf = f"""
        SELECT UMF, COUNT(*) as total
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY UMF
        ORDER BY total DESC
    """

    for umf in conn.execute(query_umf).fetchall():
        ws[f"A{row}"] = umf[0]
        ws[f"B{row}"] = int(umf[1])
        row += 1

    # Catálogo Servicios
    row += 2
    ws[f"D{row}"] = "SERVICIOS"
    aplicar_estilo_header(ws.cell(row=row, column=4))
    ws[f"E{row}"] = "Total"
    aplicar_estilo_header(ws.cell(row=row, column=5))
    row += 1

    query_serv = f"""
        SELECT Descripcion_Servicio, COUNT(*) as total
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        GROUP BY Descripcion_Servicio
        ORDER BY total DESC
    """

    start_row_serv = row
    for serv in conn.execute(query_serv).fetchall():
        ws.cell(row=row, column=4).value = serv[0]
        ws.cell(row=row, column=5).value = int(serv[1])
        row += 1

    # Metadatos
    meta_row = 3
    ws[f"G{meta_row}"] = "METADATOS"
    aplicar_estilo_header(ws.cell(row=meta_row, column=7))
    meta_row += 1

    ws[f"G{meta_row}"] = "Archivo:"
    ws[f"H{meta_row}"] = db_path
    meta_row += 1
    ws[f"G{meta_row}"] = "Generado:"
    ws[f"H{meta_row}"] = datetime.now().strftime("%d/%m/%Y %H:%M")
    meta_row += 2

    ws[f"G{meta_row}"] = "FILTROS APLICADOS:"
    aplicar_estilo_header(ws.cell(row=meta_row, column=7))
    meta_row += 1

    if any(filtros.values()):
        for filtro, valor in filtros.items():
            if valor:
                ws[f"G{meta_row}"] = filtro
                ws[f"H{meta_row}"] = valor
                meta_row += 1
    else:
        ws[f"G{meta_row}"] = "Sin filtros - Todos los datos"

    # Anchos
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["D"].width = 30
    ws.column_dimensions["G"].width = 15
    ws.column_dimensions["H"].width = 30

    ws.freeze_panes = "A4"
