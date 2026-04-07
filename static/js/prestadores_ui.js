function renderizarAnalisisPrestadores(prestadores) {
    const container = document.getElementById('analisis-prestadores-container');
    container.innerHTML = '';

    if (Object.keys(prestadores).length === 0) {
        container.innerHTML = '<p style="text-align: center; color: var(--text-muted); padding: 2rem;">No hay datos para mostrar</p>';
        return;
    }

    Object.entries(prestadores).forEach(([prestador, datos], index) => {
        const card = document.createElement('div');
        card.className = 'prestador-accordion-card';

        const cardId = `prestador-${index}`;

        // Header del acordeón (siempre visible)
        let html = `
            <div class="prestador-accordion-header" onclick="togglePrestador('${cardId}')">
                <div class="prestador-info">
                    <div class="prestador-nombre">
                        <span class="prestador-icon">👨‍⚕️</span>
                        <h3>${prestador}</h3>
                    </div>
                    <div class="prestador-stats-preview">
                        <span class="stat-badge stat-total"> ${datos.total.toLocaleString()} registros</span>
                        <span class="stat-badge stat-claves">${Object.keys(datos.por_clave_accion).length} códigos UP</span>
                        <span class="stat-badge stat-servicios">${Object.keys(datos.servicios_por_mes).length} meses activos</span>
                    </div>
                </div>
                <span class="accordion-arrow">▼</span>
            </div>
            
            <div class="prestador-accordion-body" id="${cardId}" style="display: none;">
                <!-- Grid principal 2x3 -->
                <div class="prestador-main-grid">
                    <!-- Bloque 1: Claves de Acción -->
                    <div class="data-block">
                        <h4>🔑 Claves de Acción (Códigos UP)</h4>
                        <div class="scrollable-content">
                            <table class="data-table">`;

        Object.entries(datos.por_clave_accion).forEach(([clave, cant]) => {
            const porcentaje = ((cant / datos.total) * 100).toFixed(1);
            html += `
                <tr>
                    <td><strong>${clave}</strong></td>
                    <td class="text-right">${cant.toLocaleString()}</td>
                    <td class="text-muted">${porcentaje}%</td>
                </tr>`;
        });

        html += `
                            </table>
                        </div>
                    </div>
                    
                    <!-- Bloque 2: Turnos y Equipos -->
                    <div class="data-block">
                        <h4>🕐 Turnos</h4>
                        <table class="data-table">`;

        Object.entries(datos.por_turno).forEach(([turno, cant]) => {
            html += `<tr><td>${turno}</td><td class="text-right">${cant.toLocaleString()}</td></tr>`;
        });

        html += `
                        </table>
                        <h4 style="margin-top: 1rem;">🖥️ Equipos</h4>
                        <table class="data-table">`;

        Object.entries(datos.por_equipo).forEach(([equipo, cant]) => {
            html += `<tr><td>${equipo}</td><td class="text-right">${cant.toLocaleString()}</td></tr>`;
        });

        html += `
                        </table>
                    </div>
                    
                    <!-- Bloque 3: Consultorios -->
                    <div class="data-block">
                        <h4>🏢 Consultorios</h4>
                        <div class="scrollable-content">
                            <table class="data-table">`;

        Object.entries(datos.por_consultorio).forEach(([consultorio, cant]) => {
            const consultorioCorto = consultorio.length > 40 ? consultorio.substring(0, 40) + '...' : consultorio;
            html += `<tr><td>${consultorioCorto}</td><td class="text-right">${cant.toLocaleString()}</td></tr>`;
        });

        html += `
                            </table>
                        </div>
                    </div>
                    
                    <!-- Bloque 4: Distribución Mensual -->
                    <div class="data-block">
                        <h4>📅 Distribución por Mes</h4>
                        <div class="chart-container">`;

        const meses = ['Ene', 'Feb', 'Mar', 'Abr', 'May', 'Jun', 'Jul', 'Ago', 'Sep', 'Oct', 'Nov', 'Dic'];
        const maxMes = Math.max(...Object.values(datos.por_mes));

        Object.entries(datos.por_mes).sort((a, b) => parseInt(a[0]) - parseInt(b[0])).forEach(([mes, cant]) => {
            const mesNum = parseInt(mes);
            if (!isNaN(mesNum) && mesNum >= 1 && mesNum <= 12) {
                const altura = (cant / maxMes) * 100;
                html += `
                    <div class="bar-item">
                        <div class="bar" style="height: ${altura}%" title="${cant.toLocaleString()} registros"></div>
                        <span class="bar-label">${meses[mesNum - 1]}</span>
                        <span class="bar-value">${cant.toLocaleString()}</span>
                    </div>`;
            }
        });

        html += `
                        </div>
                    </div>
                    
                    <!-- Bloque 5: Servicios por Mes (Dropdown) -->
                    <div class="data-block data-block-wide">
                        <h4> Servicios por Mes</h4>
                        <div class="dropdown-container">
                            <select class="month-selector" onchange="mostrarServiciosMes(this, '${cardId}')">
                                <option value="">Selecciona un mes...</option>`;

        Object.keys(datos.servicios_por_mes).sort((a, b) => parseInt(a) - parseInt(b)).forEach(mes => {
            const mesNum = parseInt(mes);
            const mesNombre = !isNaN(mesNum) && mesNum >= 1 && mesNum <= 12 ? meses[mesNum - 1] : mes;
            html += `<option value="${mes}">${mesNombre}</option>`;
        });

        html += `
                            </select>
                            <div class="servicios-mes-content" id="${cardId}-servicios">
                                <p class="text-muted">Selecciona un mes para ver los servicios</p>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Bloque 6: Periodos -->
                    <div class="data-block">
                        <h4>📆 Por Periodo</h4>
                        <div class="scrollable-content">
                            <table class="data-table">`;

        Object.entries(datos.por_periodo).forEach(([periodo, cant]) => {
            html += `<tr><td>${periodo}</td><td class="text-right">${cant.toLocaleString()}</td></tr>`;
        });

        html += `
                            </table>
                        </div>
                    </div>
                </div>
            </div>
        `;

        card.innerHTML = html;
        card.dataset.servicios = JSON.stringify(datos.servicios_por_mes);
        container.appendChild(card);
    });
}

