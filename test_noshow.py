#!/usr/bin/env python
"""Script de prueba para NoShowService"""

import sys
sys.path.insert(0, 'c:/Users/josue/PycharmProjects/PROYECTOIA')

from app import create_app
from app.services.noshow_service import NoShowService
import json

# Crear app context
app = create_app()

with app.app_context():
    service = NoShowService()
    
    print("\n=== Prueba 1: Predicción con datos básicos ===")
    datos1 = {
        'edad': 45,
        'faltas_previas': 2,
        'hora': '08:00',
        'dia_semana': 'Lunes',
        'dias_anticipacion': 7,
        'temperatura': 25
    }
    resultado1 = service.predecir_noshow(datos_cita=datos1)
    print(json.dumps(resultado1, indent=2, default=str))
    
    print("\n=== Prueba 2: Predicción con alto riesgo ===")
    datos2 = {
        'edad': 22,
        'faltas_previas': 5,
        'hora': '16:00',
        'dia_semana': 'Viernes',
        'dias_anticipacion': 0,
        'temperatura': 35
    }
    resultado2 = service.predecir_noshow(datos_cita=datos2)
    print(json.dumps(resultado2, indent=2, default=str))
    
    print("\n=== Prueba 3: Obtener estadísticas ===")
    stats = service.obtener_estadisticas_noshow()
    print(json.dumps(stats, indent=2, default=str))
    
    print("\n✓ Todas las pruebas completadas")
