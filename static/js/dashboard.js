// ==================== DASHBOARD COMPLETO ====================

// Registrar plugin ChartDataLabels manualmente para Chart.js v4
if (typeof ChartDataLabels !== 'undefined') {
    Chart.register(ChartDataLabels);
    // Deshabilitar por defecto (solo activar donde se configure explícitamente)
    Chart.defaults.set('plugins.datalabels', {
        display: false
    });
}

let currentFilters = {};
let prestadoresData = {};
let currentPrestador = null;
let currentPrestadorMatricula = null;
let currentPrestadorNombre = null;
let currentPeriodoData = null;
let statsData = null;
let currentPageDelegacional = 1;
let totalPagesDelegacional = 1;
let currentPageModal = 1;
let totalPagesModal = 1;

const GLOBAL_FILTER_KEYS = [
    'codigo',
    'nss',
    'agregado',
    'umf',
    'servicio',
    'periodo',
    'mes',
    'anio',
    'sexo',
    'turno',
    'equipo',
    'consultorio',
    'glucosa_min',
    'glucosa_max',
    'presion_min',
    'presion_max',
    'edad_min',
    'edad_max'
];

function appendCurrentGlobalFilters(params) {
    GLOBAL_FILTER_KEYS.forEach((key) => {
        const value = currentFilters[key];
        if (value !== undefined && value !== null && value !== '') {
            params.append(key, value);
        }
    });
    return params;
}

function collectCurrentGlobalFilters() {
    const filtros = {};
    GLOBAL_FILTER_KEYS.forEach((key) => {
        const value = currentFilters[key];
        if (value !== undefined && value !== null && value !== '') {
            filtros[key] = value;
        }
    });
    return filtros;
}

// Charts del modal
let chartMensual = null;
let chartClaves = null;

// ==================== INICIALIZACIÓN ====================

document.addEventListener('DOMContentLoaded', function () {
    console.log('Dashboard IMSS inicializado');
    initMobileSidebar();
    cargarDatosIniciales();
});

function initMobileSidebar() {
    const sidebar = document.querySelector('.sidebar');
    const openBtn = document.getElementById('mobileFiltersBtn');
    const closeBtn = document.getElementById('sidebarCloseBtn');
    const backdrop = document.getElementById('sidebarBackdrop');

    if (!sidebar || !openBtn || !closeBtn || !backdrop) return;

    const openSidebar = () => {
        sidebar.classList.add('open');
        backdrop.classList.add('active');
        document.body.style.overflow = 'hidden';
    };

    const closeSidebar = () => {
        sidebar.classList.remove('open');
        backdrop.classList.remove('active');
        document.body.style.overflow = '';
    };

    openBtn.addEventListener('click', openSidebar);
    closeBtn.addEventListener('click', closeSidebar);
    backdrop.addEventListener('click', closeSidebar);

    window.addEventListener('resize', () => {
        if (window.innerWidth > 1024) {
            closeSidebar();
        }
    });

    window.closeMobileSidebar = closeSidebar;
}

async function cargarDatosIniciales() {
    try {
        await cargarInfo();
        await cargarEstadisticas();
        await cargarPrestadores();
        await cargarTablaDelegacional();
    } catch (error) {
        console.error('Error:', error);
    }
}

// ==================== CARGAR INFO ====================

async function cargarInfo() {
    try {
        const response = await fetch('/api/info');
        const data = await response.json();

        document.getElementById('totalRegistros').textContent = data.total_registros.toLocaleString();
        document.getElementById('registrosFiltrados').textContent = data.total_registros.toLocaleString();

        poblarSelect('umf', data.umfs || []);
        poblarSelect('periodo', data.periodos || []);
        poblarSelectMeses(data.meses || []);
        poblarSelect('anio', data.anios || data.años || []);
        poblarSelect('servicio', data.servicios || []);

        // Nuevos filtros
        poblarSelect('turno', data.turnos || []);
        poblarSelect('equipo', data.equipos || []);
        poblarSelect('consultorio', data.consultorios || []);

    } catch (error) {
        console.error('Error cargando info:', error);
    }
}

function poblarSelect(id, datos) {
    const select = document.getElementById(id);
    if (!select) return;

    const selectedValue = select.value;
    const defaultOption = select.options[0] ? select.options[0].cloneNode(true) : null;

    select.innerHTML = '';
    if (defaultOption) {
        select.appendChild(defaultOption);
    }

    [...new Set((datos || []).map(d => String(d).trim()).filter(Boolean))].forEach(dato => {
        const option = document.createElement('option');
        option.value = dato;
        option.textContent = dato;
        select.appendChild(option);
    });

    if (selectedValue && Array.from(select.options).some(opt => opt.value === selectedValue)) {
        select.value = selectedValue;
    }
}

function poblarSelectMeses(meses) {
    const select = document.getElementById('mes');
    if (!select) return;

    const selectedValue = select.value;
    const defaultOption = select.options[0] ? select.options[0].cloneNode(true) : null;

    select.innerHTML = '';
    if (defaultOption) {
        select.appendChild(defaultOption);
    }

    const nombres = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
    [...new Set((meses || []).map(m => String(m).trim()).filter(Boolean))].forEach(mes => {
        const option = document.createElement('option');
        option.value = mes;
        const mesNum = parseInt(mes);
        option.textContent = !isNaN(mesNum) && mesNum >= 1 && mesNum <= 12 ? nombres[mesNum - 1] : mes;
        select.appendChild(option);
    });

    if (selectedValue && Array.from(select.options).some(opt => opt.value === selectedValue)) {
        select.value = selectedValue;
    }
}

// ==================== CARGAR ESTADÍSTICAS ====================

async function cargarEstadisticas() {
    try {
        const params = new URLSearchParams(currentFilters);
        const response = await fetch(`/api/estadisticas?${params}`);
        statsData = await response.json();

        document.getElementById('registrosFiltrados').textContent = statsData.total.toLocaleString();

        renderizarMetricas();
        cargarTablaDelegacional(1);
        renderizarGraficasDelegacionales();
        cargarPrestadores();

    } catch (error) {
        console.error('Error cargando estadísticas:', error);
    }
}

function renderizarMetricas() {
    const container = document.getElementById('metricsCards');
    const metrics = [
        { icon: 'fa-solid fa-laptop-medical', label: 'Equipos', value: Object.keys(statsData.por_equipo || {}).length },
        { icon: 'fa-solid fa-hospital-user', label: 'UMF', value: Object.keys(statsData.por_umf || {}).length },
        { icon: 'fa-solid fa-calendar-check', label: 'Periodos', value: Object.keys(statsData.por_periodo || {}).length },
        { icon: 'fa-solid fa-clock', label: 'Turnos', value: Object.keys(statsData.por_turno || {}).length }
    ];

    container.innerHTML = metrics.map(m => `
        <div class="metric-card">
            <div class="metric-card-icon"><i class="${m.icon}"></i></div>
            <div class="metric-card-value">${m.value}</div>
            <div class="metric-card-label">${m.label}</div>
        </div>
    `).join('');
}

// ==================== GRÁFICAS DELEGACIONALES ====================

let chartUmfDelegacional = null;
let chartUmfSIMF = null;
let chartUmfRAIS = null;
let chartEquipoDelegacional = null;
let chartEvolucionMensual = null;

const chartTheme = {
    primary: '#006341',
    primarySoft: '#2f8f69',
    secondary: '#0b7a4e',
    accent: '#3b7d61',
    grid: 'rgba(15, 23, 42, 0.08)',
    text: '#334155',
    muted: '#64748b'
};

function createVerticalGradient(ctx, colorStart, colorEnd) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 320);
    gradient.addColorStop(0, colorStart);
    gradient.addColorStop(1, colorEnd);
    return gradient;
}

function basePluginsOptions(showLegend = false, legendPosition = 'top') {
    return {
        legend: {
            display: showLegend,
            position: legendPosition,
            labels: {
                color: chartTheme.text,
                boxWidth: 12,
                boxHeight: 12,
                padding: 14,
                usePointStyle: true,
                pointStyle: 'circle'
            }
        },
        tooltip: {
            backgroundColor: '#0f172a',
            titleColor: '#f8fafc',
            bodyColor: '#f8fafc',
            padding: 10,
            cornerRadius: 10,
            callbacks: {
                label: (context) => `${context.dataset.label || 'Valor'}: ${Number(context.raw || 0).toLocaleString()}`
            }
        }
    };
}

function baseScalesOptions(isHorizontal = false) {
    const compact = (value) => {
        const num = Number(value) || 0;
        if (Math.abs(num) >= 1000000) return `${(num / 1000000).toFixed(1)}M`;
        if (Math.abs(num) >= 1000) return `${(num / 1000).toFixed(1)}k`;
        return num.toLocaleString();
    };

    return {
        x: {
            beginAtZero: true,
            grid: { color: chartTheme.grid, drawBorder: false },
            ticks: {
                color: chartTheme.muted,
                display: true,
                padding: 8,
                maxRotation: 0,
                autoSkip: true,
                maxTicksLimit: 6,
                font: { size: 10 },
                callback: (value) => compact(value)
            }
        },
        y: {
            grid: { color: chartTheme.grid, drawBorder: false, display: !isHorizontal },
            ticks: { color: chartTheme.text }
        }
    };
}

function formatPeriodoLabel(periodo) {
    const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
    const [mes, anio] = String(periodo || '').split('-');
    const idx = Number(mes) - 1;
    if (idx >= 0 && idx < 12 && anio) return `${meses[idx]} ${anio}`;
    return String(periodo || '');
}

