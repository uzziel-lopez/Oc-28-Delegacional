from datetime import datetime, timedelta

from flask import request


def convert_excel_date(serial_number):
    """Convierte número serial de Excel a fecha legible DD-MM-YYYY"""
    if not serial_number or serial_number == "":
        return ""
    try:
        serial = float(serial_number)
        excel_base = datetime(1899, 12, 30)
        fecha = excel_base + timedelta(days=serial)
        return fecha.strftime("%d-%m-%Y")
    except (ValueError, TypeError):
        return str(serial_number)


def excel_serial_to_datetime(serial_number):
    """Convierte número serial de Excel a datetime para celdas filtrables."""
    if serial_number in (None, ""):
        return None
    try:
        serial = float(serial_number)
        excel_base = datetime(1899, 12, 30)
        return excel_base + timedelta(days=serial)
    except (ValueError, TypeError):
        return None


def build_where_clause():
    """Construye la cláusula WHERE desde los parámetros de request de forma segura"""
    where_clauses = []

    codigo = request.args.get("codigo", "").strip().upper()
    if codigo:
        codigo_safe = codigo.replace("'", "''")
        where_clauses.append(f"Clave_Accion = '{codigo_safe}'")

    nss = request.args.get("nss", "").strip()
    if nss:
        nss_safe = nss.replace("'", "''")
        where_clauses.append(f"NumSegSoc LIKE '%{nss_safe}%'")

    agregado = request.args.get("agregado", "").strip()
    if agregado:
        agregado_safe = agregado.replace("'", "''")
        where_clauses.append(f"Agregado LIKE '%{agregado_safe}%'")

    anio = request.args.get("anio", request.args.get("año", "")).strip()
    if anio:
        anio_safe = anio.replace("'", "''")
        where_clauses.append(f"Año = '{anio_safe}'")

    servicio = request.args.get("servicio", "").strip()
    if servicio:
        servicio_safe = servicio.replace("'", "''")
        where_clauses.append(f"Descripcion_Servicio = '{servicio_safe}'")

    umf = request.args.get("umf", "").strip()
    if umf:
        umf_safe = umf.replace("'", "''")
        where_clauses.append(f"UMF = '{umf_safe}'")

    periodo = request.args.get("periodo", "").strip()
    if periodo:
        periodo_safe = periodo.replace("'", "''")
        where_clauses.append(f"Periodo = '{periodo_safe}'")

    mes = request.args.get("mes", "").strip()
    if mes:
        try:
            where_clauses.append(f"Mes = {int(mes)}")
        except ValueError:
            pass

    prestador = request.args.get("prestador", "").strip()
    if prestador:
        prestador_safe = prestador.replace("'", "''")
        where_clauses.append(f"Nombre_Prestador = '{prestador_safe}'")

    matricula = request.args.get("matricula", "").strip()
    if matricula:
        matricula_safe = matricula.replace("'", "''")
        where_clauses.append(f"Matricula = '{matricula_safe}'")

    sexo = request.args.get("sexo", "").strip()
    if sexo:
        sexo_safe = sexo.replace("'", "''")
        where_clauses.append(f"Sexo = '{sexo_safe}'")

    turno = request.args.get("turno", "").strip()
    if turno:
        turno_safe = turno.replace("'", "''")
        where_clauses.append(f"Descripcion_Turno_Adscrip = '{turno_safe}'")

    equipo = request.args.get("equipo", "").strip()
    if equipo:
        equipo_safe = equipo.replace("'", "''")
        where_clauses.append(f"Id_Equipo = '{equipo_safe}'")

    consultorio = request.args.get("consultorio", "").strip()
    if consultorio:
        consultorio_safe = consultorio.replace("'", "''")
        where_clauses.append(f"Descripcion_Consultorio_Adscrip = '{consultorio_safe}'")

    glucosa_min = request.args.get("glucosa_min", "").strip()
    glucosa_max = request.args.get("glucosa_max", "").strip()
    if glucosa_min:
        try:
            where_clauses.append(f"Glucosa >= {float(glucosa_min)}")
        except ValueError:
            pass
    if glucosa_max:
        try:
            where_clauses.append(f"Glucosa <= {float(glucosa_max)}")
        except ValueError:
            pass

    presion_min = request.args.get("presion_min", "").strip()
    presion_max = request.args.get("presion_max", "").strip()
    if presion_min:
        try:
            where_clauses.append(f"PSistolica >= {float(presion_min)}")
        except ValueError:
            pass
    if presion_max:
        try:
            where_clauses.append(f"PSistolica <= {float(presion_max)}")
        except ValueError:
            pass

    edad_min = request.args.get("edad_min", "").strip()
    edad_max = request.args.get("edad_max", "").strip()
    if edad_min:
        try:
            where_clauses.append(f"Edad >= {float(edad_min)}")
        except ValueError:
            pass
    if edad_max:
        try:
            where_clauses.append(f"Edad <= {float(edad_max)}")
        except ValueError:
            pass

    return " AND ".join(where_clauses) if where_clauses else "1=1"
