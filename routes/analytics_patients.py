from flask import Blueprint, jsonify, request

from db import get_connection
from query_filters import build_where_clause, convert_excel_date


analytics_patients_bp = Blueprint("analytics_patients", __name__)


@analytics_patients_bp.route("/api/pacientes_periodo")
def api_pacientes_periodo():
    """Endpoint para obtener pacientes únicos de un prestador en un periodo específico"""
    try:
        matricula = request.args.get("matricula", "").strip()
        mes = request.args.get("mes", "").strip()
        anio = request.args.get("anio", "").strip()

        # Filtros opcionales de paciente y clave acción
        nss = request.args.get("nss", "").strip()
        agregado = request.args.get("agregado", "").strip()
        codigo = request.args.get("codigo", "").strip()  # Keep this from original

        if not matricula or not mes or not anio:
            return jsonify({"error": "Faltan parámetros: matricula, mes, anio"}), 400

        conn = get_connection()

        #  Usar build_where_clause() para respetar TODOS los filtros globales
        where_clause = build_where_clause()

        #  Agregar filtros específicos de periodo y matrícula
        matricula_safe = matricula.replace("'", "''")
        additional_filters = [
            f"Matricula = '{matricula_safe}'",
            f"CAST(Mes AS INTEGER) = {int(mes)}",
            f"Año = '{anio}'",
        ]

        #  Agregar filtros opcionales si existen
        if codigo:
            codigo_safe = codigo.replace("'", "''")
            additional_filters.append(f"Clave_Accion = '{codigo_safe}'")

        if nss:
            nss_safe = nss.replace("'", "''")
            additional_filters.append(f"NumSegSoc = '{nss_safe}'")

        if agregado:
            agregado_safe = agregado.replace("'", "''")
            additional_filters.append(f"Agregado = '{agregado_safe}'")

        # Combinar filtros
        if where_clause and where_clause != "1=1":
            where_clause = f"{where_clause} AND {' AND '.join(additional_filters)}"
        else:
            where_clause = " AND ".join(additional_filters)

        # Query para obtener pacientes únicos con su información
        query = f"""
            SELECT 
                NumSegSoc as nss,
                Agregado as agregado,
                MAX(Nombre_Paciente) as paciente,
                COUNT(*) as total_acciones,
                MAX(Sexo) as sexo,
                MAX(Edad) as edad,
                MAX(UMF) as umf
            FROM datos
            WHERE {where_clause}
            GROUP BY NumSegSoc, Agregado
            ORDER BY total_acciones DESC
        """

        result = conn.execute(query).fetchall()
        conn.close()

        data = []
        for row in result:
            data.append(
                {
                    "nss": row[0] or "",
                    "agregado": row[1] or "",
                    "paciente": row[2] or "Sin nombre",
                    "total_acciones": row[3],
                    "sexo": row[4] or "",
                    "edad": int(row[5]) if row[5] else 0,
                    "umf": row[6] or "",
                }
            )

        return jsonify(data)

    except Exception as e:
        print(f"Error en /api/pacientes_periodo: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@analytics_patients_bp.route("/api/registros_periodo_completo")
def api_registros_periodo_completo():
    """Endpoint para obtener TODOS los registros de un periodo para exportación"""
    try:
        matricula = request.args.get("matricula", "").strip()
        mes = request.args.get("mes", "").strip()
        anio = request.args.get("anio", "").strip()

        # Filtros opcionales de paciente
        nss = request.args.get("nss", "").strip()
        agregado = request.args.get("agregado", "").strip()

        if not matricula or not mes or not anio:
            return jsonify({"error": "Faltan parámetros"}), 400

        conn = get_connection()

        #  Usar build_where_clause() para respetar TODOS los filtros globales
        where_clause = build_where_clause()

        #  Agregar filtros específicos de periodo y matrícula
        matricula_safe = matricula.replace("'", "''")
        additional_filters = [
            f"Matricula = '{matricula_safe}'",
            f"CAST(Mes AS INTEGER) = {int(mes)}",
            f"Año = '{anio}'",
        ]

        #  Agregar filtros de paciente si existen
        if nss:
            nss_safe = nss.replace("'", "''")
            additional_filters.append(f"NumSegSoc = '{nss_safe}'")

        if agregado:
            agregado_safe = agregado.replace("'", "''")
            additional_filters.append(f"Agregado = '{agregado_safe}'")

        # Combinar filtros
        if where_clause and where_clause != "1=1":
            where_clause = f"{where_clause} AND {' AND '.join(additional_filters)}"
        else:
            where_clause = " AND ".join(additional_filters)

        # Query para TODOS los registros del periodo
        query = f"""
            SELECT 
                CvePresup,
                Fecha,
                Descripcion_Servicio,
                Matricula,
                Nombre_Prestador,
                NumSegSoc,
                Agregado,
                Nombre_Paciente,
                Descripcion_Consultorio_Adscrip,
                Descripcion_Turno_Adscrip,
                Sexo,
                Grupo,
                Edad,
                Peso,
                Talla,
                PSistolica,
                PDiastolica,
                Glucosa,
                Tipo_Atencion,
                Descripcion_Accion,
                Clave_Accion,
                Id_Equipo,
                UMF,
                Periodo,
                Mes,
                Año
            FROM datos
            WHERE {where_clause}
            ORDER BY NumSegSoc, Agregado, Fecha
        """

        result = conn.execute(query).fetchall()
        conn.close()

        # Agrupar por paciente
        pacientes_dict = {}
        for row in result:
            nss = row[5] or ""  # NumSegSoc
            agregado = row[6] or ""  # Agregado
            key = f"{nss}-{agregado}"

            if key not in pacientes_dict:
                pacientes_dict[key] = {
                    "nss": nss,
                    "agregado": agregado,
                    "paciente": row[7] or "",  # Nombre_Paciente
                    "registros": [],
                }

            pacientes_dict[key]["registros"].append(
                {
                    "cve_presup": row[0] or "",
                    "fecha": convert_excel_date(row[1]),
                    "servicio": row[2] or "",
                    "matricula": row[3] or "",
                    "nombre_prestador": row[4] or "",
                    "nss": nss,
                    "agregado": agregado,
                    "nombre_paciente": row[7] or "",
                    "consultorio": row[8] or "",
                    "turno": row[9] or "",
                    "sexo": row[10] or "",
                    "grupo": row[11] if row[11] else "",
                    "edad": int(row[12]) if row[12] else "",
                    "peso": row[13] if row[13] else "",
                    "talla": row[14] if row[14] else "",
                    "p_sistolica": row[15] if row[15] else "",
                    "p_diastolica": row[16] if row[16] else "",
                    "glucosa": row[17] if row[17] else "",
                    "tipo_atencion": row[18] or "",
                    "descripcion_accion": row[19] or "",
                    "clave_accion": row[20] or "",
                    "id_equipo": row[21] or "",
                    "umf": row[22] or "",
                    "periodo": row[23] or "",
                    "mes": row[24] or "",
                    "anio": row[25] or "",
                }
            )

        return jsonify(list(pacientes_dict.values()))

    except Exception as e:
        print(f"Error en /api/registros_periodo_completo: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@analytics_patients_bp.route("/api/paciente_info")
def api_paciente_info():
    """Endpoint para obtener información detallada de un paciente específico"""
    try:
        nss = request.args.get("nss", "").strip()
        agregado = request.args.get("agregado", "").strip()

        if not nss or not agregado:
            return jsonify({"error": "Faltan parámetros: nss, agregado"}), 400

        conn = get_connection()

        # Sanitizar inputs
        nss_safe = nss.replace("'", "''")
        agregado_safe = agregado.replace("'", "''")

        # Query para obtener TODOS los registros del paciente
        query = f"""
            SELECT 
                CvePresup,
                Fecha,
                Descripcion_Servicio,
                Matricula,
                Nombre_Prestador,
                NumSegSoc,
                Agregado,
                Nombre_Paciente,
                Descripcion_Consultorio_Adscrip,
                Descripcion_Turno_Adscrip,
                Sexo,
                Grupo,
                Edad,
                Peso,
                Talla,
                PSistolica,
                PDiastolica,
                Glucosa,
                Tipo_Atencion,
                Descripcion_Accion,
                Clave_Accion,
                Id_Equipo,
                UMF,
                Periodo,
                Mes,
                Año
            FROM datos
            WHERE NumSegSoc = '{nss_safe}' AND Agregado = '{agregado_safe}'
            ORDER BY Año DESC, Mes DESC, Fecha DESC
        """

        result = conn.execute(query).fetchall()

        if not result:
            return jsonify({"error": "Paciente no encontrado"}), 404

        # Obtener info básica del primer registro
        first_row = result[0]

        # Convertir todos los registros a dict
        registros = []
        for row in result:
            registros.append(
                {
                    "CvePresup": row[0],
                    "Fecha": convert_excel_date(row[1]),
                    "Descripcion_Servicio": row[2],
                    "Matricula": row[3],
                    "Nombre_Prestador": row[4],
                    "NumSegSoc": row[5],
                    "Agregado": row[6],
                    "Nombre_Paciente": row[7],
                    "Descripcion_Consultorio_Adscrip": row[8],
                    "Descripcion_Turno_Adscrip": row[9],
                    "Sexo": row[10],
                    "Grupo": row[11],
                    "Edad": row[12],
                    "Peso": row[13],
                    "Talla": row[14],
                    "PSistolica": row[15],
                    "PDiastolica": row[16],
                    "Glucosa": row[17],
                    "Tipo_Atencion": row[18],
                    "Descripcion_Accion": row[19],
                    "Clave_Accion": row[20],
                    "Id_Equipo": row[21],
                    "UMF": row[22],
                    "Periodo": row[23],
                    "Mes": row[24],
                    "Año": row[25],
                }
            )

        conn.close()

        # Estructura de respuesta
        data = {
            "nss": first_row[5] or "",
            "agregado": first_row[6] or "",
            "nombre": first_row[7] or "Sin nombre",
            "sexo": first_row[10] or "",
            "edad": float(first_row[12]) if first_row[12] else 0,
            "umf": first_row[22] or "",
            "total_registros": len(registros),
            "registros": registros,  #  ARRAY de registros para que frontend lo procese
        }

        return jsonify(data)

    except Exception as e:
        print(f"Error en /api/paciente_info: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@analytics_patients_bp.route("/api/registros_paciente_periodo")
def api_registros_paciente_periodo():
    """Endpoint para obtener todos los registros de un paciente en un periodo"""
    try:
        nss = request.args.get("nss", "").strip()
        agregado = request.args.get("agregado", "").strip()
        mes = request.args.get("mes", "").strip()
        anio = request.args.get("anio", "").strip()
        matricula = request.args.get("matricula", "").strip()  # Opcional

        if not nss or not agregado or not mes or not anio:
            return jsonify(
                {"error": "Faltan parámetros: nss, agregado, mes, anio"}
            ), 400

        conn = get_connection()

        #  Usar build_where_clause() para respetar TODOS los filtros globales
        where_clause = build_where_clause()

        #  Agregar filtros específicos del paciente y periodo
        nss_safe = nss.replace("'", "''")
        agregado_safe = agregado.replace("'", "''")

        additional_filters = [
            f"NumSegSoc = '{nss_safe}'",
            f"Agregado = '{agregado_safe}'",
            f"CAST(Mes AS INTEGER) = {int(mes)}",
            f"Año = '{anio}'",
        ]

        if matricula:
            matricula_safe = matricula.replace("'", "''")
            additional_filters.append(f"Matricula = '{matricula_safe}'")

        # Combinar filtros
        if where_clause and where_clause != "1=1":
            where_clause = f"{where_clause} AND {' AND '.join(additional_filters)}"
        else:
            where_clause = " AND ".join(additional_filters)

        query = f"""
            SELECT 
                CvePresup,
                Fecha,
                Descripcion_Servicio,
                Matricula,
                Nombre_Prestador,
                NumSegSoc,
                Agregado,
                Nombre_Paciente,
                Descripcion_Consultorio_Adscrip,
                Descripcion_Turno_Adscrip,
                Sexo,
                Grupo,
                Edad,
                Peso,
                Talla,
                PSistolica,
                PDiastolica,
                Glucosa,
                Tipo_Atencion,
                Descripcion_Accion,
                Clave_Accion,
                Id_Equipo,
                UMF,
                Periodo,
                Mes,
                Año
            FROM datos
            WHERE {where_clause}
            ORDER BY Fecha
        """

        result = conn.execute(query).fetchall()
        conn.close()

        data = []
        for row in result:
            data.append(
                {
                    "cve_presup": row[0] or "",
                    "fecha": convert_excel_date(row[1]),
                    "servicio": row[2] or "",
                    "matricula": row[3] or "",
                    "nombre_prestador": row[4] or "",
                    "nss": row[5] or "",
                    "agregado": row[6] or "",
                    "nombre_paciente": row[7] or "",
                    "consultorio": row[8] or "",
                    "turno": row[9] or "",
                    "sexo": row[10] or "",
                    "grupo": row[11] if row[11] else "",
                    "edad": int(row[12]) if row[12] else "",
                    "peso": row[13] if row[13] else "",
                    "talla": row[14] if row[14] else "",
                    "p_sistolica": row[15] if row[15] else "",
                    "p_diastolica": row[16] if row[16] else "",
                    "glucosa": row[17] if row[17] else "",
                    "tipo_atencion": row[18] or "",
                    "descripcion_accion": row[19] or "",
                    "clave_accion": row[20] or "",
                    "id_equipo": row[21] or "",
                    "umf": row[22] or "",
                    "periodo": row[23] or "",
                    "mes": row[24] or "",
                    "anio": row[25] or "",
                }
            )

        return jsonify(data)

    except Exception as e:
        print(f"Error en /api/registros_paciente_periodo: {e}")
        import traceback

        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


