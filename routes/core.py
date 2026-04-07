from flask import Blueprint, jsonify, render_template

from db import get_connection


core_bp = Blueprint("core", __name__)


@core_bp.route("/")
def index():
    """Página principal"""
    return render_template("index.html")


@core_bp.route("/api/info")
def get_info():
    """Información general del dataset"""
    try:
        conn = get_connection()

        # Total de registros
        total = conn.execute("SELECT COUNT(*) FROM datos").fetchone()[0]

        # UMFs únicas
        umfs = conn.execute("""
            SELECT DISTINCT UMF 
            FROM datos 
            WHERE UMF IS NOT NULL 
            ORDER BY UMF
        """).fetchall()
        umfs = [row[0] for row in umfs]

        # Periodos únicos
        periodos = conn.execute("""
            SELECT DISTINCT Periodo 
            FROM datos 
            WHERE Periodo IS NOT NULL 
            ORDER BY Periodo
        """).fetchall()
        periodos = [row[0] for row in periodos]

        # Años únicos
        años = conn.execute("""
            SELECT DISTINCT Año 
            FROM datos 
            WHERE Año IS NOT NULL 
            ORDER BY Año
        """).fetchall()
        anios = [row[0] for row in años]

        # Meses únicos
        meses = conn.execute("""
            SELECT DISTINCT Mes 
            FROM datos 
            WHERE Mes IS NOT NULL 
            ORDER BY Mes
        """).fetchall()
        meses = [row[0] for row in meses]

        # Turnos únicos
        result_turnos = conn.execute(
            "SELECT DISTINCT Descripcion_Turno_Adscrip FROM datos WHERE Descripcion_Turno_Adscrip IS NOT NULL ORDER BY Descripcion_Turno_Adscrip"
        ).fetchall()
        turnos = [r[0] for r in result_turnos]

        # Servicios únicos
        result_servicios = conn.execute(
            "SELECT DISTINCT Descripcion_Servicio FROM datos WHERE Descripcion_Servicio IS NOT NULL ORDER BY Descripcion_Servicio"
        ).fetchall()
        servicios = [r[0] for r in result_servicios]

        # Equipos únicos
        result_equipos = conn.execute(
            "SELECT DISTINCT Id_Equipo FROM datos WHERE Id_Equipo IS NOT NULL ORDER BY Id_Equipo"
        ).fetchall()
        equipos = [r[0] for r in result_equipos]

        # Consultorios únicos
        result_consultorios = conn.execute(
            "SELECT DISTINCT Descripcion_Consultorio_Adscrip FROM datos WHERE Descripcion_Consultorio_Adscrip IS NOT NULL ORDER BY Descripcion_Consultorio_Adscrip"
        ).fetchall()
        consultorios = [r[0] for r in result_consultorios]

        conn.close()

        return jsonify(
            {
                "total_registros": total,
                "umfs": umfs,
                "periodos": periodos,
                "meses": meses,
                "anios": anios,
                "años": anios,
                "turnos": turnos,
                "servicios": servicios,
                "equipos": equipos,
                "consultorios": consultorios,
            }
        )

    except Exception as e:
        print(f"Error en /api/info: {e}")
        return jsonify({"error": str(e)}), 500


