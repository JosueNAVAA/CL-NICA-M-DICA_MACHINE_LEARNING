/**
 * Sistema de actualización en tiempo real para el dashboard
 * Actualiza automáticamente los gráficos cuando se agregan nuevos datos
 */

class DashboardRealtime {
    constructor(options = {}) {
        this.options = {
            updateInterval: 30000, // 30 segundos
            checkNewDataInterval: 5000, // 5 segundos
            enableWebSocket: true,
            ...options
        };

        this.lastUpdate = null;
        this.dataVersion = 0;
        this.isConnected = false;
        this.charts = {};
        this.websocket = null;
        this.autoUpdateInterval = null;

        // Estadísticas para monitoreo
        this.stats = {
            updates: 0,
            lastUpdateTime: null,
            dataChanges: 0
        };
    }

    /**
     * Inicializar el sistema de tiempo real
     */
    init() {
        console.log('🚀 Inicializando sistema de tiempo real...');

        // Inicializar WebSocket si está habilitado
        if (this.options.enableWebSocket && this.isWebSocketSupported()) {
            this.initWebSocket();
        } else {
            console.log('ℹ️ Usando actualización por polling (WebSocket no disponible)');
            this.initPolling();
        }

        // Inicializar monitoreo de cambios
        this.initChangeDetection();

        // Configurar eventos de actualización manual
        this.setupManualRefresh();

        // Mostrar estado inicial
        this.showConnectionStatus();

        console.log('✅ Sistema de tiempo real inicializado');
    }

