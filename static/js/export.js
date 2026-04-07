// ==================== UTILIDADES DE UI ====================

function showLoader(mensaje = 'Procesando...') {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        const loadingText = overlay.querySelector('p');
        if (loadingText) {
            loadingText.textContent = mensaje;
        }
        overlay.style.display = 'flex';
    }
}

function hideLoader() {
    const overlay = document.getElementById('loadingOverlay');
    if (overlay) {
        overlay.style.display = 'none';
    }
}

function showNotification(mensaje, tipo = 'info', titulo = '') {
    // Crear contenedor de notificación
    const notification = document.createElement('div');
    notification.className = `notification notification-${tipo}`;

    // Configurar colores según tipo
    const colores = {
        success: { bg: '#006341', icon: '<i class="fa-solid fa-circle-check" aria-hidden="true"></i>' },
        error: { bg: '#374151', icon: '<i class="fa-solid fa-circle-xmark" aria-hidden="true"></i>' },
        warning: { bg: '#8b6b21', icon: '<i class="fa-solid fa-triangle-exclamation" aria-hidden="true"></i>' },
        info: { bg: '#0b7a4e', icon: '<i class="fa-solid fa-circle-info" aria-hidden="true"></i>' }
    };

    const config = colores[tipo] || colores.info;

    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: ${config.bg};
        color: white;
        padding: 1.2rem 1.5rem;
        border-radius: 8px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
        z-index: 10000;
        max-width: 400px;
        animation: slideInRight 0.3s ease-out;
        font-family: 'Poppins', sans-serif;
    `;

    // Añadir animación
    const style = document.createElement('style');
    style.textContent = `
        @keyframes slideInRight {
            from {
                transform: translateX(400px);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }
        @keyframes slideOutRight {
            from {
                transform: translateX(0);
                opacity: 1;
            }
            to {
                transform: translateX(400px);
                opacity: 0;
            }
        }
    `;
    if (!document.querySelector('#notification-styles')) {
        style.id = 'notification-styles';
        document.head.appendChild(style);
    }

    notification.innerHTML = `
        <div style="display: flex; align-items: flex-start; gap: 12px;">
            <div style="font-size: 22px; flex-shrink: 0; width: 30px; height: 30px; border-radius: 999px; background: rgba(255,255,255,0.18); display: inline-flex; align-items: center; justify-content: center;">${config.icon}</div>
            <div style="flex: 1;">
                ${titulo ? `<div style="font-weight: 600; margin-bottom: 4px; font-size: 1.05rem;">${titulo}</div>` : ''}
                <div style="font-size: 0.95rem; line-height: 1.4;">${mensaje}</div>
            </div>
            <button onclick="this.parentElement.parentElement.remove()" 
                    style="background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.2); color: white; font-size: 16px; width: 24px; height: 24px; border-radius: 6px; cursor: pointer; padding: 0; margin-left: 8px; opacity: 0.9; line-height: 1;">
                ✕
            </button>
        </div>
    `;

    document.body.appendChild(notification);

    // Auto-remover después de 5 segundos
    setTimeout(() => {
        notification.style.animation = 'slideOutRight 0.3s ease-in';
        setTimeout(() => notification.remove(), 300);
    }, 5000);
}

function collectCurrentFilters() {
    const filtros = {};
    const allowedKeys = [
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

    allowedKeys.forEach(key => {
        if (currentFilters[key]) {
            filtros[key] = currentFilters[key];
        }
    });

    return filtros;
}

// ==================== EXPORTACIÓN A EXCEL ====================


async function exportarTablaDelegacional() {
    try {
        showLoader('Generando Excel profesional de la tabla...');

        // Construir URL con filtros actuales
        const params = new URLSearchParams(currentFilters);
        const apiUrl = `/api/exportar_tabla_delegacional?${params.toString()}`;

        // Llamar al backend con filtros
        const response = await fetch(apiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({})
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || `Error del servidor: ${response.status}`);
        }

        // Descargar el archivo
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `Tabla_Delegacional_${new Date().toISOString().slice(0, 10)}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        hideLoader();

        showNotification(
            'Tabla delegacional exportada con estilos profesionales',
            'success',
            'Exportación Exitosa'
        );

        console.log(' Tabla delegacional exportada');

    } catch (error) {
        hideLoader();
        console.error('Error exportando tabla:', error);
        showNotification(
            error.message || 'Ocurrió un error al exportar la tabla',
            'error',
            'Error de Exportación'
        );
    }
}


function exportarTablaPrestadores() {
    const tbody = document.getElementById('tablaPrestadores');
    const filas = Array.from(tbody.getElementsByTagName('tr'));

    if (filas.length === 0) {
        alert('No hay datos para exportar');
        return;
    }

    const data = [
        ['Prestador', 'Matrícula', 'Total Registros', 'Claves Acción', 'Meses Activos']
    ];

    filas.forEach(fila => {
        const celdas = fila.getElementsByTagName('td');
        if (celdas.length >= 5) {
            data.push([
                celdas[0].textContent.trim(),
                celdas[1].textContent.trim(),
                celdas[2].textContent.trim(),
                celdas[3].textContent.trim(),
                celdas[4].textContent.trim()
            ]);
        }
    });

    exportarAExcel(data, 'Prestadores');
}

