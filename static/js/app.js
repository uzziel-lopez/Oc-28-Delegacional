// ========================================
// Dashboard Web - JavaScript Interactivo
// ========================================

let currentPage = 1;
let totalPages = 1;
let currentFilters = {};

// ========== INICIALIZACIÓN ==========
document.addEventListener('DOMContentLoaded', function () {
    console.log(' Dashboard inicializado');
    cargarInformacionGeneral();
    cargarEstadisticas();
});

// ========== INFORMACIÓN GENERAL ==========
async function cargarInformacionGeneral() {
    try {
        const response = await fetch('/api/info');
        const data = await response.json();

        // Actualizar header
        document.getElementById('total-registros').textContent = data.total_registros.toLocaleString();

        // Poblar select de UMFs
        const umfSelect = document.getElementById('umf');
        data.umfs.forEach(umf => {
            const option = document.createElement('option');
            option.value = umf;
            option.textContent = `UMF-${umf}`;
            umfSelect.appendChild(option);
        });

        // Poblar select de periodos
        const periodoSelect = document.getElementById('periodo');
        data.periodos.forEach(periodo => {
            const option = document.createElement('option');
            option.value = periodo;
            option.textContent = periodo;
            periodoSelect.appendChild(option);
        });

        // Poblar select de meses
        const mesSelect = document.getElementById('mes');
        const meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
            'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
        data.meses.forEach(mes => {
            const option = document.createElement('option');
            option.value = mes;
            option.textContent = meses[mes - 1];
            mesSelect.appendChild(option);
        });

        // Poblar select de años
        const añoSelect = document.getElementById('anio');
        (data.anios || data.años || []).forEach(año => {
            const option = document.createElement('option');
            option.value = año;
            option.textContent = año;
            añoSelect.appendChild(option);
        });

        // Poblar select de servicios
        const servicioSelect = document.getElementById('servicio');
        data.servicios.forEach(servicio => {
            const option = document.createElement('option');
            option.value = servicio;
            option.textContent = servicio;
            servicioSelect.appendChild(option);
        });

        // Poblar select de turnos
        const turnoSelect = document.getElementById('turno');
        data.turnos.forEach(turno => {
            const option = document.createElement('option');
            option.value = turno;
            option.textContent = turno;
            turnoSelect.appendChild(option);
        });

        // Poblar select de equipos
        const equipoSelect = document.getElementById('equipo');
        data.equipos.forEach(equipo => {
            const option = document.createElement('option');
            option.value = equipo;
            option.textContent = equipo;
            equipoSelect.appendChild(option);
        });

        // Poblar select de consultorios
        const consultorioSelect = document.getElementById('consultorio');
        data.consultorios.forEach(consultorio => {
            const option = document.createElement('option');
            option.value = consultorio;
            option.textContent = consultorio;
            consultorioSelect.appendChild(option);
        });

    } catch (error) {
        console.error('Error cargando información:', error);
    }
}

// ========== ESTADÍSTICAS ==========
async function cargarEstadisticas() {
    mostrarLoading('estadisticas-container');

    try {
        const params = new URLSearchParams(currentFilters);
        const response = await fetch(`/api/estadisticas?${params}`);
        const stats = await response.json();

        // Actualizar total filtrado
        document.getElementById('total-filtrado').textContent = stats.total.toLocaleString();

        // Renderizar tarjeras de estadísticas
        renderizarEstadisticas(stats);

        // Cargar análisis detallado por prestadores (SIEMPRE, DuckDB lo maneja)
        cargarAnalisisPrestadores();

        // Cargar registros paginados
        cargarRegistros();

    } catch (error) {
        console.error('Error cargando estadísticas:', error);
    }
}

