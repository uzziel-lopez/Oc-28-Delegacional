#!/usr/bin/env python3
"""
Generador de Reportes Excel para Dashboard Web
Adaptado de dashboard_generator.py para trabajar con DuckDB
"""

import duckdb
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os
# ESTILOS EXCEL
COLOR_PRIMARY = "006341"
COLOR_PRIMARY_DARK = "005437"
COLOR_PRIMARY_SOFT = "E6F0EB"
COLOR_HEADER_ALT = "0B7A4E"
COLOR_ROW_ALT = "F6FAF8"


def excel_serial_to_datetime(value):
    """Convierte serial de Excel a datetime para celdas filtrables."""
    if value in (None, ""):
        return None
    try:
        serial = float(value)
        excel_base = datetime(1899, 12, 30)
        return excel_base + timedelta(days=serial)
    except (ValueError, TypeError):
        return None


def aplicar_estilo_encabezado(cell, bg_color=COLOR_PRIMARY, text_color="FFFFFF"):
    """Aplica estilo a una celda de encabezado"""
    cell.font = Font(name="Calibri", size=12, bold=True, color=text_color)
    cell.fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )


def aplicar_estilo_celda(cell, bg_color=None, bold=False, numero=False):
    """Aplica estilo a una celda normal"""
    cell.font = Font(name="Calibri", size=11, bold=bold)
    if bg_color:
        cell.fill = PatternFill(
            start_color=bg_color, end_color=bg_color, fill_type="solid"
        )
    cell.alignment = Alignment(
        horizontal="right" if numero else "left", vertical="center"
    )
    cell.border = Border(
        left=Side(style="thin", color="D3D3D3"),
        right=Side(style="thin", color="D3D3D3"),
        top=Side(style="thin", color="D3D3D3"),
        bottom=Side(style="thin", color="D3D3D3"),
    )