    /**
     * Inicializar WebSocket para actualizaciones en tiempo real
     */
    initWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/api/realtime/dashboard`;

        try {
            this.websocket = new WebSocket(wsUrl);

            this.websocket.onopen = () => {
                console.log('🔗 WebSocket conectado');
                this.isConnected = true;
                this.showConnectionStatus();

                // Solicitar datos iniciales
                this.websocket.send(JSON.stringify({
                    type: 'subscribe',
                    channel: 'dashboard_updates'
                }));
            };

            this.websocket.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    this.handleRealtimeUpdate(data);
                } catch (error) {
                    console.error('Error al procesar mensaje WebSocket:', error);
                }
            };

            this.websocket.onclose = () => {
                console.log('🔌 WebSocket desconectado');
                this.isConnected = false;
                this.showConnectionStatus();

                // Reintentar conexión después de 5 segundos
                setTimeout(() => {
                    if (!this.isConnected) {
                        console.log('🔄 Reconectando WebSocket...');
                        this.initWebSocket();
                    }
                }, 5000);
            };

            this.websocket.onerror = (error) => {
                console.error('❌ Error en WebSocket:', error);
                this.isConnected = false;
                this.showConnectionStatus();
            };

        } catch (error) {
            console.error('Error al inicializar WebSocket:', error);
            this.initPolling(); // Fallback a polling
        }
    }

    /**
     * Inicializar polling como fallback
     */
    initPolling() {
        console.log('🔄 Iniciando actualización por polling...');

        // Actualización principal cada 30 segundos
        this.autoUpdateInterval = setInterval(() => {
            this.checkForUpdates();
        }, this.options.updateInterval);

        // Verificación de nuevos datos cada 5 segundos
        setInterval(() => {
            this.checkNewData();
        }, this.options.checkNewDataInterval);
    }

    /**
     * Inicializar detección de cambios
     */
    initChangeDetection() {
        // Detectar cambios en formularios
        document.addEventListener('submit', (event) => {
            const form = event.target;
            if (form.dataset.affectsDashboard) {
                this.scheduleUpdate(2000); // Actualizar después de 2 segundos
            }
        });

        // Detectar cambios en modales
        const modals = document.querySelectorAll('.modal');
        modals.forEach(modal => {
            modal.addEventListener('hidden.bs.modal', () => {
                if (modal.dataset.affectsDashboard) {
                    this.scheduleUpdate(1000);
                }
            });
        });

        // Detectar cambios por AJAX
        this.interceptAjaxRequests();
    }

    /**
     * Interceptar peticiones AJAX para detectar cambios
     */
    interceptAjaxRequests() {
        const originalFetch = window.fetch;
        const self = this;

        window.fetch = async function(...args) {
            const response = await originalFetch.apply(this, args);
            const url = args[0];

            // Verificar si la petición afecta al dashboard
            const dashboardEndpoints = [
                '/pacientes/nuevo',
                '/pacientes/editar',
                '/citas/nuevo',
                '/citas/editar',
                '/triaje/nuevo',
                '/medicos/nuevo'
            ];

            if (dashboardEndpoints.some(endpoint =>
                typeof url === 'string' && url.includes(endpoint))) {

                // Clonar la respuesta para poder leerla
                const clonedResponse = response.clone();

                // Verificar si fue exitosa
                if (clonedResponse.ok) {
                    setTimeout(() => {
                        self.scheduleUpdate(1500);
                    }, 100);
                }
            }

            return response;
        };
    }

    /**
     * Manejar actualización en tiempo real
     */
    async handleRealtimeUpdate(data) {
        if (!data || !data.type) return;

        console.log('📡 Actualización en tiempo real recibida:', data.type);

        switch(data.type) {
            case 'data_updated':
                this.stats.dataChanges++;
                await this.refreshAllCharts();
                this.showNotification('Datos actualizados', 'success');
                break;

            case 'new_patient':
                this.stats.dataChanges++;
                this.updatePatientStats();
                this.showNotification('Nuevo paciente registrado', 'info');
                break;

            case 'new_appointment':
                this.stats.dataChanges++;
                this.updateAppointmentStats();
                this.showNotification('Nueva cita programada', 'info');
                break;

            case 'new_triage':
                this.stats.dataChanges++;
                this.updateTriageStats();
                this.showNotification('Nuevo triaje registrado', 'warning');
                break;

            case 'stats_update':
                this.updateStatsDisplay(data.data);
                break;
        }

        this.updateLastUpdateTime();
    }

    /**
     * Verificar si hay actualizaciones
     */
    async checkForUpdates() {
        try {
            const response = await fetch('/api/dashboard/check-updates');
            const data = await response.json();

            if (data.hasUpdates) {
                console.log('🔄 Actualizaciones detectadas, refrescando...');
                await this.refreshAllCharts();
                this.showNotification('Dashboard actualizado automáticamente', 'info');
            }

            this.updateLastUpdateTime();
        } catch (error) {
            console.error('Error al verificar actualizaciones:', error);
        }
    }

    /**
     * Verificar si hay nuevos datos
     */
    async checkNewData() {
        try {
            const response = await fetch('/api/dashboard/new-data-check');
            const data = await response.json();

            if (data.hasNewData) {
                // Actualizar estadísticas específicas
                if (data.newPatients > 0) {
                    this.updatePatientStats();
                }
                if (data.newAppointments > 0) {
                    this.updateAppointmentStats();
                }
                if (data.newTriages > 0) {
                    this.updateTriageStats();
                }

                // Solo actualizar gráficos si hay cambios significativos
                if (data.totalNew > 2) {
                    this.scheduleUpdate(3000);
                }
            }
        } catch (error) {
            console.error('Error al verificar nuevos datos:', error);
        }
    }

    /**
     * Actualizar estadísticas de pacientes
     */
    async updatePatientStats() {
        try {
            const response = await fetch('/api/dashboard/stats/patients');
            const data = await response.json();

            // Actualizar tarjeta de pacientes
            const patientCard = document.querySelector('[data-stat="patients"]');
            if (patientCard) {
                const countElement = patientCard.querySelector('.stat-count');
                if (countElement) {
                    countElement.textContent = data.total;

                    // Efecto de animación
                    countElement.classList.add('updated');
                    setTimeout(() => {
                        countElement.classList.remove('updated');
                    }, 1000);
                }
            }
        } catch (error) {
            console.error('Error al actualizar estadísticas de pacientes:', error);
        }
    }

    /**
     * Actualizar estadísticas de citas
     */
    async updateAppointmentStats() {
        try {
            const response = await fetch('/api/dashboard/stats/appointments');
            const data = await response.json();

            // Actualizar tarjeta de citas
            const appointmentCard = document.querySelector('[data-stat="appointments"]');
            if (appointmentCard) {
                const countElement = appointmentCard.querySelector('.stat-count');
                if (countElement) {
                    countElement.textContent = data.today;

                    // Efecto de animación
                    countElement.classList.add('updated');
                    setTimeout(() => {
                        countElement.classList.remove('updated');
                    }, 1000);
                }
            }
        } catch (error) {
            console.error('Error al actualizar estadísticas de citas:', error);
        }
    }

    /**
     * Actualizar estadísticas de triaje
     */
    async updateTriageStats() {
        try {
            const response = await fetch('/api/dashboard/stats/triages');
            const data = await response.json();

            // Actualizar tarjeta de triajes
            const triageCard = document.querySelector('[data-stat="triages"]');
            if (triageCard) {
                const countElement = triageCard.querySelector('.stat-count');
                if (countElement) {
                    countElement.textContent = data.critical;

                    // Efecto de animación
                    countElement.classList.add('updated');
                    setTimeout(() => {
                        countElement.classList.remove('updated');
                    }, 1000);
                }
            }
        } catch (error) {
            console.error('Error al actualizar estadísticas de triaje:', error);
        }
    }

    /**
     * Actualizar display de estadísticas
     */
    updateStatsDisplay(stats) {
        // Actualizar contadores principales
        document.querySelectorAll('[data-stat]').forEach(element => {
            const statType = element.dataset.stat;
            if (stats[statType] !== undefined) {
                const countElement = element.querySelector('.stat-count');
                if (countElement) {
                    countElement.textContent = stats[statType];
                    countElement.classList.add('updated');
                    setTimeout(() => {
                        countElement.classList.remove('updated');
                    }, 1000);
                }
            }
        });
    }

    /**
     * Refrescar todos los gráficos
     */
    async refreshAllCharts() {
        console.log('🔄 Refrescando todos los gráficos...');

        // Obtener datos actualizados
        const data = await this.fetchUpdatedData();

        if (!data) return;

        // Actualizar cada gráfico si existe
        if (window.citasChart && data.citas_tendencia) {
            this.updateChart(window.citasChart, data.citas_tendencia);
        }

        if (window.urgenciasChart && data.urgencias_dist) {
            this.updateChart(window.urgenciasChart, data.urgencias_dist);
        }

        if (window.medicosChart && data.medicos_eficiencia) {
            this.updateChart(window.medicosChart, data.medicos_eficiencia);
        }

        // Actualizar tablas
        if (data.proximas_citas) {
            this.updateTable('proximasCitasTable', data.proximas_citas, 'cita');
        }

        if (data.pacientes_recientes) {
            this.updateTable('pacientesRecientesTable', data.pacientes_recientes, 'paciente');
        }

        // Actualizar alertas
        if (data.alertas) {
            this.updateAlerts(data.alertas);
        }

        this.stats.updates++;
        this.showUpdateStats();
    }

    /**
     * Obtener datos actualizados
     */
    async fetchUpdatedData() {
        try {
            const response = await fetch('/api/dashboard/updated-data');
            if (!response.ok) throw new Error('Error en la respuesta');
            return await response.json();
        } catch (error) {
            console.error('Error al obtener datos actualizados:', error);
            return null;
        }
    }

    /**
     * Actualizar un gráfico específico
     */
    updateChart(chart, newData) {
        if (!chart || !newData) return;

        // Actualizar datos del gráfico
        if (newData.labels && chart.data.labels) {
            chart.data.labels = newData.labels;
        }

        if (newData.datasets && chart.data.datasets) {
            chart.data.datasets.forEach((dataset, index) => {
                if (newData.datasets[index]) {
                    dataset.data = newData.datasets[index].data;
                }
            });
        }

        // Actualizar el gráfico con animación
        chart.update('none'); // Sin animación para actualización rápida
    }

    /**
     * Actualizar una tabla
     */
    updateTable(tableId, data, type) {
        const table = document.getElementById(tableId);
        if (!table) return;

        const tbody = table.querySelector('tbody');
        if (!tbody) return;

        // Limpiar tabla
        tbody.innerHTML = '';

        // Agregar nuevas filas
        data.forEach(item => {
            const row = this.createTableRow(item, type);
            tbody.appendChild(row);
        });
    }

    /**
     * Crear fila de tabla
     */
    createTableRow(item, type) {
        const tr = document.createElement('tr');
        tr.style.animation = 'fadeIn 0.5s';

        switch(type) {
            case 'cita':
                tr.innerHTML = `
                    <td>${item.paciente_nombre}</td>
                    <td>${item.hora}</td>
                    <td>${item.medico_nombre}</td>
                    <td><span class="badge bg-${item.estado === 'confirmada' ? 'success' : 'warning'}">${item.estado}</span></td>
                `;
                tr.onclick = () => window.location.href = `/citas/${item.id}/editar`;
                break;

            case 'paciente':
                tr.innerHTML = `
                    <td>${item.nombre}</td>
                    <td>${item.edad} años</td>
                    <td>${item.ultima_visita}</td>
                    <td><a href="/pacientes/${item.id}" class="btn btn-sm btn-outline-primary"><i class="fas fa-eye"></i></a></td>
                `;
                break;
        }

        return tr;
    }

    /**
     * Actualizar alertas
     */
    updateAlerts(alertas) {
        const container = document.getElementById('alertasContainer');
        if (!container) return;

        container.innerHTML = '';

        alertas.forEach(alerta => {
            const alertDiv = document.createElement('div');
            alertDiv.className = `col-12 mb-3`;
            alertDiv.innerHTML = `
                <div class="alert alert-${alerta.tipo} d-flex justify-content-between align-items-center">
                    <div>
                        <i class="fas ${alerta.icono} me-2"></i>
                        <strong>${alerta.titulo}</strong> - ${alerta.descripcion}
                    </div>
                    ${alerta.accion_url !== '#' ? 
                        `<a href="${alerta.accion_url}" class="btn btn-sm btn-outline-${alerta.tipo}">Ver</a>` : ''
                    }
                </div>
            `;
            container.appendChild(alertDiv);
        });
    }

    /**
     * Programar actualización
     */
    scheduleUpdate(delay = 0) {
        // Cancelar actualización anterior si existe
        if (this.scheduledUpdate) {
            clearTimeout(this.scheduledUpdate);
        }

        // Programar nueva actualización
        this.scheduledUpdate = setTimeout(() => {
            this.refreshAllCharts();
            this.scheduledUpdate = null;
        }, delay);
    }

    /**
     * Mostrar estado de conexión
     */
    showConnectionStatus() {
        let statusElement = document.getElementById('realtimeStatus');

        if (!statusElement) {
            statusElement = document.createElement('div');
            statusElement.id = 'realtimeStatus';
            statusElement.className = 'position-fixed bottom-0 end-0 m-3 p-2 rounded shadow-sm';
            statusElement.style.zIndex = '9999';
            statusElement.style.fontSize = '0.8rem';
            document.body.appendChild(statusElement);
        }

        const status = this.isConnected ?
            '<span class="badge bg-success"><i class="fas fa-wifi"></i> Conectado</span>' :
            '<span class="badge bg-warning"><i class="fas fa-sync-alt"></i> Polling</span>';

        const time = this.lastUpdate ?
            `Actualizado: ${new Date(this.lastUpdate).toLocaleTimeString('es-ES', {hour: '2-digit', minute:'2-digit'})}` :
            'Esperando datos...';

        statusElement.innerHTML = `
            <div class="d-flex align-items-center gap-2">
                ${status}
                <span class="text-muted">${time}</span>
                <button class="btn btn-sm btn-outline-secondary" onclick="realtimeSystem.refreshAllCharts()">
                    <i class="fas fa-sync-alt"></i>
                </button>
            </div>
        `;
    }

    /**
     * Actualizar hora de última actualización
     */
    updateLastUpdateTime() {
        this.lastUpdate = new Date();
        this.showConnectionStatus();
    }

    /**
     * Mostrar estadísticas de actualización
     */
    showUpdateStats() {
        console.log(`📊 Estadísticas: ${this.stats.updates} actualizaciones, ${this.stats.dataChanges} cambios de datos`);
    }

    /**
     * Mostrar notificación
     */
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.className = `toast align-items-center text-bg-${type} border-0`;
        notification.setAttribute('role', 'alert');
        notification.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    <i class="fas fa-${type === 'success' ? 'check-circle' : 'info-circle'} me-2"></i>
                    ${message}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
            </div>
        `;

