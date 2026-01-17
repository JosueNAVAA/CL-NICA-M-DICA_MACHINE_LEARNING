"""
Script para generar datos simulados de una clínica médica usando Faker
Genera pacientes, médicos, citas y registros de triaje con patrones realistas
"""

import random
from datetime import datetime, timedelta, time
from faker import Faker
from app import create_app
from app.extensions import db
from app.models.paciente import Paciente
from app.models.medico import Medico
from app.models.cita import Cita
from app.models.triaje import Triaje

fake = Faker('es_CO')  # Usar locale en español Colombia

# Configuración
NUM_PACIENTES = 500
NUM_MEDICOS = 15
NUM_CITAS = 10000
NUM_TRIAGES = 5000

BATCH_SIZE = 1000  # Insertar en lotes para mejor rendimiento

# Definición de especialidades médicas con propiedades
ESPECIALIDADES_CONFIG = [
    {'nombre': 'Medicina General', 'color': 'primary', 'icono': 'bi-heart-pulse'},
    {'nombre': 'Pediatría', 'color': 'info', 'icono': 'bi-emoji-smile'},
    {'nombre': 'Cardiología', 'color': 'danger', 'icono': 'bi-heart'},
    {'nombre': 'Dermatología', 'color': 'warning', 'icono': 'bi-droplet'},
    {'nombre': 'Ginecología', 'color': 'pink', 'icono': 'bi-gender-female'},
    {'nombre': 'Ortopedia', 'color': 'secondary', 'icono': 'bi-bone'},
    {'nombre': 'Neurología', 'color': 'dark', 'icono': 'bi-cpu'},
    {'nombre': 'Psiquiatría', 'color': 'purple', 'icono': 'bi-brain'},
    {'nombre': 'Oftalmología', 'color': 'blue', 'icono': 'bi-eye'},
    {'nombre': 'Otorrinolaringología', 'color': 'teal', 'icono': 'bi-ear'},
    {'nombre': 'Urología', 'color': 'indigo', 'icono': 'bi-droplet-half'},
    {'nombre': 'Endocrinología', 'color': 'orange', 'icono': 'bi-activity'},
    {'nombre': 'Gastroenterología', 'color': 'brown', 'icono': 'bi-stomach'},
    {'nombre': 'Neumología', 'color': 'cyan', 'icono': 'bi-lungs'},
    {'nombre': 'Oncología', 'color': 'red', 'icono': 'bi-prescription2'}
]

# Motivos de consulta comunes
MOTIVOS_CONFIG = [
    {'motivo': 'Dolor de cabeza', 'duracion_promedio': 20, 'urgencia': 'verde'},
    {'motivo': 'Fiebre', 'duracion_promedio': 25, 'urgencia': 'amarillo'},
    {'motivo': 'Dolor abdominal', 'duracion_promedio': 30, 'urgencia': 'amarillo'},
    {'motivo': 'Tos persistente', 'duracion_promedio': 20, 'urgencia': 'verde'},
    {'motivo': 'Control rutinario', 'duracion_promedio': 15, 'urgencia': 'verde'},
    {'motivo': 'Dolor de espalda', 'duracion_promedio': 25, 'urgencia': 'verde'},
    {'motivo': 'Lesión deportiva', 'duracion_promedio': 30, 'urgencia': 'amarillo'},
    {'motivo': 'Consulta prenatal', 'duracion_promedio': 30, 'urgencia': 'verde'},
    {'motivo': 'Problemas de piel', 'duracion_promedio': 20, 'urgencia': 'verde'},
    {'motivo': 'Ansiedad', 'duracion_promedio': 45, 'urgencia': 'verde'},
    {'motivo': 'Presión arterial alta', 'duracion_promedio': 25, 'urgencia': 'amarillo'},
    {'motivo': 'Diabetes', 'duracion_promedio': 30, 'urgencia': 'amarillo'},
    {'motivo': 'Problemas de visión', 'duracion_promedio': 25, 'urgencia': 'verde'},
    {'motivo': 'Infección urinaria', 'duracion_promedio': 20, 'urgencia': 'amarillo'},
    {'motivo': 'Alergias', 'duracion_promedio': 20, 'urgencia': 'verde'},
    {'motivo': 'Dolor articular', 'duracion_promedio': 25, 'urgencia': 'verde'},
    {'motivo': 'Vacunación', 'duracion_promedio': 15, 'urgencia': 'verde'},
    {'motivo': 'Examen de laboratorio', 'duracion_promedio': 10, 'urgencia': 'verde'},
    {'motivo': 'Seguimiento crónico', 'duracion_promedio': 20, 'urgencia': 'verde'},
    {'motivo': 'Dolor en el pecho', 'duracion_promedio': 40, 'urgencia': 'rojo'},
    {'motivo': 'Dificultad para respirar', 'duracion_promedio': 40, 'urgencia': 'rojo'},
    {'motivo': 'Trauma reciente', 'duracion_promedio': 35, 'urgencia': 'rojo'},
    {'motivo': 'Hemorragia', 'duracion_promedio': 45, 'urgencia': 'rojo'},
    {'motivo': 'Quemadura', 'duracion_promedio': 35, 'urgencia': 'rojo'},
    {'motivo': 'Intoxicación', 'duracion_promedio': 45, 'urgencia': 'rojo'}
]