function renderizarGraficasDelegacionales() {
    // Destruir charts existentes
    if (chartUmfDelegacional) chartUmfDelegacional.destroy();
    if (chartUmfSIMF) chartUmfSIMF.destroy();
    if (chartUmfRAIS) chartUmfRAIS.destroy();
    if (chartEquipoDelegacional) chartEquipoDelegacional.destroy();
    if (chartEvolucionMensual) chartEvolucionMensual.destroy();

    setTimeout(() => {
        graficarUMFDelegacional();
        graficarUMFPorEquipo('SIMF', 'chartUmfSIMF');
        graficarUMFPorEquipo('RAIS', 'chartUmfRAIS');
        graficarEquipoDelegacional();
        graficarEvolucionMensual();
    }, 100);
}

function graficarUMFDelegacional() {
    const canvas = document.getElementById('chartUmfDelegacional');
    if (!canvas || !statsData) return;
    const ctx = canvas.getContext('2d');

    const isSmallPhone = window.matchMedia('(max-width: 400px)').matches;
    const umfs = Object.entries(statsData.por_umf || {})
        .sort((a, b) => b[1] - a[1]);

    const visibleUmfs = isSmallPhone ? umfs.slice(0, 8) : umfs;

    const values = visibleUmfs.map(([, v]) => v);
    const isMobile = window.matchMedia('(max-width: 768px)').matches;
    const barThickness = isSmallPhone ? 9 : (isMobile ? 12 : 18);
    const gradient = createVerticalGradient(ctx, 'rgba(0, 99, 65, 0.95)', 'rgba(11, 122, 78, 0.65)');

    const dynamicHeight = Math.min(Math.max(visibleUmfs.length * (isSmallPhone ? 30 : (isMobile ? 32 : 34)), isMobile ? 250 : 260), isMobile ? 520 : 760);
    const container = canvas.parentElement;
    if (container) {
        container.style.height = `${dynamicHeight}px`;
    }

    chartUmfDelegacional = new Chart(canvas, {
        type: 'bar',
        data: {
            labels: visibleUmfs.map(([k]) => k),
            datasets: [{
                label: 'Registros',
                data: values,
                backgroundColor: gradient,
                borderColor: chartTheme.primary,
                borderWidth: 1.5,
                borderRadius: 12,
                borderSkipped: false,
                barThickness,
                maxBarThickness: isMobile ? 14 : 22,
                categoryPercentage: 0.72,
                barPercentage: 0.82
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            layout: { padding: { bottom: 10 } },
            plugins: {
                ...basePluginsOptions(false),
                datalabels: { display: false }
            },
            scales: {
                ...baseScalesOptions(true),
                x: {
                    ...baseScalesOptions(true).x,
                    ticks: {
                        ...baseScalesOptions(true).x.ticks,
                        maxTicksLimit: isMobile ? 4 : 6,
                        font: { size: isMobile ? 9 : 10 }
                    }
                },
                y: {
                    ...baseScalesOptions(true).y,
                    ticks: {
                        color: chartTheme.text,
                        autoSkip: false,
                        font: { size: isSmallPhone ? 9 : (isMobile ? 10 : 11) },
                        callback: (value, index) => {
                            const raw = visibleUmfs[index]?.[0] || '';
                            if (!isSmallPhone) return raw;
                            return raw.length > 14 ? `${raw.slice(0, 14)}...` : raw;
                        }
                    }
                }
            }
        }
    });
}

function graficarUMFPorEquipo(equipo, canvasId) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return;

    // Cargar datos reales del backend
    const params = new URLSearchParams({ ...currentFilters, equipo: equipo });
    fetch(`/api/umf_por_equipo?${params}`)
        .then(response => response.json())
        .then(data => {
            // data es un array: [{umf: 'X', total: Y, pacientes_unicos: Z}, ...]
            const isSmallPhone = window.matchMedia('(max-width: 400px)').matches;
            const umfs = data.sort((a, b) => b.total - a.total);
            const visible = isSmallPhone ? umfs.slice(0, 7) : umfs;

            const labels = visible.map(item => item.umf);
            const registros = visible.map(item => item.total);
            const pacientes = visible.map(item => item.pacientes_unicos);

            const isMobile = window.matchMedia('(max-width: 768px)').matches;
            const dynamicHeight = Math.min(Math.max(visible.length * (isSmallPhone ? 30 : (isMobile ? 31 : 34)), isMobile ? 230 : 220), isMobile ? 500 : 620);
            const barThickness = isSmallPhone ? 8 : (isMobile ? 10 : 13);
            const container = ctx.parentElement;
            if (container) {
                container.style.height = `${dynamicHeight}px`;
            }

            const chart = new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: labels,
                    datasets: [
                        {
                            label: 'Registros',
                            data: registros,
                            backgroundColor: 'rgba(0, 99, 65, 0.85)',
                            borderColor: '#006341',
                            borderWidth: 1,
                            borderRadius: 10,
                            borderSkipped: false,
                            barThickness,
                            categoryPercentage: 0.74,
                            barPercentage: 0.84
                        },
                        {
                            label: 'Pacientes Únicos',
                            data: pacientes,
                            backgroundColor: 'rgba(47, 143, 105, 0.75)',
                            borderColor: '#0b7a4e',
                            borderWidth: 1,
                            borderRadius: 10,
                            borderSkipped: false,
                            barThickness,
                            categoryPercentage: 0.74,
                            barPercentage: 0.84
                        }
                    ]
                },
                options: {
                    indexAxis: 'y',
                    responsive: true,
                    maintainAspectRatio: false,
                    layout: { padding: { bottom: 10 } },
                    plugins: {
                        ...basePluginsOptions(true),
                        datalabels: { display: false }
                    },
                    scales: {
                        ...baseScalesOptions(true),
                        x: {
                            ...baseScalesOptions(true).x,
                            ticks: {
                                ...baseScalesOptions(true).x.ticks,
                                maxTicksLimit: isMobile ? 4 : 6,
                                font: { size: isMobile ? 9 : 10 }
                            }
                        },
                        y: {
                            ...baseScalesOptions(true).y,
                            ticks: {
                                color: chartTheme.text,
                                autoSkip: false,
                                font: { size: isSmallPhone ? 9 : (isMobile ? 10 : 11) },
                                callback: (value, index) => {
                                    const raw = labels[index] || '';
                                    if (!isSmallPhone) return raw;
                                    return raw.length > 12 ? `${raw.slice(0, 12)}...` : raw;
                                }
                            }
                        }
                    }
                }
            });

            // Guardar referencia
            if (equipo === 'SIMF') chartUmfSIMF = chart;
            else chartUmfRAIS = chart;
        })
        .catch(error => console.error(`Error cargando UMF ${equipo}:`, error));
}

function graficarEquipoDelegacional() {
    const ctx = document.getElementById('chartEquipoDelegacional').getContext('2d');
    if (!ctx || !statsData) return;

    const equipos = Object.entries(statsData.por_equipo || {});
    const values = equipos.map(([, v]) => v);
    const total = values.reduce((a, b) => a + b, 0);

    chartEquipoDelegacional = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: equipos.map(([k]) => k),
            datasets: [{
                data: values,
                backgroundColor: [
                    'rgba(0, 99, 65, 0.9)',
                    'rgba(47, 143, 105, 0.82)',
                    'rgba(104, 142, 124, 0.78)',
                    'rgba(148, 173, 161, 0.7)'
                ],
                borderWidth: 2,
                borderColor: '#ffffff',
                hoverOffset: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            aspectRatio: 2.2,
            cutout: '62%',
            plugins: {
                ...basePluginsOptions(true, 'bottom'),
                datalabels: {
                    display: true,
                    formatter: (value) => {
                        const percent = ((value / total) * 100).toFixed(1);
                        return `${percent}%`;
                    },
                    color: '#fff',
                    font: { weight: '700', size: 11 }
                }
            }
        }
    });
}

function graficarEvolucionMensual() {
    const ctx = document.getElementById('chartEvolucionMensual');
    if (!ctx || !statsData) return;

    const meses = Object.entries(statsData.por_mes || {})
        .sort((a, b) => {
            const [mesA, añoA] = a[0].split('-');
            const [mesB, añoB] = b[0].split('-');
            // Ordenar por año primero, luego por mes
            if (añoA !== añoB) {
                return parseInt(añoA) - parseInt(añoB);
            }
            return parseInt(mesA) - parseInt(mesB);
        });

    const values = meses.map(([, v]) => v);
    const total = values.reduce((a, b) => a + b, 0);
    const isSmallPhone = window.matchMedia('(max-width: 400px)').matches;
    const labels = meses.map(([k]) => formatPeriodoLabel(k));
    const gradientFill = createVerticalGradient(ctx.getContext('2d'), 'rgba(11, 122, 78, 0.34)', 'rgba(11, 122, 78, 0.02)');

    chartEvolucionMensual = new Chart(ctx, {
        type: 'line',
        data: {
            labels,
            datasets: [{
                label: 'Registros',
                data: values,
                borderColor: 'rgba(0, 100, 85, 1)',
                backgroundColor: gradientFill,
                borderWidth: 2.5,
                fill: true,
                tension: 0.35,
                pointRadius: 3,
                pointHoverRadius: 5,
                pointBackgroundColor: '#ffffff',
                pointBorderColor: '#006341',
                pointBorderWidth: 2,
                datalabels: {
                    display: false
                }
            }]
        },
        options: {
            responsive: true,
            layout: {
                padding: {
                    top: 30,
                    right: 20
                }
            },
            plugins: {
                ...basePluginsOptions(false)
            },
            scales: {
                x: {
                    grid: { color: chartTheme.grid, drawBorder: false },
                    ticks: {
                        color: chartTheme.muted,
                        maxTicksLimit: isSmallPhone ? 5 : 8,
                        autoSkip: true,
                        maxRotation: 0,
                        font: { size: isSmallPhone ? 9 : 10 }
                    }
                },
                y: {
                    beginAtZero: true,
                    grid: { color: chartTheme.grid, drawBorder: false },
                    ticks: {
                        color: chartTheme.muted,
                        callback: (value) => Number(value).toLocaleString()
                    }
                }
            }
        }
    });
}

