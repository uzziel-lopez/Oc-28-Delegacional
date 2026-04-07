#!/usr/bin/env python3
"""
Generador de Reportes Excel para Prestadores y Periodos
Usa openpyxl para generar archivos con estilos profesionales
"""

import duckdb
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os
from datetime import datetime, timedelta
# CONVERSIÓN DE FECHAS
def convert_excel_date(serial_number):
    """Convierte número serial de Excel a formato DD-MM-YYYY"""
    if not serial_number or serial_number == "":
        return ""
    try:
        serial = float(serial_number)
        excel_base = datetime(1899, 12, 30)
        fecha = excel_base + timedelta(days=serial)
        return fecha.strftime("%d-%m-%Y")
    except (ValueError, TypeError):
        return str(serial_number)


def excel_to_datetime(serial_number):
    """Convierte serial de Excel a datetime para celdas filtrables en Excel."""
    if serial_number in (None, ""):
        return None
    try:
        serial = float(serial_number)
        excel_base = datetime(1899, 12, 30)
        return excel_base + timedelta(days=serial)
    except (ValueError, TypeError):
        return None


def normalize_date_text(value):
    """Normaliza texto de fecha duplicado como '01-01-2025 01-01-2025'."""
    text = str(value or "").strip()
    if not text:
        return ""
    parts = text.split()
    if len(parts) == 2 and parts[0] == parts[1]:
        return parts[0]
    return text
# ESTILOS EXCEL
def aplicar_estilo_encabezado(cell, bg_color="006455", text_color="FFFFFF"):
    """Aplica estilo a una celda de encabezado (verde IMSS)"""
    cell.font = Font(name="Calibri", size=11, bold=True, color=text_color)
    cell.fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )


def aplicar_estilo_celda(cell, bg_color=None, bold=False):
    """Aplica estilo a una celda normal"""
    cell.font = Font(name="Calibri", size=10, bold=bold)
    if bg_color:
        cell.fill = PatternFill(
            start_color=bg_color, end_color=bg_color, fill_type="solid"
        )
    cell.alignment = Alignment(horizontal="left", vertical="center")
    cell.border = Border(
        left=Side(style="thin", color="E0E0E0"),
        right=Side(style="thin", color="E0E0E0"),
        top=Side(style="thin", color="E0E0E0"),
        bottom=Side(style="thin", color="E0E0E0"),
    )


def aplicar_estilo_titulo(cell, size=14):
    """Aplica estilo a un título"""
    cell.font = Font(name="Calibri", size=size, bold=True, color="006455")
    cell.alignment = Alignment(horizontal="left", vertical="center")


def construir_filtros_where(filtros):
    """Construye filtros SQL compartidos para exportaciones."""
    where_clauses = []

    if filtros.get("codigo"):
        codigo_safe = filtros["codigo"].replace("'", "''")
        where_clauses.append(f"Clave_Accion = '{codigo_safe}'")

    if filtros.get("nss"):
        nss_safe = filtros["nss"].replace("'", "''")
        where_clauses.append(f"NumSegSoc = '{nss_safe}'")

    if filtros.get("agregado"):
        agregado_safe = filtros["agregado"].replace("'", "''")
        where_clauses.append(f"Agregado = '{agregado_safe}'")

    if filtros.get("umf"):
        umf_safe = filtros["umf"].replace("'", "''")
        where_clauses.append(f"UMF LIKE '%{umf_safe}%'")

    if filtros.get("servicio"):
        servicio_safe = filtros["servicio"].replace("'", "''")
        where_clauses.append(f"Descripcion_Servicio LIKE '%{servicio_safe}%'")

    if filtros.get("periodo"):
        periodo_safe = filtros["periodo"].replace("'", "''")
        where_clauses.append(f"Periodo = '{periodo_safe}'")

    if filtros.get("mes"):
        where_clauses.append(f"CAST(Mes AS INTEGER) = {int(filtros['mes'])}")

    if filtros.get("anio"):
        anio_safe = filtros["anio"].replace("'", "''")
        where_clauses.append(f"Año = '{anio_safe}'")

    if filtros.get("sexo"):
        sexo_safe = filtros["sexo"].replace("'", "''")
        where_clauses.append(f"Sexo = '{sexo_safe}'")

    if filtros.get("turno"):
        turno_safe = filtros["turno"].replace("'", "''")
        where_clauses.append(f"Descripcion_Turno_Adscrip = '{turno_safe}'")

    if filtros.get("equipo"):
        equipo_safe = filtros["equipo"].replace("'", "''")
        where_clauses.append(f"Id_Equipo = '{equipo_safe}'")

    if filtros.get("consultorio"):
        consultorio_safe = filtros["consultorio"].replace("'", "''")
        where_clauses.append(f"Descripcion_Consultorio_Adscrip = '{consultorio_safe}'")

    if filtros.get("glucosa_min"):
        where_clauses.append(f"Glucosa >= {float(filtros['glucosa_min'])}")

    if filtros.get("glucosa_max"):
        where_clauses.append(f"Glucosa <= {float(filtros['glucosa_max'])}")

    if filtros.get("presion_min"):
        where_clauses.append(f"PSistolica >= {float(filtros['presion_min'])}")

    if filtros.get("presion_max"):
        where_clauses.append(f"PSistolica <= {float(filtros['presion_max'])}")

    if filtros.get("edad_min"):
        where_clauses.append(f"Edad >= {float(filtros['edad_min'])}")

    if filtros.get("edad_max"):
        where_clauses.append(f"Edad <= {float(filtros['edad_max'])}")

    return where_clauses
