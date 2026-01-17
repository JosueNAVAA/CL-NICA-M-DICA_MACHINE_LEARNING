from flask import Blueprint, request, render_template, redirect, url_for, flash, jsonify
from app.models.cita import Cita
from app.models.paciente import Paciente
from app.models.medico import Medico
from app.extensions import db
from datetime import datetime, timedelta
import random

citas_bp = Blueprint('citas', __name__)


@citas_bp.route('/')
def listar_citas():
    # Filtrar por fecha si se especifica
    fecha_str = request.args.get('fecha', '')
    estado = request.args.get('estado', '')

    query = Cita.query.join(Paciente).join(Medico)

    if fecha_str:
        try:
            fecha = datetime.strptime(fecha_str, '%Y-%m-%d')
            query = query.filter(db.func.date(Cita.fecha_hora) == fecha.date())
        except ValueError:
            flash('Formato de fecha inválido. Use YYYY-MM-DD.', 'warning')

    if estado:
        query = query.filter(Cita.estado == estado)

    citas = query.order_by(Cita.fecha_hora.desc()).all()

    return render_template('citas/listar.html', citas=citas, fecha_str=fecha_str, estado=estado)


@citas_bp.route('/nuevo', methods=['GET', 'POST'])
def nueva_cita():
    if request.method == 'POST':
        try:
            # Obtener datos del clima
            clima_data = obtener_datos_clima()

            cita = Cita(
                paciente_id=int(request.form['paciente_id']),
                medico_id=int(request.form['medico_id']),
                fecha_hora=datetime.strptime(request.form['fecha_hora'], '%Y-%m-%dT%H:%M'),
                duracion_estimada=int(request.form.get('duracion_estimada', 30)),
                motivo=request.form['motivo'],
                temperatura=clima_data.get('temperatura'),
                condiciones_climaticas=clima_data.get('condiciones'),
                dia_semana=datetime.strptime(request.form['fecha_hora'], '%Y-%m-%dT%H:%M').strftime('%A')
            )
            db.session.add(cita)
            db.session.commit()
            flash('Cita creada exitosamente.', 'success')
            return redirect(url_for('citas.listar_citas'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear cita: {str(e)}', 'danger')

    pacientes = Paciente.query.filter_by(activo=True).all()
    medicos = Medico.query.filter_by(activo=True).all()

    return render_template('citas/nuevo.html', pacientes=pacientes, medicos=medicos)


@citas_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
def editar_cita(id):
    cita = Cita.query.get_or_404(id)

    if request.method == 'POST':
        try:
            cita.paciente_id = int(request.form['paciente_id'])
            cita.medico_id = int(request.form['medico_id'])
            cita.fecha_hora = datetime.strptime(request.form['fecha_hora'], '%Y-%m-%dT%H:%M')
            cita.duracion_estimada = int(request.form['duracion_estimada'])
            cita.motivo = request.form['motivo']
            cita.estado = request.form['estado']

            if request.form.get('duracion_real'):
                cita.duracion_real = int(request.form['duracion_real'])

            db.session.commit()
            flash('Cita actualizada exitosamente.', 'success')
            return redirect(url_for('citas.listar_citas'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar cita: {str(e)}', 'danger')

    pacientes = Paciente.query.filter_by(activo=True).all()
    medicos = Medico.query.filter_by(activo=True).all()

    return render_template('citas/editar.html', cita=cita, pacientes=pacientes, medicos=medicos)


@citas_bp.route('/calendario')
def calendario():
    return render_template('citas/calendario.html')


@citas_bp.route('/api/eventos')
def api_eventos():
    start_str = request.args.get('start')
    end_str = request.args.get('end')

    try:
        start = datetime.fromisoformat(start_str.replace('Z', '+00:00'))
        end = datetime.fromisoformat(end_str.replace('Z', '+00:00'))
    except:
        start = datetime.now().replace(hour=0, minute=0, second=0)
        end = start + timedelta(days=7)

    citas = Cita.query.filter(
        Cita.fecha_hora.between(start, end)
    ).join(Paciente).join(Medico).all()

    eventos = []
    for cita in citas:
        color = {
            'programada': '#3788d8',
            'confirmada': '#28a745',
            'completada': '#6c757d',
            'cancelada': '#dc3545',
            'no_show': '#ffc107'
        }.get(cita.estado, '#3788d8')

        eventos.append({
            'id': cita.id,
            'title': f'{cita.paciente.nombre} {cita.paciente.apellido}',
            'start': cita.fecha_hora.isoformat(),
            'end': (cita.fecha_hora + timedelta(minutes=cita.duracion_estimada)).isoformat(),
            'color': color,
            'extendedProps': {
                'medico': f'{cita.medico.nombre} {cita.medico.apellido}',
                'motivo': cita.motivo,
                'estado': cita.estado
            }
        })

    return jsonify(eventos)


def obtener_datos_clima():
    """Obtiene datos del clima para la predicción de no-show"""
    # Simulación de datos climáticos
    condiciones = ['soleado', 'lluvioso', 'nublado', 'ventoso', 'tormentoso']
    return {
        'temperatura': round(random.uniform(15, 35), 1),
        'condiciones': random.choice(condiciones)
    }