        const container = document.querySelector('.toast-container');
        if (!container) {
            const newContainer = document.createElement('div');
            newContainer.className = 'toast-container position-fixed top-0 end-0 p-3';
            newContainer.style.zIndex = '9999';
            document.body.appendChild(newContainer);
            container = newContainer;
        }

        container.appendChild(notification);

        const bsToast = new bootstrap.Toast(notification, { delay: 3000 });
        bsToast.show();

        // Remover después de mostrar
        notification.addEventListener('hidden.bs.toast', () => {
            notification.remove();
        });
    }

    /**
     * Configurar actualización manual
     */
    setupManualRefresh() {
        // Botón de actualización manual
        const refreshBtn = document.getElementById('manualRefreshBtn');
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.refreshAllCharts();
                this.showNotification('Actualización manual realizada', 'info');
            });
        }

        // Atajo de teclado: Ctrl+R para actualizar
        document.addEventListener('keydown', (event) => {
            if (event.ctrlKey && event.key === 'r') {
                event.preventDefault();
                this.refreshAllCharts();
                this.showNotification('Actualizado con Ctrl+R', 'info');
            }
        });
    }

    /**
     * Verificar si WebSocket está soportado
     */
    isWebSocketSupported() {
        return 'WebSocket' in window || 'MozWebSocket' in window;
    }
}

// Instancia global
window.realtimeSystem = new DashboardRealtime({
    updateInterval: 30000, // 30 segundos
    checkNewDataInterval: 10000, // 10 segundos
    enableWebSocket: true
});

// Inicializar cuando el DOM esté listo
document.addEventListener('DOMContentLoaded', () => {
    window.realtimeSystem.init();
});