# GENERADORES
def generar_excel_registros_prestador(
    db_path, matricula, nombre_prestador, filtros, output_dir="static"
):
    """
    Genera Excel con los registros de un prestador específico
    Respeta TODOS los filtros globales aplicados
    """
    print(f" Generando Excel de registros para prestador: {nombre_prestador}")

    conn = duckdb.connect(":memory:")

    # Construir WHERE clause con TODOS los filtros
    where_clauses = [f"Matricula = '{matricula.replace(chr(39), chr(39) + chr(39))}'"]

    where_clauses.extend(construir_filtros_where(filtros))

    where_clause = " AND ".join(where_clauses)

    query = f"""
        SELECT 
            CvePresup, Fecha, Descripcion_Servicio, Matricula, NumSegSoc, Agregado,
            Nombre_Paciente, Descripcion_Consultorio_Adscrip, Descripcion_Turno_Adscrip,
            Sexo, Grupo, Edad, Peso, Talla, PSistolica, PDiastolica, Glucosa,
            Tipo_Atencion, Descripcion_Accion, Clave_Accion, Id_Equipo, UMF,
            Periodo, Mes, Año
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        ORDER BY Fecha
        LIMIT 50000
    """

    result = conn.execute(query).fetchall()
    conn.close()

    if len(result) == 0:
        raise ValueError("No hay registros para exportar")

    # Crear Excel
    wb = Workbook()
    ws = wb.active
    ws.title = "Registros"

    # Título
    ws.merge_cells("A1:Y1")
    titulo = ws["A1"]
    titulo.value = f"REGISTROS DEL PRESTADOR: {nombre_prestador}"
    aplicar_estilo_titulo(titulo, size=16)
    ws.row_dimensions[1].height = 25

    # Info
    ws.merge_cells("A2:Y2")
    info = ws["A2"]
    info.value = f"Matrícula: {matricula}   |   Fecha de Exportación: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    info.font = Font(name="Calibri", size=10, color="666666")
    info.alignment = Alignment(horizontal="left")
    ws.row_dimensions[2].height = 20

    # Headers en fila 4
    headers = [
        "CvePresup",
        "Fecha",
        "Servicio",
        "Matrícula",
        "NSS",
        "Agregado",
        "Paciente",
        "Consultorio",
        "Turno",
        "Sexo",
        "Grupo",
        "Edad",
        "Peso",
        "Talla",
        "P.Sist.",
        "P.Diast.",
        "Glucosa",
        "Tipo Atenc.",
        "Desc. Acción",
        "Clave Acción",
        "Equipo",
        "UMF",
        "Periodo",
        "Mes",
        "Año",
    ]

    for col_idx, header in enumerate(headers, start=1):
        cell = ws.cell(row=4, column=col_idx)
        cell.value = header
        aplicar_estilo_encabezado(cell)

    ws.row_dimensions[4].height = 25

    # Datos
    colores = ["FFFFFF", "F8F9FA"]
    for row_idx, row_data in enumerate(result, start=5):
        color = colores[row_idx % 2]
        for col_idx, valor in enumerate(row_data, start=1):
            cell = ws.cell(row=row_idx, column=col_idx)
            # Convertir fecha (columna 2, índice 1 en row_data)
            if col_idx == 2:  # Columna Fecha
                fecha_dt = excel_to_datetime(valor)
                if fecha_dt:
                    cell.value = fecha_dt
                    cell.number_format = "dd-mm-yyyy"
                else:
                    cell.value = normalize_date_text(convert_excel_date(valor))
            else:
                cell.value = str(valor) if valor is not None else ""
            aplicar_estilo_celda(cell, bg_color=color)

    # Anchos de columna
    anchos = [
        15,
        12,
        25,
        12,
        13,
        10,
        25,
        20,
        12,
        6,
        8,
        6,
        8,
        8,
        10,
        10,
        10,
        15,
        30,
        12,
        10,
        25,
        10,
        6,
        6,
    ]
    for idx, ancho in enumerate(anchos, start=1):
        ws.column_dimensions[get_column_letter(idx)].width = ancho

    # Congelar paneles
    ws.freeze_panes = "A5"

    # Guardar
    filename = f"Registros_{nombre_prestador.replace(' ', '_')[:30]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(output_dir, filename)
    wb.save(filepath)

    print(f" Excel generado: {filepath} ({len(result)} registros)")
    return filepath


