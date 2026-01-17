from flask import Blueprint, render_template, jsonify, request, send_file
from app.models.cita import Cita
from app.models.paciente import Paciente
from app.models.medico import Medico
from app.models.triaje import Triaje
from app.extensions import db
from datetime import datetime, timedelta, date
import pandas as pd
import io
from sqlalchemy import func, case

reportes_bp = Blueprint('reportes', __name__)

@reportes_bp.route('/')
def dashboard_reportes():
    """Dashboard principal de reportes"""
    hoy = date.today()
    inicio_mes = hoy.replace(day=1)

    citas_mes = Cita.query.filter(Cita.fecha_hora >= inicio_mes).count()
    pacientes_nuevos = Paciente.query.filter(Paciente.fecha_registro >= inicio_mes).count()

    citas_completadas = Cita.query.filter(Cita.estado == 'completada', Cita.fecha_hora >= inicio_mes).count()
    no_show_count = Cita.query.filter(Cita.estado == 'no_show', Cita.fecha_hora >= inicio_mes).count()

    eficiencia = (citas_completadas / citas_mes * 100) if citas_mes > 0 else 0
    no_show_rate = (no_show_count / citas_mes * 100) if citas_mes > 0 else 0

    return render_template('reportes/dashboard.html',
                           citas_mes=citas_mes,
                           pacientes_nuevos=pacientes_nuevos,
                           eficiencia=round(eficiencia, 1),
                           no_show_rate=round(no_show_rate, 1))

@reportes_bp.route('/citas')
def reporte_citas():
    """Reporte detallado de citas con filtros"""
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')
    medico_id = request.args.get('medico_id', '')
    estado = request.args.get('estado', '')

    query = Cita.query.join(Paciente).join(Medico)

    if fecha_inicio:
        query = query.filter(Cita.fecha_hora >= datetime.strptime(fecha_inicio, '%Y-%m-%d'))
    if fecha_fin:
        query = query.filter(Cita.fecha_hora <= datetime.strptime(fecha_fin, '%Y-%m-%d'))
    if medico_id:
        query = query.filter(Cita.medico_id == medico_id)
    if estado:
        query = query.filter(Cita.estado == estado)

    citas = query.order_by(Cita.fecha_hora.desc()).all()
    medicos = Medico.query.filter_by(activo=True).all()

    return render_template('reportes/citas.html', citas=citas, medicos=medicos)

@reportes_bp.route('/pacientes')
def reporte_pacientes():
    """Reporte demográfico de pacientes"""
    pacientes = Paciente.query.filter_by(activo=True).all()
    edades = []
    for p in pacientes:
        try:
            edades.append(p.edad())
        except:
            continue
            data_edades = [
                len([e for e in edades if e <= 18]),
                len([e for e in edades if 19 <= e <= 30]),
                len([e for e in edades if 31 <= e <= 45]),
                len([e for e in edades if 46 <= e <= 60]),
                len([e for e in edades if 61 <= e <= 75]),
                len([e for e in edades if e > 75])
            ]

    generos = db.session.query(
        Paciente.genero.label('genero'),  # Etiquetamos también el campo
        func.count(Paciente.id).label('total')
    ).filter_by(activo=True).group_by(Paciente.genero).all()

    ciudades = db.session.query(
        Paciente.ciudad.label('ciudad'),  # Etiquetamos también el campo
        func.count(Paciente.id).label('total')
    ).filter_by(activo=True).group_by(Paciente.ciudad).all()

    return render_template('reportes/pacientes.html',                           pacientes=pacientes, edades=edades,
                           generos=generos, ciudades=ciudades)

@reportes_bp.route('/eficiencia-medica')
def reporte_eficiencia():
    """Análisis de productividad por médico"""
    fecha_limite = date.today() - timedelta(days=30)
    eficiencia_raw = db.session.query(
        Medico.nombre, Medico.apellido, Medico.especialidad,
        func.count(Cita.id).label('total'),
        func.sum(case((Cita.estado == 'completada', 1), else_=0)).label('completadas'),
        func.sum(case((Cita.estado == 'no_show', 1), else_=0)).label('noshow')
    ).join(Cita).filter(Cita.fecha_hora >= fecha_limite).group_by(Medico.id).all()

    medicos_data = [{
        'nombre': f"{m.nombre} {m.apellido}",
        'especialidad': m.especialidad,
        'total_citas': m.total,
        'eficiencia': round((m.completadas / m.total * 100), 1) if m.total > 0 else 0,
        'no_show_rate': round((m.noshow / m.total * 100), 1) if m.total > 0 else 0
    } for m in eficiencia_raw]

    return render_template('reportes/eficiencia.html', medicos_data=medicos_data)