// ==================== TABLA DELEGACIONAL ====================

async function cargarTablaDelegacional(page = 1) {
    try {
        currentPageDelegacional = page;
        const params = new URLSearchParams({ ...currentFilters, page: page, per_page: 50 });
        const response = await fetch(`/api/registros?${params}`);
        const data = await response.json();

        const tbody = document.getElementById('tablaDelegacionalBody');
        tbody.innerHTML = '';

        if (data.registros.length === 0) {
            tbody.innerHTML = '<tr><td colspan="26" class="text-center">No hay registros</td></tr>';
            return;
        }

        data.registros.forEach(reg => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${reg.CvePresup || ''}</td>
                <td>${reg.Fecha || ''}</td>
                <td>${(reg.Descripcion_Servicio || '').substring(0, 30)}</td>
                <td>${reg.Matricula || ''}</td>
                <td>${(reg.Nombre_Prestador || '').substring(0, 25)}</td>
                <td>${reg.NumSegSoc || ''}</td>
                <td>${reg.Agregado || ''}</td>
                <td>${(reg.Nombre_Paciente || '').substring(0, 25)}</td>
                <td>${(reg.Descripcion_Consultorio_Adscrip || '').substring(0, 20)}</td>
                <td>${reg.Descripcion_Turno_Adscrip || ''}</td>
                <td>${reg.Sexo || ''}</td>
                <td>${reg.Grupo || ''}</td>
                <td>${reg.Edad || ''}</td>
                <td>${reg.Peso || ''}</td>
                <td>${reg.Talla || ''}</td>
                <td>${reg.PSistolica || ''}</td>
                <td>${reg.PDiastolica || ''}</td>
                <td>${reg.Glucosa || ''}</td>
                <td>${(reg.Tipo_Atencion || '').substring(0, 15)}</td>
                <td>${(reg.Descripcion_Accion || '').substring(0, 30)}</td>
                <td>${reg.Clave_Accion || ''}</td>
                <td>${reg.Id_Equipo || ''}</td>
                <td>${reg.UMF || ''}</td>
                <td>${reg.Periodo || ''}</td>
                <td>${reg.Mes || ''}</td>
                <td>${reg.Año || ''}</td>
            `;
            tbody.appendChild(tr);
        });

        totalPagesDelegacional = data.total_pages;
        document.getElementById('pageDelegacional').textContent = page;
        document.getElementById('totalPagesDelegacional').textContent = data.total_pages;
        document.getElementById('paginacionDelegacional').style.display = 'flex';

    } catch (error) {
        console.error('Error cargando tabla delegacional:', error);
    }
}

function paginaDelegacionalAnterior() {
    if (currentPageDelegacional > 1) {
        cargarTablaDelegacional(currentPageDelegacional - 1);
    }
}

function paginaDelegacionalSiguiente() {
    if (currentPageDelegacional < totalPagesDelegacional) {
        cargarTablaDelegacional(currentPageDelegacional + 1);
    }
}

// ==================== PRESTADORES ====================

async function cargarPrestadores() {
    try {
        const params = new URLSearchParams(currentFilters);
        const response = await fetch(`/api/analisis_prestadores?${params}`);
        prestadoresData = await response.json();

        document.getElementById('totalPrestadores').textContent = Object.keys(prestadoresData).length.toLocaleString();

        renderizarPrestadores();
        renderizarTablaPrestadores();

    } catch (error) {
        console.error('Error cargando prestadores:', error);
    }
}

function renderizarPrestadores() {
    const container = document.getElementById('vistaGrid');
    container.innerHTML = '';

    if (Object.keys(prestadoresData).length === 0) {
        container.innerHTML = '<div class="loading-container"><p>No hay prestadores</p></div>';
        return;
    }

    Object.entries(prestadoresData).forEach(([nombre, datos]) => {
        const card = document.createElement('div');
        card.className = 'prestador-card';
        card.onclick = () => abrirDetallesPrestador(nombre);

        const clavesAccion = Object.keys(datos.por_clave_accion || {}).length;
        const mesesActivos = Object.keys(datos.por_mes || {}).length;
        const matricula = datos.matricula || 'N/D';
        const umf = datos.umf || 'N/D';

        card.innerHTML = `
            <div class="prestador-header">
                <div>
                    <div class="prestador-name">${nombre}</div>
                    <div class="prestador-matricula">Mat: ${matricula} | UMF: ${umf}</div>
                </div>
                <div class="prestador-badge">${datos.total.toLocaleString()}</div>
            </div>
            <div class="prestador-stats">
                <div class="prestador-stat">
                    <span class="prestador-stat-value">${datos.total.toLocaleString()}</span>
                    <span class="prestador-stat-label">Registros</span>
                </div>
                <div class="prestador-stat">
                    <span class="prestador-stat-value">${clavesAccion}</span>
                    <span class="prestador-stat-label">Claves</span>
                </div>
                <div class="prestador-stat">
                    <span class="prestador-stat-value">${mesesActivos}</span>
                    <span class="prestador-stat-label">Meses</span>
                </div>
            </div>
        `;

        container.appendChild(card);
    });
}

function renderizarTablaPrestadores() {
    const tbody = document.getElementById('tablaPrestadores');
    tbody.innerHTML = '';

    Object.entries(prestadoresData).forEach(([nombre, datos]) => {
        const clavesAccion = Object.keys(datos.por_clave_accion || {}).length;
        const mesesActivos = Object.keys(datos.por_mes || {}).length;
        const matricula = datos.matricula || 'N/D';

        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${nombre}</td>
            <td>${matricula}</td>
            <td><strong>${datos.total.toLocaleString()}</strong></td>
            <td>${clavesAccion}</td>
            <td>${mesesActivos}</td>
            <td><button class="view-btn active" onclick="abrirDetallesPrestador('${nombre.replace(/'/g, "\\'")}')">Ver Detalles</button></td>
        `;
        tbody.appendChild(tr);
    });
}

// ==================== MODAL  ====================

function abrirDetallesPrestador(nombre) {
    currentPrestador = nombre;
    const datos = prestadoresData[nombre];

    if (!datos) return;

    // Guardar matrícula y nombre para el modal de pacientes
    currentPrestadorMatricula = datos.matricula;
    currentPrestadorNombre = nombre;

    document.getElementById('modalNombrePrestador').textContent = nombre;
    document.getElementById('modalMatricula').textContent = datos.matricula || 'N/D';

    // Limpiar contenido de detalles previos
    document.getElementById('serviciosPorMes').classList.remove('show');
    document.getElementById('serviciosPorMes').innerHTML = '';

    llenarTabResumen(datos);
    llenarTabClaves(datos);
    llenarTabServicios(datos);
    cargarRegistrosModal(1);

    // Cargar acciones del prestador
    if (datos.matricula) {
        cargarAccionesPrestador(datos.matricula);
    }

    document.getElementById('modalDetalles').classList.add('active');

    // Destruir charts anteriores
    if (chartMensual) chartMensual.destroy();
    if (chartClaves) chartClaves.destroy();

    setTimeout(() => {
        inicializarChartMensual(datos);
        inicializarChartClaves(datos);
    }, 200);
}

function llenarTabResumen(datos) {
    const container = document.getElementById('detalleResumen');
    const clavesAccion = Object.keys(datos.por_clave_accion || {}).length;
    const mesesActivos = Object.keys(datos.por_mes || {}).length;
    const promedio = mesesActivos > 0 ? (datos.total / mesesActivos).toFixed(1) : 0;

    container.innerHTML = `
        <div class="detail-card">
            <h4><i class="fa-solid fa-chart-pie"></i> Estadisticas generales</h4>
            <div class="detail-list">
                <div class="detail-item"><span class="detail-item-label">Total Registros</span><span class="detail-item-value">${datos.total.toLocaleString()}</span></div>
                <div class="detail-item"><span class="detail-item-label">Claves de accion unicas</span><span class="detail-item-value">${clavesAccion}</span></div>
                <div class="detail-item"><span class="detail-item-label">Meses activos</span><span class="detail-item-value">${mesesActivos}</span></div>
                <div class="detail-item"><span class="detail-item-label">Promedio mensual</span><span class="detail-item-value">${promedio}</span></div>
            </div>
        </div>
        <div class="detail-card">
            <h4><i class="fa-solid fa-clock"></i> Por turno</h4>
            <div class="detail-list">
                ${Object.entries(datos.por_turno || {}).map(([turno, cant]) => `
                    <div class="detail-item"><span class="detail-item-label">${turno}</span><span class="detail-item-value">${cant.toLocaleString()}</span></div>
                `).join('')}
            </div>
        </div>
        <div class="detail-card">
            <h4><i class="fa-solid fa-computer"></i> Por equipo</h4>
            <div class="detail-list">
                ${Object.entries(datos.por_equipo || {}).map(([equipo, cant]) => `
                    <div class="detail-item"><span class="detail-item-label">${equipo}</span><span class="detail-item-value">${cant.toLocaleString()}</span></div>
                `).join('')}
            </div>
        </div>
    `;
}