def generar_excel_pacientes_periodo(
    db_path, matricula, mes, anio, nombre_prestador, filtros, output_dir="static"
):
    """
    Genera Excel con pacientes de un periodo específico (2 hojas)
    Respeta TODOS los filtros globales aplicados
    """
    print(f" Generando Excel de pacientes para periodo {mes}-{anio}")

    conn = duckdb.connect(":memory:")

    # Construir WHERE clause
    where_clauses = [
        f"Matricula = '{matricula.replace(chr(39), chr(39) + chr(39))}'",
        f"CAST(Mes AS INTEGER) = {int(mes)}",
        f"Año = '{anio}'",
    ]

    filtros_globales = dict(filtros or {})
    filtros_globales.pop("mes", None)
    filtros_globales.pop("anio", None)
    where_clauses.extend(construir_filtros_where(filtros_globales))

    where_clause = " AND ".join(where_clauses)

    # Query para todos los registros del periodo
    query = f"""
        SELECT 
            NumSegSoc, Agregado, Nombre_Paciente, Sexo, Edad, UMF,
            CvePresup, Fecha, Descripcion_Servicio, Matricula, Nombre_Prestador,
            Descripcion_Consultorio_Adscrip, Descripcion_Turno_Adscrip, Grupo,
            Peso, Talla, PSistolica, PDiastolica, Glucosa, Tipo_Atencion,
            Descripcion_Accion, Clave_Accion, Id_Equipo, Periodo, Mes, Año
        FROM read_parquet('{db_path}')
        WHERE {where_clause}
        ORDER BY NumSegSoc, Agregado, Fecha
    """

    result = conn.execute(query).fetchall()
    conn.close()

    if len(result) == 0:
        raise ValueError("No hay datos para exportar")

    # Agrupar por paciente
    pacientes = {}
    for row in result:
        key = (row[0], row[1])  # NSS, Agregado
        if key not in pacientes:
            pacientes[key] = {
                "nss": row[0],
                "agregado": row[1],
                "nombre": row[2],
                "sexo": row[3],
                "edad": row[4],
                "umf": row[5],
                "registros": [],
            }
        pacientes[key]["registros"].append(row)

    # Crear Excel
    wb = Workbook()
# HOJA 1: Pacientes Únicos
    ws1 = wb.active
    ws1.title = "Pacientes Únicos"

    # Título
    ws1.merge_cells("A1:F1")
    titulo1 = ws1["A1"]
    titulo1.value = f"PACIENTES ÚNICOS - PERIODO {mes}-{anio}"
    aplicar_estilo_titulo(titulo1, size=14)
    ws1.row_dimensions[1].height = 25

    # Info
    ws1.merge_cells("A2:F2")
    info1 = ws1["A2"]
    info1.value = f"Prestador: {nombre_prestador}   |   Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')}"
    info1.font = Font(name="Calibri", size=10, color="666666")
    ws1.row_dimensions[2].height = 20

    # Headers
    headers1 = [
        "ID",
        "NSS",
        "Agregado",
        "Paciente",
        "Sexo",
        "Edad",
        "UMF",
        "Total Acciones",
    ]
    for col_idx, header in enumerate(headers1, start=1):
        cell = ws1.cell(row=4, column=col_idx)
        cell.value = header
        aplicar_estilo_encabezado(cell)
    ws1.row_dimensions[4].height = 25

    # Datos
    colores = ["FFFFFF", "F8F9FA"]
    for idx, (key, pac) in enumerate(pacientes.items(), start=1):
        row_idx = idx + 4
        color = colores[idx % 2]

        ws1.cell(row=row_idx, column=1).value = idx
        ws1.cell(row=row_idx, column=2).value = pac["nss"]
        ws1.cell(row=row_idx, column=3).value = pac["agregado"]
        ws1.cell(row=row_idx, column=4).value = pac["nombre"]
        ws1.cell(row=row_idx, column=5).value = pac["sexo"]
        ws1.cell(row=row_idx, column=6).value = pac["edad"]
        ws1.cell(row=row_idx, column=7).value = pac["umf"]
        ws1.cell(row=row_idx, column=8).value = len(pac["registros"])

        for col_idx in range(1, 9):
            aplicar_estilo_celda(ws1.cell(row=row_idx, column=col_idx), bg_color=color)

    # Anchos
    ws1.column_dimensions["A"].width = 6
    ws1.column_dimensions["B"].width = 13
    ws1.column_dimensions["C"].width = 12
    ws1.column_dimensions["D"].width = 30
    ws1.column_dimensions["E"].width = 6
    ws1.column_dimensions["F"].width = 6
    ws1.column_dimensions["G"].width = 25
    ws1.column_dimensions["H"].width = 15

    ws1.freeze_panes = "A5"
