from flask import Blueprint, request, render_template, redirect, url_for, flash, jsonify
from app.models.medico import Medico
from app.extensions import db
from datetime import time

medicos_bp = Blueprint('medicos', __name__)


@medicos_bp.route('/')
def listar_medicos():
    medicos = Medico.query.filter_by(activo=True).all()
    return render_template('medicos/listar.html', medicos=medicos)


@medicos_bp.route('/nuevo', methods=['GET', 'POST'])
def nuevo_medico():
    if request.method == 'POST':
        try:
            medico = Medico(
                nombre=request.form['nombre'],
                apellido=request.form['apellido'],
                especialidad=request.form['especialidad'],
                telefono=request.form['telefono'],
                email=request.form['email'],
                horario_inicio=time.fromisoformat(request.form['horario_inicio']) if request.form.get(
                    'horario_inicio') else time(8, 0),
                horario_fin=time.fromisoformat(request.form['horario_fin']) if request.form.get(
                    'horario_fin') else time(17, 0)
            )
            db.session.add(medico)
            db.session.commit()
            flash('Médico creado exitosamente.', 'success')
            return redirect(url_for('medicos.listar_medicos'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear médico: {str(e)}', 'danger')

    especialidades = [
        'Medicina General', 'Pediatría', 'Cardiología', 'Dermatología',
        'Ginecología', 'Ortopedia', 'Neurología', 'Psiquiatría',
        'Oftalmología', 'Otorrinolaringología', 'Urología', 'Endocrinología'
    ]

    return render_template('medicos/nuevo.html', especialidades=especialidades)


@medicos_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
def editar_medico(id):
    medico = Medico.query.get_or_404(id)

    if request.method == 'POST':
        try:
            medico.nombre = request.form['nombre']
            medico.apellido = request.form['apellido']
            medico.especialidad = request.form['especialidad']
            medico.telefono = request.form['telefono']
            medico.email = request.form['email']

            if request.form.get('horario_inicio'):
                medico.horario_inicio = time.fromisoformat(request.form['horario_inicio'])
            if request.form.get('horario_fin'):
                medico.horario_fin = time.fromisoformat(request.form['horario_fin'])

            db.session.commit()
            flash('Médico actualizado exitosamente.', 'success')
            return redirect(url_for('medicos.listar_medicos'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar médico: {str(e)}', 'danger')

    especialidades = [
        'Medicina General', 'Pediatría', 'Cardiología', 'Dermatología',
        'Ginecología', 'Ortopedia', 'Neurología', 'Psiquiatría',
        'Oftalmología', 'Otorrinolaringología', 'Urología', 'Endocrinología'
    ]

    return render_template('medicos/editar.html', medico=medico, especialidades=especialidades)


@medicos_bp.route('/<int:id>/eliminar', methods=['POST'])
def eliminar_medico(id):
    medico = Medico.query.get_or_404(id)
    medico.activo = False
    db.session.commit()
    flash('Médico eliminado exitosamente.', 'success')
    return redirect(url_for('medicos.listar_medicos'))