@reportes_bp.route('/triaje-urgencia')
def reporte_triaje():
    """Reporte de triaje y niveles de urgencia"""
    fecha_inicio = request.args.get('fecha_inicio', '')
    fecha_fin = request.args.get('fecha_fin', '')
    query = Triaje.query.join(Paciente)

    if fecha_inicio:
        query = query.filter(Triaje.fecha_hora >= datetime.strptime(fecha_inicio, '%Y-%m-%d'))
    if fecha_fin:
        query = query.filter(Triaje.fecha_hora <= datetime.strptime(fecha_fin, '%Y-%m-%d'))

    triajes = query.order_by(Triaje.fecha_hora.desc()).all()
    stats_urgencia = db.session.query(Triaje.nivel_urgencia, func.count(Triaje.id)).group_by(Triaje.nivel_urgencia).all()

    return render_template('reportes/triaje.html', triajes=triajes, stats_urgencia=stats_urgencia)

@reportes_bp.route('/api/eficiencia-medica')
def api_eficiencia_medica():
    """API para filtrar eficiencia médica en tiempo real"""
    rango = request.args.get('rango', 'Últimos 30 días')
    especialidad = request.args.get('especialidad', 'Todas las unidades')
    ordenar = request.args.get('ordenar', 'Eficiencia')

    # Determinar rango de fechas
    dias_rango = 30
    if 'Últimos 7' in rango:
        dias_rango = 7
    elif 'Últimos 60' in rango:
        dias_rango = 60
    elif 'Últimos 90' in rango:
        dias_rango = 90

    fecha_limite = date.today() - timedelta(days=dias_rango)

    # Construir query
    query = db.session.query(
        Medico.id,
        Medico.nombre, 
        Medico.apellido, 
        Medico.especialidad,
        func.count(Cita.id).label('total'),
        func.sum(case((Cita.estado == 'completada', 1), else_=0)).label('completadas'),
        func.sum(case((Cita.estado == 'no_show', 1), else_=0)).label('noshow')
    ).join(Cita).filter(
        Cita.fecha_hora >= fecha_limite,
        Medico.activo == True
    )

    # Filtrar por especialidad
    if especialidad and especialidad != 'Todas las unidades':
        query = query.filter(Medico.especialidad == especialidad)

    query = query.group_by(Medico.id)

    resultados = query.all()

    medicos_data = []
    for m in resultados:
        eficiencia = round((m.completadas / m.total * 100), 1) if m.total > 0 else 0
        no_show_rate = round((m.noshow / m.total * 100), 1) if m.total > 0 else 0
        
        medicos_data.append({
            'id': m.id,
            'nombre': f"{m.nombre} {m.apellido}",
            'especialidad': m.especialidad,
            'total_citas': m.total,
            'completadas': m.completadas,
            'noshow': m.noshow,
            'eficiencia': eficiencia,
            'no_show_rate': no_show_rate
        })

    # Ordenar resultados
    if ordenar == 'Eficiencia':
        medicos_data.sort(key=lambda x: x['eficiencia'], reverse=True)
    elif ordenar == 'Citas':
        medicos_data.sort(key=lambda x: x['total_citas'], reverse=True)
    elif ordenar == 'No-Show':
        medicos_data.sort(key=lambda x: x['no_show_rate'], reverse=True)

    # Calcular promedio
    promedio_eficiencia = sum(m['eficiencia'] for m in medicos_data) / len(medicos_data) if medicos_data else 0

    return jsonify({
        'success': True,
        'medicos': medicos_data,
        'promedio_eficiencia': round(promedio_eficiencia, 1),
        'total_medicos': len(medicos_data),
        'timestamp': datetime.utcnow().isoformat()
    })