# HOJA 2: Registros Detallados
    ws2 = wb.create_sheet("Registros Detallados")

    # Título
    ws2.merge_cells("A1:AA1")
    titulo2 = ws2["A1"]
    titulo2.value = f"REGISTROS DETALLADOS - PERIODO {mes}-{anio}"
    aplicar_estilo_titulo(titulo2, size=14)
    ws2.row_dimensions[1].height = 25

    # Info
    ws2.merge_cells("A2:AA2")
    info2 = ws2["A2"]
    info2.value = f"Prestador: {nombre_prestador}   |   Total: {len(pacientes)} pacientes   |   {len(result)} registros"
    info2.font = Font(name="Calibri", size=10, color="666666")
    ws2.row_dimensions[2].height = 20

    # Headers
    headers2 = [
        "ID Pac",
        "NSS",
        "Agregado",
        "Paciente",
        "Sexo",
        "Edad",
        "UMF",
        "CvePresup",
        "Fecha",
        "Servicio",
        "Matrícula",
        "Prestador",
        "Consultorio",
        "Turno",
        "Grupo",
        "Peso",
        "Talla",
        "P.Sist.",
        "P.Diast.",
        "Glucosa",
        "Tipo Atenc.",
        "Desc. Acción",
        "Clave Acción",
        "Equipo",
        "Periodo",
        "Mes",
        "Año",
    ]

    for col_idx, header in enumerate(headers2, start=1):
        cell = ws2.cell(row=4, column=col_idx)
        cell.value = header
        aplicar_estilo_encabezado(cell)
    ws2.row_dimensions[4].height = 25

    # Datos
    row_idx = 5
    for pac_idx, (key, pac) in enumerate(pacientes.items(), start=1):
        for reg in pac["registros"]:
            color = colores[row_idx % 2]

            ws2.cell(row=row_idx, column=1).value = pac_idx
            # Primeros 6 campos del paciente
            for col_idx, val in enumerate(
                [reg[0], reg[1], reg[2], reg[3], reg[4], reg[5]], start=2
            ):
                ws2.cell(row=row_idx, column=col_idx).value = val

            # Resto de campos del registro (comenzando desde índice 6 en reg)
            for idx_reg, val in enumerate(reg[6:], start=0):
                col_idx = idx_reg + 8
                cell = ws2.cell(row=row_idx, column=col_idx)
                # La fecha está en reg[7], que es idx_reg=1 (7-6=1)
                if idx_reg == 1:  # Fecha
                    fecha_dt = excel_to_datetime(val)
                    if fecha_dt:
                        cell.value = fecha_dt
                        cell.number_format = "dd-mm-yyyy"
                    else:
                        cell.value = normalize_date_text(convert_excel_date(val))
                else:
                    cell.value = str(val) if val is not None else ""

            for col_idx in range(1, 28):
                aplicar_estilo_celda(
                    ws2.cell(row=row_idx, column=col_idx), bg_color=color
                )

            row_idx += 1

    # Anchos columnas
    anchos2 = [
        7,
        13,
        12,
        25,
        6,
        6,
        25,
        15,
        12,
        25,
        12,
        25,
        20,
        12,
        8,
        8,
        8,
        10,
        10,
        10,
        15,
        30,
        12,
        10,
        10,
        6,
        6,
    ]
    for idx, ancho in enumerate(anchos2, start=1):
        ws2.column_dimensions[get_column_letter(idx)].width = ancho

    ws2.freeze_panes = "A5"

    # Guardar
    filename = f"Periodo_{mes}-{anio}_{nombre_prestador.replace(' ', '_')[:20]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    filepath = os.path.join(output_dir, filename)
    wb.save(filepath)

    print(
        f" Excel generado: {filepath} ({len(pacientes)} pacientes, {len(result)} registros)"
    )
    return filepath