# CONSULTAS DUCKDB
def ejecutar_query_filtrada(db_path, filtros):
    """Ejecuta query en DuckDB aplicando filtros directo al Parquet (evita cargar 21M en memoria)"""

    print(f"   Filtros recibidos: {filtros}")

    conn = duckdb.connect(":memory:")

    # Construir WHERE clause - mapear nombres frontend -> backend
    where_clauses = []

    # MAPEO CRÍTICO: frontend usa 'codigo', backend usa 'Clave_Accion'
    # CASE-INSENSITIVE para evitar problema UP14 vs up14
    if filtros.get("codigo"):
        where_clauses.append("UPPER(Clave_Accion) = UPPER(?)")
        print(f"    Filtro Clave_Accion = {filtros['codigo'].upper()}")

    if filtros.get("nss"):
        where_clauses.append("NSS = ?")
        print(f"    Filtro NSS = {filtros['nss']}")

    if filtros.get("agregado"):
        where_clauses.append("Agregado = ?")
        print(f"    Filtro Agregado = {filtros['agregado']}")

    if filtros.get("clave_accion"):
        where_clauses.append("UPPER(Clave_Accion) = UPPER(?)")
        print(f"    Filtro Clave_Accion = {filtros['clave_accion'].upper()}")

    if filtros.get("equipo"):
        where_clauses.append("Id_Equipo = ?")
        print(f"    Filtro Equipo = {filtros['equipo']}")

    if filtros.get("prestador"):
        where_clauses.append("Matricula = ?")
        print(f"    Filtro Matricula = {filtros['prestador']}")

    if filtros.get("umf"):
        where_clauses.append("UMF LIKE ?")
        print(f"    Filtro UMF LIKE %{filtros['umf']}%")

    if filtros.get("servicio"):
        where_clauses.append("Descripcion_Servicio LIKE ?")
        print(f"    Filtro Servicio LIKE %{filtros['servicio']}%")

    # FILTROS FALTANTES CRÍTICOS
    if filtros.get("periodo"):
        where_clauses.append("Periodo = ?")
        print(f"    Filtro Periodo = {filtros['periodo']}")

    if filtros.get("mes"):
        where_clauses.append("CAST(Mes AS INTEGER) = ?")
        print(f"    Filtro Mes = {filtros['mes']}")

    if filtros.get("anio"):
        where_clauses.append("Año = ?")
        print(f"    Filtro Año = {filtros['anio']}")

    # Nuevos filtros operativos
    if filtros.get("sexo"):
        where_clauses.append("Sexo = ?")
        print(f"    Filtro Sexo = {filtros['sexo']}")

    if filtros.get("turno"):
        where_clauses.append("Descripcion_Turno_Adscrip = ?")
        print(f"    Filtro Turno = {filtros['turno']}")

    if filtros.get("consultorio"):
        where_clauses.append("Descripcion_Consultorio_Adscrip = ?")
        print(f"    Filtro Consultorio = {filtros['consultorio']}")

    # Filtros de rango
    if filtros.get("glucosa_min"):
        where_clauses.append("Glucosa >= ?")
        print(f"    Filtro Glucosa >= {filtros['glucosa_min']}")
    if filtros.get("glucosa_max"):
        where_clauses.append("Glucosa <= ?")
        print(f"    Filtro Glucosa <= {filtros['glucosa_max']}")

    if filtros.get("presion_min"):
        where_clauses.append("PSistolica >= ?")
        print(f"    Filtro Presión >= {filtros['presion_min']}")
    if filtros.get("presion_max"):
        where_clauses.append("PSistolica <= ?")
        print(f"    Filtro Presión <= {filtros['presion_max']}")

    if filtros.get("edad_min"):
        where_clauses.append("Edad >= ?")
        print(f"    Filtro Edad >= {filtros['edad_min']}")
    if filtros.get("edad_max"):
        where_clauses.append("Edad <= ?")
        print(f"    Filtro Edad <= {filtros['edad_max']}")

    # Query base - CRÍTICO: filtrar en el Parquet, NO después
    query = f"SELECT * FROM read_parquet('{db_path}')"

    if where_clauses:
        query += " WHERE " + " AND ".join(where_clauses)

    # LÍMITE DE SEGURIDAD: máximo 500k registros
    query += " LIMIT 500000"

    print(f"   Query: {query[:100]}...")

    # Preparar parámetros en orden
    params = []
    if filtros.get("codigo"):
        params.append(filtros["codigo"])
    if filtros.get("nss"):
        params.append(filtros["nss"])
    if filtros.get("agregado"):
        params.append(filtros["agregado"])
    if filtros.get("clave_accion"):
        params.append(filtros["clave_accion"])
    if filtros.get("equipo"):
        params.append(filtros["equipo"])
    if filtros.get("prestador"):
        params.append(filtros["prestador"])
    if filtros.get("umf"):
        params.append(f"%{filtros['umf']}%")
    if filtros.get("servicio"):
        params.append(f"%{filtros['servicio']}%")

    # Parámetros faltantes
    if filtros.get("periodo"):
        params.append(filtros["periodo"])
    if filtros.get("mes"):
        params.append(int(filtros["mes"]))
    if filtros.get("anio"):
        params.append(filtros["anio"])
    if filtros.get("sexo"):
        params.append(filtros["sexo"])
    if filtros.get("turno"):
        params.append(filtros["turno"])
    if filtros.get("consultorio"):
        params.append(filtros["consultorio"])
    if filtros.get("glucosa_min"):
        params.append(float(filtros["glucosa_min"]))
    if filtros.get("glucosa_max"):
        params.append(float(filtros["glucosa_max"]))
    if filtros.get("presion_min"):
        params.append(float(filtros["presion_min"]))
    if filtros.get("presion_max"):
        params.append(float(filtros["presion_max"]))
    if filtros.get("edad_min"):
        params.append(float(filtros["edad_min"]))
    if filtros.get("edad_max"):
        params.append(float(filtros["edad_max"]))

    print(f"   Parametros: {params}")

    try:
        # Ejecutar con parámetros
        result = conn.execute(query, params).fetchall()
        columns = [desc[0] for desc in conn.description]

        print(f"   Query ejecutada: {len(result)} registros recuperados")

        conn.close()

        # Convertir a lista de diccionarios
        registros = []
        for row in result:
            registros.append(dict(zip(columns, row)))

        return registros

    except Exception as e:
        print("   ERROR en query:")
        print(f"      {type(e).__name__}: {str(e)}")
        conn.close()
        raise
