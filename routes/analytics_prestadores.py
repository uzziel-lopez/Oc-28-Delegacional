from flask import Blueprint, jsonify, request

from db import get_connection
from query_filters import build_where_clause, convert_excel_date


analytics_prestadores_bp = Blueprint("analytics_prestadores", __name__)


@analytics_prestadores_bp.route("/api/analisis_prestadores")
def get_analisis_prestadores():
    """Análisis detallado multidimensional por prestador"""
    try:
        conn = get_connection()
        where_sql = build_where_clause()
        max_prestadores = request.args.get("max_prestadores", 300, type=int) or 300
        max_prestadores = max(1, min(max_prestadores, 1000))

        # Obtener TODOS los prestadores con su total, matrícula y UMF
        prestadores_query = f"""
            SELECT 
                Nombre_Prestador, 
                COUNT(*) as total,
                MAX(Matricula) as matricula,
                MAX(UMF) as umf
            FROM datos
            WHERE {where_sql}
            GROUP BY Nombre_Prestador
            ORDER BY total DESC
            LIMIT {max_prestadores}
        """
        prestadores = conn.execute(prestadores_query).fetchall()

        print(f" Mostrando {len(prestadores)} prestadores")

        # Para cada prestador, obtener desglose
        resultado = {}

        for prestador, total, matricula, umf in prestadores:
            if prestador is None:
                continue

            # Escapar nombre del prestador
            prestador_safe = str(prestador).replace("'", "''")
            where_prestador = where_sql + f" AND Nombre_Prestador = '{prestador_safe}'"

            # Por turno
            por_turno = conn.execute(f"""
                SELECT Descripcion_Turno_Adscrip, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Descripcion_Turno_Adscrip
            """).fetchall()

            # Por consultorio
            por_consultorio = conn.execute(f"""
                SELECT Descripcion_Consultorio_Adscrip, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Descripcion_Consultorio_Adscrip
            """).fetchall()

            # Por equipo
            por_equipo = conn.execute(f"""
                SELECT Id_Equipo, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Id_Equipo
            """).fetchall()

            # Por periodo
            por_periodo = conn.execute(f"""
                SELECT Periodo, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Periodo
                ORDER BY Periodo
            """).fetchall()

            # Por mes
            por_mes = conn.execute(f"""
                SELECT Mes, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Mes
                ORDER BY Mes
            """).fetchall()

            # Por tipo atención
            por_tipo_atencion = conn.execute(f"""
                SELECT Tipo_Atencion, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Tipo_Atencion
            """).fetchall()

            # Por Clave_Accion (desglose completo)
            por_clave_accion = conn.execute(f"""
                SELECT Clave_Accion, COUNT(*) 
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Clave_Accion
                ORDER BY COUNT(*) DESC
            """).fetchall()

            # Por Descripcion_Servicio por mes
            servicios_por_mes = conn.execute(f"""
                SELECT Mes, Descripcion_Servicio, COUNT(*) as cnt
                FROM datos 
                WHERE {where_prestador}
                GROUP BY Mes, Descripcion_Servicio
                ORDER BY Mes, cnt DESC
            """).fetchall()

            # Organizar servicios por mes
            servicios_mes_dict = {}
            for mes, servicio, cnt in servicios_por_mes:
                mes_str = str(mes) if mes else "N/A"
                if mes_str not in servicios_mes_dict:
                    servicios_mes_dict[mes_str] = {}
                servicios_mes_dict[mes_str][str(servicio) if servicio else "N/A"] = cnt

            resultado[prestador] = {
                "total": total,
                "matricula": str(matricula) if matricula else "N/D",
                "umf": str(umf) if umf else "N/D",
                "por_turno": {str(k) if k else "N/A": v for k, v in por_turno},
                "por_consultorio": {
                    str(k) if k else "N/A": v for k, v in por_consultorio
                },
                "por_equipo": {str(k) if k else "N/A": v for k, v in por_equipo},
                "por_periodo": {str(k) if k else "N/A": v for k, v in por_periodo},
                "por_mes": {str(k) if k else "N/A": v for k, v in por_mes},
                "por_tipo_atencion": {
                    str(k) if k else "N/A": v for k, v in por_tipo_atencion
                },
                "por_clave_accion": {
                    str(k) if k else "N/A": v for k, v in por_clave_accion
                },
                "servicios_por_mes": servicios_mes_dict,
            }

        conn.close()
        return jsonify(resultado)

    except Exception as e:
        print(f"Error en /api/analisis_prestadores: {e}")
        return jsonify({"error": str(e)}), 500


