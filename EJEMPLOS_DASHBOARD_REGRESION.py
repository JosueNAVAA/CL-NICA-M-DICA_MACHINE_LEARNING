"""
EJEMPLOS DE USO - Dashboard de Regresión de Duración
======================================================

Este archivo muestra ejemplos prácticos de cómo usar el dashboard
y los endpoints disponibles.
"""

# ============================================================
# 1. ACCEDER AL DASHBOARD
# ============================================================
"""
URL: http://localhost:5000/agenda/dashboard-duracion

Se abrirá una interfaz con:
- 4 KPIs en tarjetas
- Tabla de estimaciones por tipo
- Gráficos interactivos
- Formulario predictor
- Optimizador de agenda
"""

# ============================================================
# 2. USAR EL PREDICTOR (JAVASCRIPT)
# ============================================================
"""
Ejemplo: Predecir duración para cardiología
"""

ejemplo_prediccion_1 = {
    "especialidad": "Cardiología",
    "tipo_consulta": "diagnostico",
    "edad": 58,
    "complejidad": 3  # Alta complejidad
}

"""
Respuesta esperada:
{
    "duracion_minutos": 50,
    "rango_minutos": [40, 60],
    "confianza": 0.89,
    "recomendaciones": [
        "📍 Consulta extensa - Agendar al inicio del día",
        "🕐 Considerar buffer de 15 minutos después",
        "⚠️ Alta complejidad - Disposición de recursos",
        "📋 Documentación detallada requerida"
    ]
}
"""

# ============================================================
# 3. USAR EL PREDICTOR - PYTHON (Backend)
# ============================================================
"""
Desde Python (Flask shell o scripts):
"""

from app.services.duracion_service import DuracionService

# Instanciar servicio
duracion_service = DuracionService()

# Ejemplo 1: Control rutinario en pediatría
prediccion_1 = duracion_service.predecir_duracion({
    'especialidad': 'Pediatría',
    'tipo_consulta': 'control',
    'edad_paciente': 8,
    'complejidad': 1
})

print(f"Control pediátrico: {prediccion_1['duracion_minutos']} minutos")
print(f"Rango: {prediccion_1['rango_minutos']}")
print(f"Confianza: {prediccion_1['confianza']* 100}%")
# Output:
# Control pediátrico: 23 minutos
# Rango: (18, 28)
# Confianza: 95.0%

# Ejemplo 2: Procedimiento complejo
prediccion_2 = duracion_service.predecir_duracion({
    'especialidad': 'Cirugía',
    'tipo_consulta': 'procedimiento',
    'edad_paciente': 45,
    'complejidad': 3
})

print(f"Procedimiento: {prediccion_2['duracion_minutos']} minutos")
# Output: Procedimiento: 75 minutos (40 × 1.5 factor cirugía × 1.25 complejidad)

# ============================================================
# 4. OPTIMIZAR AGENDA
# ============================================================
"""
Optimizar automáticamente las citas de un médico
"""

from datetime import date

# Optimizar agenda del Dr. García para hoy
resultado = duracion_service.optimizar_agenda(
    medico_id=1,
    fecha=date.today()
)

print(f"Citas optimizadas: {len(resultado['citas'])}")
for cita in resultado['citas']:
    print(f"""
    Paciente: {cita['paciente']}
    Hora original: {cita['hora_original']}
    Hora optimizada: {cita['hora_optimizada']}
    Duración: {cita['duracion_minutos']} minutos
    Cambio: {cita['cambio']:.0f} minutos
    """)

# ============================================================
# 5. REENTRENAR MODELO
# ============================================================
"""
Actualizar el modelo con datos más recientes
"""

resultado = duracion_service.reentrenar_modelo()

if resultado['success']:
    print(f"Modelo reentrenado!")
    print(f"MAE: {resultado['mae']:.2f} minutos")
    print(f"R²: {resultado['r2']:.3f}")
    print(f"Registros usados: {resultado['registros_usados']}")
else:
    print(f"Error: {resultado['error']}")

# ============================================================
# 6. OBTENER ESTADÍSTICAS
# ============================================================
"""
Obtener análisis completo del modelo y datos
"""

stats = duracion_service.obtener_estadisticas()

print(f"Total de citas: {stats['total_citas']}")
print(f"Duración promedio: {stats['duracion_promedio']} minutos")
print(f"Rango: {stats['duracion_min']}-{stats['duracion_max']} minutos")
print(f"MAE del modelo: {stats['mae']:.2f}")
print(f"R² del modelo: {stats['r2']:.3f}")

print("\nEstadísticas por especialidad:")
for esp in stats['especialidades']:
    print(f"  {esp['especialidad']}: {esp['duracion_promedio']} min (n={esp['cantidad']})")

# ============================================================
# 7. ENDPOINTS REST (CURL EXAMPLES)
# ============================================================
"""
Usar los endpoints directamente con curl o Postman
"""

# 7.1 Predecir duración (POST)
# curl -X POST http://localhost:5000/agenda/predecir-duracion \
#   -H "Content-Type: application/json" \
#   -d '{
#     "especialidad": "Cardiología",
#     "tipo_consulta": "diagnostico",
#     "edad": 58,
#     "complejidad": 2
#   }'