function llenarTabClaves(datos) {
    const listaClaves = document.getElementById('listaClaves');
    const claves = datos.por_clave_accion || {};
    const buscarInput = document.getElementById('buscarClaveAccion');

    if (buscarInput) {
        buscarInput.value = '';
    }

    listaClaves.innerHTML = Object.entries(claves)
        .sort((a, b) => b[1] - a[1])
        .map(([clave, cant]) => {
            const porcentaje = ((cant / datos.total) * 100).toFixed(1);
            const searchable = `${clave} ${cant} ${porcentaje}`.toLowerCase();
            return `<div class="detail-item clave-item" data-search="${searchable}"><span class="detail-item-label">${clave}</span><span class="detail-item-value">${cant.toLocaleString()} (${porcentaje}%)</span></div>`;
        }).join('');
}

function filtrarClavesAccion() {
    const input = document.getElementById('buscarClaveAccion');
    const term = (input?.value || '').trim().toLowerCase();
    const items = document.querySelectorAll('#listaClaves .clave-item');

    items.forEach((item) => {
        const hayMatch = !term || (item.dataset.search || '').includes(term);
        item.style.display = hayMatch ? '' : 'none';
    });
}

function llenarTabServicios(datos) {
    const formatPct = (value) => {
        const n = Number(value);
        if (!Number.isFinite(n)) return '0%';
        const fixed = n.toFixed(1);
        return `${fixed.endsWith('.0') ? fixed.slice(0, -2) : fixed}%`;
    };

    const serviciosMes = datos.servicios_por_mes || {};
    const select = document.getElementById('selectMes');
    select.innerHTML = '<option value="">-- Selecciona un mes --</option>';

    const meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];

    Object.keys(serviciosMes).sort((a, b) => parseInt(a) - parseInt(b)).forEach(mes => {
        const mesNum = parseInt(mes);
        if (!isNaN(mesNum) && mesNum >= 1 && mesNum <= 12) {
            const cantidadTotal = Object.values(serviciosMes[mes]).reduce((a, b) => a + b, 0);
            const option = document.createElement('option');
            option.value = mes;
            option.textContent = `${meses[mesNum - 1]} (${cantidadTotal} registros)`;
            select.appendChild(option);
        }
    });

    // Llenar Top Servicios (Global) - agregando todos los servicios de todos los meses
    const serviciosGlobal = {};
    Object.values(serviciosMes).forEach(serviciosMesObj => {
        Object.entries(serviciosMesObj).forEach(([servicio, cant]) => {
            serviciosGlobal[servicio] = (serviciosGlobal[servicio] || 0) + cant;
        });
    });

    const totalServiciosGlobal = Object.values(serviciosGlobal).reduce((acc, val) => acc + val, 0);
    const topGlobal = Object.entries(serviciosGlobal)
        .sort((a, b) => b[1] - a[1])
        .slice(0, 10);

    const listaServicios = document.getElementById('listaServicios');
    listaServicios.innerHTML = topGlobal.length === 0
        ? '<div class="detail-item"><span class="detail-item-label">Sin informacion disponible</span></div>'
        : `<div class="servicios-ranking">${topGlobal.map(([servicio, cant], idx) => {
            const porcentajeNum = totalServiciosGlobal > 0 ? ((cant / totalServiciosGlobal) * 100) : 0;
            return `
                <div class="ranking-item">
                    <div class="ranking-head">
                        <span class="ranking-pos">${idx + 1}</span>
                        <span class="ranking-name" title="${servicio}">${servicio}</span>
                        <span class="ranking-value">${cant.toLocaleString()} (${formatPct(porcentajeNum)})</span>
                    </div>
                    <div class="ranking-bar"><span style="width:${Math.min(porcentajeNum, 100)}%"></span></div>
                </div>
            `;
        }).join('')}</div>`;

    const periodosOrdenados = Object.entries(datos.por_periodo || {})
        .map(([periodo, cant]) => [periodo, Number(cant) || 0])
        .filter(([, cant]) => cant > 0)
        .sort((a, b) => a[0].localeCompare(b[0]));
    const maxPeriodo = periodosOrdenados.length ? Math.max(...periodosOrdenados.map(([, cant]) => cant)) : 0;
    const totalPeriodos = periodosOrdenados.reduce((acc, [, cant]) => acc + cant, 0);

    const listaPeriodos = document.getElementById('listaPeriodos');
    listaPeriodos.innerHTML = periodosOrdenados.length === 0
        ? '<div class="detail-item"><span class="detail-item-label">Sin informacion disponible</span></div>'
        : `<div class="servicios-ranking">${periodosOrdenados.map(([periodo, cant]) => {
            const pct = maxPeriodo > 0 ? (cant / maxPeriodo) * 100 : 0;
            const pctTotal = totalPeriodos > 0 ? ((cant / totalPeriodos) * 100) : 0;
            return `
                <div class="ranking-item">
                    <div class="ranking-head ranking-head-periodo">
                        <span class="ranking-name">${periodo}</span>
                        <span class="ranking-value">${cant.toLocaleString()} (${formatPct(pctTotal)})</span>
                    </div>
                    <div class="ranking-bar ranking-bar-soft"><span style="width:${pct}%"></span></div>
                </div>
            `;
        }).join('')}</div>`;
}

// ==================== REGISTROS MODAL ====================