# Síntomas para triaje
SINTOMAS_CONFIG = {
    'verde': [
        'Dolor leve', 'Tos seca', 'Estornudos', 'Congestión nasal',
        'Dolor de garganta leve', 'Malestar general', 'Cansancio',
        'Dolor muscular leve', 'Picazón en la piel', 'Acidez estomacal'
    ],
    'amarillo': [
        'Fiebre alta (>39°C)', 'Dolor abdominal moderado', 'Vómito persistente',
        'Diarrea frecuente', 'Dolor de cabeza intenso', 'Mareo constante',
        'Dificultad para tragar', 'Erupción cutánea extensa', 'Dolor articular intenso',
        'Sangrado moderado', 'Lesión con inflamación', 'Quemadura de segundo grado'
    ],
    'rojo': [
        'Dolor en el pecho', 'Dificultad para respirar', 'Pérdida de conciencia',
        'Convulsiones', 'Hemorragia abundante', 'Trauma craneal',
        'Quemadura de tercer grado', 'Dolor abdominal intenso', 'Parálisis repentina',
        'Hinchazón facial y dificultad para respirar', 'Intoxicación grave',
        'Herida penetrante', 'Fractura expuesta', 'Parto inminente'
    ]
}

# Días de la semana en español
DIAS_SEMANA = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

# Condiciones climáticas
CONDICIONES_CLIMATICAS = ['soleado', 'lluvioso', 'nublado', 'ventoso', 'tormentoso']


def limpiar_datos():
    """Elimina todos los datos existentes"""
    print("Limpiando datos existentes...")
    Triaje.query.delete()
    Cita.query.delete()
    Medico.query.delete()
    Paciente.query.delete()
    db.session.commit()
    print("  Datos eliminados")


def crear_pacientes():
    """Crea pacientes simulados"""
    print(f"Creando {NUM_PACIENTES} pacientes...")

    pacientes_creados = 0
    lote_pacientes = []

    for i in range(NUM_PACIENTES):
        # Generar fecha de nacimiento (entre 0 y 90 años)
        fecha_nac = fake.date_of_birth(minimum_age=0, maximum_age=90)

        # 80% activos
        activo = random.choice([True, True, True, True, False])

        paciente = Paciente(
            nombre=fake.first_name(),
            apellido=fake.last_name(),
            fecha_nacimiento=fecha_nac,
            genero=random.choice(['Masculino', 'Femenino', 'Otro']),
            telefono=fake.phone_number()[:20],
            email=fake.unique.email(),
            direccion=fake.address()[:200],
            ciudad=fake.city(),
            fecha_registro=fake.date_time_between(start_date='-5y', end_date='now'),
            activo=activo,
            grupo_sanguineo=random.choice(['A+', 'A-', 'B+', 'B-', 'O+', 'O-', 'AB+', 'AB-', None]),
            alergias=fake.sentence() if random.random() > 0.7 else None,
            condiciones_cronicas=fake.sentence() if random.random() > 0.5 else None,
            medicamentos_actuales=fake.sentence() if random.random() > 0.6 else None
        )
        lote_pacientes.append(paciente)

        # Insertar en lotes
        if len(lote_pacientes) >= BATCH_SIZE:
            db.session.bulk_save_objects(lote_pacientes)
            db.session.commit()
            pacientes_creados += len(lote_pacientes)
            print(f"  Progreso: {pacientes_creados}/{NUM_PACIENTES} pacientes ({(pacientes_creados/NUM_PACIENTES*100):.1f}%)")
            lote_pacientes = []

    # Insertar lote final
    if lote_pacientes:
        db.session.bulk_save_objects(lote_pacientes)
        db.session.commit()
        pacientes_creados += len(lote_pacientes)

    print(f"  {pacientes_creados} pacientes creados")
    return Paciente.query.filter_by(activo=True).all()