function renderizarEstadisticas(stats) {
    const container = document.getElementById('estadisticas-container');
    container.innerHTML = '';

    // Tarjeta por Equipo
    if (Object.keys(stats.por_equipo).length > 0) {
        container.appendChild(crearTarjetaEstadistica('🖥️ Por Equipo', stats.por_equipo, 'accent-1'));
    }

    // Tarjeta por UMF
    if (Object.keys(stats.por_umf).length > 0) {
        container.appendChild(crearTarjetaEstadistica('🏥 Por UMF', stats.por_umf, 'accent-2'));
    }

    // Tarjeta por Periodo
    if (Object.keys(stats.por_periodo).length > 0) {
        container.appendChild(crearTarjetaEstadistica('📅 Por Periodo', stats.por_periodo, 'accent-3'));
    }

    // Tarjeta por Prestador (Top 10)
    if (Object.keys(stats.por_prestador).length > 0) {
        container.appendChild(crearTarjetaEstadistica('👨‍⚕️ Top Prestadores', stats.por_prestador, 'accent-4'));
    }

    // Tarjeta por Consultorio
    if (Object.keys(stats.por_consultorio).length > 0) {
        container.appendChild(crearTarjetaEstadistica('🏢 Por Consultorio', stats.por_consultorio, 'accent-5'));
    }

    // Tarjeta por Turno
    if (Object.keys(stats.por_turno).length > 0) {
        container.appendChild(crearTarjetaEstadistica('🕐 Por Turno', stats.por_turno, 'accent-6'));
    }
}

function crearTarjetaEstadistica(titulo, datos, colorClass) {
    const card = document.createElement('div');
    card.className = 'stat-card';

    let html = `<h3>${titulo}</h3><table class="stat-table">`;

    Object.entries(datos).forEach(([key, value]) => {
        const displayKey = key || 'Sin especificar';
        html += `
            <tr>
                <td>${displayKey}</td>
                <td>${value.toLocaleString()}</td>
            </tr>
        `;
    });

    html += '</table>';
    card.innerHTML = html;

    return card;
}

// ========== REGISTROS PAGINADOS ==========
async function cargarRegistros() {
    mostrarLoading('registros-body');

    try {
        const params = new URLSearchParams({
            ...currentFilters,
            page: currentPage,
            per_page: 50
        });

        const response = await fetch(`/api/registros?${params}`);
        const data = await response.json();

        totalPages = data.total_pages;

        renderizarRegistros(data.registros);
        actualizarPaginacion(data.page, data.total_pages, data.total);

    } catch (error) {
        console.error('Error cargando registros:', error);
    }
}