// ==================== UTILIDADES ====================

function exportarAExcel(data, nombreHoja) {
    try {
        const ws = XLSX.utils.aoa_to_sheet(data);
        const wb = XLSX.utils.book_new();
        XLSX.utils.book_append_sheet(wb, ws, nombreHoja);

        const fecha = new Date().toISOString().slice(0, 10);
        XLSX.writeFile(wb, `${nombreHoja}_${fecha}.xlsx`);

        console.log(`Exportación exitosa: ${nombreHoja}`);
    } catch (error) {
        console.error('Error en exportación:', error);
        alert('Error al generar el archivo Excel');
    }
}

// ==================== REPORTE FILTRADO ====================

async function descargarReporteFiltrado() {
    // Verificar que haya al menos UN filtro aplicado
    const hayFiltros = Object.keys(collectCurrentFilters()).length > 0;

    if (!hayFiltros) {
        const totalTexto = (document.getElementById('totalRegistros')?.textContent || '').replace(/,/g, '').trim();
        const totalRegistros = Number(totalTexto);
        const totalLabel = Number.isFinite(totalRegistros) && totalRegistros > 0
            ? `${totalRegistros.toLocaleString()} registros`
            : 'todos los registros';
        showNotification(
            `Sin filtros se exportan ${totalLabel}. Aplica al menos un filtro: NSS, Agregado, UMF, Servicio, Periodo, Mes/Año o Clave de Accion.`,
            'warning',
            'Debes aplicar filtros'
        );
        return;
    }

    try {
        // Mostrar loader
        showLoader('Generando reporte Excel...');

        console.log('Generando reporte completo filtrado...');

        // Construir objeto de filtros para POST
        const filtros = collectCurrentFilters();

        // Llamar al endpoint de generación de reporte del backend (POST)
        const response = await fetch('/api/generar_reporte', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(filtros)
        });

        if (!response.ok) {
            throw new Error(`Error del servidor: ${response.status}`);
        }

        // Descargar el archivo Excel generado
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `reporte_filtrado_${new Date().toISOString().slice(0, 10)}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        // Ocultar loader
        hideLoader();

        // Notificación de éxito
        showNotification(
            'El reporte se ha descargado correctamente con 3 hojas: Registros, Análisis por Prestador y Resúmenes.',
            'success',
            'Reporte Generado'
        );

        console.log(' Reporte descargado exitosamente');

    } catch (error) {
        // Ocultar loader
        hideLoader();

        console.error('Error generando reporte:', error);
        showNotification(
            'Ocurrió un error al generar el reporte. Por favor intenta nuevamente o contacta al administrador.',
            'error',
            'Error en Generación'
        );
    }
}
// ==================== EXPORTAR REGISTROS DEL PRESTADOR (MODAL) ====================



async function exportarRegistrosPrestador() {
    try {
        // Obtener nombre del prestador y matrícula del modal
        const nombrePrestador = document.getElementById('modalNombrePrestador')?.textContent || 'Prestador';
        const matricula = document.getElementById('modalMatricula')?.textContent || '';

        if (!matricula) {
            showNotification('No se pudo obtener la matrícula del prestador', 'error', 'Error');
            return;
        }

        // Mostrar loader
        showLoader('Generando Excel profesional...');

        // Preparar datos para enviar al backend
        const data = {
            matricula: matricula,
            nombre_prestador: nombrePrestador,
            filtros: collectCurrentFilters()
        };

        // Llamar al backend
        const response = await fetch('/api/exportar_registros_prestador', {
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
        a.download = `Registros_${nombrePrestador.substring(0, 30).replace(/[^a-zA-Z0-9]/g, '_')}_${new Date().toISOString().slice(0, 10)}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        hideLoader();

        showNotification(
            'Excel generado con estilos profesionales',
            'success',
            'Exportación Exitosa'
        );

        console.log(` Exportados registros del prestador ${nombrePrestador}`);

    } catch (error) {
        hideLoader();
        console.error('Error exportando registros del prestador:', error);
        showNotification(
            'Ocurrió un error al generar el Excel',
            'error',
            'Error de Exportación'
        );
    }
}




// ==================== DASHBOARD ESTADÍSTICO COMPLETO ====================

async function descargarDashboardEstadistico() {
    try {
        showLoader('Generando dashboard estadistico (6 hojas)...');

        // Preparar filtros actuales
        const filtros = collectCurrentFilters();

        console.log('Generando dashboard estadistico con filtros:', filtros);

        // Llamar al backend
        const response = await fetch('/api/dashboard_estadistico', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(filtros)
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error || `Error del servidor: ${response.status}`);
        }

        // Descargar el archivo
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `Dashboard_Estadistico_${new Date().toISOString().slice(0, 10)}.xlsx`;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(url);
        document.body.removeChild(a);

        hideLoader();

        showNotification(
            'Dashboard estadistico generado con 6 hojas de analisis',
            'success',
            'Dashboard Generado'
        );

        console.log(' Dashboard estadístico descargado');

    } catch (error) {
        hideLoader();
        console.error('Error generando dashboard:', error);
        showNotification(
            error.message || 'Ocurrió un error al generar el dashboard estadístico',
            'error',
            'Error de Generación'
        );
    }
}