def crear_medicos():
    """Crea médicos simulados basados en las especialidades configuradas"""
    print(f"Creando {NUM_MEDICOS} médicos...")

    medicos_creados = 0
    lote_medicos = []

    # Crear al menos un médico por especialidad
    for i, config in enumerate(ESPECIALIDADES_CONFIG[:min(NUM_MEDICOS, len(ESPECIALIDADES_CONFIG))]):
        # Verificar si ya existe un médico con esta especialidad
        existe = Medico.query.filter_by(especialidad=config['nombre']).first()
        if not existe:
            # Crear horarios variados (algunos en la mañana, otros en la tarde)
            if i % 3 == 0:
                horario_inicio = time(7, 0)
                horario_fin = time(15, 0)
            elif i % 3 == 1:
                horario_inicio = time(9, 0)
                horario_fin = time(17, 0)
            else:
                horario_inicio = time(12, 0)
                horario_fin = time(20, 0)

            medico = Medico(
                nombre=fake.first_name(),
                apellido=fake.last_name(),
                especialidad=config['nombre'],
                telefono=fake.phone_number()[:20],
                email=fake.unique.email(),
                horario_inicio=horario_inicio,
                horario_fin=horario_fin,
                activo=True
            )
            lote_medicos.append(medico)
            medicos_creados += 1

            # Insertar en lotes
            if len(lote_medicos) >= BATCH_SIZE:
                db.session.bulk_save_objects(lote_medicos)
                db.session.commit()
                print(f"  Progreso: {medicos_creados}/{NUM_MEDICOS} médicos ({(medicos_creados/NUM_MEDICOS*100):.1f}%)")
                lote_medicos = []

    # Si necesitamos más médicos, crear con especialidades aleatorias
    while medicos_creados < NUM_MEDICOS:
        config = random.choice(ESPECIALIDADES_CONFIG)

        # Crear horarios variados
        if medicos_creados % 3 == 0:
            horario_inicio = time(7, 0)
            horario_fin = time(15, 0)
        elif medicos_creados % 3 == 1:
            horario_inicio = time(9, 0)
            horario_fin = time(17, 0)
        else:
            horario_inicio = time(12, 0)
            horario_fin = time(20, 0)

        medico = Medico(
            nombre=fake.first_name(),
            apellido=fake.last_name(),
            especialidad=config['nombre'],
            telefono=fake.phone_number()[:20],
            email=fake.unique.email(),
            horario_inicio=horario_inicio,
            horario_fin=horario_fin,
            activo=True
        )
        lote_medicos.append(medico)
        medicos_creados += 1

        # Insertar en lotes
        if len(lote_medicos) >= BATCH_SIZE:
            db.session.bulk_save_objects(lote_medicos)
            db.session.commit()
            print(f"  Progreso: {medicos_creados}/{NUM_MEDICOS} médicos ({(medicos_creados/NUM_MEDICOS*100):.1f}%)")
            lote_medicos = []

    # Insertar lote final
    if lote_medicos:
        db.session.bulk_save_objects(lote_medicos)
        db.session.commit()

    print(f"  {medicos_creados} médicos creados")
    return Medico.query.filter_by(activo=True).all()