// Toggle acordeón
function togglePrestador(cardId) {
    const body = document.getElementById(cardId);
    const card = body.parentElement;
    const arrow = card.querySelector('.accordion-arrow');

    if (body.style.display === 'none') {
        body.style.display = 'block';
        arrow.textContent = '▲';
        card.classList.add('expanded');
    } else {
        body.style.display = 'none';
        arrow.textContent = '▼';
        card.classList.remove('expanded');
    }
}

// Mostrar servicios de un mes específico
function mostrarServiciosMes(selectElement, cardId) {
    const mes = selectElement.value;
    const contentDiv = document.getElementById(`${cardId}-servicios`);

    if (!mes) {
        contentDiv.innerHTML = '<p class="text-muted">Selecciona un mes para ver los servicios</p>';
        return;
    }

    const card = selectElement.closest('.prestador-accordion-card');
    const serviciosData = JSON.parse(card.dataset.servicios);
    const serviciosMes = serviciosData[mes];

    if (!serviciosMes || Object.keys(serviciosMes).length === 0) {
        contentDiv.innerHTML = '<p class="text-muted">No hay servicios registrados en este mes</p>';
        return;
    }

    let html = '<table class="data-table"><thead><tr><th>Servicio</th><th class="text-right">Cantidad</th></tr></thead><tbody>';

    Object.entries(serviciosMes).sort((a, b) => b[1] - a[1]).forEach(([servicio, cant]) => {
        html += `<tr><td>${servicio}</td><td class="text-right"><strong>${cant.toLocaleString()}</strong></td></tr>`;
    });

    html += '</tbody></table>';
    contentDiv.innerHTML = html;
}