async function cargarRegistrosModal(page = 1) {
    if (!currentPrestador) return;

    try {
        currentPageModal = page;
        const params = new URLSearchParams({
            ...currentFilters,
            prestador: currentPrestador,
            page: page,
            per_page: 20
        });

        const response = await fetch(`/api/registros?${params}`);
        const data = await response.json();

        const tbody = document.getElementById('tablaRegistrosModal');
        tbody.innerHTML = '';

        if (data.registros.length === 0) {
            tbody.innerHTML = '<tr><td colspan="25" class="text-center">No hay registros</td></tr>';
            return;
        }

        data.registros.forEach(reg => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${reg.CvePresup || ''}</td>
                <td>${reg.Fecha || ''}</td>
                <td>${(reg.Descripcion_Servicio || '').substring(0, 25)}</td>
                <td>${reg.Matricula || ''}</td>
                <td>${reg.NumSegSoc || ''}</td>
                <td>${reg.Agregado || ''}</td>
                <td>${(reg.Nombre_Paciente || '').substring(0, 20)}</td>
                <td>${(reg.Descripcion_Consultorio_Adscrip || '').substring(0, 15)}</td>
                <td>${reg.Descripcion_Turno_Adscrip || ''}</td>
                <td>${reg.Sexo || ''}</td>
                <td>${reg.Grupo || ''}</td>
                <td>${reg.Edad || ''}</td>
                <td>${reg.Peso || ''}</td>
                <td>${reg.Talla || ''}</td>
                <td>${reg.PSistolica || ''}</td>
                <td>${reg.PDiastolica || ''}</td>
                <td>${reg.Glucosa || ''}</td>
                <td>${(reg.Tipo_Atencion || '').substring(0, 12)}</td>
                <td>${(reg.Descripcion_Accion || '').substring(0, 25)}</td>
                <td>${reg.Clave_Accion || ''}</td>
                <td>${reg.Id_Equipo || ''}</td>
                <td>${reg.UMF || ''}</td>
                <td>${reg.Periodo || ''}</td>
                <td>${reg.Mes || ''}</td>
                <td>${reg.Año || ''}</td>
            `;
            tbody.appendChild(tr);
        });

        totalPagesModal = data.total_pages;
        document.getElementById('pageModal').textContent = page;
        document.getElementById('totalPagesModal').textContent = data.total_pages;
        document.getElementById('paginacionModal').style.display = 'flex';

    } catch (error) {
        console.error('Error cargando registros modal:', error);
    }
}

function paginaModalAnterior() {
    if (currentPageModal > 1) cargarRegistrosModal(currentPageModal - 1);
}

function paginaModalSiguiente() {
    if (currentPageModal < totalPagesModal) cargarRegistrosModal(currentPageModal + 1);
}

// ==================== DROPDOWNS ====================

function mostrarServiciosMes(mes) {
    if (!currentPrestador || !mes) {
        document.getElementById('serviciosPorMes').classList.remove('show');
        return;
    }

    const datos = prestadoresData[currentPrestador];
    const serviciosMes = datos.servicios_por_mes[mes] || {};
    const meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
    const mesNum = parseInt(mes);
    const mesNombre = !isNaN(mesNum) && mesNum >= 1 && mesNum <= 12 ? meses[mesNum - 1] : mes;
    const total = Object.values(serviciosMes).reduce((a, b) => a + b, 0);

    const formatPct = (value) => {
        const n = Number(value);
        if (!Number.isFinite(n)) return '0%';
        const fixed = n.toFixed(1);
        return `${fixed.endsWith('.0') ? fixed.slice(0, -2) : fixed}%`;
    };

    const serviciosOrdenados = Object.entries(serviciosMes).sort((a, b) => b[1] - a[1]);
    const servicioLider = serviciosOrdenados.length ? serviciosOrdenados[0] : null;
    const mayorCantidad = serviciosOrdenados.length ? serviciosOrdenados[0][1] : 0;

    const contenedor = document.getElementById('serviciosPorMes');
    contenedor.innerHTML = `
        <div class="servicios-kpis">
            <div class="servicios-kpi">
                <span class="kpi-label">Mes seleccionado</span>
                <span class="kpi-value">${mesNombre}</span>
            </div>
            <div class="servicios-kpi">
                <span class="kpi-label">Registros del mes</span>
                <span class="kpi-value">${total.toLocaleString()}</span>
            </div>
            <div class="servicios-kpi">
                <span class="kpi-label">Servicio lider</span>
                <span class="kpi-value" title="${servicioLider ? servicioLider[0] : ''}">${servicioLider ? servicioLider[0] : 'Sin datos'}</span>
            </div>
        </div>

        <div class="servicios-panel">
            <div class="servicios-panel-head">
                <h4><i class="fa-solid fa-hospital"></i> Distribucion de servicios</h4>
                <span class="servicios-panel-note">Ordenado de mayor a menor por registros</span>
            </div>
            <div class="servicios-list">
                ${serviciosOrdenados.map(([servicio, cant], idx) => {
        const porcentajeNum = total > 0 ? ((cant / total) * 100) : 0;
        const anchoBarra = mayorCantidad > 0 ? ((cant / mayorCantidad) * 100) : 0;
        return `
            <div class="servicio-row">
                <div class="servicio-row-top">
                    <div class="servicio-row-name-wrap">
                        <span class="servicio-rank">${idx + 1}</span>
                        <span class="servicio-row-name" title="${servicio}">${servicio}</span>
                    </div>
                    <div class="servicio-row-values">
                        <span class="servicio-row-count">${cant.toLocaleString()}</span>
                        <span class="servicio-row-percent">${formatPct(porcentajeNum)}</span>
                    </div>
                </div>
                <div class="servicio-row-bar">
                    <span style="width:${anchoBarra.toFixed(2)}%"></span>
                </div>
            </div>
        `;
    }).join('')}
            </div>
        </div>
    `;
    contenedor.classList.add('show');
}

// ==================== ANÁLISIS DE ACCIONES MENSUALES ====================

async function cargarTablaAcciones() {
    try {
        // Construir query params desde filtros actuales
        const params = appendCurrentGlobalFilters(new URLSearchParams());

        const response = await fetch(`/api/acciones_mensuales?${params}`);
        const data = await response.json();

        const tbody = document.getElementById('tablaAcciones');

        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center">No hay datos disponibles</td></tr>';
            return;
        }

        let html = '';
        data.forEach(row => {
            const diferencia = row.total_acciones - row.pacientes_unicos;
            const porcentajeDuplicados = ((diferencia / row.total_acciones) * 100).toFixed(1);

            html += `
                <tr>
                    <td style="font-weight: bold;">${row.periodo}</td>
                    <td style="text-align: center; color: #006341; font-weight: bold;">${row.pacientes_unicos.toLocaleString()}</td>
                    <td style="text-align: center;">${row.total_acciones.toLocaleString()}</td>
                    <td style="text-align: center; color: #0b7a4e;">${row.promedio_acciones}</td>
                    <td style="text-align: center;">
                        <span style="background: ${diferencia > 0 ? '#374151' : '#006341'}; color: white; padding: 4px 8px; border-radius: 4px; font-size: 0.85rem;">
                            +${diferencia.toLocaleString()} (${porcentajeDuplicados}%)
                        </span>
                    </td>
                </tr>
            `;
        });

        tbody.innerHTML = html;

        console.log(` Tabla acciones cargada: ${data.length} periodos`);

    } catch (error) {
        console.error('Error cargando tabla acciones:', error);
        document.getElementById('tablaAcciones').innerHTML =
            '<tr><td colspan="5" class="text-center" style="color: #374151;">Error cargando datos</td></tr>';
    }
}

async function cargarAccionesPrestador(matricula) {
    try {
        const params = new URLSearchParams();
        params.append('matricula', matricula);  //  FILTRAR POR MATRÍCULA DEL PRESTADOR
        appendCurrentGlobalFilters(params);

        const response = await fetch(`/api/acciones_mensuales?${params}`);
        const data = await response.json();

        const tbody = document.getElementById('tablaPrestadorAcciones');

        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="5" class="text-center">No hay datos disponibles para este prestador</td></tr>';
            return;
        }

        let html = '';
        data.forEach(row => {
            const diferencia = row.total_acciones - row.pacientes_unicos;
            const porcentajeDuplicados = ((diferencia / row.total_acciones) * 100).toFixed(1);

            html += `
                <tr onclick="abrirModalPacientesPeriodo('${row.mes}', '${row.anio}', currentPrestadorMatricula, currentPrestadorNombre)" 
                    style="cursor: pointer; transition: background 0.2s;" 
                    onmouseover="this.style.background='#e6f0eb'" 
                    onmouseout="this.style.background=''">
                    <td style="font-weight: bold;">${row.periodo}</td>
                    <td style="text-align: center; color: #006341; font-weight: bold;">${row.pacientes_unicos.toLocaleString()}</td>
                    <td style="text-align: center;">${row.total_acciones.toLocaleString()}</td>
                    <td style="text-align: center; color: #0b7a4e;">${row.promedio_acciones}</td>
                    <td style="text-align: center;">
                        <span style="background: ${diferencia > 0 ? '#374151' : '#006341'}; color: white; padding: 4px 8px; border-radius: 4px; font-size: 0.85rem;">
                            +${diferencia.toLocaleString()} (${porcentajeDuplicados}%)
                        </span>
                    </td>
                </tr>
            `;
        });

        tbody.innerHTML = html;
        console.log(` Acciones prestador cargadas: ${data.length} periodos`);

    } catch (error) {
        console.error('Error cargando acciones prestador:', error);
        document.getElementById('tablaPrestadorAcciones').innerHTML =
            '<tr><td colspan="5" class="text-center" style="color: #374151;">Error cargando datos</td></tr>';
    }
}

// ==================== MODAL PACIENTES POR PERIODO ====================

async function abrirModalPacientesPeriodo(mes, anio, matricula, nombrePrestador) {
    if (!matricula) {
        alert('Error: No se pudo obtener la matrícula del prestador');
        return;
    }

    // Actualizar título del modal
    document.getElementById('tituloModalPacientes').textContent = `Pacientes del periodo ${mes}-${anio}`;
    document.getElementById('prestadorPacientes').textContent = nombrePrestador || 'N/D';

    // Limpiar detalle anterior
    document.getElementById('detalleRegistrosPaciente').style.display = 'none';
    document.getElementById('tablaDetalleRegistros').innerHTML = '';
    const buscarInput = document.getElementById('buscarPacientesPeriodo');
    const resumen = document.getElementById('pacientesPeriodoResumen');
    if (buscarInput) buscarInput.value = '';
    if (resumen) resumen.textContent = '';

    // Abrir modal
    document.getElementById('modalPacientesPeriodo').classList.add('active');

    // Cargar pacientes
    await cargarPacientesPeriodo(mes, anio, matricula);
}

async function cargarPacientesPeriodo(mes, anio, matricula) {
    try {
        const params = new URLSearchParams({ matricula, mes, anio });
        appendCurrentGlobalFilters(params);

        const response = await fetch(`/api/pacientes_periodo?${params}`);
        const data = await response.json();

        // Guardar para exportar
        currentPeriodoData = {
            mes,
            anio,
            matricula,
            pacientes: data
        };

        const tbody = document.getElementById('tablaPacientesPeriodo');

        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">No hay pacientes en este periodo</td></tr>';
            const resumen = document.getElementById('pacientesPeriodoResumen');
            if (resumen) resumen.textContent = '0 pacientes';
            return;
        }
        renderPacientesPeriodoRows(data, mes, anio, matricula);
        console.log(` Cargados ${data.length} pacientes del periodo ${mes}-${anio}`);

    } catch (error) {
        console.error('Error cargando pacientes periodo:', error);
        document.getElementById('tablaPacientesPeriodo').innerHTML =
            '<tr><td colspan="7" class="text-center" style="color: #374151;">Error cargando datos</td></tr>';
    }
}

function renderPacientesPeriodoRows(pacientes, mes, anio, matricula) {
    const tbody = document.getElementById('tablaPacientesPeriodo');
    const resumen = document.getElementById('pacientesPeriodoResumen');

    if (!pacientes || pacientes.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="text-center">Sin coincidencias</td></tr>';
        if (resumen) resumen.textContent = '0 pacientes visibles';
        return;
    }

    let html = '';
    pacientes.forEach((paciente) => {
        html += `
            <tr>
                <td style="font-weight: bold;">${paciente.nss} - ${paciente.agregado}</td>
                <td>${paciente.paciente}</td>
                <td style="text-align: center;">${paciente.sexo}</td>
                <td style="text-align: center;">${paciente.edad}</td>
                <td>${paciente.umf}</td>
                <td style="text-align: center; font-weight: bold; color: #006341;">${Number(paciente.total_acciones || 0).toLocaleString()}</td>
                <td style="text-align: center;">
                    <button onclick="verDetallePaciente('${paciente.nss}', '${paciente.agregado}', '${mes}', '${anio}', '${matricula}')"
                            style="background: #006341; color: white; border: none; padding: 0.4rem 0.8rem; border-radius: 4px; cursor: pointer; font-size: 0.85rem;">
                        Ver detalle
                    </button>
                </td>
            </tr>
        `;
    });

    tbody.innerHTML = html;
    if (resumen) {
        const total = currentPeriodoData?.pacientes?.length || pacientes.length;
        resumen.textContent = `${pacientes.length.toLocaleString()} de ${total.toLocaleString()} pacientes`;
    }
}

function filtrarPacientesPeriodo() {
    if (!currentPeriodoData || !Array.isArray(currentPeriodoData.pacientes)) return;

    const term = (document.getElementById('buscarPacientesPeriodo')?.value || '').trim().toLowerCase();
    const { pacientes, mes, anio, matricula } = currentPeriodoData;

    if (!term) {
        renderPacientesPeriodoRows(pacientes, mes, anio, matricula);
        return;
    }

    const filtrados = pacientes.filter((p) => {
        const texto = [
            p.nss,
            p.agregado,
            p.paciente,
            p.sexo,
            p.edad,
            p.umf,
            p.total_acciones,
        ].join(' ').toLowerCase();
        return texto.includes(term);
    });

    renderPacientesPeriodoRows(filtrados, mes, anio, matricula);
}

async function verDetallePaciente(nss, agregado, mes, anio, matricula) {
    try {
        const params = new URLSearchParams({ nss, agregado, mes, anio, matricula });
        appendCurrentGlobalFilters(params);
        const response = await fetch(`/api/registros_paciente_periodo?${params}`);
        const data = await response.json();

        const tbody = document.getElementById('tablaDetalleRegistros');
        const container = document.getElementById('detalleRegistrosPaciente');

        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="26" class="text-center">No hay registros</td></tr>';
            container.style.display = 'block';
            return;
        }

        let html = '';
        data.forEach(registro => {
            html += `
                <tr>
                    <td>${registro.cve_presup}</td>
                    <td>${registro.fecha}</td>
                    <td>${registro.servicio}</td>
                    <td>${registro.matricula}</td>
                    <td>${registro.nombre_prestador}</td>
                    <td>${registro.nss}</td>
                    <td>${registro.agregado}</td>
                    <td>${registro.nombre_paciente}</td>
                    <td>${registro.consultorio}</td>
                    <td>${registro.turno}</td>
                    <td style="text-align: center;">${registro.sexo}</td>
                    <td style="text-align: center;">${registro.grupo}</td>
                    <td style="text-align: center;">${registro.edad}</td>
                    <td style="text-align: center;">${registro.peso}</td>
                    <td style="text-align: center;">${registro.talla}</td>
                    <td style="text-align: center;">${registro.p_sistolica}</td>
                    <td style="text-align: center;">${registro.p_diastolica}</td>
                    <td style="text-align: center;">${registro.glucosa}</td>
                    <td>${registro.tipo_atencion}</td>
                    <td>${registro.descripcion_accion}</td>
                    <td style="font-weight: bold; color: #006341;">${registro.clave_accion}</td>
                    <td style="text-align: center;">${registro.id_equipo}</td>
                    <td>${registro.umf}</td>
                    <td>${registro.periodo}</td>
                    <td style="text-align: center;">${registro.mes}</td>
                    <td style="text-align: center;">${registro.anio}</td>
                </tr>
            `;
        });

        tbody.innerHTML = html;
        container.style.display = 'block';

        // NO hacer scroll - mantener posición actual

        console.log(` Cargados ${data.length} registros del paciente ${nss}-${agregado}`);

    } catch (error) {
        console.error('Error cargando detalle paciente:', error);
        alert('Error al cargar los registros del paciente');
    }
}

function cerrarDetallePaciente() {
    document.getElementById('detalleRegistrosPaciente').style.display = 'none';
    document.getElementById('tablaDetalleRegistros').innerHTML = '';
}

function cerrarModalPacientes() {
    document.getElementById('modalPacientesPeriodo').classList.remove('active');
    cerrarDetallePaciente();
    const buscarInput = document.getElementById('buscarPacientesPeriodo');
    const resumen = document.getElementById('pacientesPeriodoResumen');
    if (buscarInput) buscarInput.value = '';
    if (resumen) resumen.textContent = '';
    currentPeriodoData = null;
}


async function exportarPacientesPeriodo() {
    if (!currentPeriodoData || !currentPeriodoData.pacientes) {
        showNotification('No hay datos para exportar', 'warning', 'Sin datos');
        return;
    }

    try {
        // Mostrar loader
        showLoader('Generando Excel profesional...');

        // Preparar datos
        const data = {
            matricula: currentPeriodoData.matricula,
            mes: currentPeriodoData.mes,
            anio: currentPeriodoData.anio,
            nombre_prestador: currentPrestadorNombre || 'Prestador',
            filtros: collectCurrentGlobalFilters()
        };

        // Llamar al backend
        const response = await fetch('/api/exportar_pacientes_periodo', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });

        if (!response.ok) {
            throw new Error(`Error del servidor: ${response.status}`);
        }

        // Descargar el archivo
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `Periodo_${currentPeriodoData.mes}-${currentPeriodoData.anio}_${new Date().toISOString().slice(0, 10)}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        hideLoader();

        showNotification(
            'Excel generado con 2 hojas: Pacientes Únicos y Registros Detallados',
            'success',
            'Exportación Exitosa'
        );

        console.log(` Exportado periodo ${currentPeriodoData.mes}-${currentPeriodoData.anio}`);

    } catch (error) {
        hideLoader();
        console.error('Error exportando:', error);
        showNotification(
            'Ocurrió un error al exportar los datos del periodo',
            'error',
            'Error de Exportación'
        );
    }
}

// ==================== NAVEGACIÓN ====================

function cambiarVista(vista) {
    document.querySelectorAll('.view-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');

    document.getElementById('vistaGridWrapper').style.display = vista === 'grid' ? 'block' : 'none';
    document.getElementById('vistaTable').style.display = vista === 'table' ? 'block' : 'none';
    document.getElementById('vistaCharts').style.display = vista === 'charts' ? 'block' : 'none';

    if (vista === 'charts') setTimeout(() => inicializarChartPrestadores(), 100);
}

function cambiarTab(tab) {
    document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
    event.target.classList.add('active');

    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.getElementById('tab' + tab.charAt(0).toUpperCase() + tab.slice(1)).classList.add('active');
}

function cerrarModal() {
    document.getElementById('modalDetalles').classList.remove('active');
}

// ==================== FILTROS ====================

function mostrarLoading() {
    document.getElementById('loadingOverlay').style.display = 'flex';
}

function ocultarLoading() {
    document.getElementById('loadingOverlay').style.display = 'none';
}

async function aplicarFiltros() {
    currentFilters = {};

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
    const glucosa_min = document.getElementById('glucosa_min').value;
    const glucosa_max = document.getElementById('glucosa_max').value;
    const presion_min = document.getElementById('presion_min').value;
    const presion_max = document.getElementById('presion_max').value;
    const edad_min = document.getElementById('edad_min').value;
    const edad_max = document.getElementById('edad_max').value;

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
    if (glucosa_min) currentFilters.glucosa_min = glucosa_min;
    if (glucosa_max) currentFilters.glucosa_max = glucosa_max;
    if (presion_min) currentFilters.presion_min = presion_min;
    if (presion_max) currentFilters.presion_max = presion_max;
    if (edad_min) currentFilters.edad_min = edad_min;
    if (edad_max) currentFilters.edad_max = edad_max;

    mostrarLoading();
    try {
        await cargarEstadisticas();
        await cargarPrestadores();
        await cargarTablaDelegacional();

        // Detectar si es búsqueda de paciente individual
        if (nss || agregado) {
            await cargarVistaPaciente(nss, agregado);
        } else {
            document.getElementById('vistaPaciente').style.display = 'none';
        }
    } finally {
        ocultarLoading();
        if (window.innerWidth <= 1024 && typeof window.closeMobileSidebar === 'function') {
            window.closeMobileSidebar();
        }
    }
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
    document.getElementById('glucosa_min').value = '';
    document.getElementById('glucosa_max').value = '';
    document.getElementById('presion_min').value = '';
    document.getElementById('presion_max').value = '';
    document.getElementById('edad_min').value = '';
    document.getElementById('edad_max').value = '';

    currentFilters = {};
    mostrarLoading();
    cargarDatosIniciales().finally(() => ocultarLoading());

    if (window.innerWidth <= 1024 && typeof window.closeMobileSidebar === 'function') {
        window.closeMobileSidebar();
    }
}

// ==================== FILTRADO EN TIEMPO REAL ====================

function filtrarPrestadores() {
    // Obtener texto de ambos inputs (Grid y Tabla)
    const inputGrid = document.getElementById('buscarPrestadorGrid');
    const inputTabla = document.getElementById('buscarPrestador');

    const filter = (inputGrid?.value || inputTabla?.value || '').toLowerCase();

    // Filtrar cards del grid
    const cards = document.querySelectorAll('.prestador-card');
    cards.forEach(card => {
        const text = card.textContent.toLowerCase();
        card.style.display = text.includes(filter) ? '' : 'none';
    });

    // Filtrar filas de la tabla
    const rows = document.querySelectorAll('#tablaPrestadores tr');
    rows.forEach(row => {
        const text = row.textContent.toLowerCase();
        row.style.display = text.includes(filter) ? '' : 'none';
    });
}

function filtrarTablaDelegacional() {
    const busqueda = document.getElementById('buscarTabla').value.toLowerCase();
    const filas = document.querySelectorAll('#tablaDelegacionalBody tr');

    let visibles = 0;
    filas.forEach(fila => {
        const texto = fila.textContent.toLowerCase();
        if (texto.includes(busqueda)) {
            fila.style.display = '';
            visibles++;
        } else {
            fila.style.display = 'none';
        }
    });

    // Mostrar mensaje si no hay resultados
    if (visibles === 0 && filas.length > 0) {
        const tbody = document.getElementById('tablaDelegacionalBody');
        if (!tbody.querySelector('.no-results-msg')) {
            const tr = document.createElement('tr');
            tr.className = 'no-results-msg';
            tr.innerHTML = '<td colspan="26" class="text-center" style="color: var(--gris-medio);">No se encontraron resultados</td>';
            tbody.appendChild(tr);
        }
    } else {
        const msg = document.querySelector('.no-results-msg');
        if (msg) msg.remove();
    }
}

// ==================== GRÁFICOS ====================

function inicializarChartMensual(datos) {
    const ctx = document.getElementById('chartMensual');
    if (!ctx) return;

    const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
    const labels = [];
    const values = [];

    Object.entries(datos.por_mes || {}).sort((a, b) => parseInt(a[0]) - parseInt(b[0])).forEach(([mes, cant]) => {
        const mesNum = parseInt(mes);
        if (!isNaN(mesNum) && mesNum >= 1 && mesNum <= 12) {
            labels.push(meses[mesNum - 1]);
            values.push(cant);
        }
    });

    chartMensual = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Registros',
                data: values,
                backgroundColor: 'rgba(27, 138, 107, 0.8)',
                borderColor: 'rgba(0, 100, 85, 1)',
                borderWidth: 2,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: { legend: { display: false } },
        }
    });
}

