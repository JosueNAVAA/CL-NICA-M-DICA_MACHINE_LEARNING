/**
 * Sistema de Actualización en Tiempo Real para Dashboards
 * Proporciona funciones para sincronizar datos automáticamente
 */

class DashboardRealtime {
    constructor(config = {}) {
        this.intervalo = config.intervalo || 30000; // 30 segundos por defecto
        this.callbacks = {};
        this.intervaloId = null;
        this.activo = false;
    }

    // Registrar callback para actualización de datos
    on(evento, callback) {
        if (!this.callbacks[evento]) {
            this.callbacks[evento] = [];
        }
        this.callbacks[evento].push(callback);
        return this;
    }

    // Disparar evento personalizado
    emit(evento, datos) {
        if (this.callbacks[evento]) {
            this.callbacks[evento].forEach(callback => callback(datos));
        }
        return this;
    }

    // Obtener datos de un endpoint API
    async obtenerDatos(endpoint) {
        try {
            const response = await fetch(endpoint);
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            return await response.json();
        } catch (error) {
            console.error(`Error fetching ${endpoint}:`, error);
            this.emit('error', { error: error.message, endpoint });
            return null;
        }
    }

    // Actualizar elemento del DOM con nuevo valor
    actualizarElemento(selector, valor, animacion = true) {
        const elemento = document.querySelector(selector);
        if (!elemento) return false;

        if (animacion) {
            elemento.style.opacity = '0.5';
            setTimeout(() => {
                elemento.textContent = valor;
                elemento.style.opacity = '1';
            }, 150);
        } else {
            elemento.textContent = valor;
        }
        return true;
    }

    // Actualizar múltiples elementos
    actualizarElementos(mapeo, animacion = true) {
        Object.entries(mapeo).forEach(([selector, valor]) => {
            this.actualizarElemento(selector, valor, animacion);
        });
    }

    // Iniciar actualización automática
    iniciar(funcionActualizacion) {
        if (this.activo) return;

        this.activo = true;
        funcionActualizacion(); // Ejecutar inmediatamente
        
        this.intervaloId = setInterval(() => {
            if (this.activo) {
                funcionActualizacion();
            }
        }, this.intervalo);

        this.emit('started', { intervalo: this.intervalo });
    }

    // Detener actualización automática
    detener() {
        if (this.intervaloId) {
            clearInterval(this.intervaloId);
            this.intervaloId = null;
        }
        this.activo = false;
        this.emit('stopped', {});
    }

    // Obtener estado
    estaActivo() {
        return this.activo;
    }

    // Cambiar intervalo
    cambiarIntervalo(nuevoIntervalo) {
        this.intervalo = nuevoIntervalo;
        if (this.activo) {
            this.detener();
            // No reinicia automáticamente, el usuario debe hacerlo
        }
    }
}

// Gestión de actualizaciones en tiempo real para tablas
class TablaRealtime {
    constructor(selector, config = {}) {
        this.tabla = document.querySelector(selector);
        this.selector = selector;
        this.config = config;
        this.datos = [];
    }

    // Actualizar tabla con nuevos datos
    actualizarDatos(datosArray) {
        if (!this.tabla || !datosArray) return;

        const tbody = this.tabla.querySelector('tbody');
        if (!tbody) return;

        // Comparar y solo actualizar si hay cambios
        const datosString = JSON.stringify(datosArray);
        const datosActualString = JSON.stringify(this.datos);

        if (datosString === datosActualString) return; // Sin cambios

        this.datos = datosArray;

        // Limpiar tabla
        tbody.innerHTML = '';

        // Insertar nuevas filas con animación
        datosArray.forEach((fila, index) => {
            const tr = document.createElement('tr');
            tr.style.animation = `slideIn 0.3s ease ${index * 50}ms`;

            if (this.config.renderFila) {
                tr.innerHTML = this.config.renderFila(fila);
            } else {
                tr.innerHTML = Object.values(fila).map(v => `<td>${v}</td>`).join('');
            }

            tbody.appendChild(tr);
        });

        this.emit('actualizado', { filas: datosArray.length });
    }

    // Agregar fila a la tabla
    agregarFila(datos) {
        const tbody = this.tabla.querySelector('tbody');
        if (!tbody) return;

        const tr = document.createElement('tr');
        if (this.config.renderFila) {
            tr.innerHTML = this.config.renderFila(datos);
        } else {
            tr.innerHTML = Object.values(datos).map(v => `<td>${v}</td>`).join('');
        }

        tbody.insertBefore(tr, tbody.firstChild);

        // Limitar filas si es necesario
        if (this.config.maxFilas && tbody.children.length > this.config.maxFilas) {
            tbody.removeChild(tbody.lastChild);
        }
    }

    emit(evento, datos) {
        // Dispatch custom event
        const event = new CustomEvent(evento, { detail: datos });
        this.tabla.dispatchEvent(event);
    }
}

// Sistema de notificaciones flotantes
class NotificacionFlotante {
    static mostrar(mensaje, tipo = 'info', duracion = 3000) {
        const div = document.createElement('div');
        div.className = `alert alert-${tipo} alert-dismissible fade show`;
        div.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 9999;
            min-width: 300px;
            animation: slideIn 0.3s ease;
        `;

        div.innerHTML = `
            ${mensaje}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;

        document.body.appendChild(div);

        if (duracion > 0) {
            setTimeout(() => {
                div.remove();
            }, duracion);
        }

        return div;
    }

    static exito(mensaje, duracion = 3000) {
        return this.mostrar(`<i class="bi bi-check-circle"></i> ${mensaje}`, 'success', duracion);
    }

    static error(mensaje, duracion = 5000) {
        return this.mostrar(`<i class="bi bi-exclamation-circle"></i> ${mensaje}`, 'danger', duracion);
    }

    static advertencia(mensaje, duracion = 4000) {
        return this.mostrar(`<i class="bi bi-exclamation-triangle"></i> ${mensaje}`, 'warning', duracion);
    }

    static info(mensaje, duracion = 3000) {
        return this.mostrar(`<i class="bi bi-info-circle"></i> ${mensaje}`, 'info', duracion);
    }
}

// Agregar animación CSS
if (!document.querySelector('#realtime-animations')) {
    const style = document.createElement('style');
    style.id = 'realtime-animations';
    style.textContent = `
        @keyframes slideIn {
            from {
                transform: translateX(400px);
                opacity: 0;
            }
            to {
                transform: translateX(0);
                opacity: 1;
            }
        }

        @keyframes pulse {
            0%, 100% {
                opacity: 1;
            }
            50% {
                opacity: 0.5;
            }
        }

        .pulse {
            animation: pulse 1s ease-in-out;
        }
    `;
    document.head.appendChild(style);
}

// Exportar para uso global
window.DashboardRealtime = DashboardRealtime;
window.TablaRealtime = TablaRealtime;
window.NotificacionFlotante = NotificacionFlotante;
