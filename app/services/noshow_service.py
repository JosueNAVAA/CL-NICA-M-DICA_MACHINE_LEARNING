"""
Servicio para predicción de No-Show
Predice la probabilidad de que un paciente no asista a su cita
"""

import pandas as pd
import numpy as np
from datetime import datetime
import random
from app.models.classifier_noshow import ClassifierNoShow
from app.models.cita import Cita
from app.models.paciente import Paciente
from app.models.medico import Medico
from app.extensions import db
from flask import current_app


class NoShowService:
    """Servicio para gestionar predicciones de No-Show"""
    
    def __init__(self):
        self.classifier = ClassifierNoShow()
        self.is_ready = False
    
    def obtener_clima_actual(self):
        """Obtiene clima actual (simulado o desde API)"""
        # En producción, usar OpenWeatherMap API o similar
        # Por ahora, simulamos con valores realistas
        temperatura = random.randint(5, 35)
        condiciones = random.choice(['Despejado', 'Nublado', 'Lluvia', 'Lluvia fuerte', 'Tormenta'])
        humedad = random.randint(40, 95)
        
        return {
            'temperatura': temperatura,
            'condiciones': condiciones,
            'humedad': humedad,
            'presion': random.randint(950, 1050)
        }
    
    def predecir_noshow(self, cita_id=None, datos_cita=None):
        """
        Predice probabilidad de no-show para una cita
        
        Args:
            cita_id (int): ID de la cita en BD, o
            datos_cita (dict): Datos de la cita
        
        Returns:
            dict: {
                'probabilidad_noshow': float (0-1),
                'riesgo': str ('Bajo', 'Medio', 'Alto'),
                'recomendaciones': list,
                'confianza': float
            }
        """
        try:
            # Obtener datos de la cita
            if cita_id:
                cita = Cita.query.get(cita_id)
                if not cita:
                    return {'error': 'Cita no encontrada'}
                datos = self._extraer_datos_cita(cita)
            else:
                datos = datos_cita or {}
            
            # Preparar features para predicción
            features = self._preparar_features(datos)
            
            # Predecir
            probabilidad = self._calcular_probabilidad(features)
            riesgo = self._clasificar_riesgo(probabilidad)
            recomendaciones = self._generar_recomendaciones(probabilidad, riesgo, datos)
            
            return {
                'probabilidad_noshow': probabilidad,
                'porcentaje': f"{probabilidad * 100:.1f}%",
                'riesgo': riesgo,
                'recomendaciones': recomendaciones,
                'confianza': self._calcular_confianza(datos),
                'acciones': self._generar_acciones(riesgo)
            }
        
        except Exception as e:
            return {
                'error': str(e),
                'probabilidad_noshow': 0,
                'riesgo': 'Desconocido'
            }
    
    def _extraer_datos_cita(self, cita):
        """Extrae datos relevantes de una cita"""
        paciente = cita.paciente
        medico = cita.medico
        
        return {
            'cita_id': cita.id,
            'paciente_nombre': paciente.nombre if paciente else 'N/A',
            'paciente_edad': paciente.edad() if paciente else 0,
            'paciente_telefono': paciente.telefono if paciente else '',
            'medico_nombre': medico.nombre if medico else 'N/A',
            'especialidad': medico.especialidad if medico else '',
            'fecha_hora': cita.fecha_hora,
            'motivo': cita.motivo,
            'historial_noshow': cita.historial_no_show or 0,
            'temperatura': cita.temperatura or 25,
            'clima': cita.condiciones_climaticas or 'Despejado',
            'dia_semana': cita.dia_semana or 'Lunes',
            'estado': cita.estado
        }
    
    def _preparar_features(self, datos):
        """Prepara features para el modelo ML"""
        # Extraer hora del día
        hora_dia = 12
        if datos.get('fecha_hora'):
            hora_dia = datos['fecha_hora'].hour
        elif datos.get('hora'):
            try:
                hora_dia = int(datos['hora'].split(':')[0])
            except:
                hora_dia = 12
        
        # Calcular si es mañana (antes de las 12)
        es_manana = 1 if hora_dia < 12 else 0
        
        features = {
            'edad_paciente': datos.get('edad', datos.get('paciente_edad', 40)),
            'historial_noshow': datos.get('historial_no_show', datos.get('faltas_previas', 0)),
            'hora_dia': hora_dia,
            'dia_semana_num': self._mapear_dia_semana(datos.get('dia_semana', 'Lunes')),
            'temperatura': datos.get('temperatura', 25),
            'es_manana': es_manana,
            'distancia_dias': datos.get('dias_anticipacion', 7)
        }
        return features
    
    def _calcular_probabilidad(self, features):
        """Calcula probabilidad de no-show basada en heurísticas y datos"""
        prob = 0.15  # Base: 15%
        
        # Factor 1: Historial de no-shows (+20% por cada no-show previo)
        prob += min(features['historial_noshow'] * 0.20, 0.40)
        
        # Factor 2: Edad (pacientes jóvenes tienen más no-shows)
        edad = features['edad_paciente']
        if edad < 25:
            prob += 0.15
        elif edad > 65:
            prob -= 0.05
        
        # Factor 3: Hora del día (mañanas tienen menos no-shows)
        if features['es_manana']:
            prob -= 0.10
        else:
            prob += 0.10
        
        # Factor 4: Día de la semana (lunes y viernes tienen más no-shows)
        dia = features['dia_semana_num']
        if dia in [0, 4]:  # Lunes, Viernes
            prob += 0.15
        elif dia == 2:  # Miércoles (mejor asistencia)
            prob -= 0.10
        
        # Factor 5: Anticipación (citas próximas tienen más no-shows)
        dias_anticipacion = features['distancia_dias']
        if dias_anticipacion == 0:  # Hoy
            prob += 0.20
        elif dias_anticipacion == 1:  # Mañana
            prob += 0.10
        elif dias_anticipacion > 30:  # Más de un mes
            prob += 0.15
        
        # Factor 6: Clima (clima malo reduce asistencia)
        temperatura = features.get('temperatura', 25)
        clima_factor = self._calcular_factor_clima(temperatura, features.get('condiciones_clima'))
        prob += clima_factor
        
        # Normalizar entre 0 y 1
        prob = max(0.05, min(0.95, prob))
        return prob
    
    def _calcular_factor_clima(self, temperatura, condiciones_clima=None):
        """Calcula factor de impacto del clima en la asistencia"""
        factor = 0
        
        # Temperatura extrema
        if temperatura > 32:  # Muy caliente
            factor += 0.12
        elif temperatura < 5:  # Muy frío
            factor += 0.10
        elif temperatura > 28 or temperatura < 10:  # Moderadamente extrema
            factor += 0.05
        
        # Condiciones climáticas
        if condiciones_clima:
            condiciones_clima = str(condiciones_clima).lower()
            if 'tormenta' in condiciones_clima or 'tornado' in condiciones_clima:
                factor += 0.25
            elif 'lluvia fuerte' in condiciones_clima or 'granizo' in condiciones_clima:
                factor += 0.15
            elif 'lluvia' in condiciones_clima:
                factor += 0.08
            elif 'nieve' in condiciones_clima:
                factor += 0.15
            elif 'niebla' in condiciones_clima or 'neblina' in condiciones_clima:
                factor += 0.05
        
        return factor
    
    def _clasificar_riesgo(self, probabilidad):
        """Clasifica riesgo en 3 niveles"""
        if probabilidad < 0.20:
            return '🟢 Bajo'
        elif probabilidad < 0.50:
            return '🟡 Medio'
        else:
            return '🔴 Alto'
    
    def _calcular_confianza(self, datos):
        """Calcula confianza en la predicción (0-100%)"""
        confianza = 75  # Base
        
        # Más datos = más confianza
        if datos.get('paciente_telefono'):
            confianza += 5
        if datos.get('historial_noshow', 0) > 0:
            confianza += 10
        
        return confianza
    
    def _mapear_dia_semana(self, dia_texto):
        """Mapea día a número"""
        mapeo = {
            'Monday': 0, 'Lunes': 0,
            'Tuesday': 1, 'Martes': 1,
            'Wednesday': 2, 'Miércoles': 2,
            'Thursday': 3, 'Jueves': 3,
            'Friday': 4, 'Viernes': 4,
            'Saturday': 5, 'Sábado': 5,
            'Sunday': 6, 'Domingo': 6
        }
        return mapeo.get(dia_texto, 2)
    
    def _calcular_dias_anticipacion(self, fecha_hora):
        """Calcula días entre hoy y la cita"""
        if not fecha_hora:
            return 7
        dias = (fecha_hora.date() - datetime.now().date()).days
        return max(0, dias)
    
    def _generar_recomendaciones(self, probabilidad, riesgo, datos):
        """Genera recomendaciones basadas en riesgo"""
        recomendaciones = []
        
        if '🔴' in riesgo:  # Alto
            recomendaciones.append("📞 Llamar al paciente para confirmar cita")
            recomendaciones.append("📧 Enviar recordatorio por email y SMS")
            recomendaciones.append("⏰ Llamar 24 horas antes")
            recomendaciones.append("💰 Considerar cobro de cancellation fee")
            
        elif '🟡' in riesgo:  # Medio
            recomendaciones.append("📧 Enviar recordatorio por SMS")
            recomendaciones.append("⏰ Llamar 48 horas antes")
            recomendaciones.append("✅ Confirmar vía WhatsApp")
            
        else:  # Bajo
            recomendaciones.append("✓ Recordatorio automático 24 horas antes")
            recomendaciones.append("✓ Programación normal")
        
        # Recomendaciones adicionales por características
        if datos.get('historial_noshow', 0) > 2:
            recomendaciones.append("⚠️ Paciente con historial de faltas - Mayor seguimiento")
        
        if '🔴' not in riesgo and (datetime.now().hour > 15):
            recomendaciones.append("🕐 Cita al final del día - Mayor probabilidad de olvido")
        
        return recomendaciones
    
    def _generar_acciones(self, riesgo):
        """Genera acciones automatizadas recomendadas"""
        acciones = []
        
        if '🔴' in riesgo:
            acciones = [
                {'accion': 'Llamar', 'icono': '📞', 'urgencia': 'Alta'},
                {'accion': 'SMS', 'icono': '📱', 'urgencia': 'Alta'},
                {'accion': 'Email', 'icono': '📧', 'urgencia': 'Media'}
            ]
        elif '🟡' in riesgo:
            acciones = [
                {'accion': 'SMS', 'icono': '📱', 'urgencia': 'Media'},
                {'accion': 'Email', 'icono': '📧', 'urgencia': 'Media'}
            ]
        else:
            acciones = [
                {'accion': 'Recordatorio Automático', 'icono': '⏰', 'urgencia': 'Baja'}
            ]
        
        return acciones
    
    def obtener_estadisticas_noshow(self):
        """Obtiene estadísticas de no-shows en el sistema"""
        total_citas = Cita.query.count()
        noshow_citas = Cita.query.filter_by(estado='no_show').count()
        
        tasa_noshow = (noshow_citas / total_citas * 100) if total_citas > 0 else 0
        
        # Estadísticas por especialidad
        citas_con_medico = Cita.query.join(Medico).all()
        especialidades = {}
        
        for cita in citas_con_medico:
            if cita.medico and cita.medico.especialidad:
                esp = cita.medico.especialidad
                if esp not in especialidades:
                    especialidades[esp] = {'total': 0, 'noshow': 0}
                especialidades[esp]['total'] += 1
                if cita.estado == 'no_show':
                    especialidades[esp]['noshow'] += 1
        
        stats_esp = [
            {
                'especialidad': esp,
                'total': stats['total'],
                'noshow': stats['noshow'],
                'tasa': f"{(stats['noshow'] / stats['total'] * 100):.1f}%" if stats['total'] > 0 else '0%'
            }
            for esp, stats in especialidades.items()
        ]
        
        # Calcular promedio de probabilidad de predicción
        promedio_prob = tasa_noshow / 100.0
        
        return {
            'total': total_citas,
            'total_citas': total_citas,
            'noshow_citas': noshow_citas,
            'tasa_noshow': f"{tasa_noshow:.1f}%",
            'tasa_asistencia': f"{(100 - tasa_noshow):.1f}%",
            'promedio': promedio_prob,
            'sin_historico': 0,
            'con_historico': total_citas,
            'por_especialidad': sorted(stats_esp, key=lambda x: x['noshow'], reverse=True)
        }
    
    def obtener_citas_alto_riesgo(self, limit=10):
        """Obtiene citas con alto riesgo de no-show"""
        from datetime import datetime as dt
        
        citas_proximas = Cita.query.filter(
            Cita.estado.in_(['programada', 'confirmada']),
            Cita.fecha_hora >= dt.now()
        ).order_by(Cita.fecha_hora).all()
        
        citas_riesgo = []
        for cita in citas_proximas[:limit * 2]:  # Revisar el doble para filtrar
            prediccion = self.predecir_noshow(cita_id=cita.id)
            if prediccion.get('riesgo') and ('🔴' in prediccion['riesgo'] or '🟡' in prediccion['riesgo']):
                citas_riesgo.append((cita.id, prediccion))
        
        return citas_riesgo[:limit]
