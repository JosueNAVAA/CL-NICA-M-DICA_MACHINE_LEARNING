from flask import Blueprint, jsonify, request, current_app
from functools import wraps
import requests
from datetime import datetime, timedelta
import hashlib
import hmac
from app.models.paciente import Paciente
from app.models.cita import Cita
from app.models.medico import Medico
from app.models.triaje import Triaje
from app.extensions import db
from app.models.classifier_noshow import ClassifierNoShow
from app.models.classifier_urgencia import ClassifierUrgencia
from app.models.regressor_duracion import RegressorDuracion
import pandas as pd

api_bp = Blueprint('api', __name__)


# Decorador para autenticación API
def require_api_key(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')

        # En producción, validar contra base de datos
        valid_keys = ['clinic-2024-key', 'integration-key-2024', 'emergency-access']

        if not api_key or api_key not in valid_keys:
            return jsonify({
                'error': 'API key inválida o faltante',
                'status': 401
            }), 401

        return f(*args, **kwargs)

    return decorated_function


@api_bp.route('/health', methods=['GET'])
def health_check():
    """Endpoint de verificación de salud del sistema"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.utcnow().isoformat(),
        'service': 'PROYECTOIA Medical API',
        'version': '1.0.0'
    })


@api_bp.route('/pacientes', methods=['GET'])
@require_api_key
def api_listar_pacientes():
    """API para listar pacientes"""
    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 50, type=int)
    activo = request.args.get('activo', 'true')

    query = Paciente.query

    if activo.lower() == 'true':
        query = query.filter_by(activo=True)

    pacientes = query.paginate(page=page, per_page=limit, error_out=False)

    pacientes_data = []
    for paciente in pacientes.items:
        pacientes_data.append({
            'id': paciente.id,
            'nombre': paciente.nombre,
            'apellido': paciente.apellido,
            'fecha_nacimiento': paciente.fecha_nacimiento.isoformat(),
            'edad': paciente.edad(),
            'genero': paciente.genero,
            'email': paciente.email,
            'telefono': paciente.telefono,
            'ciudad': paciente.ciudad,
            'grupo_sanguineo': paciente.grupo_sanguineo,
            'alergias': paciente.alergias,
            'condiciones_cronicas': paciente.condiciones_cronicas,
            'fecha_registro': paciente.fecha_registro.isoformat()
        })

    return jsonify({
        'pacientes': pacientes_data,
        'total': pacientes.total,
        'page': pacientes.page,
        'pages': pacientes.pages,
        'per_page': pacientes.per_page
    })


@api_bp.route('/pacientes/<int:paciente_id>', methods=['GET'])
@require_api_key
def api_obtener_paciente(paciente_id):
    """API para obtener información detallada de un paciente"""
    paciente = Paciente.query.get_or_404(paciente_id)

    # Obtener citas recientes
    citas = Cita.query.filter_by(paciente_id=paciente_id) \
        .order_by(Cita.fecha_hora.desc()) \
        .limit(5).all()

    citas_data = []
    for cita in citas:
        citas_data.append({
            'id': cita.id,
            'fecha_hora': cita.fecha_hora.isoformat(),
            'medico': f'{cita.medico.nombre} {cita.medico.apellido}',
            'especialidad': cita.medico.especialidad,
            'motivo': cita.motivo,
            'estado': cita.estado
        })

    return jsonify({
        'paciente': {
            'id': paciente.id,
            'nombre': paciente.nombre,
            'apellido': paciente.apellido,
            'fecha_nacimiento': paciente.fecha_nacimiento.isoformat(),
            'edad': paciente.edad(),
            'genero': paciente.genero,
            'email': paciente.email,
            'telefono': paciente.telefono,
            'direccion': paciente.direccion,
            'ciudad': paciente.ciudad,
            'grupo_sanguineo': paciente.grupo_sanguineo,
            'alergias': paciente.alergias,
            'condiciones_cronicas': paciente.condiciones_cronicas,
            'medicamentos_actuales': paciente.medicamentos_actuales
        },
        'citas_recientes': citas_data
    })


@api_bp.route('/citas', methods=['GET', 'POST'])
@require_api_key
def api_gestion_citas():
    """API para gestionar citas (GET lista, POST crear)"""
    if request.method == 'GET':
        return api_listar_citas()
    else:
        return api_crear_cita()


def api_listar_citas():
    """Listar citas con filtros"""
    fecha_inicio = request.args.get('fecha_inicio')
    fecha_fin = request.args.get('fecha_fin')
    medico_id = request.args.get('medico_id', type=int)
    paciente_id = request.args.get('paciente_id', type=int)
    estado = request.args.get('estado')

    page = request.args.get('page', 1, type=int)
    limit = request.args.get('limit', 50, type=int)

    query = Cita.query.join(Paciente).join(Medico)

    if fecha_inicio:
        fecha_inicio_dt = datetime.fromisoformat(fecha_inicio.replace('Z', '+00:00'))
        query = query.filter(Cita.fecha_hora >= fecha_inicio_dt)

    if fecha_fin:
        fecha_fin_dt = datetime.fromisoformat(fecha_fin.replace('Z', '+00:00'))
        query = query.filter(Cita.fecha_hora <= fecha_fin_dt)

    if medico_id:
        query = query.filter(Cita.medico_id == medico_id)

    if paciente_id:
        query = query.filter(Cita.paciente_id == paciente_id)

    if estado:
        query = query.filter(Cita.estado == estado)

    citas = query.order_by(Cita.fecha_hora.desc()) \
        .paginate(page=page, per_page=limit, error_out=False)

    citas_data = []
    for cita in citas.items:
        citas_data.append({
            'id': cita.id,
            'fecha_hora': cita.fecha_hora.isoformat(),
            'paciente': {
                'id': cita.paciente.id,
                'nombre': f'{cita.paciente.nombre} {cita.paciente.apellido}'
            },
            'medico': {
                'id': cita.medico.id,
                'nombre': f'{cita.medico.nombre} {cita.medico.apellido}',
                'especialidad': cita.medico.especialidad
            },
            'motivo': cita.motivo,
            'duracion_estimada': cita.duracion_estimada,
            'duracion_real': cita.duracion_real,
            'estado': cita.estado,
            'fecha_creacion': cita.fecha_creacion.isoformat()
        })

    return jsonify({
        'citas': citas_data,
        'total': citas.total,
        'page': citas.page,
        'pages': citas.pages,
        'per_page': citas.per_page
    })


def api_crear_cita():
    """Crear una nueva cita via API"""
    data = request.json

    # Validaciones básicas
    required_fields = ['paciente_id', 'medico_id', 'fecha_hora', 'motivo']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'error': f'Campo requerido faltante: {field}',
                'status': 400
            }), 400

    try:
        # Verificar existencia de paciente y médico
        paciente = Paciente.query.get(data['paciente_id'])
        medico = Medico.query.get(data['medico_id'])

        if not paciente:
            return jsonify({'error': 'Paciente no encontrado', 'status': 404}), 404

        if not medico:
            return jsonify({'error': 'Médico no encontrado', 'status': 404}), 404

        # Parsear fecha
        fecha_hora = datetime.fromisoformat(data['fecha_hora'].replace('Z', '+00:00'))

        # Verificar disponibilidad (simplificado)
        citas_existentes = Cita.query.filter(
            Cita.medico_id == medico.id,
            Cita.fecha_hora.between(
                fecha_hora - timedelta(minutes=29),
                fecha_hora + timedelta(minutes=29)
            ),
            Cita.estado.in_(['programada', 'confirmada'])
        ).count()

        if citas_existentes > 0:
            return jsonify({
                'error': 'El médico ya tiene una cita en ese horario',
                'status': 409
            }), 409

        # Crear cita
        cita = Cita(
            paciente_id=paciente.id,
            medico_id=medico.id,
            fecha_hora=fecha_hora,
            duracion_estimada=data.get('duracion_estimada', 30),
            motivo=data['motivo'],
            estado='programada'
        )

        db.session.add(cita)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Cita creada exitosamente',
            'cita_id': cita.id,
            'status': 201
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': f'Error al crear cita: {str(e)}',
            'status': 500
        }), 500


@api_bp.route('/citas/<int:cita_id>', methods=['GET', 'PUT', 'DELETE'])
@require_api_key
def api_gestion_cita(cita_id):
    """API para gestionar una cita específica"""
    cita = Cita.query.get_or_404(cita_id)

    if request.method == 'GET':
        return api_obtener_cita_detalle(cita)

    elif request.method == 'PUT':
        return api_actualizar_cita(cita)

    elif request.method == 'DELETE':
        return api_eliminar_cita(cita)


def api_obtener_cita_detalle(cita):
    """Obtener detalle de una cita"""
    return jsonify({
        'id': cita.id,
        'fecha_hora': cita.fecha_hora.isoformat(),
        'paciente': {
            'id': cita.paciente.id,
            'nombre': f'{cita.paciente.nombre} {cita.paciente.apellido}',
            'email': cita.paciente.email,
            'telefono': cita.paciente.telefono
        },
        'medico': {
            'id': cita.medico.id,
            'nombre': f'{cita.medico.nombre} {cita.medico.apellido}',
            'especialidad': cita.medico.especialidad,
            'email': cita.medico.email
        },
        'motivo': cita.motivo,
        'duracion_estimada': cita.duracion_estimada,
        'duracion_real': cita.duracion_real,
        'estado': cita.estado,
        'fecha_creacion': cita.fecha_creacion.isoformat(),
        'fecha_actualizacion': cita.fecha_actualizacion.isoformat() if cita.fecha_actualizacion else None
    })


def api_actualizar_cita(cita):
    """Actualizar una cita existente"""
    data = request.json

    campos_permitidos = ['fecha_hora', 'motivo', 'duracion_estimada', 'estado', 'duracion_real']

    try:
        for campo in campos_permitidos:
            if campo in data:
                if campo == 'fecha_hora':
                    setattr(cita, campo, datetime.fromisoformat(data[campo].replace('Z', '+00:00')))
                else:
                    setattr(cita, campo, data[campo])

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Cita actualizada exitosamente',
            'cita_id': cita.id
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': f'Error al actualizar cita: {str(e)}',
            'status': 500
        }), 500


def api_eliminar_cita(cita):
    """Eliminar (cancelar) una cita"""
    try:
        # En lugar de eliminar, cambiamos estado a cancelada
        cita.estado = 'cancelada'
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Cita cancelada exitosamente',
            'cita_id': cita.id
        })

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': f'Error al cancelar cita: {str(e)}',
            'status': 500
        }), 500


@api_bp.route('/triaje', methods=['POST'])
@require_api_key
def api_registrar_triaje():
    """API para registrar triaje de emergencia"""
    data = request.json

    required_fields = ['paciente_id', 'sintomas']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'error': f'Campo requerido faltante: {field}',
                'status': 400
            }), 400

    try:
        # Verificar paciente
        paciente = Paciente.query.get(data['paciente_id'])
        if not paciente:
            return jsonify({'error': 'Paciente no encontrado', 'status': 404}), 404

        # Predecir nivel de urgencia
        nivel_urgencia = predecir_urgencia_api(data['sintomas'])

        # Crear registro de triaje
        triaje = Triaje(
            paciente_id=paciente.id,
            sintomas=data['sintomas'],
            nivel_urgencia=nivel_urgencia,
            presion_arterial=data.get('presion_arterial'),
            frecuencia_cardiaca=data.get('frecuencia_cardiaca'),
            temperatura=data.get('temperatura'),
            saturacion_oxigeno=data.get('saturacion_oxigeno'),
            observaciones=data.get('observaciones')
        )

        db.session.add(triaje)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Triaje registrado exitosamente',
            'triaje_id': triaje.id,
            'nivel_urgencia': nivel_urgencia,
            'prioridad': calcular_prioridad_api(nivel_urgencia),
            'recomendacion': generar_recomendacion_urgencia(nivel_urgencia)
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'error': f'Error al registrar triaje: {str(e)}',
            'status': 500
        }), 500


@api_bp.route('/ml/predict-noshow', methods=['POST'])
@require_api_key
def api_predict_noshow():
    """API para predecir probabilidad de no-show"""
    data = request.json

    try:
        # Usar modelo de clasificación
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

        # En producción, aquí se cargaría el modelo y se haría la predicción real
        # Por ahora, simulación
        probabilidad = 0.3
        if datos_cita['condiciones_climaticas'] == 'lluvioso':
            probabilidad += 0.2
        if datos_cita['historial_no_show'] > 0:
            probabilidad += datos_cita['historial_no_show'] * 0.15

        probabilidad = min(max(probabilidad, 0), 1)

        return jsonify({
            'probabilidad_no_show': round(probabilidad * 100, 2),
            'riesgo': 'alto' if probabilidad > 0.7 else
            'medio' if probabilidad > 0.4 else 'bajo',
            'recomendaciones': [
                'Enviar recordatorio SMS 24h antes' if probabilidad > 0.3 else None,
                'Llamada de confirmación' if probabilidad > 0.6 else None,
                'Buffer de tiempo en agenda' if probabilidad > 0.8 else None
            ]
        })

    except Exception as e:
        return jsonify({
            'error': f'Error en predicción: {str(e)}',
            'status': 500
        }), 500


@api_bp.route('/ml/predict-urgencia', methods=['POST'])
@require_api_key
def api_predict_urgencia():
    """API para predecir nivel de urgencia"""
    data = request.json

    if 'sintomas' not in data:
        return jsonify({'error': 'Campo sintomas es requerido', 'status': 400}), 400

    try:
        sintomas = data['sintomas']
        nivel_urgencia = predecir_urgencia_api(sintomas)

        return jsonify({
            'nivel_urgencia': nivel_urgencia,
            'color_codigo': {
                'verde': '#2ecc71',
                'amarillo': '#f39c12',
                'rojo': '#e74c3c'
            }[nivel_urgencia],
            'tiempo_espera_estimado': {
                'verde': '1-2 horas',
                'amarillo': '30-60 minutos',
                'rojo': 'Atención inmediata'
            }[nivel_urgencia],
            'recomendacion': generar_recomendacion_urgencia(nivel_urgencia)
        })

    except Exception as e:
        return jsonify({
            'error': f'Error en predicción: {str(e)}',
            'status': 500
        }), 500


@api_bp.route('/ml/predict-duracion', methods=['POST'])
@require_api_key
def api_predict_duracion():
    """API para predecir duración de consulta"""
    data = request.json

    required_fields = ['especialidad', 'motivo', 'edad_paciente']
    for field in required_fields:
        if field not in data:
            return jsonify({
                'error': f'Campo requerido faltante: {field}',
                'status': 400
            }), 400

    try:
        # Usar modelo de regresión
        regressor = RegressorDuracion()

        # En producción, aquí se haría la predicción real
        # Por ahora, lógica basada en reglas

        especialidad = data['especialidad']
        motivo = data['motivo'].lower()
        edad = data['edad_paciente']

        # Duración base por especialidad
        duraciones_base = {
            'Medicina General': 20,
            'Pediatría': 25,
            'Cardiología': 30,
            'Dermatología': 15,
            'Ginecología': 25,
            'Ortopedia': 30,
            'Neurología': 40,
            'Psiquiatría': 50,
            'Oftalmología': 20,
            'Otorrinolaringología': 20
        }

        duracion = duraciones_base.get(especialidad, 25)

        # Ajustes por motivo
        if 'control' in motivo or 'rutina' in motivo:
            duracion -= 5
        elif 'dolor' in motivo or 'síntoma' in motivo:
            duracion += 10
        elif 'emergencia' in motivo or 'urgente' in motivo:
            duracion += 15

        # Ajustes por edad
        if edad < 10 or edad > 65:
            duracion += 5

        # Asegurar valores razonables
        duracion = max(15, min(duracion, 60))

        return jsonify({
            'duracion_estimada_minutos': duracion,
            'rango_estimado': f'{duracion - 5}-{duracion + 5} minutos',
            'factores_considerados': {
                'especialidad': especialidad,
                'motivo': data['motivo'],
                'edad_paciente': edad,
                'complejidad': 'media' if duracion > 30 else 'baja'
            }
        })

    except Exception as e:
        return jsonify({
            'error': f'Error en predicción: {str(e)}',
            'status': 500
        }), 500


@api_bp.route('/estadisticas/tiempo-real')
@require_api_key
def api_estadisticas_tiempo_real():
    """API para estadísticas en tiempo real"""
    hoy = datetime.now().date()

    # Citas hoy
    citas_hoy = Cita.query.filter(db.func.date(Cita.fecha_hora) == hoy).count()
    citas_completadas = Cita.query.filter(
        db.func.date(Cita.fecha_hora) == hoy,
        Cita.estado == 'completada'
    ).count()

    # Urgencias hoy
    urgencias_hoy = Triaje.query.filter(db.func.date(Triaje.fecha_hora) == hoy).count()
    urgencias_rojas = Triaje.query.filter(
        db.func.date(Triaje.fecha_hora) == hoy,
        Triaje.nivel_urgencia == 'rojo'
    ).count()

    # Pacientes en espera
    pacientes_espera = Cita.query.filter(
        db.func.date(Cita.fecha_hora) == hoy,
        Cita.estado.in_(['programada', 'confirmada']),
        Cita.fecha_hora > datetime.now()
    ).count()

    return jsonify({
        'timestamp': datetime.utcnow().isoformat(),
        'estadisticas': {
            'citas_hoy': citas_hoy,
            'citas_completadas': citas_completadas,
            'eficiencia_hoy': round((citas_completadas / citas_hoy * 100) if citas_hoy > 0 else 0, 1),
            'urgencias_hoy': urgencias_hoy,
            'urgencias_rojas': urgencias_rojas,
            'pacientes_en_espera': pacientes_espera,
            'medicos_activos': Medico.query.filter_by(activo=True).count()
        }
    })


# Funciones auxiliares para la API
def predecir_urgencia_api(sintomas):
    """Predice nivel de urgencia basado en síntomas"""
    sintomas_lower = sintomas.lower()

    # Palabras clave para urgencia roja
    palabras_rojo = [
        'dolor pecho', 'dificultad respirar', 'desmayo', 'convulsión',
        'hemorragia', 'sangrado abundante', 'trauma craneal', 'paro cardiaco',
        'quemadura grave', 'pérdida de conciencia'
    ]

    # Palabras clave para urgencia amarilla
    palabras_amarillo = [
        'fiebre alta', 'dolor abdominal intenso', 'vómito persistente',
        'dolor cabeza intenso', 'fractura', 'esguince', 'lesión moderada',
        'dificultad para tragar', 'reacción alérgica moderada'
    ]

    for palabra in palabras_rojo:
        if palabra in sintomas_lower:
            return 'rojo'

    for palabra in palabras_amarillo:
        if palabra in sintomas_lower:
            return 'amarillo'

    return 'verde'


def calcular_prioridad_api(nivel_urgencia):
    """Calcula prioridad numérica basada en nivel de urgencia"""
    prioridades = {
        'rojo': 1,
        'amarillo': 2,
        'verde': 3
    }
    return prioridades.get(nivel_urgencia, 3)


def generar_recomendacion_urgencia(nivel_urgencia):
    """Genera recomendación basada en nivel de urgencia"""
    recomendaciones = {
        'rojo': 'Atención inmediata requerida. Prioridad máxima.',
        'amarillo': 'Atención en menos de 1 hora. Monitoreo constante.',
        'verde': 'Atención en orden de llegada. Puede esperar.'
    }
    return recomendaciones.get(nivel_urgencia, 'Evaluación pendiente.')