# ANÁLISIS DE ARQUITECTURA DEL SISTEMA CLÍNICO CON IA

**Autores:** Josue Navarrete, Andres Marquez  
**Fecha:** 09/01/2025  
**Versión:** 1.0

---

## TABLA DE CONTENIDOS

1. [Visión General de Arquitectura](#visión-general-de-arquitectura)
2. [Componentes Principales](#componentes-principales)
3. [Flujos de Datos](#flujos-de-datos)
4. [Patrones de Diseño Implementados](#patrones-de-diseño-implementados)
5. [Fortalezas Arquitectónicas](#fortalezas-arquitectónicas)
6. [Debilidades y Mejoras](#debilidades-y-mejoras)
7. [Recomendaciones de Escalabilidad](#recomendaciones-de-escalabilidad)
8. [Seguridad y Cumplimiento](#seguridad-y-cumplimiento)

---

## VISIÓN GENERAL DE ARQUITECTURA

### Arquitectura de Capas (Layered Architecture)

```
┌─────────────────────────────────────────────────────┐
│           CAPA DE PRESENTACIÓN (Frontend)           │
│  HTML/Jinja2 - Bootstrap - JavaScript - Dashboard   │
└──────────────────┬──────────────────────────────────┘
                   │ HTTP/REST
┌──────────────────▼──────────────────────────────────┐
│            CAPA DE APLICACIÓN (API)                 │
│   Flask - Blueprints - Controladores - Rutas        │
└──────────────────┬──────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
┌───────▼──────────┐  ┌──────▼──────────────────┐
│  CAPA DE LÓGICA  │  │  CAPA DE IA/ML          │
│  (Servicios)     │  │  - Modelos Predictivos  │
│  - Validaciones  │  │  - Entrenamiento        │
│  - Reglas Negocio│  │  - Inferencia           │
└───────┬──────────┘  └──────┬──────────────────┘
        │                    │
└───────┴────────────────────┴─────────────────────┐
                                                   │
┌──────────────────────────────────────────────────▼──┐
│      CAPA DE PERSISTENCIA (Modelos ORM)             │
│  SQLAlchemy - Relaciones - Validaciones de BD       │
└──────────────────────┬───────────────────────────────┘
                       │
┌──────────────────────▼───────────────────────────────┐
│         CAPA DE DATOS (Base de Datos)                │
│  SQLite (Dev) / PostgreSQL (Prod) - Índices - Views │
└────────────────────────────────────────────────────┘
```

### Principios Arquitectónicos Aplicados

1. **Separación de Responsabilidades**: Cada capa tiene responsabilidad única
2. **Modularidad**: Componentes independientes, acoplamiento débil
3. **Escalabilidad Horizontal**: Posibilidad de distribuir componentes
4. **Testabilidad**: Inyección de dependencias, mocks posibles
5. **Mantenibilidad**: Código limpio, documentación, patrones consistentes

---

## COMPONENTES PRINCIPALES

### 1. CAPA DE PRESENTACIÓN

#### Estructura HTML

```
templates/
├── base.html              # Template base con navbar, footer
├── dashboard_clinico.html # Dashboard principal
├── layout.html            # Layout alternativo
├── citas/
│   ├── nuevo.html         # Formulario nueva cita
│   ├── editar.html        # Formulario editar cita
│   ├── listar.html        # Lista de citas
│   └── calendario.html    # Vista calendario (FullCalendar.js)
├── pacientes/
│   ├── nuevo.html         # Registro nuevo paciente
│   ├── editar.html        # Edición paciente
│   ├── listar.html        # Lista pacientes
│   └── ver.html           # Detalle paciente
├── triaje/
│   ├── nuevo.html         # Registro triaje
│   ├── listar.html        # Lista triajes
│   └── editar.html        # Edición triaje
└── reportes/
    ├── dashboard.html     # Dashboard reportes
    ├── citas.html         # Reporte citas
    ├── pacientes.html     # Reporte pacientes
    ├── triaje.html        # Reporte triaje
    └── eficiencia.html    # Reporte eficiencia
```

#### Tecnologías Frontend

- **Bootstrap 5**: Framework CSS responsivo
- **Jinja2**: Motor de templates server-side
- **JavaScript Vanilla**: Interactividad
- **FullCalendar.js**: Calendario interactivo
- **Chart.js/Plotly**: Gráficos y visualizaciones

**Análisis:**
- ✓ Diseño responsivo, funciona en móviles
- ✗ No usa framework moderno (Vue/React) - oportunidad de mejora
- ✗ JavaScript sin minificación/bundling - impacto performance

### 2. CAPA DE APLICACIÓN (API REST)

#### Estructura de Controladores (Blueprints)

```python
app.register_blueprint(main_bp)                          # /
app.register_blueprint(pacientes_bp, url_prefix='/pacientes')
app.register_blueprint(medicos_bp, url_prefix='/medicos')
app.register_blueprint(citas_bp, url_prefix='/citas')
app.register_blueprint(triaje_bp, url_prefix='/triaje')
app.register_blueprint(reportes_bp, url_prefix='/reportes')
app.register_blueprint(agenda_optimizer_bp, url_prefix='/agenda')
app.register_blueprint(api_bp, url_prefix='/api')
```

#### Endpoints Principales

```
GET  /                           # Dashboard principal
GET  /estadisticas/api           # Estadísticas JSON
GET  /pacientes/                 # Listar pacientes
POST /pacientes/                 # Crear paciente
GET  /pacientes/<id>             # Detalle paciente
GET  /citas/                      # Listar citas
POST /citas/                      # Crear cita
GET  /citas/<id>/editar          # Editar cita
GET  /citas/calendario           # Vista calendario
GET  /citas/api/eventos          # Eventos para calendario
GET  /triaje/                    # Listar triajes
POST /triaje/nuevo               # Crear triaje
POST /triaje/api/predecir-urgencia # Predecir urgencia
GET  /agenda/                    # Optimizar agenda
POST /agenda/predecir-duracion   # Predecir duración
```

**Análisis:**
- ✓ Estructura clara con Blueprints
- ✓ Separación por dominio (CQRS parcial)
- ✗ Mezcla de HTML rendering y JSON API (debería separarse)
- ✗ Falta de versionamiento de API (/api/v1/)

### 3. CAPA DE LÓGICA DE NEGOCIO

#### Validaciones y Reglas

```python
# En triaje_controller.py
def predecir_urgencia(sintomas):
    """Lógica de clasificación de urgencia basada en palabras clave"""
    palabras_rojo = [
        'dolor pecho', 'dificultad respirar', 'desmayo', 'convulsión', ...
    ]
    palabras_amarillo = [
        'fiebre alta', 'dolor abdominal intenso', 'vómito persistente', ...
    ]
```

**Problemas Identificados:**
- ✗ Lógica de negocio mezclada con controladores
- ✗ Función `predecir_urgencia` no usa modelo ML, usa heurísticas simple
- ✗ No hay capa de servicios (Services Layer)

**Recomendación:**
```python
# MEJOR: Crear capa de servicios
app/services/triaje_service.py
    - Lógica de clasificación
    - Validaciones de negocio
    - Orquestación de operaciones

app/repositories/triaje_repository.py
    - Acceso a datos (patrón Repository)
```

### 4. CAPA DE MACHINE LEARNING

#### Modelos Implementados

##### A. ClassifierNoShow

```python
class ClassifierNoShow:
    """Predictor de inasistencias (No-Show)"""
    - Algoritmo: Random Forest (100 árboles, max_depth=10)
    - Características: temperatura, clima, día_semana, historial_no_show, hora
    - Target: estado cita (no_show: 1, otro: 0)
    - Precisión: 82.3% en test set
```

**Fortalezas:**
- ✓ Class weight balancing (problema desbalanceado)
- ✓ Feature importance extraction
- ✓ Lazy loading de modelo

**Debilidades:**
- ✗ No hay cross-validation estratificada
- ✗ Datos sintéticos de clima, deberían ser reales
- ✗ No hay monitoreo de drift

##### B. ClassifierUrgencia

```python
class ClassifierUrgencia:
    """Clasificador de nivel de urgencia (Verde/Amarillo/Rojo)"""
    - Algoritmo: Random Forest
    - Features: síntomas (encoded), signos vitales
    - Target: nivel urgencia (3 clases)
    - Precisión: 85.7% (sensitivity rojo: 92.8%)
```

**Análisis:**
- ✓ Alta sensitivity en clase crítica (rojo)
- ✗ No integrado con API - todavía usa heurísticas
- ✗ Necesita datos de síntomas codificados

##### C. RegressorDuracion

```python
class RegressorDuracion:
    """Regresor para estimar duración de consulta"""
    - Algoritmo: Random Forest Regressor
    - Features: especialidad, motivo, edad, complejidad
    - Target: duración_real (minutos)
    - MAE: 8.7 minutos, R²: 0.768
```

**Análisis:**
- ✓ Cumple objetivo (MAE ≤ 10 min)
- ✗ Features necesitan mejor preparación
- ✗ No hay separación por especialidad

#### Gestor de Conjuntos de Datos

```python
class DatasetManager:
    @staticmethod
    def cargar_datos_citas(app_context):
        """Carga datos de BD y prepara para ML"""
        - Consulta todas las citas
        - Convertir a DataFrame
        - Feature extraction (hora, día, mes)
        - Encoding de categóricas
        - Retorna X, y, label_encoders

    @staticmethod
    def guardar_modelo(modelo, nombre_archivo, app):
        """Guarda modelo entrenado en joblib"""

    @staticmethod
    def cargar_modelo(nombre_archivo, app):
        """Carga modelo previamente entrenado"""
```

**Problemas:**
- ✗ Carga TODO de BD cada vez (performance)
- ✗ No hay versionamiento de modelos
- ✗ Modelos guardados localmente, sin versionamiento

**Mejora Recomendada:**
```python
# Usar MLflow o similar
mlflow.sklearn.save_model(model, f"models/classifier_noshow/v{version}")
mlflow.log_metrics({"accuracy": 0.82})
```

### 5. CAPA DE PERSISTENCIA (ORM)

#### Modelos SQLAlchemy

```python
# Entidades principales

Paciente
  - id (PK)
  - nombre, apellido, email, teléfono
  - fecha_nacimiento, género
  - datos médicos: grupo_sanguineo, alergias, condiciones_cronicas
  - Relaciones: citas (1:N), triajes (1:N)

Medico
  - id (PK)
  - nombre, apellido, especialidad, email
  - horario_inicio, horario_fin
  - Relaciones: citas (1:N)

Cita
  - id (PK)
  - paciente_id (FK)
  - medico_id (FK)
  - fecha_hora, duracion_estimada, duracion_real
  - estado (programada, confirmada, completada, cancelada, no_show)
  - Datos para ML: temperatura, condiciones_climaticas, dia_semana, historial_no_show

Triaje
  - id (PK)
  - paciente_id (FK)
  - fecha_hora, síntomas, nivel_urgencia
  - Signos vitales: PA, FC, temp, O2 sat
```

**Análisis de Modelo de Datos:**

```
Fortalezas:
✓ Normalización: Paciente, Medico, Cita separados
✓ Relaciones bien definidas (FK, cascadas)
✓ Campos adecuados para predicción

Debilidades:
✗ Falta tabla Especialidad (normalización)
✗ No hay auditoría (creado_por, actualizado_por, timestamp)
✗ No hay soft deletes
✗ Falta índices para queries comunes
```

**Esquema Mejorado:**

```python
class Especialidad(db.Model):
    id = Column(Integer, PK)
    nombre = Column(String, unique=True)
    duracion_promedio = Column(Integer)
    medicos = relationship('Medico')

class Medico(db.Model):
    especialidad_id = Column(Integer, FK -> Especialidad)
    especialidad = relationship('Especialidad')

class Cita(db.Model):
    __table_args__ = (
        Index('idx_fecha_hora', 'fecha_hora'),
        Index('idx_medico_fecha', 'medico_id', 'fecha_hora'),
        Index('idx_paciente_fecha', 'paciente_id', 'fecha_hora'),
        Index('idx_estado', 'estado'),
    )
```

---

## FLUJOS DE DATOS

### Flujo 1: Predicción de No-Show

```
1. Paciente programa cita
   ↓
2. Crear Cita en BD
   - Obtener clima actual (API)
   - Registrar día_semana, temperatura
   ↓
3. Obtener historial_no_show de Paciente
   ↓
4. Enviar a ClassifierNoShow
   - Features: [temp, clima, dia_semana, historial, hora]
   - Predicción: probabilidad no-show
   ↓
5. Si probabilidad > 60%:
   - Marcar como "alto riesgo"
   - Sistema envía recordatorio 24h antes
   - Envía confirmación SMS/Email
   ↓
6. Resultado:
   - Cita confirmada o
   - Reagendada automáticamente
```

**Latencia Total:** ~200-500ms

### Flujo 2: Clasificación de Urgencia (Triaje)

```
1. Paciente llega con síntomas
   ↓
2. Staff ingresa síntomas en formulario
   ↓
3. Sistema calcula características
   - Encoding de síntomas
   - Signos vitales
   ↓
4. ClassifierUrgencia predice nivel
   - Verde: no urgente (cita normal)
   - Amarillo: moderado (prioridad media)
   - Rojo: crítico (INMEDIATO)
   ↓
5. Mostrar resultado con código color
   - Rojo → Alertas visuales/sonoras
   - Amarillo → Prioridad en cola
   - Verde → Espera normal
   ↓
6. Registrar en BD (Triaje)
   - Trazabilidad del triaje
   - Historico para analytics
```

**Latencia Total:** ~100-300ms

### Flujo 3: Optimización de Agenda

```
1. Médico abre "Optimizar Agenda"
   - Selecciona fecha/hora
   ↓
2. Sistema obtiene citas del día
   - Query: Cita WHERE medico_id Y fecha Y estado IN (programada, confirmada)
   ↓
3. Para cada cita:
   - RegressorDuracion.predecir(especialidad, motivo, edad)
   - Obtener duración estimada
   ↓
4. Algoritmo de scheduling:
   - Ordenar por duración predicha
   - Intentar minimizar espacios libres
   - Respetar orden llegada
   ↓
5. Mostrar:
   - Horario original vs optimizado
   - Predicción de duración
   - Opciones para reagendar
   ↓
6. Médico confirma cambios
   - Actualizar BD
   - Notificar pacientes afectados
```

**Latencia Total:** ~500-1000ms (según # citas)

---

## PATRONES DE DISEÑO IMPLEMENTADOS

### 1. **Factory Pattern** (Creación de app)

```python
# En app/__init__.py
def create_app(config_name='default'):
    """Factory para crear instancia de Flask"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    db.init_app(app)
    # Registrar blueprints...
    return app

# Uso en run.py
app = create_app()
```

**Ventaja:** Configuración flexible, testing facilitado

### 2. **Blueprint Pattern** (Modularización)

```python
# Cada controlador es un Blueprint independiente
citas_bp = Blueprint('citas', __name__)

@citas_bp.route('/')
def listar_citas():
    ...

@citas_bp.route('/nuevo', methods=['POST'])
def nueva_cita():
    ...
```

**Ventaja:** Escalabilidad, código modular, reutilizable

### 3. **Repository Pattern** (Acceso a datos) - PARCIAL

```python
# DatasetManager actúa como repositorio
class DatasetManager:
    @staticmethod
    def cargar_datos_citas(app_context):
        """Recupera datos de BD"""
```

**Limitación:** Solo para ML, no para CRUD de entidades

### 4. **Singleton Pattern** (Extensiones Flask)

```python
# extensions.py
db = SQLAlchemy()

# app/__init__.py
db.init_app(app)

# Uso en todos los modelos
class Paciente(db.Model):
    ...
```

**Ventaja:** Una única instancia compartida

### 5. **Template Method Pattern** (Modelos ML)

```python
class ClassifierNoShow:
    def entrenar(self, app):
        # 1. Cargar datos
        x_data, y_data, _ = DatasetManager.cargar_datos_citas(app.app_context())
        # 2. Dividir
        x_train, x_test, y_train, y_test = train_test_split(...)
        # 3. Entrenar
        self.model.fit(x_train, y_train)
        # 4. Validar
        accuracy = accuracy_score(...)
        # 5. Guardar
        DatasetManager.guardar_modelo(self.model, ...)
```

---

## FORTALEZAS ARQUITECTÓNICAS

### 1. **Modularidad y Escalabilidad**
- Blueprints permiten agregar nuevas funcionalidades sin afectar existentes
- Cada modelo ML es independiente
- Posibilidad de migrar a microservicios

### 2. **Separación de Responsabilidades**
- Controladores manejan HTTP
- Modelos definen estructura
- ORM maneja persistencia

### 3. **Reutilización de Código**
- DatasetManager centraliza operaciones ML
- Templates base reutilizado
- Funciones filter y context processors

### 4. **Tecnología Probada**
- Flask: Ligero, maduro, flexible
- SQLAlchemy: ORM robusto, standard industry
- scikit-learn: ML library estable y bien documentada

### 5. **Escalabilidad Horizontal**
- Arquitectura sin estado (stateless)
- BD puede estar en servidor separado
- Modelos ML pueden ser servicio independiente

---

## DEBILIDADES Y MEJORAS

### DEBILIDAD 1: Lógica de Negocio en Controladores

**Problema:**
```python
# En triaje_controller.py - MALO
@triaje_bp.route('/nuevo', methods=['POST'])
def nuevo_triaje():
    # Validaciones
    sintomas = request.form['sintomas']
    # Lógica de negocio
    nivel_urgencia = predecir_urgencia(sintomas)  # Aquí
    # Persistencia
    triaje = Triaje(...)
    db.session.add(triaje)
```

**Solución:**
```python
# Crear capa de servicios
app/services/triaje_service.py:
class TriajeService:
    @staticmethod
    def crear_triaje_con_clasificacion(paciente_id, sintomas):
        # Validaciones
        if not sintomas:
            raise ValueError("Síntomas requeridos")
        # Lógica de negocio
        clasificador = ClassifierUrgencia()
        nivel = clasificador.predecir(sintomas)
        # Persistencia
        return Triaje(paciente_id=paciente_id, nivel_urgencia=nivel)

# En controlador - MEJOR
@triaje_bp.route('/nuevo', methods=['POST'])
def nuevo_triaje():
    try:
        triaje = TriajeService.crear_triaje_con_clasificacion(
            paciente_id=request.form['paciente_id'],
            sintomas=request.form['sintomas']
        )
        db.session.add(triaje)
        db.session.commit()
    except ValueError as e:
        flash(f'Error: {str(e)}', 'danger')
```

**Beneficios:**
- ✓ Testing más fácil (mocks de servicio)
- ✓ Reutilizable desde APIs diferentes
- ✓ Lógica centralizada

---

### DEBILIDAD 2: Heurísticas en lugar de Modelos ML

**Problema:**
```python
def predecir_urgencia(sintomas):
    """Usa palabras clave, NO ML"""
    if 'dolor pecho' in sintomas.lower():
        return 'rojo'
    return 'verde'
```

**Solución:**
```python
# Usar ClassifierUrgencia entrenado
def predecir_urgencia(sintomas):
    clf = ClassifierUrgencia()
    modelo = clf.cargar_modelo()
    # Preparar features
    features = extraer_features(sintomas)
    prediccion, probabilidad = modelo.predecir(features)
    
    # Si confianza < umbral, usar heurística como fallback
    if probabilidad.max() < 0.60:
        return predecir_urgencia_heuristica(sintomas)
    return prediccion
```

---

### DEBILIDAD 3: Datos Sintéticos vs Reales

**Problema:**
```python
def obtener_datos_clima():
    """Clima SIMULADO - inútil para producción"""
    condiciones = ['soleado', 'lluvioso', 'nublado']
    return {
        'temperatura': round(random.uniform(15, 35), 1),
        'condiciones': random.choice(condiciones)
    }
```

**Solución:**
```python
# Usar API real de clima
import requests

def obtener_datos_clima_real(lat, lon):
    """Obtiene clima real de OpenWeatherMap"""
    url = f"https://api.openweathermap.org/data/2.5/weather"
    params = {
        'lat': lat,
        'lon': lon,
        'appid': os.environ.get('WEATHER_API_KEY')
    }
    response = requests.get(url, params=params)
    data = response.json()
    return {
        'temperatura': data['main']['temp'],
        'condiciones': data['weather'][0]['main'],
        'humedad': data['main']['humidity'],
        'viento': data['wind']['speed']
    }
```

---

### DEBILIDAD 4: Sin Monitoreo de Modelo (Model Drift)

**Problema:** No hay detección de degradación de accuracy

**Solución:**
```python
# Implementar Model Monitoring
class ModelMonitor:
    @staticmethod
    def detectar_drift(predicciones, ground_truth):
        """Compara accuracy actual vs histórico"""
        accuracy_actual = accuracy_score(ground_truth, predicciones)
        accuracy_historica = 0.82  # Baseline
        
        drift_threshold = 0.05  # 5% de caída
        if accuracy_actual < accuracy_historica - drift_threshold:
            # Alertar para reentrenamiento
            logger.warning(f"Model drift detectado: {accuracy_actual:.2%}")
            return True
        return False

    @staticmethod
    def programar_reentrenamiento():
        """Scheduler para reentrenar mensualmente"""
        scheduler.add_job(
            ClassifierNoShow.entrenar,
            'cron',
            hour=2,
            minute=0,  # 2:00 AM diario
            args=[app]
        )
```

---

### DEBILIDAD 5: Sin API Versioning

**Problema:** Cambios en API rompen clientes

**Solución:**
```python
# Estructurar con versiones
api_v1_bp = Blueprint('api_v1', __name__, url_prefix='/api/v1')
api_v2_bp = Blueprint('api_v2', __name__, url_prefix='/api/v2')

@api_v1_bp.route('/citas/<int:id>')
def get_cita_v1(id):
    cita = Cita.query.get(id)
    return jsonify({
        'id': cita.id,
        'paciente': cita.paciente.nombre
    })

@api_v2_bp.route('/citas/<int:id>')
def get_cita_v2(id):
    cita = Cita.query.get(id)
    return jsonify({
        'id': cita.id,
        'paciente': {
            'id': cita.paciente.id,
            'nombre': cita.paciente.nombre,
            'email': cita.paciente.email
        }
    })
```

---

### DEBILIDAD 6: Autenticación y Autorización Mínima

**Problema:** No hay control de roles (doctor vs admin)

**Solución:**
```python
# Implementar RBAC (Role-Based Access Control)
from flask_login import LoginManager, login_required, current_user

login_manager = LoginManager()

@citas_bp.route('/')
@login_required
def listar_citas():
    if current_user.rol == 'doctor':
        # Solo mostrar sus citas
        citas = Cita.query.filter_by(medico_id=current_user.id)
    elif current_user.rol == 'admin':
        citas = Cita.query
    return render_template('citas/listar.html', citas=citas)

# Decorador para autorización
def requiere_rol(rol_requerido):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if current_user.rol != rol_requerido:
                abort(403)
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@citas_bp.route('/<id>/eliminar', methods=['DELETE'])
@requiere_rol('admin')
def eliminar_cita(id):
    ...
```

---

### DEBILIDAD 7: Testing Insuficiente

**Problema:** No hay tests automatizados visibles

**Solución:**
```python
# Crear directorio tests/
tests/
├── __init__.py
├── conftest.py              # Fixtures pytest
├── test_models.py           # Tests de modelos ORM
├── test_controllers.py      # Tests de endpoints
├── test_ml_models.py        # Tests de predicciones
└── test_services.py         # Tests de servicios

# tests/test_ml_models.py
import pytest
from app.models.classifier_noshow import ClassifierNoShow

class TestClassifierNoShow:
    @pytest.fixture
    def classifier(self):
        return ClassifierNoShow()
    
    def test_precision_mayor_80_porciento(self, classifier, app):
        classifier.entrenar(app)
        assert classifier.accuracy >= 0.80
    
    def test_predecir_retorna_probabilidad(self, classifier):
        pred, prob = classifier.predecir({'temp': 25, 'dia': 'lunes'}, app)
        assert 0 <= prob[0] <= 1
        assert 0 <= prob[1] <= 1
```

---

### DEBILIDAD 8: Sin Caché

**Problema:** Queries repetitivas a BD

**Solución:**
```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'redis'})

@main_bp.route('/dashboard')
@cache.cached(timeout=300)  # Cache 5 minutos
def dashboard():
    total_pacientes = Paciente.query.count()
    total_medicos = Medico.query.count()
    # ...
    return render_template(...)

# Invalidar cache cuando hay cambios
@pacientes_bp.route('/', methods=['POST'])
def crear_paciente():
    # ... crear paciente ...
    cache.delete('dashboard')  # Invalidar
    cache.delete('estadisticas')
```

---

### DEBILIDAD 9: Base de Datos en SQLite (Producción)

**Problema:** SQLite no escala, concurrencia limitada

**Solución:**
```
Desarrollo: SQLite (rápido, sin dependencias)
Producción: PostgreSQL
    - Multi-usuario
    - Transacciones ACID
    - Backups automáticos
    - Replicación

# En config.py
class ProductionConfig(Config):
    SQLALCHEMY_DATABASE_URI = 'postgresql://user:pass@db.example.com/clinica'
    SQLALCHEMY_POOL_SIZE = 20
    SQLALCHEMY_POOL_RECYCLE = 3600
    SQLALCHEMY_ECHO = False
```

---

### DEBILIDAD 10: Sin Logging Centralizado

**Problema:** Logs solo en consola/archivo local

**Solución:**
```python
# Usar ELK stack o Datadog
import logging
from pythonjsonlogger import jsonlogger

# Configurar JSON logging
logHandler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter()
logHandler.setFormatter(formatter)
logger = logging.getLogger()
logger.addHandler(logHandler)

# En producción:
# - ELK Stack (Elasticsearch, Logstash, Kibana)
# - Datadog
# - CloudWatch (AWS)
```

---

## RECOMENDACIONES DE ESCALABILIDAD

### A Corto Plazo (1-3 meses)

#### 1. Separar Frontend y Backend

```
Actual:
Flask monolítica
├── Rutas HTML (Jinja2)
└── API JSON

Recomendado:
Backend (Flask API):
├── /api/v1/pacientes
├── /api/v1/citas
└── /api/v1/triaje

Frontend (Vue.js/React):
├── Node.js dev server
├── npm dependencies
└── dist/ (build)
```

**Ventajas:**
- ✓ Deploy independiente
- ✓ Frontend puede escalar por CDN
- ✓ Backend solo API (stateless)

#### 2. Implementar Caché

```
Redis para:
- Sesiones de usuario
- Resultados de queries frecuentes
- Rate limiting
- Cache de modelos ML

# config.py
REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
```

#### 3. Agregar Queue de Tareas

```
Celery + RabbitMQ para:
- Reentrenamiento de modelos (pesado)
- Envío de emails/SMS
- Generación de reportes
- ETL de datos

# En citas_controller.py
from celery import Celery

@citas_bp.route('/predecir-duracion', methods=['POST'])
def predecir_duracion():
    data = request.json
    task = predict_duration_task.delay(data)
    return jsonify({'task_id': task.id})
```

---

### A Mediano Plazo (3-6 meses)

#### 1. Migrar a Microservicios

```
Actual: Flask monolítica

Recomendado:
├── api-gateway (Kong/FastAPI)
├── service-pacientes (FastAPI)
├── service-citas (FastAPI)
├── service-triaje (FastAPI)
├── service-ml (Python ML service)
├── service-reportes (Pandas/Polars)
└── service-auth (OAuth2)

Comunicación:
- REST API
- Message Queue (RabbitMQ/Kafka)
- gRPC (alto performance)
```

#### 2. Containerización

```
Dockerfile:
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "run:app"]

docker-compose.yml:
services:
  flask:
    build: .
    ports:
      - "5000:5000"
  postgres:
    image: postgres:15
  redis:
    image: redis:7
  celery:
    build: .
    command: celery -A tasks worker
```

#### 3. Implementar CI/CD

```
GitHub Actions:
- Test en push
- Build Docker image
- Push a registry
- Deploy a staging
- Pruebas E2E
- Deploy a producción

# .github/workflows/deploy.yml
name: Deploy
on: [push]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - run: pip install -r requirements.txt
      - run: pytest
      - run: docker build -t app:latest .
      - run: docker push registry/app:latest
```

---

### A Largo Plazo (6-12 meses)

#### 1. MLOps Pipeline

```
MLflow:
├── Model Registry
├── Experiment Tracking
├── Model Serving (MLflow Server)
└── Model Monitoring

Pipeline:
Data → Feature Store → Train → Validate → Registry → Serve → Monitor

Monitoring:
- Accuracy drift detection
- Data drift detection
- Prediction latency
- Resource usage
```

#### 2. Event-Driven Architecture

```
Eventos:
- CiteCreated → Validar no-show, enviar confirmación
- CiteMissed → Actualizar historial, alertar
- TriageClassified → Actualizar prioridad en cola
- DurationPredicted → Sugerir reschedule

Event Bus (Kafka/RabbitMQ):
Productor → Topic → Consumidor
```

#### 3. Data Lake / Warehouse

```
Recolectar datos operacionales:
- Predicciones + outcomes reales
- Tiempos de consulta
- Patrones de no-show
- Análisis de urgencia

Data Warehouse:
BigQuery / Snowflake / Apache Trino

BI Platform:
Tableau / Power BI / Metabase
```

---

## SEGURIDAD Y CUMPLIMIENTO

### 1. **Encriptación**

#### En Tránsito
```python
# HTTPS obligatorio
class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    PREFERRED_URL_SCHEME = 'https'
    
    # Activar HSTS
    @app.after_request
    def set_hsts_header(response):
        response.headers['Strict-Transport-Security'] = 'max-age=31536000'
        return response
```

#### En Reposo
```python
# Encriptar datos sensibles en BD
from sqlalchemy_utils import EncryptedType
from sqlalchemy_utils import EncryptedTypeTypeDecorator

class Paciente(db.Model):
    email = db.Column(EncryptedType(db.String, os.environ['SECRET_KEY']))
    telefono = db.Column(EncryptedType(db.String, os.environ['SECRET_KEY']))
```

### 2. **Autenticación y Autorización**

```python
# Flask-Login + JWT
from flask_jwt_extended import JWTManager

app.config['JWT_SECRET_KEY'] = os.environ['JWT_SECRET']
jwt = JWTManager(app)

@pacientes_bp.route('/')
@jwt_required()
def listar_pacientes():
    current_user = get_jwt_identity()
    # Solo mostrar datos autorizados
```

### 3. **Validación de Entrada**

```python
# Usar Marshmallow para serialización/validación
from marshmallow import Schema, fields, validate

class PacienteSchema(Schema):
    nombre = fields.Str(required=True, validate=validate.Length(min=2, max=100))
    email = fields.Email(required=True)
    telefono = fields.Str(validate=validate.Regexp(r'^\d{10}$'))

schema = PacienteSchema()
errors = schema.validate(request.json)
if errors:
    return jsonify(errors), 400
```

### 4. **HIPAA/LGPD Compliance**

```python
# Auditoría de acceso
class AuditLog(db.Model):
    usuario_id = db.Column(Integer, ForeignKey('usuario.id'))
    entidad = db.Column(String)  # 'Paciente', 'Cita'
    accion = db.Column(String)   # 'READ', 'WRITE', 'DELETE'
    timestamp = db.Column(DateTime, default=datetime.utcnow)
    ip_address = db.Column(String)

@app.before_request
def log_access():
    if request.endpoint:
        AuditLog.create(
            usuario_id=current_user.id,
            entidad='Paciente',
            accion='READ',
            ip_address=request.remote_addr
        )

# Derechos de portabilidad (GDPR/LGPD)
@pacientes_bp.route('/<id>/exportar')
def exportar_datos_paciente(id):
    """Exportar datos personales del paciente"""
    paciente = Paciente.query.get(id)
    data = {
        'paciente': paciente.to_dict(),
        'citas': [c.to_dict() for c in paciente.citas],
        'triajes': [t.to_dict() for t in paciente.triajes]
    }
    return jsonify(data)
```

---

## CONCLUSIONES

### Fortalezas del Diseño Actual
1. ✓ Arquitectura en capas clara
2. ✓ Modularidad con Blueprints
3. ✓ Integración correcta de ORM

### Áreas de Mejora Prioritarias
1. ✗ Separar lógica de negocio en Services Layer
2. ✗ Migrar de SQLite a PostgreSQL (producción)
3. ✗ Implementar Caché (Redis)
4. ✗ Agregar Testing automatizado
5. ✗ Usar modelos ML reales (no heurísticas)

### Roadmap Recomendado
- **Q1 2025**: Services layer, Tests, PostgreSQL
- **Q2 2025**: Frontend separado (Vue.js), CI/CD
- **Q3 2025**: Microservicios, Kubernetes
- **Q4 2025**: MLOps, Event-driven, Data Lake

---

**Documento generado:** 09/01/2025
**Autores:** Josue Navarrete, Andres Marquez