@reportes_bp.route('/api/eficiencia-filtrado')
def api_eficiencia_filtrado():
    """API para obtener datos de eficiencia con filtros en tiempo real"""
    try:
        rango = request.args.get('rango', 'Últimos 30 días')
        especialidad = request.args.get('especialidad', 'Todas las unidades')
        ordenar_por = request.args.get('ordenar', 'Eficiencia')

        # Calcular rango de fechas
        hoy = date.today()
        if '7' in rango:
            fecha_inicio = hoy - timedelta(days=7)
        elif '60' in rango:
            fecha_inicio = hoy - timedelta(days=60)
        elif '90' in rango:
            fecha_inicio = hoy - timedelta(days=90)
        else:  # 30 días
            fecha_inicio = hoy - timedelta(days=30)

        # Query medicos
        query_medicos = Medico.query.filter_by(activo=True)
        
        if especialidad != 'Todas las unidades':
            query_medicos = query_medicos.filter_by(especialidad=especialidad)

        medicos = query_medicos.all()
        medicos_data = []

        for medico in medicos:
            # Citas en el período
            citas = Cita.query.filter(
                Cita.medico_id == medico.id,
                Cita.fecha_hora >= datetime.combine(fecha_inicio, datetime.min.time()),
                Cita.fecha_hora <= datetime.combine(hoy, datetime.max.time())
            ).all()

            total_citas = len(citas)
            if total_citas == 0:
                eficiencia = 0
                noshow_rate = 0
            else:
                completadas = len([c for c in citas if c.estado == 'completada'])
                no_shows = len([c for c in citas if c.estado == 'no_show'])
                eficiencia = (completadas / total_citas * 100) if total_citas > 0 else 0
                noshow_rate = (no_shows / total_citas * 100) if total_citas > 0 else 0

            medicos_data.append({
                'id': medico.id,
                'nombre': f"{medico.nombre} {medico.apellido}",
                'especialidad': medico.especialidad,
                'total_citas': total_citas,
                'eficiencia': round(eficiencia, 1),
                'noshow_rate': round(noshow_rate, 1)
            })

        # Ordenar
        if ordenar_por == 'Citas':
            medicos_data = sorted(medicos_data, key=lambda x: x['total_citas'], reverse=True)
        elif ordenar_por == 'No-Show':
            medicos_data = sorted(medicos_data, key=lambda x: x['noshow_rate'], reverse=True)
        else:  # Eficiencia
            medicos_data = sorted(medicos_data, key=lambda x: x['eficiencia'], reverse=True)

        # Calcular promedio de eficiencia
        promedio_eficiencia = sum([m['eficiencia'] for m in medicos_data]) / len(medicos_data) if medicos_data else 0

        return jsonify({
            'success': True,
            'medicos': medicos_data,
            'promedio_eficiencia': round(promedio_eficiencia, 1),
            'total_medicos': len(medicos_data),
            'timestamp': datetime.utcnow().isoformat()
        })

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@reportes_bp.route('/exportar/csv')
def exportar_csv():
    """Exportación dinámica a CSV según el tipo"""
    tipo = request.args.get('tipo', 'citas')
    data = []

    if tipo == 'citas':
        items = Cita.query.all()
        data = [{'Fecha': i.fecha_hora, 'Paciente': f"{i.paciente.nombre}", 'Estado': i.estado} for i in items]
    elif tipo == 'pacientes':
        items = Paciente.query.all()
        data = [{'Nombre': i.nombre, 'Ciudad': i.ciudad, 'Genero': i.genero} for i in items]
    elif tipo == 'triaje':
        items = Triaje.query.all()
        data = [{'Fecha': i.fecha_hora, 'Nivel': i.nivel_urgencia, 'Paciente': i.paciente.nombre} for i in items]

    if not data:
        return jsonify({'status': 'error', 'message': 'No hay datos o tipo no válido'}), 400

    df = pd.DataFrame(data)
    output = io.BytesIO()
    df.to_csv(output, index=False, encoding='utf-8-sig')
    output.seek(0)
    return send_file(output, mimetype='text/csv', as_attachment=True, download_name=f'reporte_{tipo}.csv')