async function exportarRegistrosModal() {
    if (!currentPrestador) {
        alert('No hay prestador seleccionado');
        return;
    }

    try {
        // Obtener TODOS los registros (sin paginación)
        const params = new URLSearchParams({ prestador: currentPrestador });
        appendCurrentGlobalFilters(params);
        params.append('all', 'true');
        params.append('max_rows', '50000');

        const response = await fetch(`/api/registros?${params}`);
        const data = await response.json();

        // La respuesta tiene: { registros: [...], total: X, page: 1, total_pages: Y }
        const registros = data.registros || [];

        if (registros.length === 0) {
            alert('No hay registros para exportar');
            return;
        }

        // Preparar datos para Excel con TODOS los campos
        const datosExcel = registros.map(r => ({
            'CvePresup': r.CvePresup || '',
            'Fecha': r.Fecha || '',
            'Servicio': r.Descripcion_Servicio || '',
            'Matricula': r.Matricula || '',
            'NSS': r.NumSegSoc || '',
            'Agregado': r.Agregado || '',
            'Paciente': r.Nombre_Paciente || '',
            'Consultorio': r.Descripcion_Consultorio_Adscrip || '',
            'Turno': r.Descripcion_Turno_Adscrip || '',
            'Sexo': r.Sexo || '',
            'Grupo': r.Grupo || '',
            'Edad': r.Edad || '',
            'Peso': r.Peso || '',
            'Talla': r.Talla || '',
            'P.Sist.': r.PSistolica || '',
            'P.Diast.': r.PDiastolica || '',
            'Glucosa': r.Glucosa || '',
            'Tipo Atenc.': r.Tipo_Atencion || '',
            'Desc. Acción': r.Descripcion_Accion || '',
            'Clave Acción': r.Clave_Accion || '',
            'Equipo': r.Id_Equipo || '',
            'UMF': r.UMF || '',
            'Periodo': r.Periodo || '',
            'Mes': r.Mes || '',
            'Año': r.Año || ''
        }));

        // Crear workbook
        const wb = XLSX.utils.book_new();
        const ws = XLSX.utils.json_to_sheet(datosExcel);

        // Agregar hoja
        XLSX.utils.book_append_sheet(wb, ws, 'Registros');

        // Exportar
        const filename = `Registros_${currentPrestador.substring(0, 30)}_${Date.now()}.xlsx`;
        XLSX.writeFile(wb, filename);

        if (data.export_truncated) {
            showNotification(
                `La exportación se limitó a ${data.export_limit.toLocaleString()} registros para proteger el rendimiento.`,
                'warning',
                'Exportación limitada'
            );
        }

        console.log(` Exportados ${datosExcel.length} registros: ${filename}`);

    } catch (error) {
        console.error('Error exportando registros:', error);
        alert('Error al exportar registros');
    }
}