def crear_citas(pacientes, medicos):
    """Crea citas simuladas con patrones realistas"""
    print(f"Creando {NUM_CITAS} citas...")

    paciente_ids = [p.id for p in pacientes]
    medico_data = [(m.id, m.especialidad) for m in medicos]

    # Estados con distribución realista
    estados = ['completada', 'completada', 'completada', 'programada', 'confirmada', 'confirmada', 'cancelada', 'no_show']

    # Distribuir citas en los últimos 2 años con patrones realistas
    fecha_inicio = datetime.now() - timedelta(days=730)  # 2 años atrás
    fecha_fin = datetime.now()

    citas_creadas = 0
    lote_citas = []

    # Pre-calcular días festivos para patrones realistas
    festivos = []
    for year in range(fecha_inicio.year, fecha_fin.year + 1):
        # Algunos días festivos aproximados
        festivos.extend([
            datetime(year, 1, 1),   # Año nuevo
            datetime(year, 5, 1),   # Día del trabajo
            datetime(year, 7, 20),  # Independencia
            datetime(year, 12, 25), # Navidad
        ])

    for i in range(NUM_CITAS):
        # Generar fecha con patrones realistas
        fecha = fake.date_time_between(start_date=fecha_inicio, end_date=fecha_fin)

        # Evitar fines de semana para algunas especialidades (ajustar probabilidad)
        dia_semana = fecha.weekday()

        # Más citas en días laborables (lunes a viernes)
        if dia_semana >= 5:  # Sábado o domingo
            if random.random() > 0.2:  # 80% de cambiar a día laborable
                fecha = fecha - timedelta(days=random.randint(1, 2))

        # Evitar días festivos
        for festivo in festivos:
            if abs((fecha.date() - festivo.date()).days) < 2:
                fecha = fecha + timedelta(days=random.randint(2, 4))

        # Ajustar hora según el horario del médico (entre 8am y 5pm)
        hora = random.randint(8, 17)
        minuto = random.choice([0, 15, 30, 45])
        fecha = fecha.replace(hour=hora, minute=minuto, second=0)

        # Seleccionar paciente y médico
        paciente_id = random.choice(paciente_ids)
        medico_id, especialidad = random.choice(medico_data)

        # Seleccionar motivo
        motivo_data = random.choice(MOTIVOS_CONFIG)

        # Calcular duración con variación
        duracion_base = motivo_data['duracion_promedio']
        duracion_variacion = random.randint(-5, 10)
        duracion_estimada = max(15, duracion_base + duracion_variacion)

        # Para citas completadas, agregar duración real (con alguna variación)
        estado = random.choice(estados)
        duracion_real = None
        if estado == 'completada':
            duracion_real = duracion_estimada + random.randint(-10, 15)
            duracion_real = max(5, duracion_real)  # Mínimo 5 minutos

        # Generar datos para ML
        temperatura = round(random.uniform(15, 35), 1)  # Temperatura ambiente
        condicion_clima = random.choice(CONDICIONES_CLIMATICAS)

        # Historial de no-show basado en probabilidad
        historial_no_show = random.randint(0, 3) if random.random() > 0.8 else 0

        # Mapear día de la semana
        dia_semana_nombre = DIAS_SEMANA[fecha.weekday()]

        # Crear objeto cita
        cita = Cita(
            paciente_id=paciente_id,
            medico_id=medico_id,
            fecha_hora=fecha,
            duracion_estimada=duracion_estimada,
            duracion_real=duracion_real,
            motivo=motivo_data['motivo'],
            estado=estado,
            temperatura=temperatura,
            condiciones_climaticas=condicion_clima,
            dia_semana=dia_semana_nombre,
            historial_no_show=historial_no_show
        )

        lote_citas.append(cita)

        # Insertar en lotes
        if len(lote_citas) >= BATCH_SIZE:
            db.session.bulk_save_objects(lote_citas)
            db.session.commit()
            citas_creadas += len(lote_citas)
            print(f"  Progreso: {citas_creadas:,}/{NUM_CITAS:,} citas ({citas_creadas*100//NUM_CITAS}%)")
            lote_citas = []

    # Insertar lote final
    if lote_citas:
        db.session.bulk_save_objects(lote_citas)
        db.session.commit()
        citas_creadas += len(lote_citas)

    print(f"  {citas_creadas:,} citas creadas")
    return citas_creadas


