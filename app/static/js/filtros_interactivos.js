/**
 * Sistema de Filtros Interactivos para Dashboards
 * Proporciona utilidades para filtración dinámica de datos
 */

class FiltrosInteractivos {
    constructor(config = {}) {
        this.endpoint = config.endpoint;
        this.selectores = config.selectores || [];
        this.tabla = config.tabla;
        this.kpis = config.kpis || {};
        this.autoaplicar = config.autoaplicar !== false;
        this.intervaloActualizacion = config.intervalo || 30000;
        this.intervaloId = null;
        this.inicializar();
    }

    inicializar() {
        // Agregar listeners a selectores
        this.selectores.forEach(selector => {
            const elemento = document.querySelector(selector);
            if (elemento) {
                if (this.autoaplicar) {
                    elemento.addEventListener('change', () => this.aplicarFiltros());
                }
            }
        });

        // Iniciar actualización automática
        this.iniciarActualizacion();
    }

    // Obtener valores de filtros
    obtenerFiltros() {
        const filtros = {};
        
        const rango = document.getElementById('rango');
        if (rango) filtros.rango = rango.value;
        
        const especialidad = document.getElementById('especialidad');
        if (especialidad) filtros.especialidad = especialidad.value;
        
        const ordenar = document.getElementById('ordenar');
        if (ordenar) filtros.ordenar = ordenar.value;

        // Filtros adicionales personalizados
        Object.entries(this.selectores).forEach(([key, selector]) => {
            const elemento = document.querySelector(selector);
            if (elemento) {
                filtros[key] = elemento.value;
            }
        });

        return filtros;
    }

    // Construir URL con parámetros
    construirURL(filtros) {
        const params = new URLSearchParams(filtros);
        return `${this.endpoint}?${params.toString()}`;
    }

    // Aplicar filtros
    async aplicarFiltros() {
        try {
            const filtros = this.obtenerFiltros();
            const url = this.construirURL(filtros);

            const response = await fetch(url);
            const datos = await response.json();

            if (datos.success) {
                this.actualizarUI(datos);
                NotificacionFlotante.exito('Datos actualizados', 2000);
            } else {
                NotificacionFlotante.error('Error al aplicar filtros');
            }
        } catch (error) {
            console.error('Error:', error);
            NotificacionFlotante.error('Error en la solicitud');
        }
    }

    // Actualizar UI con nuevos datos
    actualizarUI(datos) {
        // Actualizar tabla si existe
        if (this.tabla && datos.medicos) {
            this.actualizarTabla(datos.medicos);
        }

        // Actualizar KPIs
        Object.entries(this.kpis).forEach(([clave, selector]) => {
            const elemento = document.querySelector(selector);
            if (elemento && datos[clave] !== undefined) {
                elemento.textContent = datos[clave];
                this.animarElemento(elemento);
            }
        });
    }

    // Actualizar tabla
    actualizarTabla(medicos) {
        const tbody = document.querySelector(this.tabla);
        if (!tbody) return;

        tbody.innerHTML = '';

        if (!medicos || medicos.length === 0) {
            tbody.innerHTML = '<tr><td colspan="6" class="text-center py-4">No hay datos disponibles.</td></tr>';
            return;
        }

        medicos.forEach((fila, index) => {
            const tr = document.createElement('tr');
            tr.style.animation = `slideIn 0.3s ease ${index * 50}ms`;
            
            // Renderizar fila (personalizar según necesidad)
            tr.innerHTML = this.renderFila(fila, index);
            tbody.appendChild(tr);
        });
    }

    // Renderizar fila de tabla (personalizar en subclases)
    renderFila(fila, index) {
        return `
            <td class="ps-4 text-muted">#${index + 1}</td>
            <td>${JSON.stringify(fila)}</td>
        `;
    }

    // Animar elemento
    animarElemento(elemento) {
        elemento.style.opacity = '0.5';
        setTimeout(() => {
            elemento.style.opacity = '1';
            elemento.style.transition = 'opacity 0.3s ease';
        }, 100);
    }

    // Iniciar actualización automática
    iniciarActualizacion() {
        if (this.intervaloId) clearInterval(this.intervaloId);

        this.intervaloId = setInterval(() => {
            this.aplicarFiltros();
        }, this.intervaloActualizacion);
    }

    // Detener actualización
    detenerActualizacion() {
        if (this.intervaloId) {
            clearInterval(this.intervaloId);
            this.intervaloId = null;
        }
    }

    // Destruir instancia
    destruir() {
        this.detenerActualizacion();
    }
}

// Clase especializada para eficiencia médica
class FiltrosEficienciaMedica extends FiltrosInteractivos {
    constructor(config = {}) {
        config.endpoint = config.endpoint || '/reportes/api/eficiencia-medica';
        config.selectores = config.selectores || ['#rango', '#especialidad', '#ordenar'];
        config.tabla = config.tabla || '#tablaMedicos';
        config.kpis = config.kpis || {
            'promedio_eficiencia': '#promedioEficiencia'
        };
        super(config);
    }

    renderFila(medico, index) {
        const iniciales = medico.nombre.split(' ').map(p => p[0]).join('');
        const color = medico.eficiencia >= 90 ? 'success' : medico.eficiencia >= 70 ? 'primary' : 'danger';
        
        return `
            <td class="ps-4 text-muted">#${index + 1}</td>
            <td>
                <div class="d-flex align-items-center">
                    <div class="avatar-initals me-3">${iniciales}</div>
                    <div class="fw-bold">${medico.nombre}</div>
                </div>
            </td>
            <td><span class="badge rounded-pill bg-light text-primary border px-3 small">${medico.especialidad}</span></td>
            <td class="text-center"><strong>${medico.total_citas}</strong></td>
            <td>
                <div class="d-flex align-items-center gap-2">
                    <div class="efficiency-progress">
                        <div class="progress-bar bg-${color}" style="width:${medico.eficiencia}%"></div>
                    </div>
                    <span class="small fw-bold">${medico.eficiencia}%</span>
                </div>
            </td>
            <td class="text-end pe-4">
                <button class="btn btn-light btn-sm border" onclick="verDetalleMedico('${medico.nombre}', ${medico.eficiencia}, ${medico.no_show_rate})">
                    <i class="bi bi-eye"></i>
                </button>
            </td>
        `;
    }
}

// Exportar para uso global
window.FiltrosInteractivos = FiltrosInteractivos;
window.FiltrosEficienciaMedica = FiltrosEficienciaMedica;
