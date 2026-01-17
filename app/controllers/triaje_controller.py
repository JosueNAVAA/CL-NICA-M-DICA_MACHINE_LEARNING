from flask import Blueprint, request, render_template, redirect, url_for, flash, jsonify
from app.models.triaje import Triaje
from app.models.paciente import Paciente
from app.extensions import db
from datetime import datetime
import re

triaje_bp = Blueprint('triaje', __name__)


@triaje_bp.route('/')
def listar_triajes():
    nivel = request.args.get('nivel', '')

    query = Triaje.query

    if nivel:
        query = query.filter_by(nivel_urgencia=nivel)

    triajes = query.order_by(Triaje.fecha_hora.desc()).limit(50).all()

    return render_template('triaje/listar.html', triajes=triajes, nivel=nivel)


@triaje_bp.route('/nuevo', methods=['GET', 'POST'])
def nuevo_triaje():
    if request.method == 'POST':
        try:
            sintomas = request.form['sintomas']

            # Predecir nivel de urgencia usando ML (esto es un ejemplo simple)
            nivel_urgencia = predecir_urgencia(sintomas)

            triaje = Triaje(
                paciente_id=request.form['paciente_id'],
                sintomas=sintomas,
                nivel_urgencia=nivel_urgencia,
                presion_arterial=request.form.get('presion_arterial'),
                frecuencia_cardiaca=request.form.get('frecuencia_cardiaca'),
                temperatura=request.form.get('temperatura'),
                saturacion_oxigeno=request.form.get('saturacion_oxigeno'),
                observaciones=request.form.get('observaciones')
            )
            db.session.add(triaje)
            db.session.commit()

            flash(f'Triaje registrado. Nivel de urgencia: {nivel_urgencia.upper()}', 'success')

            if nivel_urgencia == 'rojo':
                flash('¡URGENCIA ALTA! Atención inmediata requerida.', 'danger')

            return redirect(url_for('triaje.listar_triajes'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al registrar triaje: {str(e)}', 'danger')

    pacientes = Paciente.query.filter_by(activo=True).all()
    return render_template('triaje/nuevo.html', pacientes=pacientes)


@triaje_bp.route('/api/predecir-urgencia', methods=['POST'])
def api_predecir_urgencia():
    """API para predecir urgencia en tiempo real"""
    data = request.json
    sintomas = data.get('sintomas', '')

    if not sintomas:
        return jsonify({'error': 'No se proporcionaron síntomas'}), 400

    nivel_urgencia = predecir_urgencia(sintomas)

    return jsonify({
        'nivel_urgencia': nivel_urgencia,
        'color': {
            'verde': 'success',
            'amarillo': 'warning',
            'rojo': 'danger'
        }.get(nivel_urgencia, 'secondary')
    })


def predecir_urgencia(sintomas):
    """Función simple para predecir urgencia basada en palabras clave"""
    sintomas_lower = sintomas.lower()

    # Palabras clave para cada nivel
    palabras_rojo = [
        'dolor pecho', 'dificultad respirar', 'desmayo', 'convulsión',
        'hemorragia', 'quemadura grave', 'trauma craneal', 'paro cardiaco'
    ]

    palabras_amarillo = [
        'fiebre alta', 'dolor abdominal intenso', 'vómito persistente',
        'dolor cabeza intenso', 'lesión moderada', 'fractura'
    ]

    for palabra in palabras_rojo:
        if palabra in sintomas_lower:
            return 'rojo'

    for palabra in palabras_amarillo:
        if palabra in sintomas_lower:
            return 'amarillo'

    return 'verde'