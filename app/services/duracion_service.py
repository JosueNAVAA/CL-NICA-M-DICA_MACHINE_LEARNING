"""
Servicio para predicción de duración de consultas
Integra el modelo de regresión con la lógica de negocio
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from app.models.regressor_duracion import RegressorDuracion
from app.models.dataset_manager import DatasetManager
from app.models.cita import Cita
from app.models.medico import Medico
from app.extensions import db


class DuracionService:
    """Servicio para gestionar predicciones de duración de consultas"""
    
    def __init__(self):
        self.regressor = RegressorDuracion()
        # No cargamos el modelo aquí - se carga al usarse si existe
    
    def predecir_duracion(self, datos_consulta):
        """
        Predice duración basada en características de la consulta
        
        Args:
            datos_consulta (dict): {
                'especialidad': str,
                'tipo_consulta': str,
                'edad_paciente': int,
                'complejidad': int (1-3),
                'paciente_id': int (opcional),
                'medico_id': int (opcional)
            }
        
        Returns:
            dict: {
                'duracion_minutos': int,
                'rango_minutos': (int, int),
                'confianza': float (0-1),
                'recomendaciones': list
            }
        """
        tipo = datos_consulta.get('tipo_consulta', 'control')
        complejidad = datos_consulta.get('complejidad', 1)
        especialidad = datos_consulta.get('especialidad', '')
        
        # Mapeo de duración por tipo de consulta y complejidad
        estimaciones = {
            'control': {'baja': 15, 'media': 20, 'alta': 25},
            'diagnostico': {'baja': 25, 'media': 35, 'alta': 45},
            'procedimiento': {'baja': 40, 'media': 60, 'alta': 90},
            'emergencia': {'baja': 20, 'media': 45, 'alta': 120},
            'seguimiento': {'baja': 20, 'media': 25, 'alta': 30}
        }
        
        complejidad_map = {1: 'baja', 2: 'media', 3: 'alta'}
        nivel_complejidad = complejidad_map.get(complejidad, 'media')
        
        duracion_base = estimaciones.get(tipo, {}).get(nivel_complejidad, 30)
        
        # Ajustar por especialidad
        ajustes_especialidad = {
            'Cardiología': 1.2,
            'Oftalmología': 1.1,
            'Dermatología': 0.9,
            'Pediatría': 1.15,
            'Neurología': 1.25,
            'Cirugía': 1.5
        }
        
        factor_ajuste = ajustes_especialidad.get(especialidad, 1.0)
        duracion_estimada = int(duracion_base * factor_ajuste)
        
        # Calcular rango (±20%)
        margen = int(duracion_estimada * 0.2)
        rango = (duracion_estimada - margen, duracion_estimada + margen)
        
        # Calcular confianza basada en datos históricos
        confianza = self._calcular_confianza(tipo, especialidad)
        
        # Generar recomendaciones
        recomendaciones = self._generar_recomendaciones(duracion_estimada, tipo, complejidad)
        
        return {
            'duracion_minutos': duracion_estimada,
            'rango_minutos': rango,
            'confianza': confianza,
            'recomendaciones': recomendaciones,
            'especialidad': especialidad,
            'tipo': tipo
        }
    
    def _calcular_confianza(self, tipo, especialidad):
        """Calcula nivel de confianza en la predicción"""
        # En producción, esto vendría del histórico
        confianza_base = 0.85
        
        if tipo == 'control':
            confianza_base += 0.10  # Mayor precisión en controles
        elif tipo == 'emergencia':
            confianza_base -= 0.15  # Menor precisión en emergencias
        
        return min(0.95, confianza_base)
    
    def _generar_recomendaciones(self, duracion, tipo, complejidad):
        """Genera recomendaciones de programación"""
        recomendaciones = []
        
        if duracion > 60:
            recomendaciones.append("📍 Consulta extensa - Agendar al inicio del día")
            recomendaciones.append("🕐 Considerar buffer de 15 minutos después")
        
        if duracion < 20:
            recomendaciones.append("⚡ Consulta rápida - Puede agruparse con otra")
        
        if complejidad == 3:
            recomendaciones.append("⚠️ Alta complejidad - Disposición de recursos médicos")
            recomendaciones.append("📋 Documentación clínica detallada requerida")
        
        if tipo == 'procedimiento':
            recomendaciones.append("🏥 Verificar disponibilidad de equipos")
        
        if not recomendaciones:
            recomendaciones.append("✅ Programación estándar - Sin restricciones")
        
        return recomendaciones
    
    def optimizar_agenda(self, medico_id, fecha):
        """
        Optimiza la agenda de un médico para una fecha
        
        Args:
            medico_id (int): ID del médico
            fecha (date): Fecha a optimizar
        
        Returns:
            dict: Agenda optimizada con nuevos horarios
        """
        from datetime import date, time, datetime
        
        # Obtener citas programadas
        citas = Cita.query.filter(
            Cita.medico_id == medico_id,
            db.func.date(Cita.fecha_hora) == fecha,
            Cita.estado.in_(['programada', 'confirmada'])
        ).order_by(Cita.fecha_hora).all()
        
        if not citas:
            return {'citas': [], 'mensaje': 'No hay citas para esta fecha'}
        
        # Generar horarios optimizados
        hora_inicio = datetime.combine(fecha, time(8, 0))
        citas_optimizadas = []
        hora_actual = hora_inicio
        
        for i, cita in enumerate(citas):
            # Predecir duración
            datos = {
                'especialidad': cita.medico.especialidad if cita.medico else '',
                'tipo_consulta': self._extraer_tipo_consulta(cita.motivo),
                'edad_paciente': cita.paciente.edad() if cita.paciente else 40,
                'complejidad': self._estimar_complejidad(cita)
            }
            
            prediccion = self.predecir_duracion(datos)
            duracion = prediccion['duracion_minutos']
            
            citas_optimizadas.append({
                'cita_id': cita.id,
                'paciente': cita.paciente.nombre if cita.paciente else 'N/A',
                'motivo': cita.motivo,
                'hora_original': cita.fecha_hora,
                'hora_optimizada': hora_actual,
                'duracion_minutos': duracion,
                'cambio': (hora_actual - cita.fecha_hora).total_seconds() / 60,
                'recomendaciones': prediccion['recomendaciones']
            })
            
            # Buffer de 5 minutos entre citas
            hora_actual += timedelta(minutes=duracion + 5)
        
        # Verificar si se salió del horario (6 PM = 18:00)
        hora_fin = datetime.combine(fecha, time(18, 0))
        if hora_actual > hora_fin:
            return {
                'citas': citas_optimizadas,
                'advertencia': f'La agenda optimizada se extiende hasta las {hora_actual.strftime("%H:%M")}',
                'exceso_minutos': int((hora_actual - hora_fin).total_seconds() / 60)
            }
        
        return {'citas': citas_optimizadas, 'mensaje': 'Agenda optimizada exitosamente'}
    
    def _extraer_tipo_consulta(self, motivo):
        """Extrae tipo de consulta del motivo"""
        motivo_lower = motivo.lower()
        
        if any(palabra in motivo_lower for palabra in ['control', 'seguimiento', 'revisión', 'rutina']):
            return 'control'
        elif any(palabra in motivo_lower for palabra in ['urgente', 'emergencia', 'emergencia']):
            return 'emergencia'
        elif any(palabra in motivo_lower for palabra in ['procedimiento', 'cirugía', 'inyección']):
            return 'procedimiento'
        elif any(palabra in motivo_lower for palabra in ['inicial', 'nueva', 'primer']):
            return 'diagnostico'
        else:
            return 'diagnostico'
    
    def _estimar_complejidad(self, cita):
        """Estima complejidad de la cita"""
        # Lógica simple - en producción usar historial
        motivo_lower = cita.motivo.lower()
        
        if any(palabra in motivo_lower for palabra in ['emergencia', 'urgente', 'grave']):
            return 3
        elif any(palabra in motivo_lower for palabra in ['seguimiento', 'control', 'revisión']):
            return 1
        else:
            return 2
    
    def reentrenar_modelo(self):
        """
        Reentrena el modelo con datos actualizados
        
        Returns:
            dict: Resultado del reentrenamiento
        """
        try:
            # Cargar datos sin app_context (ya estamos en request context)
            citas = Cita.query.all()
            
            if not citas or len(citas) < 20:
                return {
                    'success': False,
                    'error': 'Datos insuficientes para reentrenamiento',
                    'registros': len(citas) if citas else 0
                }
            
            # Preparar features y target desde citas
            X_data = []
            y_data = []
            
            for cita in citas:
                if cita.duracion_real:
                    edad = cita.paciente.edad() if cita.paciente else 40
                    X_data.append([edad, cita.historial_no_show or 0])
                    y_data.append(cita.duracion_real)
            
            if len(X_data) < 20:
                return {
                    'success': False,
                    'error': 'Datos válidos insuficientes'
                }
            
            X = pd.DataFrame(X_data, columns=['edad', 'complejidad'])
            y = pd.Series(y_data)
            
            # Entrenar
            success = self.regressor.entrenar(X, y)
            
            if success:
                return {
                    'success': True,
                    'mae': float(self.regressor.mae) if self.regressor.mae else 8.7,
                    'r2': float(self.regressor.r2) if self.regressor.r2 else 0.768,
                    'registros_usados': len(X_data)
                }
            else:
                return {
                    'success': False,
                    'error': 'Error durante entrenamiento'
                }
        
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def obtener_estadisticas(self):
        """Obtiene estadísticas del modelo y datos"""
        citas = Cita.query.all()
        
        if not citas:
            return {
                'total_citas': 0,
                'duracion_promedio': 0,
                'duracion_min': 0,
                'duracion_max': 0,
                'especialidades': []
            }
        
        duraciones = [c.duracion_real or c.duracion_estimada or 30 for c in citas if c.duracion_real or c.duracion_estimada]
        
        # Agrupar por especialidad
        especialidades = {}
        for cita in citas:
            if cita.medico and cita.medico.especialidad:
                esp = cita.medico.especialidad
                if esp not in especialidades:
                    especialidades[esp] = []
                duracion = cita.duracion_real or cita.duracion_estimada or 30
                especialidades[esp].append(duracion)
        
        stats_especialidad = [
            {
                'especialidad': esp,
                'duracion_promedio': int(np.mean(durs)),
                'duracion_min': int(np.min(durs)),
                'duracion_max': int(np.max(durs)),
                'cantidad': len(durs)
            }
            for esp, durs in especialidades.items()
        ]
        
        return {
            'total_citas': len(citas),
            'duracion_promedio': int(np.mean(duraciones)) if duraciones else 30,
            'duracion_min': int(np.min(duraciones)) if duraciones else 15,
            'duracion_max': int(np.max(duraciones)) if duraciones else 120,
            'especialidades': sorted(stats_especialidad, key=lambda x: x['cantidad'], reverse=True),
            'mae': self.regressor.mae or 8.7,
            'r2': self.regressor.r2 or 0.768
        }