# ESTADÍSTICAS
def generar_estadisticas(registros):
    """Genera estadísticas de los registros"""
    stats = {
        "total": len(registros),
        "por_equipo": Counter(),
        "por_tipo_atencion": Counter(),
        "por_prestador": Counter(),
        "por_consultorio": Counter(),
        "por_sexo": Counter(),
        "por_turno": Counter(),
        "por_umf": Counter(),
        "por_mes": Counter(),
    }

    for reg in registros:
        stats["por_equipo"][reg.get("Id_Equipo", "Sin especificar")] += 1
        stats["por_tipo_atencion"][reg.get("Tipo_Atencion", "Sin especificar")] += 1

        # Prestador con matrícula
        prestador = reg.get("Nombre_Prestador", "Sin especificar")
        matricula = reg.get("Matricula", "")
        prestador_key = f"{prestador} ({matricula})" if matricula else prestador
        stats["por_prestador"][prestador_key] += 1

        stats["por_consultorio"][
            reg.get("Descripcion_Consultorio_Adscrip", "Sin especificar")
        ] += 1
        stats["por_sexo"][reg.get("Sexo", "Sin especificar")] += 1
        stats["por_turno"][reg.get("Descripcion_Turno_Adscrip", "Sin especificar")] += 1
        stats["por_umf"][reg.get("UMF", "Sin especificar")] += 1

        # Mes-Año
        fecha = reg.get("Mes", "")
        if fecha:
            stats["por_mes"][str(fecha)] += 1

    return stats
# CREACIÓN EXCEL
def crear_seccion_resumen(ws, stats, fila_inicio, titulo_extra=""):
    """Crea la sección de resumen general"""
    # Título
    ws.merge_cells(f"A{fila_inicio}:D{fila_inicio}")
    cell = ws[f"A{fila_inicio}"]
    cell.value = f"RESUMEN GENERAL {titulo_extra}"
    aplicar_estilo_encabezado(cell, bg_color=COLOR_PRIMARY_DARK)
    ws.row_dimensions[fila_inicio].height = 30

    fila = fila_inicio + 1

    # Total de registros
    ws.merge_cells(f"A{fila}:C{fila}")
    ws[f"A{fila}"].value = "Total de Registros:"
    aplicar_estilo_celda(ws[f"A{fila}"], bold=True)
    ws[f"D{fila}"].value = stats["total"]
    aplicar_estilo_celda(
        ws[f"D{fila}"], bg_color=COLOR_PRIMARY_SOFT, bold=True, numero=True
    )
    ws.row_dimensions[fila].height = 25

    return fila + 2


def crear_tabla_estadisticas(
    ws, titulo, datos, columna_inicio, fila_inicio, color_tema
):
    """Crea una tabla de estadísticas con diseño profesional"""
    col_letra = get_column_letter(columna_inicio)
    col_letra_valor = get_column_letter(columna_inicio + 1)

    # Título de la sección
    ws.merge_cells(f"{col_letra}{fila_inicio}:{col_letra_valor}{fila_inicio}")
    cell = ws[f"{col_letra}{fila_inicio}"]
    cell.value = titulo
    aplicar_estilo_encabezado(cell, bg_color=color_tema)
    ws.row_dimensions[fila_inicio].height = 25

    fila = fila_inicio + 1

    # Encabezados
    ws[f"{col_letra}{fila}"].value = "Categoría"
    ws[f"{col_letra_valor}{fila}"].value = "Cantidad"
    aplicar_estilo_encabezado(ws[f"{col_letra}{fila}"], bg_color=COLOR_HEADER_ALT)
    aplicar_estilo_encabezado(ws[f"{col_letra_valor}{fila}"], bg_color=COLOR_HEADER_ALT)

    fila += 1

    # Datos ordenados por cantidad (descendente)
    datos_ordenados = sorted(datos.items(), key=lambda x: x[1], reverse=True)[
        :20
    ]  # Top 20

    colores_alternos = ["FFFFFF", COLOR_ROW_ALT]
    for idx, (categoria, cantidad) in enumerate(datos_ordenados):
        color = colores_alternos[idx % 2]

        ws[f"{col_letra}{fila}"].value = str(categoria)[:50]  # Truncar si es muy largo
        aplicar_estilo_celda(ws[f"{col_letra}{fila}"], bg_color=color)

        ws[f"{col_letra_valor}{fila}"].value = cantidad
        aplicar_estilo_celda(
            ws[f"{col_letra_valor}{fila}"], bg_color=color, numero=True
        )

        fila += 1

    # Total al final
    ws[f"{col_letra}{fila}"].value = "TOTAL"
    ws[f"{col_letra_valor}{fila}"].value = sum(datos.values())
    aplicar_estilo_celda(
        ws[f"{col_letra}{fila}"], bg_color=COLOR_PRIMARY_SOFT, bold=True
    )
    aplicar_estilo_celda(
        ws[f"{col_letra_valor}{fila}"],
        bg_color=COLOR_PRIMARY_SOFT,
        bold=True,
        numero=True,
    )

    return fila + 2