def crear_triajes(pacientes):
    """Crea registros de triaje simulados"""
    print(f"Creando {NUM_TRIAGES} registros de triaje...")

    paciente_ids = [p.id for p in pacientes]

    triajes_creados = 0
    lote_triajes = []

    # Distribuir triajes en el último año
    fecha_inicio = datetime.now() - timedelta(days=365)
    fecha_fin = datetime.now()

    for i in range(NUM_TRIAGES):
        # Seleccionar paciente
        paciente_id = random.choice(paciente_ids)

        # Generar fecha aleatoria en el último año
        fecha_triaje = fake.date_time_between(start_date=fecha_inicio, end_date=fecha_fin)

        # Determinar nivel de urgencia (distribución: 70% verde, 20% amarillo, 10% rojo)
        rand_val = random.random()
        if rand_val < 0.7:
            nivel_urgencia = 'verde'
        elif rand_val < 0.9:
            nivel_urgencia = 'amarillo'
        else:
            nivel_urgencia = 'rojo'

        # Seleccionar síntomas según nivel de urgencia
        sintomas_lista = random.sample(SINTOMAS_CONFIG[nivel_urgencia], random.randint(1, 3))
        sintomas_texto = ', '.join(sintomas_lista)

        # Generar signos vitales según nivel de urgencia
        if nivel_urgencia == 'verde':
            presion_arterial = f"{random.randint(100, 130)}/{random.randint(60, 85)}"
            frecuencia_cardiaca = random.randint(60, 90)
            temperatura = round(random.uniform(36.0, 37.5), 1)
            saturacion_oxigeno = random.randint(95, 100)
        elif nivel_urgencia == 'amarillo':
            presion_arterial = f"{random.randint(130, 160)}/{random.randint(85, 100)}"
            frecuencia_cardiaca = random.randint(90, 120)
            temperatura = round(random.uniform(37.5, 39.5), 1)
            saturacion_oxigeno = random.randint(90, 95)
        else:  # rojo
            presion_arterial = f"{random.randint(160, 200)}/{random.randint(100, 120)}"
            frecuencia_cardiaca = random.randint(120, 180)
            temperatura = round(random.uniform(39.5, 41.0), 1)
            saturacion_oxigeno = random.randint(80, 90)

        triaje = Triaje(
            paciente_id=paciente_id,
            fecha_hora=fecha_triaje,
            sintomas=sintomas_texto,
            nivel_urgencia=nivel_urgencia,
            presion_arterial=presion_arterial,
            frecuencia_cardiaca=frecuencia_cardiaca,
            temperatura=temperatura,
            saturacion_oxigeno=saturacion_oxigeno,
            observaciones=fake.sentence() if random.random() > 0.5 else None
        )

        lote_triajes.append(triaje)

        # Insertar en lotes
        if len(lote_triajes) >= BATCH_SIZE:
            db.session.bulk_save_objects(lote_triajes)
            db.session.commit()
            triajes_creados += len(lote_triajes)
            print(f"  Progreso: {triajes_creados:,}/{NUM_TRIAGES:,} triajes ({triajes_creados*100//NUM_TRIAGES}%)")
            lote_triajes = []

    # Insertar lote final
    if lote_triajes:
        db.session.bulk_save_objects(lote_triajes)
        db.session.commit()
        triajes_creados += len(lote_triajes)

    print(f"  {triajes_creados:,} triajes creados")
    return triajes_creados