function inicializarChartClaves(datos) {
    const ctx = document.getElementById('chartClaves');
    if (!ctx || !datos) return;

    // Acceder a las claves desde datos.por_clave_accion
    const clavesData = datos.por_clave_accion || datos.claves || {};
    const claves = Object.entries(clavesData).sort((a, b) => b[1] - a[1]); //  SIN LÍMITE - Mostrar TODAS

    if (claves.length === 0) {
        console.log('No hay datos de claves para graficar');
        return;
    }

    //  DESTRUIR gráfica anterior antes de crear nueva
    if (chartClaves) {
        chartClaves.destroy();
        chartClaves = null;
    }

    chartClaves = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: claves.map(([k]) => k),
            datasets: [{
                label: 'Registros',
                data: claves.map(([, v]) => v),
                backgroundColor: 'rgba(0, 100, 85, 0.82)',
                borderColor: 'rgba(0, 100, 85, 1)',
                borderWidth: 2
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false, //  CRÍTICO: evita loops infinitos
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: { beginAtZero: true }
            }
        }
    });
}

function inicializarChartPrestadores() {
    const ctx = document.getElementById('chartPrestadores');
    if (!ctx) return;

    const todos = Object.entries(prestadoresData).sort((a, b) => b[1].total - a[1].total);

    // Nombres con UMF concatenada
    const labels = todos.map(([nombre, datos]) => {
        const umf = datos.umf ? ` (${datos.umf})` : '';
        return nombre + umf;
    });
    const values = todos.map(([, datos]) => datos.total);

    // Datos para tooltip
    const umfs = todos.map(([, datos]) => datos.umf || 'Sin UMF');

    // Calcular height necesario: 15px por prestador (mínimo 400px)
    const heightNecesario = Math.max(todos.length * 15, 400);

    // Establecer height en el CONTENEDOR PADRE una sola vez
    const container = ctx.parentElement;
    if (container && !container.dataset.heightSet) {
        container.style.height = `${heightNecesario}px`;
        container.dataset.heightSet = 'true';
    }

    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Registros',
                data: values,
                backgroundColor: 'rgba(0, 100, 85, 0.8)',
                borderRadius: 8,
                umfs: umfs // Guardar UMFs para tooltip
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            indexAxis: 'y',
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function (context) {
                            const umf = context.dataset.umfs[context.dataIndex];
                            return [
                                `UMF: ${umf} `,
                                `Registros: ${context.parsed.x.toLocaleString()} `
                            ];
                        }
                    }
                }
            },
            scales: {
                x: { beginAtZero: true },
                y: {
                    ticks: {
                        autoSkip: false,
                        maxRotation: 0,
                        minRotation: 0,
                        font: { size: 9 }
                    }
                }
            }
        }
    });
}

window.onclick = function (event) {
    const modal = document.getElementById('modalDetalles');
    if (event.target === modal) cerrarModal();
}

// ==================== VISTA DE PACIENTE ====================

let datoPaciente = null;

// Función para convertir fecha de Excel a formato legible
function excelDateToJSDate(excelDate) {
    if (!excelDate || isNaN(excelDate)) return '';

    // Excel cuenta días desde 1 de enero de 1900
    const excelEpoch = new Date(1899, 11, 30);
    const jsDate = new Date(excelEpoch.getTime() + excelDate * 86400000);

    const dia = jsDate.getDate();
    const mes = jsDate.getMonth() + 1;
    const año = jsDate.getFullYear();

    return `${dia} /${mes}/${año} `;
}

async function cargarVistaPaciente(nss, agregado) {
    try {
        const params = new URLSearchParams();
        if (nss) params.append('nss', nss);
        if (agregado) params.append('agregado', agregado);

        const response = await fetch(`/api/paciente_info?nss=${nss}&agregado=${agregado}`);

        if (!response.ok) {
            console.error('Paciente no encontrado');
            document.getElementById('vistaPaciente').style.display = 'none';
            return;
        }

        datoPaciente = await response.json();

        // Llenar información
        document.getElementById('pacienteNSS').textContent = datoPaciente.nss || '-';
        document.getElementById('pacienteAgregado').textContent = datoPaciente.agregado || '-';
        document.getElementById('pacienteNombre').textContent = datoPaciente.nombre || '-';
        document.getElementById('pacienteSexo').textContent = datoPaciente.sexo === 'F' ? 'Femenino' : 'Masculino';
        document.getElementById('pacienteEdad').textContent = datoPaciente.edad ? `${datoPaciente.edad} años` : '-';
        document.getElementById('pacienteUMF').textContent = datoPaciente.umf || '-';

        // Llenar estadísticas básicas
        document.getElementById('pacienteTotalRegistros').textContent = datoPaciente.total_registros || 0;

        // Verificar que existan registros antes de procesarlos
        const registros = datoPaciente.registros || [];

        // Calcular meses únicos
        const mesesUnicos = new Set();
        registros.forEach(reg => {
            if (reg.Mes && reg.Año) {
                mesesUnicos.add(`${reg.Mes}-${reg.Año}`);
            }
        });
        document.getElementById('pacienteMeses').textContent = mesesUnicos.size;

        // Calcular prestadores únicos
        const prestadoresUnicos = new Set();
        registros.forEach(reg => {
            if (reg.Matricula) {
                prestadoresUnicos.add(reg.Matricula);
            }
        });
        document.getElementById('pacientePrestadores').textContent = prestadoresUnicos.size;

        // Agrupar por mes
        const registrosPorMes = {};
        registros.forEach(reg => {
            const mes = reg.Mes;
            const anio = reg.Año;
            const key = `${mes}-${anio}`;
            if (!registrosPorMes[key]) {
                registrosPorMes[key] = [];
            }
            registrosPorMes[key].push(reg);
        });

        // Llenar acciones por mes SIMF/RAIS
        llenarAccionesPorEquipo(registrosPorMes);

        // Llenar todas las acciones
        llenarTodasAcciones(registrosPorMes);

        // Renderizar timeline
        renderizarTimelinePaciente(registrosPorMes);

        // Mostrar sección
        document.getElementById('vistaPaciente').style.display = 'block';

    } catch (error) {
        console.error('Error cargando vista de paciente:', error);
        document.getElementById('vistaPaciente').style.display = 'none';
    }
}