function renderizarRegistros(registros) {
    const tbody = document.getElementById('registros-body');
    tbody.innerHTML = '';

    if (registros.length === 0) {
        tbody.innerHTML = '<tr><td colspan="10" class="text-center">No se encontraron registros</td></tr>';
        return;
    }

    registros.forEach(reg => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${reg.Fecha || ''}</td>
            <td>${reg.Nombre_Prestador || ''}</td>
            <td>${reg.Nombre_Paciente || ''}</td>
            <td>${reg.Sexo || ''}</td>
            <td>${reg.Edad || ''}</td>
            <td>${reg.Tipo_Atencion || ''}</td>
            <td>${reg.Clave_Accion || ''}</td>
            <td>${reg.Id_Equipo || ''}</td>
            <td>${reg.UMF || ''}</td>
            <td>${reg.Periodo || ''}</td>
        `;
        tbody.appendChild(tr);
    });
}

function actualizarPaginacion(page, total_pages, total) {
    document.getElementById('current-page').textContent = page;
    document.getElementById('total-pages').textContent = total_pages;
    document.getElementById('total-registros-filtrados').textContent = total.toLocaleString();

    document.getElementById('btn-prev').disabled = page <= 1;
    document.getElementById('btn-next').disabled = page >= total_pages;
}

// ========== FILTROS ==========
function aplicarFiltros() {
    const codigo = document.getElementById('codigoUp').value.trim();
    const nss = document.getElementById('nss').value.trim();
    const agregado = document.getElementById('agregado').value.trim();
    const umf = document.getElementById('umf').value;
    const servicio = document.getElementById('servicio').value;
    const periodo = document.getElementById('periodo').value;
    const mes = document.getElementById('mes').value;
    const anio = document.getElementById('anio').value;

    // Nuevos filtros
    const sexo = document.getElementById('sexo').value;
    const turno = document.getElementById('turno').value;
    const equipo = document.getElementById('equipo').value;
    const consultorio = document.getElementById('consultorio').value;

    // Filtros de rango
    const glucosa_min = document.getElementById('glucosa_min').value;
    const glucosa_max = document.getElementById('glucosa_max').value;
    const presion_min = document.getElementById('presion_min').value;
    const presion_max = document.getElementById('presion_max').value;
    const edad_min = document.getElementById('edad_min').value;
    const edad_max = document.getElementById('edad_max').value;

    currentFilters = {};

    if (codigo) currentFilters.codigo = codigo;
    if (nss) currentFilters.nss = nss;
    if (agregado) currentFilters.agregado = agregado;
    if (umf) currentFilters.umf = umf;
    if (servicio) currentFilters.servicio = servicio;
    if (periodo) currentFilters.periodo = periodo;
    if (mes) currentFilters.mes = mes;
    if (anio) currentFilters.anio = anio;

    // Nuevos filtros
    if (sexo) currentFilters.sexo = sexo;
    if (turno) currentFilters.turno = turno;
    if (equipo) currentFilters.equipo = equipo;
    if (consultorio) currentFilters.consultorio = consultorio;

    // Filtros de rango
    if (glucosa_min) currentFilters.glucosa_min = glucosa_min;
    if (glucosa_max) currentFilters.glucosa_max = glucosa_max;
    if (presion_min) currentFilters.presion_min = presion_min;
    if (presion_max) currentFilters.presion_max = presion_max;
    if (edad_min) currentFilters.edad_min = edad_min;
    if (edad_max) currentFilters.edad_max = edad_max;

    currentPage = 1;
    cargarEstadisticas();
}

function limpiarFiltros() {
    document.getElementById('codigoUp').value = '';
    document.getElementById('nss').value = '';
    document.getElementById('agregado').value = '';
    document.getElementById('umf').value = '';
    document.getElementById('servicio').value = '';
    document.getElementById('periodo').value = '';
    document.getElementById('mes').value = '';
    document.getElementById('anio').value = '';

    // Nuevos filtros
    document.getElementById('sexo').value = '';
    document.getElementById('turno').value = '';
    document.getElementById('equipo').value = '';
    document.getElementById('consultorio').value = '';

    // Filtros de rango
    document.getElementById('glucosa_min').value = '';
    document.getElementById('glucosa_max').value = '';
    document.getElementById('presion_min').value = '';
    document.getElementById('presion_max').value = '';
    document.getElementById('edad_min').value = '';
    document.getElementById('edad_max').value = '';

    currentFilters = {};
    currentPage = 1;
    cargarEstadisticas();
}

// ========== PAGINACIÓN ==========
function paginaAnterior() {
    if (currentPage > 1) {
        currentPage--;
        cargarRegistros();
    }
}

function paginaSiguiente() {
    if (currentPage < totalPages) {
        currentPage++;
        cargarRegistros();
    }
}

// ========== EXPORTAR ==========
async function exportarExcel() {
    const btnExportar = document.getElementById('btn-exportar');
    btnExportar.disabled = true;
    btnExportar.textContent = '⏳ Exportando...';

    try {
        const params = new URLSearchParams(currentFilters);
        const response = await fetch(`/api/exportar?${params}`);
        const data = await response.json();

        if (data.success) {
            // Descargar archivo
            window.location.href = data.url;
            alert(data.mensaje);
        } else {
            alert('Error al exportar: ' + data.error);
        }
    } catch (error) {
        console.error('Error exportando:', error);
        alert('Error al exportar datos');
    } finally {
        btnExportar.disabled = false;
        btnExportar.textContent = '📥 Exportar Excel';
    }
}

// ========== ANÁLISIS DETALLADO POR PRESTADORES ==========
async function cargarAnalisisPrestadores() {
    mostrarLoading('analisis-prestadores-container');

    try {
        const params = new URLSearchParams(currentFilters);
        const response = await fetch(`/api/analisis_prestadores?${params}`);
        const prestadores = await response.json();

        // Usa la función del nuevo archivo prestadores_ui.js
        renderizarAnalisisPrestadores(prestadores);

    } catch (error) {
        console.error('Error cargando análisis de prestadores:', error);
    }
}

// NOTA: La función renderizarAnalisisPrestadores() ahora está en prestadores_ui.js
// con el nuevo diseño tipo acordeón moderno

/*
function renderizarAnalisisPrestadores(prestadores) {
    const container = document.getElementById('analisis-prestadores-container');
    container.innerHTML = '';

    if (Object.keys(prestadores).length === 0) {
        container.innerHTML = '<p style="text-align: center; color: var(--text-muted); padding: 2rem;">No hay datos para mostrar</p>';
        return;
    }

    Object.entries(prestadores).forEach(([prestador, datos]) => {
        const card = document.createElement('div');
        card.className = 'prestador-detalle-card';

        // Encabezado del prestador
        let html = `
            <div class="prestador-header">
                <h3>👨‍⚕️ ${prestador}</h3>
                <span class="prestador-total">Total: ${datos.total.toLocaleString()}</span>
            </div>
            <div class="prestador-grid">
        `;

        // Columna 1: Por Turno
        html += '<div class="prestador-column">';
        html += '<h4>🕐 Por Turno</h4><table class="mini-table">';
        Object.entries(datos.por_turno).forEach(([turno, cant]) => {
            html += `<tr><td>${turno || 'N/E'}</td><td>${cant.toLocaleString()}</td></tr>`;
        });
        html += '</table></div>';

        // Columna 2: Por Consultorio (TODOS)
        html += '<div class="prestador-column">';
        html += '<h4>🏢 Por Consultorio</h4><table class="mini-table">';
        Object.entries(datos.por_consultorio).forEach(([consultorio, cant]) => {
            const consultorioCorto = consultorio.length > 30 ? consultorio.substring(0, 30) + '...' : consultorio;
            html += `<tr><td>${consultorioCorto}</td><td>${cant.toLocaleString()}</td></tr>`;
        });
        html += '</table></div>';

        // Columna 3: Por Equipo
        html += '<div class="prestador-column">';
        html += '<h4>🖥️ Por Equipo</h4><table class="mini-table">';
        Object.entries(datos.por_equipo).forEach(([equipo, cant]) => {
            html += `<tr><td>${equipo || 'N/E'}</td><td>${cant.toLocaleString()}</td></tr>`;
        });
        html += '</table></div>';

        // Columna 4: Por Periodo (TODOS)
        html += '<div class="prestador-column">';
        html += '<h4>📅 Por Periodo</h4><table class="mini-table">';
        Object.entries(datos.por_periodo).forEach(([periodo, cant]) => {
            html += `<tr><td>${periodo}</td><td>${cant.toLocaleString()}</td></tr>`;
        });
        html += '</table></div>';

        html += '</div>'; // Cierra prestador-grid

        card.innerHTML = html;
        container.appendChild(card);
    });
}
*/

function mostrarMensajeAnalisis(mensaje) {
    const container = document.getElementById('analisis-prestadores-container');
    container.innerHTML = `
        <div style="text-align: center; padding: 3rem; background: rgba(0, 168, 89, 0.05); border-radius: 8px; border: 2px dashed var(--primary);">
            <p style="font-size: 1.1rem; color: var(--text-secondary); margin-bottom: 1rem;">
                 ${mensaje}
            </p>
            <p style="font-size: 0.9rem; color: var(--text-muted);">
                Usa los filtros de arriba (Código UP, NSS, UMF, etc.) para cargar el análisis
            </p>
        </div>
    `;
}

// ========== UTILIDADES ==========
function mostrarLoading(elementId) {
    const element = document.getElementById(elementId);
    element.innerHTML = '<div class="loading"><div class="loading-spinner"></div><p>Cargando datos...</p></div>';
}