def mostrar_estadisticas():
    """Muestra estadísticas detalladas de los datos generados"""
    print("\n" + "=" * 60)
    print("ESTADÍSTICAS DETALLADAS")
    print("=" * 60)

    # Pacientes
    total_pacientes = Paciente.query.count()
    pacientes_activos = Paciente.query.filter_by(activo=True).count()
    print(f"Pacientes totales: {total_pacientes:,}")
    print(f"Pacientes activos: {pacientes_activos:,} ({pacientes_activos/total_pacientes*100:.1f}%)")

    # Médicos
    total_medicos = Medico.query.count()
    print(f"Médicos totales: {total_medicos:,}")

    # Distribución de especialidades
    print("\nMédicos por especialidad:")
    especialidades = {}
    for medico in Medico.query.all():
        especialidades[medico.especialidad] = especialidades.get(medico.especialidad, 0) + 1

    for especialidad, cantidad in sorted(especialidades.items(), key=lambda x: x[1], reverse=True):
        print(f"  - {especialidad}: {cantidad}")

    # Citas
    total_citas = Cita.query.count()
    print(f"\nCitas totales: {total_citas:,}")

    # Citas por estado
    estados = ['programada', 'confirmada', 'completada', 'cancelada', 'no_show']
    print("Citas por estado:")
    for estado in estados:
        count = Cita.query.filter_by(estado=estado).count()
        porcentaje = (count / total_citas * 100) if total_citas > 0 else 0
        print(f"  - {estado.capitalize()}: {count:,} ({porcentaje:.1f}%)")

    # Triajes
    total_triajes = Triaje.query.count()
    print(f"\nTriajes totales: {total_triajes:,}")

    # Triajes por nivel de urgencia
    print("Triajes por nivel de urgencia:")
    for nivel in ['verde', 'amarillo', 'rojo']:
        count = Triaje.query.filter_by(nivel_urgencia=nivel).count()
        porcentaje = (count / total_triajes * 100) if total_triajes > 0 else 0
        print(f"  - {nivel.capitalize()}: {count:,} ({porcentaje:.1f}%)")

    # Distribución de edad de pacientes
    print("\nDistribución de edad de pacientes:")
    edades = []
    for p in Paciente.query.all():
        try:
            edad = p.edad()
            edades.append(edad)
        except:
            continue

    if edades:
        bins = [0, 18, 30, 45, 60, 75, 90, 120]
        labels = ['0-18', '19-30', '31-45', '46-60', '61-75', '76-90', '91+']

        for i in range(len(bins)-1):
            count = sum(1 for edad in edades if bins[i] <= edad < bins[i+1])
            porcentaje = (count / len(edades) * 100) if edades else 0
            print(f"  - {labels[i]} años: {count:,} ({porcentaje:.1f}%)")

    print("=" * 60)


def main():
    """Función principal"""
    print("=" * 60)
    print("GENERADOR DE DATOS DE CLÍNICA SIMULADOS")
    print("=" * 60)
    print(f"Configuración:")
    print(f"  - Pacientes: {NUM_PACIENTES:,}")
    print(f"  - Médicos: {NUM_MEDICOS}")
    print(f"  - Citas: {NUM_CITAS:,}")
    print(f"  - Triajes: {NUM_TRIAGES:,}")
    print("=" * 60)

    app = create_app()

    with app.app_context():
        # Preguntar si limpiar datos
        respuesta = input("\n¿Desea eliminar los datos existentes? (s/n): ").lower()
        if respuesta == 's':
            limpiar_datos()
        elif respuesta == 'n':
            # Verificar si ya hay datos
            if Paciente.query.count() > 0:
                print("Usando datos existentes...")
                pacientes = Paciente.query.filter_by(activo=True).all()
                medicos = Medico.query.filter_by(activo=True).all()

                # Si no hay suficientes pacientes o médicos, crear más
                if len(pacientes) < NUM_PACIENTES * 0.5:
                    print(f"Creando {NUM_PACIENTES - len(pacientes)} pacientes adicionales...")
                    nuevos_pacientes = crear_pacientes()
                    pacientes.extend(nuevos_pacientes)

                if len(medicos) < NUM_MEDICOS * 0.5:
                    print("Creando médicos adicionales...")
                    nuevos_medicos = crear_medicos()
                    medicos.extend(nuevos_medicos)

                print("\n" + "-" * 40)
                print("Creando citas adicionales...")
                citas_actuales = Cita.query.count()
                if citas_actuales < NUM_CITAS:
                    crear_citas(pacientes, medicos)

                print("\nCreando triajes adicionales...")
                triajes_actuales = Triaje.query.count()
                if triajes_actuales < NUM_TRIAGES:
                    crear_triajes(pacientes)

                mostrar_estadisticas()
                return
            else:
                print("No hay datos existentes. Creando nuevos...")

        print("\n" + "-" * 40)

        # Crear pacientes
        print("Paso 1: Creando pacientes...")
        pacientes = crear_pacientes()

        # Crear médicos
        print("\nPaso 2: Creando médicos...")
        medicos = crear_medicos()

        print("\n" + "-" * 40)

        # Crear citas
        print("Paso 3: Creando citas...")
        crear_citas(pacientes, medicos)

        # Crear triajes
        print("\nPaso 4: Creando triajes...")
        crear_triajes(pacientes)

        # Mostrar estadísticas finales
        mostrar_estadisticas()

        print("\n¡Proceso completado exitosamente!")
        print("=" * 60)


if __name__ == '__main__':
    main()