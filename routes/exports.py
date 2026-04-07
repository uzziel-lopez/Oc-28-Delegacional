import os
import tempfile
from datetime import datetime

from flask import Blueprint, after_this_request, jsonify, request, send_file
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from db import get_connection
from config import PARQUET_FILE
from query_filters import build_where_clause, excel_serial_to_datetime


exports_bp = Blueprint("exports", __name__)


def send_temp_file(filepath, download_name=None):
    """Envía un archivo temporal y lo elimina al finalizar la respuesta."""

    @after_this_request
    def cleanup(response):
        try:
            if filepath and os.path.exists(filepath):
                os.remove(filepath)
        except Exception as e:
            print(f"No se pudo eliminar temporal {filepath}: {e}")
        return response

    return send_file(
        filepath,
        as_attachment=True,
        download_name=download_name or os.path.basename(filepath),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )





@exports_bp.route("/api/exportar")
def exportar_excel():
    """Exporta registered filtrados a Excel"""
    try:
        conn = get_connection()
        where_sql = build_where_clause()

        # Limitar a 100,000 registros
        query = f"""
            SELECT * FROM datos
            WHERE {where_sql}
            LIMIT 100000
        """

        # Exportar directamente desde la base de datos
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        codigo = request.args.get("codigo", "datos")
        filename = f"registros_{codigo}_{timestamp}.xlsx"
        filepath = os.path.join("static", filename)

        # Exportacion a Excel via pandas
        import pandas as pd

        df = conn.execute(query).fetchdf()

        total_exportados = len(df)
        df.to_excel(filepath, index=False)

        conn.close()

        mensaje = f" Exportados {total_exportados:,} registros"
        if total_exportados >= 100000:
            mensaje = f"Warning: Exportados 100,000 registros (límite alcanzado)"

        return jsonify(
            {"success": True, "mensaje": mensaje, "url": f"/static/{filename}"}
        )

    except Exception as e:
        print(f"Error en /api/exportar: {e}")
        return jsonify({"error": str(e)}), 500
# ENDPOINTS GENERACIÓN REPORTES
@exports_bp.route("/api/generar_reporte", methods=["POST"])
def generar_reporte():
    """Genera reporte Excel completo (3 hojas) con filtros aplicados"""
    try:
        from services.exports import report_generator
        import traceback

        filtros = request.json or {}

        # Validar que haya filtros
        if not filtros or len(filtros) == 0:
            return jsonify(
                {"error": "Debes aplicar filtros antes de generar el reporte"}
            ), 400

        print(f"Generando reporte completo con filtros: {filtros}")

        # Generar reporte usando Parquet
        filepath = report_generator.generar_reporte_completo(
            db_path=PARQUET_FILE, filtros=filtros, output_dir=tempfile.gettempdir()
        )

        print(f" Reporte generado: {filepath}")

        return send_temp_file(filepath)

    except ValueError as e:
        print(f"Warning: Validación: {e}")
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"Error: Error generando reporte:")
        print(error_traceback)
        return jsonify(
            {
                "error": f"Error generando reporte: {str(e)}",
                "traceback": error_traceback,
            }
        ), 500


@exports_bp.route("/api/exportar_registros_prestador", methods=["POST"])
def exportar_registros_prestador():
    """Genera Excel con registros de un prestador específico"""
    try:
        from services.exports import excel_prestador_generator

        data = request.json or {}
        matricula = data.get("matricula", "").strip()
        nombre_prestador = data.get("nombre_prestador", "").strip()
        filtros = data.get("filtros", {})

        if not matricula or not nombre_prestador:
            return jsonify(
                {"error": "Faltan parámetros: matricula, nombre_prestador"}
            ), 400

        print(f"Generando Excel de registros - Prestador: {nombre_prestador}")

        filepath = excel_prestador_generator.generar_excel_registros_prestador(
            db_path=PARQUET_FILE,
            matricula=matricula,
            nombre_prestador=nombre_prestador,
            filtros=filtros,
            output_dir=tempfile.gettempdir(),
        )

        print(f" Excel generado: {filepath}")

        return send_temp_file(filepath)

    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"Error: Error exportando registros prestador:")
        print(error_traceback)
        return jsonify({"error": f"Error: {str(e)}"}), 500


@exports_bp.route("/api/exportar_pacientes_periodo", methods=["POST"])
def exportar_pacientes_periodo():
    """Genera Excel con pacientes de un periodo específico (2 hojas)"""
    try:
        from services.exports import excel_prestador_generator

        data = request.json or {}
        matricula = data.get("matricula", "").strip()
        mes = data.get("mes", "").strip()
        anio = data.get("anio", "").strip()
        nombre_prestador = data.get("nombre_prestador", "").strip()
        filtros = data.get("filtros", {})

        if not matricula or not mes or not anio or not nombre_prestador:
            return jsonify(
                {"error": "Faltan parámetros: matricula, mes, anio, nombre_prestador"}
            ), 400

        print(f"Generando Excel de pacientes - Periodo: {mes}-{anio}")

        filepath = excel_prestador_generator.generar_excel_pacientes_periodo(
            db_path=PARQUET_FILE,
            matricula=matricula,
            mes=mes,
            anio=anio,
            nombre_prestador=nombre_prestador,
            filtros=filtros,
            output_dir=tempfile.gettempdir(),
        )

        print(f" Excel generado: {filepath}")

        return send_temp_file(filepath)

    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"Error: Error exportando pacientes periodo:")
        print(error_traceback)
        return jsonify({"error": f"Error: {str(e)}"}), 500


