from flask import Blueprint, request, render_template, redirect, url_for, flash, jsonify
from app.models.paciente import Paciente
from app.models.cita import Cita
from app.models.triaje import Triaje
from app.extensions import db
from datetime import datetime

pacientes_bp = Blueprint('pacientes', __name__)


@pacientes_bp.route('/')
def listar_pacientes():
    page = request.args.get('page', 1, type=int)
    per_page = 20

    search = request.args.get('search', '')
    if search:
        pacientes = Paciente.query.filter(
            (Paciente.nombre.ilike(f'%{search}%')) |
            (Paciente.apellido.ilike(f'%{search}%')) |
            (Paciente.email.ilike(f'%{search}%'))
        ).filter_by(activo=True).paginate(page=page, per_page=per_page, error_out=False)
    else:
        pacientes = Paciente.query.filter_by(activo=True).paginate(page=page, per_page=per_page, error_out=False)

    return render_template('pacientes/listar.html', pacientes=pacientes, search=search)


@pacientes_bp.route('/nuevo', methods=['GET', 'POST'])
def nuevo_paciente():
    if request.method == 'POST':
        try:
            paciente = Paciente(
                nombre=request.form['nombre'],
                apellido=request.form['apellido'],
                fecha_nacimiento=datetime.strptime(request.form['fecha_nacimiento'], '%Y-%m-%d').date(),
                genero=request.form['genero'],
                telefono=request.form['telefono'],
                email=request.form['email'],
                direccion=request.form['direccion'],
                ciudad=request.form['ciudad'],
                grupo_sanguineo=request.form.get('grupo_sanguineo'),
                alergias=request.form.get('alergias'),
                condiciones_cronicas=request.form.get('condiciones_cronicas'),
                medicamentos_actuales=request.form.get('medicamentos_actuales')
            )
            db.session.add(paciente)
            db.session.commit()
            flash('Paciente creado exitosamente.', 'success')
            return redirect(url_for('pacientes.ver_paciente', id=paciente.id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear paciente: {str(e)}', 'danger')

    return render_template('pacientes/nuevo.html')


@pacientes_bp.route('/<int:id>')
def ver_paciente(id):
    paciente = Paciente.query.get_or_404(id)

    # Obtener citas del paciente
    citas = Cita.query.filter_by(paciente_id=id).order_by(Cita.fecha_hora.desc()).limit(10).all()

    # Obtener triajes del paciente
    triajes = Triaje.query.filter_by(paciente_id=id).order_by(Triaje.fecha_hora.desc()).limit(5).all()

    return render_template('pacientes/ver.html', paciente=paciente, citas=citas, triajes=triajes)


@pacientes_bp.route('/<int:id>/editar', methods=['GET', 'POST'])
def editar_paciente(id):
    paciente = Paciente.query.get_or_404(id)

    if request.method == 'POST':
        try:
            paciente.nombre = request.form['nombre']
            paciente.apellido = request.form['apellido']
            paciente.fecha_nacimiento = datetime.strptime(request.form['fecha_nacimiento'], '%Y-%m-%d').date()
            paciente.genero = request.form['genero']
            paciente.telefono = request.form['telefono']
            paciente.email = request.form['email']
            paciente.direccion = request.form['direccion']
            paciente.ciudad = request.form['ciudad']
            paciente.grupo_sanguineo = request.form.get('grupo_sanguineo')
            paciente.alergias = request.form.get('alergias')
            paciente.condiciones_cronicas = request.form.get('condiciones_cronicas')
            paciente.medicamentos_actuales = request.form.get('medicamentos_actuales')

            db.session.commit()
            flash('Paciente actualizado exitosamente.', 'success')
            return redirect(url_for('pacientes.ver_paciente', id=id))
        except Exception as e:
            db.session.rollback()
            flash(f'Error al actualizar paciente: {str(e)}', 'danger')

    return render_template('pacientes/editar.html', paciente=paciente)


@pacientes_bp.route('/<int:id>/eliminar', methods=['POST'])
def eliminar_paciente(id):
    paciente = Paciente.query.get_or_404(id)
    paciente.activo = False
    db.session.commit()
    flash('Paciente eliminado exitosamente.', 'success')
    return redirect(url_for('pacientes.listar_pacientes'))


@pacientes_bp.route('/api/listar')
def api_listar_pacientes():
    pacientes = Paciente.query.filter_by(activo=True).all()
    pacientes_json = [{
        'id': p.id,
        'nombre': f'{p.nombre} {p.apellido}',
        'email': p.email,
        'telefono': p.telefono,
        'edad': p.edad()
    } for p in pacientes]
    return jsonify(pacientes_json)