# 7.2 Optimizar agenda (GET)
# curl "http://localhost:5000/agenda/optimizar-ajax?medico_id=1&fecha=2025-01-15"

# 7.3 Reentrenar modelo (POST)
# curl -X POST http://localhost:5000/agenda/reentrenar-modelo

# ============================================================
# 8. CASOS DE USO REALES
# ============================================================

"""
CASO 1: Secretaria reservando cita urgente
========================================
- Abre dashboard en navegador
- Selecciona "Cardiología" y "Emergencia"
- Obtiene: 50 minutos
- Sabe que necesita un slot de 1 hora
- Encuentra hueco a las 14:00
"""

prediccion_urgencia = duracion_service.predecir_duracion({
    'especialidad': 'Cardiología',
    'tipo_consulta': 'emergencia',
    'edad_paciente': 65,
    'complejidad': 3
})
print(f"Emergencia cardiaca: {prediccion_urgencia['duracion_minutos']} minutos")
# → 50-60 minutos

"""
CASO 2: Doctor queriendo optimizar su día
==========================================
- Tiene 8 citas programadas a horas dispersas
- Pide "Optimizar Agenda"
- Sistema reorganiza manteniendo disponibilidad de pacientes
- Mejora eficiencia sin esperas innecesarias
"""

optimizacion = duracion_service.optimizar_agenda(medico_id=2, fecha=date.today())
print(f"Citas reorganizadas: {len(optimizacion['citas'])}")
for cita in optimizacion['citas']:
    cambio_min = cita['cambio']
    if cambio_min > 0:
        print(f"  {cita['paciente']}: Adelantada {cambio_min:.0f} minutos")
    elif cambio_min < 0:
        print(f"  {cita['paciente']}: Atrasada {abs(cambio_min):.0f} minutos")

"""
CASO 3: Analista BI monitoreando calidad
==========================================
- Revisa diariamente KPIs
- Si MAE > 12 minutos: inicia reentrenamiento
- Compara R² histórico vs actual
- Detecta si modelo está degradándose
"""

stats = duracion_service.obtener_estadisticas()
if stats['mae'] > 12:
    print("⚠️ MAE alto - Iniciando reentrenamiento...")
    duracion_service.reentrenar_modelo()
else:
    print(f"✅ Modelo en buen estado (MAE: {stats['mae']:.2f})")

"""
CASO 4: Planificar recursos
============================
- Admins planifican disponibilidad de médicos
- Usan datos de duración promedio por tipo
- Crean turnos más eficientes
- Reducen tiempo muerto
"""

# Saber duración promedio para cada especialidad
stats = duracion_service.obtener_estadisticas()
for esp in stats['especialidades']:
    horas_necesarias = (esp['duracion_promedio'] * esp['cantidad']) / 60
    print(f"{esp['especialidad']}: {horas_necesarias:.1f} horas/día")

# ============================================================
# 9. INTEGRACIÓN CON OTROS MÓDULOS
# ============================================================

"""
Integración con ClassifierNoShow
==================================
"""

from app.models.classifier_noshow import ClassifierNoShow

# Predecir duración Y riesgo de no-show juntos
duracion = duracion_service.predecir_duracion({
    'especialidad': 'Pediatría',
    'tipo_consulta': 'control',
    'edad_paciente': 5,
    'complejidad': 1
})

classifier = ClassifierNoShow()
# prediccion_noshow = classifier.predecir(datos_cita)

# Resultado combinado:
# Si riesgo alto de no-show + consulta larga → Confirmar con familia

"""
Integración con TriajeService (futuro)
=======================================
"""

# Después de triaje, recalibrar duración
# Triaje da severidad → Ajusta duración predicha
# Ej: Triaje dice "Rojo urgencia" → +30 minutos

# ============================================================
# 10. BENCHMARKS DE PERFORMANCE
# ============================================================

"""
Métricas esperadas:
- Tiempo predicción: < 100ms
- Optimización agenda (8 citas): < 200ms
- Reentrenamiento (1000 citas): 5-10 segundos
- Dashboard carga: < 2 segundos

En producción con PostgreSQL:
- Queries: < 50ms
- Caché Redis: < 10ms
"""

# ============================================================
# 11. MONITOREO Y ALERTAS
# ============================================================

"""
Monitoreo recomendado:
"""

# Diario
def chequeo_diario():
    stats = duracion_service.obtener_estadisticas()
    
    if stats['mae'] > 10:
        # ALERTA: Modelo degradado
        pass
    
    if stats['total_citas'] < 50:
        # ALERTA: Datos insuficientes
        pass
    
    # Registrar en log
    print(f"Daily check - MAE: {stats['mae']}, Citas: {stats['total_citas']}")

# Semanal
def chequeo_semanal():
    duracion_service.reentrenar_modelo()  # Actualizar con nuevos datos
    stats = duracion_service.obtener_estadisticas()
    # Comparar vs semana anterior
    pass

# Mensual
def chequeo_mensual():
    # Análisis de tendencias
    # Ajuste de factores de especialidad
    # Revisión de thresholds
    pass