@exports_bp.route("/api/exportar_tabla_delegacional", methods=["POST"])
def exportar_tabla_delegacional():
    """Genera Excel de la tabla delegacional con estilos profesionales"""
    try:
        from services.exports import excel_prestador_generator
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter
        from datetime import datetime

        print("Generando Excel de tabla delegacional")

        # Obtener registros usando build_where_clause
        where_clause = build_where_clause()
        conn = get_connection()

        # Límite máximo de Excel: 1,048,576 filas (dejando 1 para headers)
        EXCEL_MAX_ROWS = 1048575

        query = f"""
            SELECT 
                CvePresup, Fecha, Descripcion_Servicio, Matricula, Nombre_Prestador,
                NumSegSoc, Agregado, Nombre_Paciente, Descripcion_Consultorio_Adscrip,
                Descripcion_Turno_Adscrip, Sexo, Grupo, Edad, Peso, Talla,
                PSistolica, PDiastolica, Glucosa, Tipo_Atencion, Descripcion_Accion,
                Clave_Accion, Id_Equipo, UMF, Periodo, Mes, Año
            FROM datos
            WHERE {where_clause}
            ORDER BY Fecha DESC
            LIMIT {EXCEL_MAX_ROWS}
        """

        result = conn.execute(query).fetchall()
        conn.close()

        if len(result) == 0:
            return jsonify({"error": "No hay registros para exportar"}), 400

        if len(result) >= EXCEL_MAX_ROWS:
            print(
                f"Warning:  ADVERTENCIA: Se alcanzó el límite máximo de Excel ({EXCEL_MAX_ROWS:,} filas)"
            )

        print(f"    Recuperados {len(result)} registros")

        # Crear Excel con estilos
        wb = Workbook()
        ws = wb.active
        ws.title = "Registros Delegacionales"

        # Título
        ws.merge_cells("A1:Z1")
        titulo = ws["A1"]
        titulo.value = "TABLA DELEGACIONAL DE REGISTROS"
        titulo.font = Font(name="Calibri", size=16, bold=True, color="006455")
        titulo.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        # Info
        ws.merge_cells("A2:Z2")
        info = ws["A2"]
        info.value = f"Fecha de Exportación: {datetime.now().strftime('%d/%m/%Y %H:%M')}   |   Total: {len(result):,} registros (límite: 10,000)"
        info.font = Font(name="Calibri", size=10, color="666666")
        info.alignment = Alignment(horizontal="center")
        ws.row_dimensions[2].height = 20

        # Headers
        headers = [
            "CvePresup",
            "Fecha",
            "Servicio",
            "Matrícula",
            "Prestador",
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
            cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            cell.fill = PatternFill(
                start_color="006455", end_color="006455", fill_type="solid"
            )
            cell.alignment = Alignment(
                horizontal="center", vertical="center", wrap_text=True
            )
            cell.border = Border(
                left=Side(style="thin"),
                right=Side(style="thin"),
                top=Side(style="thin"),
                bottom=Side(style="thin"),
            )

        ws.row_dimensions[4].height = 25

        # Datos SIN estilos individuales (mucho más rápido)
        for row_idx, row_data in enumerate(result, start=5):
            for col_idx, valor in enumerate(row_data, start=1):
                cell = ws.cell(row=row_idx, column=col_idx)
                # Convertir fecha (columna 2)
                if col_idx == 2:
                    fecha_dt = excel_serial_to_datetime(valor)
                    if fecha_dt:
                        cell.value = fecha_dt
                        cell.number_format = "dd-mm-yyyy"
                    else:
                        cell.value = excel_prestador_generator.convert_excel_date(valor)
                else:
                    cell.value = str(valor) if valor is not None else ""

        # Anchos de columna
        anchos = [
            15,
            12,
            25,
            12,
            25,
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

        # Freeze panes
        ws.freeze_panes = "A5"

        # Guardar
        filename = f"Tabla_Delegacional_{len(result)}_registros_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        filepath = os.path.join(tempfile.gettempdir(), filename)
        wb.save(filepath)

        print(f" Excel generado: {filepath}")

        return send_temp_file(filepath, download_name=filename)

    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"Error: Error exportando tabla delegacional:")
        print(error_traceback)
        return jsonify({"error": f"Error: {str(e)}"}), 500


@exports_bp.route("/api/dashboard_estadistico", methods=["POST"])
def dashboard_estadistico():
    """Genera dashboard estadístico (solo resúmenes, sin registros crudos)"""
    try:
        from services.exports import dashboard_estadistico_generator
        import traceback

        filtros = request.json or {}

        print(
            f"Generando dashboard estadistico completo (14 hojas) con filtros: {filtros}"
        )

        # Generar dashboard usando el nuevo generador de 14 hojas
        filepath = (
            dashboard_estadistico_generator.generar_dashboard_estadistico_completo(
                db_path=PARQUET_FILE, filtros=filtros, output_dir=tempfile.gettempdir()
            )
        )

        print(f" Dashboard generado: {filepath}")

        return send_temp_file(filepath)

    except Exception as e:
        import traceback

        error_traceback = traceback.format_exc()
        print(f"Error: Error generando dashboard estadístico:")
        print(error_traceback)
        return jsonify({"error": f"Error: {str(e)}", "traceback": error_traceback}), 500