@analytics_prestadores_bp.route("/api/registros")
def get_registros():
    """Obtiene registros completos paginados con todos los campos"""
    try:
        max_per_page = 500
        max_export_rows = 50000

        conn = get_connection()
        where_sql = build_where_clause()

        export_all = request.args.get("all", "").strip().lower() in (
            "1",
            "true",
            "yes",
            "on",
        )
        page = request.args.get("page", 1, type=int) or 1
        per_page = request.args.get("per_page", 50, type=int) or 50
        page = max(page, 1)
        per_page = max(1, min(per_page, max_per_page))

        total_query = f"SELECT COUNT(*) FROM datos WHERE {where_sql}"
        total = conn.execute(total_query).fetchone()[0]

        if export_all:
            requested_max_rows = request.args.get("max_rows", max_export_rows, type=int)
            if requested_max_rows is None:
                requested_max_rows = max_export_rows
            row_limit = max(1, min(requested_max_rows, max_export_rows))
            registros_query = f"""
                SELECT
                    CvePresup, Fecha, Descripcion_Servicio, Matricula, Nombre_Prestador,
                    NumSegSoc, Agregado, Nombre_Paciente, Descripcion_Consultorio_Adscrip,
                    Descripcion_Turno_Adscrip, Sexo, Grupo, Edad, Peso, Talla,
                    PSistolica, PDiastolica, Glucosa, Tipo_Atencion, Descripcion_Accion, Clave_Accion,
                    Id_Equipo, UMF, Periodo, Mes, Año
                FROM datos
                WHERE {where_sql}
                ORDER BY Fecha DESC
                LIMIT {row_limit}
            """
            rows = conn.execute(registros_query).fetchall()
            total_pages = 1
            page = 1
            per_page = row_limit
            export_truncated = total > row_limit
        else:
            offset = (page - 1) * per_page
            total_pages = (total + per_page - 1) // per_page if total > 0 else 1
            registros_query = f"""
                SELECT
                    CvePresup, Fecha, Descripcion_Servicio, Matricula, Nombre_Prestador,
                    NumSegSoc, Agregado, Nombre_Paciente, Descripcion_Consultorio_Adscrip,
                    Descripcion_Turno_Adscrip, Sexo, Grupo, Edad, Peso, Talla,
                    PSistolica, PDiastolica, Glucosa, Tipo_Atencion, Descripcion_Accion, Clave_Accion,
                    Id_Equipo, UMF, Periodo, Mes, Año
                FROM datos
                WHERE {where_sql}
                ORDER BY Fecha DESC
                LIMIT {per_page} OFFSET {offset}
            """
            rows = conn.execute(registros_query).fetchall()
            export_truncated = False

        columnas = [
            "CvePresup",
            "Fecha",
            "Descripcion_Servicio",
            "Matricula",
            "Nombre_Prestador",
            "NumSegSoc",
            "Agregado",
            "Nombre_Paciente",
            "Descripcion_Consultorio_Adscrip",
            "Descripcion_Turno_Adscrip",
            "Sexo",
            "Grupo",
            "Edad",
            "Peso",
            "Talla",
            "PSistolica",
            "PDiastolica",
            "Glucosa",
            "Tipo_Atencion",
            "Descripcion_Accion",
            "Clave_Accion",
            "Id_Equipo",
            "UMF",
            "Periodo",
            "Mes",
            "Año",
        ]

        # Convertir rows a registros con conversión de fecha
        registros = []
        for row in rows:
            registro = dict(zip(columnas, row))
            # Convertir la fecha de número serial de Excel a formato legible
            registro["Fecha"] = convert_excel_date(registro["Fecha"])
            registros.append(registro)

        conn.close()

        return jsonify(
            {
                "registros": registros,
                "total": total,
                "page": page,
                "per_page": per_page,
                "total_pages": total_pages,
                "export_truncated": export_truncated,
                "export_limit": max_export_rows if export_all else None,
            }
        )

    except Exception as e:
        print(f"Error en /api/registros: {e}")
        return jsonify({"error": str(e)}), 500