function llenarAccionesPorEquipo(registrosPorMes) {
    const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];

    // Agrupar por equipo y mes
    const simf = {};
    const rais = {};

    Object.entries(registrosPorMes).forEach(([key, registros]) => {
        // key format: "8-2025" (mes-año)
        const [mes, anio] = key.split('-');
        const mesNum = parseInt(mes);
        const mesNombre = !isNaN(mesNum) && mesNum >= 1 && mesNum <= 12
            ? `${meses[mesNum - 1]} ${anio}`
            : key;

        simf[mesNombre] = 0;
        rais[mesNombre] = 0;

        registros.forEach(reg => {
            if (reg.Id_Equipo === 'SIMF') simf[mesNombre]++;
            else if (reg.Id_Equipo === 'RAIS') rais[mesNombre]++;
        });
    });

    // Renderizar SIMF
    const simfContainer = document.getElementById('accionesSIMF');
    simfContainer.innerHTML = Object.entries(simf)
        .filter(([, count]) => count > 0)
        .sort((a, b) => b[1] - a[1])
        .map(([mes, count]) => `<div class="accion-item"><strong>${mes}:</strong> ${count} acciones</div>`)
        .join('') || '<div class="no-data">Sin acciones SIMF</div>';

    // Renderizar RAIS
    const raisContainer = document.getElementById('accionesRAIS');
    raisContainer.innerHTML = Object.entries(rais)
        .filter(([, count]) => count > 0)
        .sort((a, b) => b[1] - a[1])
        .map(([mes, count]) => `<div class="accion-item"><strong>${mes}:</strong> ${count} acciones</div>`)
        .join('') || '<div class="no-data">Sin acciones RAIS</div>';
}

function llenarTodasAcciones(registrosPorMes) {
    const accionesCount = {};

    // Contar ocurrencias de cada acción
    Object.values(registrosPorMes).forEach(registros => {
        registros.forEach(reg => {
            const clave = reg.Clave_Accion || 'Sin Clave';
            const desc = reg.Descripcion_Accion || clave;
            const key = `${clave}| ${desc} `;

            if (!accionesCount[key]) {
                accionesCount[key] = { clave, desc, count: 0, meses: new Set() };
            }
            accionesCount[key].count++;

            const [mes] = Object.keys(registrosPorMes).find(k => registrosPorMes[k].includes(reg)).split('-');
            accionesCount[key].meses.add(mes);
        });
    });

    // Renderizar
    const container = document.getElementById('todasAcciones');
    const sorted = Object.values(accionesCount).sort((a, b) => b.count - a.count);

    container.innerHTML = sorted.map(acc => `
        <div class="accion-clickeable" data-clave="${acc.clave}">
            <strong>${acc.clave}</strong> - ${acc.desc.substring(0, 50)}
            <span class="accion-badge">${acc.count} veces</span>
        </div>
        `).join('') || '<div class="no-data">Sin acciones</div>';

    // Agregar event listeners
    container.querySelectorAll('.accion-clickeable').forEach(el => {
        el.addEventListener('click', () => {
            const clave = el.dataset.clave;
            buscarEnTimeline(clave);
        });
    });
}

function buscarEnTimeline(clave) {
    const timelineEl = document.getElementById('timelinePaciente');
    const meses = timelineEl.querySelectorAll('.timeline-mes');

    // Expandir todos primero
    meses.forEach(mes => {
        const content = mes.querySelector('.timeline-mes-content');
        const toggle = mes.querySelector('.toggle');
        content.style.display = 'block';
        toggle.textContent = '▼';
    });

    // Highlight registros con esa clave
    setTimeout(() => {
        const registros = timelineEl.querySelectorAll('.timeline-registro');
        registros.forEach(reg => {
            const header = reg.querySelector('.registro-header strong');
            if (header && header.textContent === clave) {
                reg.style.border = '3px solid #006341';
                reg.style.backgroundColor = '#E8F5F3';
                reg.scrollIntoView({ behavior: 'smooth', block: 'center' });
            } else {
                reg.style.border = '';
                reg.style.backgroundColor = '';
            }
        });
    }, 100);
}

function filtrarAcciones() {
    const input = document.getElementById('buscarAccion');
    const filter = input.value.toLowerCase();
    const container = document.getElementById('todasAcciones');
    const items = container.querySelectorAll('.accion-clickeable');

    let visible = 0;
    items.forEach(item => {
        const text = item.textContent.toLowerCase();
        if (text.includes(filter)) {
            item.style.display = '';
            visible++;
        } else {
            item.style.display = 'none';
        }
    });

    // Mostrar mensaje si no hay resultados
    const noData = container.querySelector('.no-data-filter');
    if (noData) noData.remove();

    if (visible === 0 && filter) {
        const msg = document.createElement('div');
        msg.className = 'no-data no-data-filter';
        msg.textContent = 'No se encontraron acciones';
        container.appendChild(msg);
    }
}

function filtrarTimeline() {
    const input = document.getElementById('buscarTimeline');
    const filter = input.value.toLowerCase();
    const meses = document.querySelectorAll('.timeline-mes');

    let visibleMeses = 0;
    meses.forEach(mes => {
        const registros = mes.querySelectorAll('.timeline-registro');
        let visibleRegistros = 0;

        registros.forEach(reg => {
            const text = reg.textContent.toLowerCase();
            if (text.includes(filter)) {
                reg.style.display = '';
                visibleRegistros++;
            } else {
                reg.style.display = 'none';
            }
        });

        if (visibleRegistros > 0) {
            mes.style.display = '';
            // Auto-expandir si hay coincidencias
            const content = mes.querySelector('.timeline-mes-content');
            const toggle = mes.querySelector('.toggle');
            content.style.display = 'block';
            toggle.textContent = '▼';
            visibleMeses++;
        } else {
            mes.style.display = filter ? 'none' : '';
        }
    });
}

function renderizarTimelinePaciente(registrosPorMes) {
    const container = document.getElementById('timelinePaciente');
    container.innerHTML = '';

    const meses = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
        'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];

    // Ordenar por mes-año descendente
    const mesesOrdenados = Object.entries(registrosPorMes).sort((a, b) => {
        const [mesA, añoA] = a[0].split('-').map(Number);
        const [mesB, añoB] = b[0].split('-').map(Number);
        if (añoB !== añoA) return añoB - añoA;
        return mesB - mesA;
    });

    mesesOrdenados.forEach(([mesKey, registros]) => {
        const [mes, año] = mesKey.split('-');
        const mesNum = parseInt(mes);
        const mesNombre = (mesNum >= 1 && mesNum <= 12) ? meses[mesNum - 1] : mes;

        const mesCard = document.createElement('div');
        mesCard.className = 'timeline-mes';

        const mesHeader = document.createElement('div');
        mesHeader.className = 'timeline-mes-header';
        mesHeader.innerHTML = `${mesNombre} ${año} <span>(${registros.length} acciones)</span> <span class="toggle">▼</span>`;
        mesHeader.onclick = () => toggleMes(mesCard);

        const mesContent = document.createElement('div');
        mesContent.className = 'timeline-mes-content';

        // Agrupar por clave acción
        const porClave = {};
        registros.forEach(reg => {
            const clave = reg.Clave_Accion || 'Sin Clave';
            if (!porClave[clave]) porClave[clave] = [];
            porClave[clave].push(reg);
        });

        Object.entries(porClave).forEach(([clave, regs]) => {
            regs.forEach(reg => {
                const card = document.createElement('div');
                card.className = 'timeline-registro';

                // Convertir fecha de Excel si es número
                const fechaLegible = reg.Fecha && !isNaN(reg.Fecha) ? excelDateToJSDate(reg.Fecha) : (reg.Fecha || '');

                card.innerHTML = `<div class="registro-header">
            <strong>${reg.Clave_Accion || 'N/D'}</strong> - ${reg.Descripcion_Accion || 'Sin descripción'}
            <span class="registro-fecha">${fechaLegible}</span>
                    </div>
        <div class="registro-details">
            <div><strong>Prestador:</strong> ${(reg.Nombre_Prestador || 'N/D').substring(0, 30)}</div>
            <div><strong>Matricula:</strong> ${reg.Matricula || 'N/D'}</div>
            <div><strong>ID equipo:</strong> ${reg.Id_Equipo || 'N/D'}</div>
            <div><strong>Servicio:</strong> ${(reg.Descripcion_Servicio || 'N/D').substring(0, 45)}</div>
            <div><strong>Tipo atencion:</strong> ${(reg.Tipo_Atencion || 'N/D').substring(0, 35)}</div>
            ${reg.Peso ? `<div><strong>Peso:</strong> ${reg.Peso} kg</div>` : ''}
            ${reg.Talla ? `<div><strong>Talla:</strong> ${reg.Talla} m</div>` : ''}
            ${reg.PSistolica ? `<div><strong>Presión:</strong> ${reg.PSistolica}/${reg.PDiastolica}</div>` : ''}
            ${reg.Glucosa ? `<div><strong>Glucosa:</strong> ${reg.Glucosa}</div>` : ''}
        </div>
    </div>`;
                mesContent.appendChild(card);
            });
        });

        mesCard.appendChild(mesHeader);
        mesCard.appendChild(mesContent);
        container.appendChild(mesCard);
    });
}

function toggleMes(mesCard) {
    const content = mesCard.querySelector('.timeline-mes-content');
    const toggle = mesCard.querySelector('.toggle');

    if (content.style.display === 'none') {
        content.style.display = 'block';
        toggle.textContent = '▼';
    } else {
        content.style.display = 'none';
        toggle.textContent = '▶';
    }
}
