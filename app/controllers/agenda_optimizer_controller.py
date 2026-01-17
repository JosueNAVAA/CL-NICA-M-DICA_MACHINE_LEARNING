from flask import Blueprint, render_template, jsonify, request, flash, redirect, url_for, current_app
from flask_login import login_required
from app.models.cita import Cita
from app.models.paciente import Paciente
from app.models.medico import Medico
from app.extensions import db
from datetime import datetime, timedelta, date, time
from app.models.regressor_duracion import RegressorDuracion
from app.models.classifier_noshow import ClassifierNoShow
from app.models.dataset_manager import DatasetManager
from app.services.duracion_service import DuracionService
from app.services.noshow_service import NoShowService
import pandas as pd
import numpy as np
from sqlalchemy import and_

agenda_optimizer_bp = Blueprint('agenda', __name__)


@agenda_optimizer_bp.route('/')
def optimizar_agenda():
    """Vista principal para optimización de agenda"""
    medico_id = request.args.get('medico_id', '')
    fecha = request.args.get('fecha', date.today().strftime('%Y-%m-%d'))

    medicos = Medico.query.filter_by(activo=True).all()

    if medico_id and fecha:
        medico = Medico.query.get_or_404(medico_id)
        fecha_dt = datetime.strptime(fecha, '%Y-%m-%d')

        # Obtener citas programadas para ese día
        citas = Cita.query.filter(
            Cita.medico_id == medico_id,
            db.func.date(Cita.fecha_hora) == fecha_dt.date(),
            Cita.estado.in_(['programada', 'confirmada'])
        ).order_by(Cita.fecha_hora).all()

        # Generar agenda optimizada
        agenda_optimizada = generar_agenda_optimizada(citas, medico)

        return render_template('optimizacion_agenda.html',
                               medicos=medicos,
                               medico_seleccionado=medico,
                               fecha=fecha,
                               citas=citas,
                               agenda_optimizada=agenda_optimizada)

    return render_template('optimizacion_agenda.html',
                           medicos=medicos,
                           medico_seleccionado=None,
                           fecha=fecha)


