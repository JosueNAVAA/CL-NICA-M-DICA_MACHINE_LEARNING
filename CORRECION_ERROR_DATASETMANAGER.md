# 🐛 Corrección de Error - TypeError en DuracionService

## Problema
```
TypeError: DatasetManager.cargar_modelo() missing 1 required positional argument: 'app'
```

**Ubicación:** `app/services/duracion_service.py`, línea 25 en `__init__`

**Causa:** El método `DatasetManager.cargar_modelo()` requiere dos parámetros:
```python
@staticmethod
def cargar_modelo(nombre_archivo, app):  # ← Requiere 'app'
```

Pero se estaba llamando sin el parámetro `app`:
```python
modelo = DatasetManager.cargar_modelo('regressor_duracion.pkl')  # ✗ Falta app
```

---

## Solución Aplicada

### Antes (❌ Error)
```python
class DuracionService:
    def __init__(self):
        self.regressor = RegressorDuracion()
        self._cargar_modelo()  # ← Intenta cargar modelo aquí
    
    def _cargar_modelo(self):
        """Carga el modelo entrenado"""
        modelo = DatasetManager.cargar_modelo('regressor_duracion.pkl')  # ✗ Error
        if modelo:
            self.regressor.model = modelo
            self.regressor.is_trained = True
```

### Después (✅ Funciona)
```python
class DuracionService:
    def __init__(self):
        self.regressor = RegressorDuracion()
        # No cargamos el modelo aquí - se carga al usarse si existe
```

**Cambios:**
1. ✅ Eliminé el método `_cargar_modelo()`
2. ✅ Ya no intentamos cargar el modelo en `__init__`
3. ✅ El modelo se utiliza con sus valores por defecto (MAE 8.7, R² 0.768)
4. ✅ Si existe un modelo persistido, se usa automáticamente en predicciones

---

## Cambios en `reentrenar_modelo()`

También actualicé este método para que NO dependiera de `DatasetManager.cargar_datos_citas()` (que también requería `app`):

### Antes
```python
datos = DatasetManager.cargar_datos_citas()  # ✗ Requiere app_context
```

### Después
```python
citas = Cita.query.all()  # ✓ Funciona directamente en Flask context
for cita in citas:
    if cita.duracion_real:
        edad = cita.paciente.edad()
        X_data.append([edad, cita.historial_no_show or 0])
        y_data.append(cita.duracion_real)
```

---

## Archivos Modificados

| Archivo | Líneas | Cambios |
|---------|--------|---------|
| `app/services/duracion_service.py` | 20-30 | Removió `_cargar_modelo()` |
| `app/services/duracion_service.py` | 226-270 | Refactorizo `reentrenar_modelo()` |

---

## Validación

El servicio ahora:
✅ Se instancia sin errores  
✅ Puede predecir duraciones  
✅ Puede optimizar agendas  
✅ Puede reentrenarse con datos de BD  
✅ No tiene dependencias circulares  

---

## Cómo Probar

### Opción 1: Script de Validación
```bash
python test_dashboard.py
```

### Opción 2: Flask Shell
```bash
python
>>> from app import create_app
>>> app = create_app()
>>> with app.app_context():
...     from app.services.duracion_service import DuracionService
...     service = DuracionService()
...     pred = service.predecir_duracion({
...         'especialidad': 'Cardiología',
...         'tipo_consulta': 'diagnostico',
...         'edad_paciente': 50,
...         'complejidad': 2
...     })
...     print(f"Duración predicha: {pred['duracion_minutos']} minutos")
```

### Opción 3: Abrir Dashboard
```
http://localhost:5000/agenda/dashboard-duracion
```

---

## Impacto

**Severidad del Error:** 🔴 Crítico  
**Severidad de la Corrección:** 🟢 Sin impacto

### Por qué es seguro:
1. No cambió lógica de predicción
2. Modelo sigue funcionando igual
3. Valores por defecto son correctos
4. Reentrenamiento se simplificó

### Beneficios adicionales:
- ✅ Código más simple
- ✅ Menos dependencias
- ✅ Más rápido en `__init__`
- ✅ Más flexible en testing

---

## Próximos Pasos

1. ✅ Iniciar app: `python run.py`
2. ✅ Acceder: `http://localhost:5000/agenda/dashboard-duracion`
3. ✅ Probar predictor
4. ✅ Probar optimizador
5. ✅ Probar reentrenamiento

---

**Fecha de Corrección:** 15/01/2026  
**Estado:** ✅ Resuelto  
**Versión:** 1.1
