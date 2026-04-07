from flask import Blueprint, jsonify, request

from db import get_connection
from query_filters import build_where_clause, convert_excel_date


analytics_summary_bp = Blueprint("analytics_summary", __name__)


@analytics_summary_bp.route("/api/estadisticas")
def get_estadisticas():
    """Estadísticas generales o filtradas"""
    try:
        conn = get_connection()
        where_sql = build_where_clause()

        # Total
        total_query = f"SELECT COUNT(*) FROM datos WHERE {where_sql}"
        total = conn.execute(total_query).fetchone()[0]

        # Función helper para contar por campo
        def count_by_field(field):
            query = f"""
                SELECT {field}, COUNT(*) as cnt 
                FROM datos 
                WHERE {where_sql}
                GROUP BY {field}
                ORDER BY cnt DESC
            """
            results = conn.execute(query).fetchall()
            return {
                str(row[0]) if row[0] is not None else "N/A": row[1] for row in results
            }

        stats = {
            "total": total,
            "por_equipo": count_by_field("Id_Equipo"),
            "por_tipo_atencion": count_by_field("Tipo_Atencion"),
            "por_prestador": dict(
                list(count_by_field("Nombre_Prestador").items())[:20]
            ),
            "por_consultorio": count_by_field("Descripcion_Consultorio_Adscrip"),
            "por_turno": count_by_field("Descripcion_Turno_Adscrip"),
            "por_sexo": count_by_field("Sexo"),
            "por_umf": count_by_field("UMF"),
            "por_periodo": count_by_field("Periodo"),
            "por_mes": count_by_field("Mes"),
            "por_año": count_by_field("Año"),
        }

        conn.close()
        return jsonify(stats)

    except Exception as e:
        print(f"Error en /api/estadisticas: {e}")
        return jsonify({"error": str(e)}), 500


@analytics_summary_bp.route("/api/umf_por_equipo")
def api_umf_por_equipo():
    """Endpoint para obtener datos de UMF filtrados por equipo específico (SIMF o RAIS)"""
    try:
        conn = get_connection()

        equipo = request.args.get("equipo")  # SIMF o RAIS

        where_clause = build_where_clause()  # Sin argumentos

        equipo_param = None
        if equipo:
            equipo_param = equipo.replace(
                "'", "''"
            )  # Sanitize for direct use in query if needed, but using param is better

        # Query para obtener registros y pacientes únicos por UMF
        query_parts = []
        params = []

        if where_clause:
            query_parts.append(where_clause)

        if equipo_param:
            query_parts.append("Id_Equipo = ?")
            params.append(equipo_param)

        full_where_clause = " AND ".join(query_parts)

        query = f"""
            SELECT 
                UMF,
                COUNT(*) as total_registros,
                COUNT(DISTINCT NumSegSoc || '-' || Agregado) as pacientes_unicos
            FROM datos
            {"WHERE " + full_where_clause if full_where_clause else ""}
            GROUP BY UMF
            ORDER BY total_registros DESC
        """

        result = conn.execute(query, params).fetchall()
        conn.close()

        data = []
        for row in result:
            data.append(
                {
                    "umf": row[0] or "Sin UMF",
                    "total": row[1],
                    "pacientes_unicos": row[2],
                }
            )

        return jsonify(data)

    except Exception as e:
        print(f"Error en /api/umf_por_equipo: {e}")
        return jsonify({"error": str(e)}), 500


@analytics_summary_bp.route("/api/acciones_mensuales")
def api_acciones_mensuales():
    """Endpoint para análisis de acciones: pacientes únicos vs total acciones por mes"""
    try:
        conn = get_connection()

        # Verificar si viene matrícula (para modal prestador específico)
        matricula = request.args.get("matricula", "").strip()

        #  SIEMPRE usar build_where_clause() para respetar TODOS los filtros globales
        where_clause = build_where_clause()

        #  Si hay matrícula, agregarla a los filtros existentes
        if matricula:
            matricula_safe = matricula.replace("'", "''")
            # Si ya hay filtros, agregar con AND, si no, crear nuevo
            if where_clause and where_clause != "1=1":
                where_clause = f"{where_clause} AND Matricula = '{matricula_safe}'"
            else:
                where_clause = f"Matricula = '{matricula_safe}'"

        # Query para obtener pacientes únicos y total acciones por mes
        query = f"""
            SELECT 
                Mes,
                Año,
                COUNT(DISTINCT CONCAT(NumSegSoc, '-', Agregado)) as pacientes_unicos,
                COUNT(*) as total_acciones
            FROM datos
            {"WHERE " + where_clause if where_clause else ""}
            GROUP BY Mes, Año
            ORDER BY Año DESC, Mes DESC
        """

        result = conn.execute(query).fetchall()
        conn.close()

        data = []
        for row in result:
            mes = row[0]
            anio = row[1]
            pacientes_unicos = row[2]
            total_acciones = row[3]

            # Convertir a int para formato correcto
            mes_int = int(mes) if mes else 0
            anio_int = int(anio) if anio else 0

            promedio = (
                round(total_acciones / pacientes_unicos, 2)
                if pacientes_unicos > 0
                else 0
            )

            data.append(
                {
                    "mes": mes,
                    "anio": anio,
                    "periodo": f"{mes_int:02d}-{anio_int}"
                    if mes_int and anio_int
                    else "N/D",
                    "pacientes_unicos": pacientes_unicos,
                    "total_acciones": total_acciones,
                    "promedio_acciones": promedio,
                }
            )

        return jsonify(data)

    except Exception as e:
        print(f"Error en /api/acciones_mensuales: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


