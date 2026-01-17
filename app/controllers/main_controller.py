from flask import Blueprint, render_template, jsonify, redirect, url_for
from flask_login import login_required, current_user
from app.models.paciente import Paciente
from app.models.cita import Cita
from app.models.medico import Medico
from app.models.triaje import Triaje
from app.extensions import db
from datetime import datetime, date, timedelta, timezone

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    return redirect(url_for('auth.login'))


@main_bp.route('/dashboard')
@login_required
def dashboard():
    """Dashboard principal"""
    # Estadísticas básicas
    total_pacientes = Paciente.query.filter_by(activo=True).count()
    total_medicos = Medico.query.filter_by(activo=True).count()

    # Citas de hoy usando db.func.date
    hoy = date.today()
    citas_hoy = Cita.query.filter(
        db.func.date(Cita.fecha_hora) == hoy
    ).count()

    # Citas para la semana usando timedelta para evitar errores de cambio de mes
    fin_semana = hoy + timedelta(days=7)
    citas_semana = Cita.query.filter(
        Cita.fecha_hora.between(hoy, fin_semana)
    ).count()

    # Urgencias críticas (Nivel Rojo)
    urgencias_hoy = Triaje.query.filter(
        db.func.date(Triaje.fecha_hora) == hoy,
        Triaje.nivel_urgencia == 'rojo'
    ).count()

    # Asegúrate de que el archivo existe en templates/dashboard_clinico.html
    return render_template('dashboard_clinico.html',
                           total_pacientes=total_pacientes,
                           total_medicos=total_medicos,
                           citas_hoy=citas_hoy,
                           citas_semana=citas_semana,
                           urgencias_hoy=urgencias_hoy,
                           now=datetime.now())


@main_bp.route('/estadisticas/api')
def api_estadisticas():
    """API para obtener estadísticas en formato JSON"""

    # Citas por estado (agrupadas para mejor rendimiento)
    citas_estado = {
        'programada': Cita.query.filter_by(estado='programada').count(),
        'confirmada': Cita.query.filter_by(estado='confirmada').count(),
        'completada': Cita.query.filter_by(estado='completada').count(),
        'cancelada': Cita.query.filter_by(estado='cancelada').count(),
        'no_show': Cita.query.filter_by(estado='no_show').count()
    }

    # Triajes por nivel de urgencia
    triajes_urgencia = {
        'verde': Triaje.query.filter_by(nivel_urgencia='verde').count(),
        'amarillo': Triaje.query.filter_by(nivel_urgencia='amarillo').count(),
        'rojo': Triaje.query.filter_by(nivel_urgencia='rojo').count()
    }

    return jsonify({
        'citas_por_estado': citas_estado,
        'triajes_por_urgencia': triajes_urgencia,
        'timestamp': datetime.now(timezone.utc).isoformat()
    })