@agenda_optimizer_bp.route('/predecir-duracion', methods=['POST'])
@login_required
def predecir_duracion():
    """Predice la duración de una consulta"""
    data = request.json

    try:
        # Cargar modelo de regresión
        regressor = RegressorDuracion()

        # Preparar datos para predicción
        datos_consulta = {
            'especialidad': data.get('especialidad'),
            'motivo': data.get('motivo'),
            'edad_paciente': data.get('edad'),
            'historial_complejidad': data.get('historial_complejidad', 1)
        }

        # Convertir a DataFrame (esto es un ejemplo, ajustar según características reales)
        df = pd.DataFrame([datos_consulta])

        # Aquí deberías preprocesar los datos como en el entrenamiento
        # Por ahora, usamos una predicción simple
        if data.get('motivo', '').lower() in ['control', 'rutina', 'seguimiento']:
            duracion_predicha = 20
        elif data.get('motivo', '').lower() in ['dolor', 'síntomas', 'consulta']:
            duracion_predicha = 30
        elif data.get('motivo', '').lower() in ['emergencia', 'urgente', 'dolor intenso']:
            duracion_predicha = 45
        else:
            duracion_predicha = 25

        return jsonify({
            'duracion_predicha': duracion_predicha,
            'unidad': 'minutos',
            'mensaje': f'Duración estimada: {duracion_predicha} minutos'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/guardar-duracion/<int:cita_id>', methods=['POST'])
@login_required
def guardar_duracion(cita_id):
    """Guarda la duración predicha en la cita"""
    try:
        data = request.json
        cita = Cita.query.get_or_404(cita_id)
        
        # Actualizar duración estimada
        if 'duracion_estimada' in data:
            cita.duracion_estimada = data['duracion_estimada']
        
        # Actualizar motivo si se proporciona
        if 'motivo' in data:
            cita.motivo = data['motivo']
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'mensaje': 'Cita actualizada correctamente',
            'cita_id': cita_id
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/guardar-prediccion/<int:cita_id>', methods=['POST'])
@login_required
def guardar_prediccion(cita_id):
    """Guarda la predicción de no-show en la cita"""
    try:
        data = request.json
        cita = Cita.query.get_or_404(cita_id)
        
        # Guardar datos de predicción como JSON si es necesario
        # Por ahora solo marcar si está en riesgo
        if 'riesgo' in data:
            if 'Alto' in data['riesgo']:
                cita.estado = 'confirmada'  # Marcar para seguimiento
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'mensaje': 'Predicción guardada correctamente',
            'cita_id': cita_id
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500
def prediccion_noshow():
    """Predice probabilidad de no-show para una cita"""
    data = request.json

    try:
        # Cargar modelo de clasificación
        classifier = ClassifierNoShow()

        # Preparar datos para predicción
        datos_cita = {
            'temperatura': data.get('temperatura', 25.0),
            'condiciones_climaticas': data.get('condiciones_climaticas', 'soleado'),
            'dia_semana': data.get('dia_semana', 'Lunes'),
            'historial_no_show': data.get('historial_no_show', 0),
            'hora_dia': data.get('hora_dia', 10),
            'dia_mes': data.get('dia_mes', 15),
            'mes': data.get('mes', 6)
        }

        # Convertir a DataFrame
        df = pd.DataFrame([datos_cita])

        # Códificadores de ejemplo (en producción cargar los reales)
        from sklearn.preprocessing import LabelEncoder

        # Codificar variables categóricas
        condiciones_map = {'soleado': 0, 'lluvioso': 1, 'nublado': 2, 'ventoso': 3, 'tormentoso': 4}
        dias_map = {'Lunes': 0, 'Martes': 1, 'Miércoles': 2, 'Jueves': 3, 'Viernes': 4, 'Sábado': 5, 'Domingo': 6}

        if 'condiciones_climaticas' in df.columns:
            df['condiciones_climaticas'] = df['condiciones_climaticas'].map(condiciones_map)
        if 'dia_semana' in df.columns:
            df['dia_semana'] = df['dia_semana'].map(dias_map)

        # Predicción simple (en producción usar el modelo real)
        probabilidad_no_show = 0.3  # 30% por defecto

        # Factores que aumentan probabilidad
        if data.get('condiciones_climaticas') == 'lluvioso':
            probabilidad_no_show += 0.2
        if data.get('historial_no_show', 0) > 0:
            probabilidad_no_show += data.get('historial_no_show', 0) * 0.1
        if data.get('dia_semana') in ['Sábado', 'Domingo']:
            probabilidad_no_show += 0.1

        # Limitar entre 0 y 1
        probabilidad_no_show = min(max(probabilidad_no_show, 0), 1)

        return jsonify({
            'probabilidad_no_show': round(probabilidad_no_show * 100, 1),
            'riesgo': 'alto' if probabilidad_no_show > 0.7 else
            'medio' if probabilidad_no_show > 0.4 else 'bajo',
            'recomendacion': generar_recomendacion_noshow(probabilidad_no_show)
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/reprogramar-citas', methods=['POST'])
def reprogramar_citas():
    """Reprograma citas automáticamente basado en optimización"""
    data = request.json
    medico_id = data.get('medico_id')
    fecha = data.get('fecha')

    try:
        medico = Medico.query.get_or_404(medico_id)
        fecha_dt = datetime.strptime(fecha, '%Y-%m-%d')

        # Obtener citas del día
        citas = Cita.query.filter(
            Cita.medico_id == medico_id,
            db.func.date(Cita.fecha_hora) == fecha_dt.date(),
            Cita.estado.in_(['programada', 'confirmada'])
        ).order_by(Cita.fecha_hora).all()

        if not citas:
            return jsonify({'error': 'No hay citas para reprogramar'}), 400

        # Optimizar agenda
        agenda_optimizada = optimizar_horarios(citas, medico)

        # Aplicar cambios a la base de datos
        cambios_aplicados = []
        for cita_opt in agenda_optimizada:
            cita = Cita.query.get(cita_opt['id'])
            if cita:
                # Actualizar solo si hay cambios significativos
                nueva_hora = cita_opt['hora_optimizada']
                if nueva_hora != cita.fecha_hora:
                    cita.fecha_hora = nueva_hora
                    cambios_aplicados.append({
                        'id': cita.id,
                        'paciente': f'{cita.paciente.nombre} {cita.paciente.apellido}',
                        'hora_anterior': cita_opt['hora_original'].strftime('%H:%M'),
                        'hora_nueva': nueva_hora.strftime('%H:%M')
                    })

        db.session.commit()

        return jsonify({
            'success': True,
            'mensaje': f'Se reprogramaron {len(cambios_aplicados)} citas',
            'cambios': cambios_aplicados
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/api/duracion-stats')
@login_required
def api_duracion_stats():
    """API para obtener estadísticas de duración en tiempo real"""
    try:
        service = DuracionService()
        stats = service.obtener_estadisticas()
        return jsonify({
            'success': True,
            'mae': round(stats.get('mae', 0), 2),
            'r2': round(stats.get('r2', 0), 4),
            'total_consultas': stats.get('total_citas', 0),
            'duracion_promedio': round(stats.get('duracion_promedio', 0), 1),
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/api/noshow-stats')
@login_required
def api_noshow_stats():
    """API para obtener estadísticas de no-show en tiempo real"""
    try:
        service = NoShowService()
        stats = service.obtener_estadisticas_noshow()
        citas_alto_riesgo_raw = service.obtener_citas_alto_riesgo(limit=10)
        
        # Procesar citas de alto riesgo
        citas_alto_riesgo = []
        for cita_id, prediccion in citas_alto_riesgo_raw:
            cita = Cita.query.get(cita_id)
            if cita:
                citas_alto_riesgo.append({
                    'id': cita_id,
                    'paciente': f"{cita.paciente.nombre} {cita.paciente.apellido}" if cita.paciente else 'N/A',
                    'especialidad': cita.medico.especialidad if cita.medico else 'N/A',
                    'fecha_hora': cita.fecha_hora.strftime('%d/%m/%Y %H:%M') if cita.fecha_hora else 'N/A',
                    'probabilidad': round(prediccion.get('probabilidad_noshow', 0) * 100, 2),
                    'riesgo': prediccion.get('riesgo', 'Desconocido')
                })
        
        # Extraer tasas de las estadísticas
        tasa_noshow_str = stats.get('tasa_noshow', '0%').replace('%', '')
        tasa_asistencia_str = stats.get('tasa_asistencia', '100%').replace('%', '')
        
        try:
            tasa_noshow = float(tasa_noshow_str)
            tasa_asistencia = float(tasa_asistencia_str)
        except:
            tasa_noshow = 0
            tasa_asistencia = 100
        
        # Calcular estadísticas generales
        total_citas = stats.get('total', 0)
        noshow_count = stats.get('noshow_citas', 0)
        
        return jsonify({
            'success': True,
            'total_citas': total_citas,
            'tasa_noshow': round(tasa_noshow, 1),
            'tasa_asistencia': round(tasa_asistencia, 1),
            'noshow_count': noshow_count,
            'alto_riesgo_count': len(citas_alto_riesgo),
            'citas_alto_riesgo': citas_alto_riesgo,
            'por_especialidad': stats.get('por_especialidad', []),
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/api/citas-proximas')
@login_required
def api_citas_proximas():
    """API para obtener citas próximas en tiempo real"""
    try:
        # Citas en los próximos 7 días
        fecha_inicio = datetime.utcnow().date()
        fecha_fin = fecha_inicio + timedelta(days=7)
        
        citas = Cita.query.filter(
            Cita.fecha_hora >= datetime.combine(fecha_inicio, time.min),
            Cita.fecha_hora <= datetime.combine(fecha_fin, time.max),
            Cita.estado.in_(['programada', 'confirmada'])
        ).order_by(Cita.fecha_hora).limit(10).all()
        
        return jsonify({
            'success': True,
            'total': len(citas),
            'citas': [
                {
                    'id': c.id,
                    'paciente': f"{c.paciente.nombre} {c.paciente.apellido}",
                    'medico': f"{c.medico.nombre} {c.medico.apellido}",
                    'fecha': c.fecha_hora.strftime('%d/%m/%Y'),
                    'hora': c.fecha_hora.strftime('%H:%M'),
                    'motivo': c.motivo,
                    'estado': c.estado
                } for c in citas
            ],
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/api/medicos-ocupacion')
@login_required
def api_medicos_ocupacion():
    """API para obtener ocupación de médicos en tiempo real"""
    try:
        fecha_hoy = datetime.utcnow().date()
        medicos = Medico.query.filter_by(activo=True).all()
        
        resultado = []
        for medico in medicos:
            citas_hoy = Cita.query.filter(
                Cita.medico_id == medico.id,
                db.func.date(Cita.fecha_hora) == fecha_hoy,
                Cita.estado.in_(['programada', 'confirmada'])
            ).count()
            
            resultado.append({
                'id': medico.id,
                'nombre': f"{medico.nombre} {medico.apellido}",
                'especialidad': medico.especialidad,
                'citas_hoy': citas_hoy,
                'estado': 'Ocupado' if citas_hoy > 4 else 'Disponible'
            })
        
        return jsonify({
            'success': True,
            'medicos': resultado,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/slot-disponible/<int:medico_id>')
def buscar_slot_disponible(medico_id):
    """Busca el próximo slot disponible para un médico"""
    fecha_inicio = request.args.get('fecha', date.today().strftime('%Y-%m-%d'))
    duracion = request.args.get('duracion', 30, type=int)

    medico = Medico.query.get_or_404(medico_id)
    fecha_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d')

    # Buscar slots disponibles en los próximos 7 días
    slots_disponibles = []

    for dias in range(7):
        fecha_busqueda = fecha_dt + timedelta(days=dias)

        # Obtener citas de ese día
        citas_dia = Cita.query.filter(
            Cita.medico_id == medico_id,
            db.func.date(Cita.fecha_hora) == fecha_busqueda.date(),
            Cita.estado.in_(['programada', 'confirmada'])
        ).order_by(Cita.fecha_hora).all()

        # Horario del médico
        hora_inicio = datetime.combine(fecha_busqueda.date(), medico.horario_inicio)
        hora_fin = datetime.combine(fecha_busqueda.date(), medico.horario_fin)

        # Buscar huecos
        slots = encontrar_huecos(citas_dia, hora_inicio, hora_fin, duracion)

        for slot in slots:
            slots_disponibles.append({
                'fecha': fecha_busqueda.strftime('%Y-%m-%d'),
                'hora_inicio': slot['inicio'].strftime('%H:%M'),
                'hora_fin': slot['fin'].strftime('%H:%M'),
                'duracion': slot['duracion']
            })

        if len(slots_disponibles) >= 5:  # Máximo 5 resultados
            break

    return jsonify({'slots_disponibles': slots_disponibles})


def generar_agenda_optimizada(citas, medico):
    """Genera una agenda optimizada basada en predicciones"""
    agenda = []

    # Inicializar regresor y clasificador
    regressor = RegressorDuracion()
    classifier = ClassifierNoShow()

    for cita in citas:
        # Predecir duración real
        datos_duracion = {
            'especialidad': medico.especialidad,
            'motivo': cita.motivo,
            'edad_paciente': cita.paciente.edad(),
            'historial_complejidad': 1  # Esto debería calcularse de historial médico
        }

        # Predicción simple (reemplazar con modelo real)
        if 'control' in cita.motivo.lower() or 'rutina' in cita.motivo.lower():
            duracion_predicha = 20
        elif 'dolor' in cita.motivo.lower() or 'síntoma' in cita.motivo.lower():
            duracion_predicha = 35
        else:
            duracion_predicha = 25

        # Predecir no-show
        datos_noshow = {
            'temperatura': cita.temperatura or 25.0,
            'condiciones_climaticas': cita.condiciones_climaticas or 'soleado',
            'dia_semana': cita.dia_semana or 'Lunes',
            'historial_no_show': cita.historial_no_show or 0,
            'hora_dia': cita.fecha_hora.hour,
            'dia_mes': cita.fecha_hora.day,
            'mes': cita.fecha_hora.month
        }

        # Probabilidad simple (reemplazar con modelo real)
        probabilidad_no_show = 0.3
        if cita.condiciones_climaticas == 'lluvioso':
            probabilidad_no_show += 0.2
        if cita.historial_no_show > 0:
            probabilidad_no_show += cita.historial_no_show * 0.15

        agenda.append({
            'id': cita.id,
            'paciente': f'{cita.paciente.nombre} {cita.paciente.apellido}',
            'hora_original': cita.fecha_hora,
            'duracion_estimada': cita.duracion_estimada,
            'duracion_predicha': duracion_predicha,
            'motivo': cita.motivo,
            'probabilidad_no_show': round(probabilidad_no_show * 100, 1),
            'riesgo_noshow': 'alto' if probabilidad_no_show > 0.7 else
            'medio' if probabilidad_no_show > 0.4 else 'bajo',
            'recomendacion': generar_recomendacion_agenda(duracion_predicha, probabilidad_no_show)
        })

    return agenda


def optimizar_horarios(citas, medico):
    """Optimiza los horarios de las citas"""
    agenda_optimizada = []

    # Ordenar citas por urgencia y prioridad
    citas_ordenadas = sorted(citas, key=lambda x: (
        -calcular_prioridad(x),  # Prioridad más alta primero
        x.fecha_hora  # Luego por hora original
    ))

    hora_actual = datetime.combine(citas[0].fecha_hora.date(), medico.horario_inicio)

    for cita in citas_ordenadas:
        # Predecir duración
        if 'control' in cita.motivo.lower():
            duracion = 20
        elif 'dolor' in cita.motivo.lower():
            duracion = 35
        else:
            duracion = 25

        # Verificar si hay tiempo para buffer
        buffer = 5 if cita.historial_no_show > 0 else 0

        agenda_optimizada.append({
            'id': cita.id,
            'hora_original': cita.fecha_hora,
            'hora_optimizada': hora_actual,
            'duracion_optimizada': duracion,
            'buffer': buffer
        })

        hora_actual += timedelta(minutes=duracion + buffer)

    return agenda_optimizada


def encontrar_huecos(citas, hora_inicio, hora_fin, duracion_minima=15):
    """Encuentra huecos disponibles en la agenda"""
    huecos = []

    # Ordenar citas por hora
    citas_ordenadas = sorted(citas, key=lambda x: x.fecha_hora)

    hora_actual = hora_inicio

    for cita in citas_ordenadas:
        # Calcular tiempo entre hora actual y inicio de cita
        tiempo_disponible = (cita.fecha_hora - hora_actual).total_seconds() / 60

        if tiempo_disponible >= duracion_minima:
            huecos.append({
                'inicio': hora_actual,
                'fin': cita.fecha_hora,
                'duracion': tiempo_disponible
            })

        # Actualizar hora actual al final de la cita
        duracion_cita = cita.duracion_estimada or 30
        hora_actual = cita.fecha_hora + timedelta(minutes=duracion_cita)

    # Verificar hueco al final del día
    tiempo_final = (hora_fin - hora_actual).total_seconds() / 60
    if tiempo_final >= duracion_minima:
        huecos.append({
            'inicio': hora_actual,
            'fin': hora_fin,
            'duracion': tiempo_final
        })

    return huecos


def calcular_prioridad(cita):
    """Calcula la prioridad de una cita para reprogramación"""
    prioridad = 0

    # Prioridad alta para urgencias
    if 'urgente' in cita.motivo.lower() or 'dolor' in cita.motivo.lower():
        prioridad += 3

    # Prioridad por edad
    if cita.paciente.edad() > 60:
        prioridad += 2
    elif cita.paciente.edad() < 10:
        prioridad += 1

    # Penalización por historial de no-show
    if cita.historial_no_show > 0:
        prioridad -= cita.historial_no_show

    return prioridad


def generar_recomendacion_noshow(probabilidad):
    """Genera recomendación basada en probabilidad de no-show"""
    if probabilidad > 0.7:
        return "Alto riesgo de no-show. Considerar confirmación telefónica urgente."
    elif probabilidad > 0.4:
        return "Riesgo medio de no-show. Enviar recordatorio por SMS/email."
    else:
        return "Bajo riesgo de no-show. Recordatorio estándar es suficiente."


def generar_recomendacion_agenda(duracion, probabilidad_noshow):
    """Genera recomendación para agenda"""
    recomendaciones = []

    if duracion > 40:
        recomendaciones.append("Consulta extensa - programar al inicio del día")

    if probabilidad_noshow > 0.7:
        recomendaciones.append("Alto riesgo de no-show - agregar buffer de tiempo")
    elif probabilidad_noshow > 0.4:
        recomendaciones.append("Riesgo medio - enviar confirmación doble")

    if not recomendaciones:
        recomendaciones.append("Programación estándar")

    return "; ".join(recomendaciones)


@agenda_optimizer_bp.route('/dashboard-duracion')
@login_required
def dashboard_duracion():
    """Dashboard con análisis de regresión de duración"""
    duracion_service = DuracionService()
    
    # Obtener estadísticas
    stats = duracion_service.obtener_estadisticas()
    
    # Preparar KPIs con valores por defecto
    kpis = {
        'mae': stats.get('mae', 0),
        'r2': stats.get('r2', 0),
        'total_consultas': stats.get('total_citas', 0),
        'duracion_promedio': stats.get('duracion_promedio', 0)
    }
    
    # Estimaciones por tipo
    estimaciones = obtener_estimaciones_por_tipo(None)
    
    # Especialidades data
    especialidades_data = stats.get('especialidades', [])
    
    medicos = Medico.query.filter_by(activo=True).all()
    
    return render_template('regresion_duracion_dashboard.html',
                           kpis=kpis,
                           estimaciones_por_tipo=estimaciones,
                           datos_grafico=especialidades_data,
                           estadisticas_especialidad=especialidades_data,
                           especialidades=['Consulta General', 'Cardiología', 'Pediatría', 
                                          'Dermatología', 'Oftalmología', 'Neurología'],
                           medicos=medicos,
                           ultima_actualizacion=datetime.now().strftime('%d/%m/%Y %H:%M'))


@agenda_optimizer_bp.route('/optimizar-ajax')
def optimizar_ajax():
    """Endpoint AJAX para optimizar agenda"""
    medico_id = request.args.get('medico_id')
    fecha = request.args.get('fecha')
    
    if not medico_id or not fecha:
        return jsonify({'error': 'Parámetros inválidos'}), 400
    
    try:
        fecha_dt = datetime.strptime(fecha, '%Y-%m-%d').date()
        duracion_service = DuracionService()
        
        # Optimizar agenda
        resultado = duracion_service.optimizar_agenda(int(medico_id), fecha_dt)
        
        # Convertir datetime a string para JSON
        citas_json = []
        for cita in resultado.get('citas', []):
            cita_dict = dict(cita)
            if isinstance(cita_dict.get('hora_original'), datetime):
                cita_dict['hora_original'] = cita_dict['hora_original'].isoformat()
            if isinstance(cita_dict.get('hora_optimizada'), datetime):
                cita_dict['hora_optimizada'] = cita_dict['hora_optimizada'].strftime('%H:%M')
            citas_json.append(cita_dict)
        
        return jsonify({'citas': citas_json})
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@agenda_optimizer_bp.route('/reentrenar-modelo', methods=['POST'])
def reentrenar_modelo():
    """Reentrenar modelo de regresión con datos actuales"""
    try:
        duracion_service = DuracionService()
        resultado = duracion_service.reentrenar_modelo()
        
        if resultado['success']:
            return jsonify({
                'success': True,
                'message': 'Modelo reentrenado exitosamente',
                'mae': resultado.get('mae'),
                'r2': resultado.get('r2')
            })
        else:
            return jsonify({
                'success': False,
                'message': resultado.get('error', 'Error desconocido')
            }), 400
    
    except Exception as e:
        return jsonify({
            'success': False,
            'message': str(e)
        }), 500


def obtener_estimaciones_por_tipo(datos):
    """Extrae estimaciones de duración por tipo de consulta"""
    estimaciones = []
    
    tipos_consulta = [
        {'tipo': 'Control/Seguimiento', 'min': 15, 'max': 25, 'promedio': 20},
        {'tipo': 'Diagnóstico Inicial', 'min': 25, 'max': 45, 'promedio': 35},
        {'tipo': 'Procedimiento', 'min': 40, 'max': 90, 'promedio': 60},
        {'tipo': 'Emergencia', 'min': 20, 'max': 120, 'promedio': 45},
    ]
    
    for tipo in tipos_consulta:
        estimaciones.append({
            'tipo': tipo['tipo'],
            'duracion_min': tipo['min'],
            'duracion_max': tipo['max'],
            'duracion_promedio': tipo['promedio'],
            'cantidad': np.random.randint(5, 20),  # En producción, desde BD
            'confianza': np.random.randint(75, 95)
        })
    
    return estimaciones


def obtener_estadisticas_especialidad(citas):
    """Calcula estadísticas por especialidad"""
    especialidades = {}
    
    for cita in citas:
        if cita.medico and cita.medico.especialidad:
            esp = cita.medico.especialidad
            if esp not in especialidades:
                especialidades[esp] = {
                    'especialidad': esp,
                    'cantidad': 0,
                    'duracion_total': 0,
                    'duracion_promedio': 0
                }
            especialidades[esp]['cantidad'] += 1
            duracion = cita.duracion_real or cita.duracion_estimada or 30
            especialidades[esp]['duracion_total'] += duracion
    
    # Calcular promedios
    for esp in especialidades.values():
        esp['duracion_promedio'] = int(esp['duracion_total'] / esp['cantidad']) if esp['cantidad'] > 0 else 0
    
    return list(especialidades.values())


# ============================================================================
# RUTAS PARA PREDICCIÓN NO-SHOW
# ============================================================================

@agenda_optimizer_bp.route('/dashboard-noshow')
@login_required
def dashboard_noshow():
    """Dashboard para predicción de no-show"""
    try:
        noshow_service = NoShowService()
        
        # Obtener estadísticas generales
        stats = noshow_service.obtener_estadisticas_noshow()
        
        # Obtener citas en alto riesgo
        citas_riesgo_list = noshow_service.obtener_citas_alto_riesgo(limit=15)
        
        # Preparar datos para el template
        citas_riesgo = []
        for cita_id, prediccion in citas_riesgo_list:
            cita = Cita.query.get(cita_id)
            if cita:
                citas_riesgo.append({
                    'cita': cita,
                    'prediccion': prediccion
                })
        
        # Obtener pacientes para selector
        pacientes = Paciente.query.filter_by(activo=True).all()
        
        # Preparar datos de pacientes para JavaScript
        pacientes_data = {}
        for paciente in pacientes:
            # Contar faltas previas del paciente
            faltas = Cita.query.filter_by(paciente_id=paciente.id, estado='no_show').count()
            pacientes_data[paciente.id] = {
                'nombre': paciente.nombre,
                'edad': paciente.edad(),
                'faltas_previas': faltas,
                'telefono': paciente.telefono
            }
        
        # Preparar JSON de estadísticas
        estadisticas_json = {
            **stats,
            'por_especialidad': stats.get('por_especialidad', [])
        }
        
        return render_template('noshow_dashboard.html',
                               estadisticas=stats,
                               estadisticas_json=estadisticas_json,
                               citas_riesgo=citas_riesgo,
                               pacientes=pacientes,
                               pacientes_data=pacientes_data)
    
    except Exception as e:
        flash(f'Error al cargar dashboard: {str(e)}', 'error')
        return redirect(url_for('main.index'))


@agenda_optimizer_bp.route('/predecir-noshow', methods=['POST'])
@login_required
def predecir_noshow():
    """Predice no-show para una cita individual"""
    try:
        data = request.get_json()
        noshow_service = NoShowService()
        
        # Preparar datos de predicción
        datos_cita = {
            'edad': data.get('edad', 40),
            'historial_no_show': data.get('faltas_previas', 0),
            'hora': data.get('hora', '12:00'),
            'dia_semana': data.get('dia_semana', 'Lunes'),
            'dias_anticipacion': data.get('dias_anticipacion', 7),
            'temperatura': data.get('temperatura', 25)
        }
        
        # Obtener predicción
        resultado = noshow_service.predecir_noshow(datos_cita=datos_cita)
        
        return jsonify(resultado)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 400


@agenda_optimizer_bp.route('/citas-alto-riesgo')
@login_required
def citas_alto_riesgo_ajax():
    """Retorna lista de citas en alto riesgo en JSON"""
    try:
        noshow_service = NoShowService()
        limit = request.args.get('limit', 10, type=int)
        
        citas_riesgo_list = noshow_service.obtener_citas_alto_riesgo(limit=limit)
        
        resultado = []
        for cita_id, prediccion in citas_riesgo_list:
            cita = Cita.query.get(cita_id)
            if cita:
                resultado.append({
                    'cita_id': cita.id,
                    'paciente': cita.paciente.nombre if cita.paciente else 'N/A',
                    'fecha_hora': cita.fecha_hora.isoformat(),
                    'especialidad': cita.medico.especialidad if cita.medico else 'N/A',
                    'probabilidad': round(prediccion['probabilidad_noshow'] * 100, 1),
                    'riesgo': prediccion['riesgo'],
                    'confianza': prediccion['confianza']
                })
        
        return jsonify(resultado)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 400