def crear_hoja_registros(wb, registros, titulo_hoja):
    """Crea una hoja con todos los registros filtrados"""
    ws = wb.create_sheet(titulo_hoja)

    if not registros:
        return

    columnas = list(registros[0].keys())

    # Título
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columnas))
    titulo = ws.cell(row=1, column=1)
    titulo.value = f"REGISTROS COMPLETOS ({len(registros)} registros)"
    aplicar_estilo_encabezado(titulo, bg_color=COLOR_PRIMARY_DARK)
    ws.row_dimensions[1].height = 30
    titulo.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")

    # Encabezados de columnas
    for col_idx, columna in enumerate(columnas, start=1):
        cell = ws.cell(row=2, column=col_idx)
        cell.value = columna
        aplicar_estilo_encabezado(cell, bg_color=COLOR_HEADER_ALT)
        ws.column_dimensions[get_column_letter(col_idx)].width = 20

    ws.row_dimensions[2].height = 25

    # Datos (máximo 100,000 para evitar Excel lento)
    colores_alternos = ["FFFFFF", COLOR_ROW_ALT]
    fecha_idx = columnas.index("Fecha") if "Fecha" in columnas else -1
    for row_idx, registro in enumerate(registros[:100000], start=3):
        color = colores_alternos[row_idx % 2]
        for col_idx, columna in enumerate(columnas, start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            valor = registro.get(columna, "")
            if fecha_idx >= 0 and (col_idx - 1) == fecha_idx:
                fecha_dt = excel_serial_to_datetime(valor)
                if fecha_dt:
                    cell.value = fecha_dt
                    cell.number_format = "dd-mm-yyyy"
                else:
                    cell.value = str(valor) if valor is not None else ""
            else:
                cell.value = str(valor) if valor is not None else ""
            aplicar_estilo_celda(cell, bg_color=color)

    # Congelar paneles
    ws.freeze_panes = "A3"


def crear_hoja_analisis_detallado(wb, registros, filtro_nombre):
    """Crea una hoja con análisis detallado por prestador"""
    print("   Creando hoja de análisis detallado por prestador...")

    ws = wb.create_sheet("Analisis por Prestador")

    if not registros:
        return

    # Agrupar datos por prestador
    prestadores_detalle = defaultdict(
        lambda: {
            "total": 0,
            "por_tipo_atencion": Counter(),
            "por_turno": Counter(),
            "por_consultorio": Counter(),
            "por_equipo": Counter(),
            "por_sexo": Counter(),
        }
    )

    for reg in registros:
        prestador = reg.get("Nombre_Prestador", "Sin especificar")
        prestadores_detalle[prestador]["total"] += 1
        prestadores_detalle[prestador]["por_tipo_atencion"][
            reg.get("Tipo_Atencion", "N/A")
        ] += 1
        prestadores_detalle[prestador]["por_turno"][
            reg.get("Descripcion_Turno_Adscrip", "N/A")
        ] += 1
        prestadores_detalle[prestador]["por_consultorio"][
            reg.get("Descripcion_Consultorio_Adscrip", "N/A")
        ] += 1
        prestadores_detalle[prestador]["por_equipo"][reg.get("Id_Equipo", "N/A")] += 1
        prestadores_detalle[prestador]["por_sexo"][reg.get("Sexo", "N/A")] += 1

    # Título principal
    ws.merge_cells("A1:F1")
    titulo = ws["A1"]
    titulo.value = "ANALISIS DETALLADO POR PRESTADOR"
    aplicar_estilo_encabezado(titulo, bg_color=COLOR_PRIMARY_DARK)
    ws.row_dimensions[1].height = 35
    titulo.font = Font(name="Calibri", size=16, bold=True, color="FFFFFF")

    # Configurar anchos
    ws.column_dimensions["A"].width = 35
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 15
    ws.column_dimensions["D"].width = 30
    ws.column_dimensions["E"].width = 15
    ws.column_dimensions["F"].width = 15

    fila = 3

    # Ordenar prestadores por total de registros
    prestadores_ordenados = sorted(
        prestadores_detalle.items(), key=lambda x: x[1]["total"], reverse=True
    )

    for idx, (prestador, datos) in enumerate(prestadores_ordenados):
        # Encabezado del prestador
        ws.merge_cells(f"A{fila}:F{fila}")
        cell_prestador = ws[f"A{fila}"]
        cell_prestador.value = f"{prestador} - Total: {datos['total']} registros"
        aplicar_estilo_encabezado(cell_prestador, bg_color=COLOR_PRIMARY)
        ws.row_dimensions[fila].height = 25
        fila += 1

        # Crear tabla de desglose
        # Encabezados
        ws[f"A{fila}"].value = "Tipo Atención"
        ws[f"B{fila}"].value = "Cantidad"
        ws[f"C{fila}"].value = "Turno"
        ws[f"D{fila}"].value = "Cantidad"
        ws[f"E{fila}"].value = "Equipo"
        ws[f"F{fila}"].value = "Cantidad"

        for col in ["A", "B", "C", "D", "E", "F"]:
            aplicar_estilo_encabezado(ws[f"{col}{fila}"], bg_color=COLOR_HEADER_ALT)
        fila += 1

        # Datos - encontrar el máximo de filas necesarias
        tipo_atencion_items = list(datos["por_tipo_atencion"].items())
        turno_items = list(datos["por_turno"].items())
        equipo_items = list(datos["por_equipo"].items())

        max_filas = max(len(tipo_atencion_items), len(turno_items), len(equipo_items))

        for i in range(max_filas):
            color = "FFFFFF" if i % 2 == 0 else COLOR_ROW_ALT

            # Tipo de Atención
            if i < len(tipo_atencion_items):
                tipo, cant = tipo_atencion_items[i]
                ws[f"A{fila}"].value = tipo
                ws[f"B{fila}"].value = cant
                aplicar_estilo_celda(ws[f"A{fila}"], bg_color=color)
                aplicar_estilo_celda(ws[f"B{fila}"], bg_color=color, numero=True)

            # Turno
            if i < len(turno_items):
                turno, cant = turno_items[i]
                ws[f"C{fila}"].value = turno
                ws[f"D{fila}"].value = cant
                aplicar_estilo_celda(ws[f"C{fila}"], bg_color=color)
                aplicar_estilo_celda(ws[f"D{fila}"], bg_color=color, numero=True)

            # Equipo
            if i < len(equipo_items):
                equipo, cant = equipo_items[i]
                ws[f"E{fila}"].value = equipo
                ws[f"F{fila}"].value = cant
                aplicar_estilo_celda(ws[f"E{fila}"], bg_color=color)
                aplicar_estilo_celda(ws[f"F{fila}"], bg_color=color, numero=True)

            fila += 1

        # Sección de consultorios y sexo en las siguientes filas
        fila += 1
        ws[f"A{fila}"].value = "Consultorio"
        ws[f"B{fila}"].value = "Cantidad"
        ws[f"C{fila}"].value = "Sexo"
        ws[f"D{fila}"].value = "Cantidad"

        for col in ["A", "B", "C", "D"]:
            aplicar_estilo_encabezado(ws[f"{col}{fila}"], bg_color=COLOR_PRIMARY)
        fila += 1

        consultorio_items = list(datos["por_consultorio"].items())
        sexo_items = list(datos["por_sexo"].items())
        max_filas2 = max(len(consultorio_items), len(sexo_items))

        for i in range(max_filas2):
            color = "FFFFFF" if i % 2 == 0 else COLOR_ROW_ALT

            # Consultorio
            if i < len(consultorio_items):
                consultorio, cant = consultorio_items[i]
                ws[f"A{fila}"].value = consultorio
                ws[f"B{fila}"].value = cant
                aplicar_estilo_celda(ws[f"A{fila}"], bg_color=color)
                aplicar_estilo_celda(ws[f"B{fila}"], bg_color=color, numero=True)

            # Sexo
            if i < len(sexo_items):
                sexo, cant = sexo_items[i]
                ws[f"C{fila}"].value = sexo
                ws[f"D{fila}"].value = cant
                aplicar_estilo_celda(ws[f"C{fila}"], bg_color=color)
                aplicar_estilo_celda(ws[f"D{fila}"], bg_color=color, numero=True)

            fila += 1

        # Espacio entre prestadores
        fila += 2

    print(
        f"    Análisis detallado de {len(prestadores_ordenados)} prestadores agregado"
    )
# GENERADORES PRINCIPALES
def generar_reporte_completo(db_path, filtros, output_dir="static"):
    """Genera reporte Excel completo con 3 hojas (Dashboard, Análisis, Registros)"""

    print(f"Generando reporte completo con filtros: {filtros}")

    # Obtener registros
    registros = ejecutar_query_filtrada(db_path, filtros)

    if len(registros) == 0:
        raise ValueError("No se encontraron registros con los filtros aplicados")

    if len(registros) > 500000:
        raise ValueError(
            f"Demasiados registros ({len(registros):,}). Máximo: 500,000. Aplica más filtros."
        )

    # Generar estadísticas
    stats = generar_estadisticas(registros)

    # Crear Excel
    wb = Workbook()
    ws = wb.active

    # Título del filtro
    filtro_nombre = filtros.get("clave_accion") or filtros.get("nss") or "Filtrado"
    ws.title = f"Dashboard {filtro_nombre[:20]}"

    # Configurar anchos
    for col in ["A", "B", "C", "D", "E", "F"]:
        ws.column_dimensions[col].width = 25

    # Título principal
    ws.merge_cells("A1:F1")
    titulo = ws["A1"]
    titulo.value = f"DASHBOARD - {filtro_nombre.upper()}"
    aplicar_estilo_encabezado(titulo, bg_color=COLOR_PRIMARY_DARK)
    ws.row_dimensions[1].height = 40
    titulo.font = Font(name="Calibri", size=18, bold=True, color="FFFFFF")

    # Fecha de generación
    ws.merge_cells("A2:F2")
    fecha = ws["A2"]
    fecha.value = f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}"
    fecha.font = Font(name="Calibri", size=10, italic=True)
    fecha.alignment = Alignment(horizontal="center")
    ws.row_dimensions[2].height = 20

    # Resumen general
    fila_actual = 4
    fila_actual = crear_seccion_resumen(ws, stats, fila_actual, filtro_nombre)

    # Tablas en disposición 2x3
    colores_tema = ["006341", "0B7A4E", "2F8F69", "005437", "3B7D61", "0F5B46"]

    # Primera fila de tablas
    fila_tabla = fila_actual

    ultima_fila = crear_tabla_estadisticas(
        ws, "POR EQUIPO", stats["por_equipo"], 1, fila_tabla, colores_tema[0]
    )
    ultima_fila = max(
        ultima_fila,
        crear_tabla_estadisticas(
            ws,
            "POR TIPO ATENCION",
            stats["por_tipo_atencion"],
            3,
            fila_tabla,
            colores_tema[1],
        ),
    )
    ultima_fila = max(
        ultima_fila,
        crear_tabla_estadisticas(
            ws, "POR SEXO", stats["por_sexo"], 5, fila_tabla, colores_tema[2]
        ),
    )

    # Segunda fila de tablas
    fila_tabla = ultima_fila + 1

    ultima_fila = crear_tabla_estadisticas(
        ws, "TOP PRESTADORES", stats["por_prestador"], 1, fila_tabla, colores_tema[3]
    )
    ultima_fila = max(
        ultima_fila,
        crear_tabla_estadisticas(
            ws, "POR UMF", stats["por_umf"], 3, fila_tabla, colores_tema[4]
        ),
    )
    ultima_fila = max(
        ultima_fila,
        crear_tabla_estadisticas(
            ws, "POR MES", stats["por_mes"], 5, fila_tabla, colores_tema[5]
        ),
    )

    # Hoja de análisis por prestador
    crear_hoja_analisis_detallado(wb, registros, filtro_nombre)

    # Hoja de registros
    crear_hoja_registros(wb, registros, "Registros Completos")

    # Guardar
    filename = (
        f"Reporte_{filtro_nombre}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    )
    filepath = os.path.join(output_dir, filename)
    wb.save(filepath)

    print(f"Reporte generado: {filepath}")
    return filepath


def generar_dashboard_estadistico(db_path, filtros, output_dir="static"):
    """Genera Excel SOLO con estadísticas (sin registros crudos) - siempre disponible"""

    print("Generando dashboard estadistico...")
    print(f"   DB Path: {db_path}")
    print(f"   Filtros: {filtros}")

    try:
        # Obtener registros
        print("   [1/6] Ejecutando query...")
        registros = ejecutar_query_filtrada(db_path, filtros)
        print(f"    Query completada: {len(registros)} registros")

        if len(registros) == 0:
            raise ValueError("No hay datos para generar el dashboard")

        # Generar estadísticas
        print("   [2/6] Generando estadísticas...")
        stats = generar_estadisticas(registros)
        print(f"    Stats generadas: {stats['total']} registros")

        # Crear Excel
        print("   [3/6] Creando workbook Excel...")
        wb = Workbook()
        ws = wb.active
        ws.title = "Dashboard Estadístico"
        print("    Workbook creado")

        # Configurar anchos
        print("   [4/6] Configurando estructura...")
        for col in ["A", "B", "C", "D", "E", "F"]:
            ws.column_dimensions[col].width = 25

        # Título principal
        ws.merge_cells("A1:F1")
        titulo = ws["A1"]
        titulo.value = "DASHBOARD ESTADISTICO - IMSS"
        aplicar_estilo_encabezado(titulo, bg_color=COLOR_PRIMARY_DARK)
        ws.row_dimensions[1].height = 40
        titulo.font = Font(name="Calibri", size=18, bold=True, color="FFFFFF")

        # Fecha
        ws.merge_cells("A2:F2")
        fecha = ws["A2"]
        fecha.value = f"Generado: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')} | Registros: {stats['total']:,}"
        fecha.font = Font(name="Calibri", size=10, italic=True)
        fecha.alignment = Alignment(horizontal="center")

        # Resumen
        fila_actual = 4
        fila_actual = crear_seccion_resumen(ws, stats, fila_actual)
        print("    Estructura lista")

        # Tablas
        print("   [5/6] Creando tablas estadísticas...")
        colores_tema = ["006341", "0B7A4E", "2F8F69", "005437", "3B7D61", "0F5B46"]
        fila_tabla = fila_actual

        ultima_fila = crear_tabla_estadisticas(
            ws, "POR EQUIPO", stats["por_equipo"], 1, fila_tabla, colores_tema[0]
        )
        ultima_fila = max(
            ultima_fila,
            crear_tabla_estadisticas(
                ws,
                "POR TIPO ATENCION",
                stats["por_tipo_atencion"],
                3,
                fila_tabla,
                colores_tema[1],
            ),
        )
        ultima_fila = max(
            ultima_fila,
            crear_tabla_estadisticas(
                ws, "POR SEXO", stats["por_sexo"], 5, fila_tabla, colores_tema[2]
            ),
        )

        fila_tabla = ultima_fila + 1

        ultima_fila = crear_tabla_estadisticas(
            ws,
            "TOP 20 PRESTADORES",
            stats["por_prestador"],
            1,
            fila_tabla,
            colores_tema[3],
        )
        ultima_fila = max(
            ultima_fila,
            crear_tabla_estadisticas(
                ws, "TOP UMF", stats["por_umf"], 3, fila_tabla, colores_tema[4]
            ),
        )
        ultima_fila = max(
            ultima_fila,
            crear_tabla_estadisticas(
                ws,
                "EVOLUCION MENSUAL",
                stats["por_mes"],
                5,
                fila_tabla,
                colores_tema[5],
            ),
        )
        print("    Tablas creadas")

        # Guardar
        print("   [6/6] Guardando archivo...")
        filename = (
            f"Dashboard_Estadistico_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        )
        filepath = os.path.join(output_dir, filename)
        wb.save(filepath)

        print(f"Dashboard estadistico generado: {filepath}")
        return filepath

    except Exception as e:
        print("ERROR en generar_dashboard_estadistico:")
        print(f"   Tipo: {type(e).__name__}")
        print(f"   Mensaje: {str(e)}")
        import traceback

        traceback.print_exc()
        raise
