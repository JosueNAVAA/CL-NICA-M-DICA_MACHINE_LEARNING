"""
Script de validación del Dashboard de Regresión de Duración
Este script prueba que toda la funcionalidad esté correctamente integrada
"""

import sys
import os

# Añadir el directorio al path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test 1: Verificar que los imports funcionen"""
    print("✓ Test 1: Verificando imports...")
    try:
        from app.services.duracion_service import DuracionService
        from app.models.regressor_duracion import RegressorDuracion
        from app.models.cita import Cita
        print("  ✓ Todos los imports exitosos")
        return True
    except Exception as e:
        print(f"  ✗ Error en imports: {e}")
        return False

def test_service_creation():
    """Test 2: Crear instancia de DuracionService"""
    print("\n✓ Test 2: Creando DuracionService...")
    try:
        from app.services.duracion_service import DuracionService
        service = DuracionService()
        print(f"  ✓ DuracionService creado exitosamente")
        print(f"    - Regressor inicializado: {service.regressor is not None}")
        return True
    except Exception as e:
        print(f"  ✗ Error al crear DuracionService: {e}")
        return False

def test_prediccion():
    """Test 3: Probar predicción básica"""
    print("\n✓ Test 3: Probando predicción...")
    try:
        from app.services.duracion_service import DuracionService
        service = DuracionService()
        
        resultado = service.predecir_duracion({
            'especialidad': 'Cardiología',
            'tipo_consulta': 'diagnostico',
            'edad_paciente': 50,
            'complejidad': 2
        })
        
        print(f"  ✓ Predicción exitosa")
        print(f"    - Duración: {resultado['duracion_minutos']} min")
        print(f"    - Rango: {resultado['rango_minutos']}")
        print(f"    - Confianza: {resultado['confianza']*100:.1f}%")
        return True
    except Exception as e:
        print(f"  ✗ Error en predicción: {e}")
        return False

def test_controller_imports():
    """Test 4: Verificar que el controlador importe correctamente"""
    print("\n✓ Test 4: Verificando controlador...")
    try:
        from app.controllers.agenda_optimizer_controller import agenda_optimizer_bp
        print(f"  ✓ Controlador importado exitosamente")
        print(f"    - Blueprint: {agenda_optimizer_bp.name}")
        return True
    except Exception as e:
        print(f"  ✗ Error en controlador: {e}")
        return False

def main():
    """Ejecutar todos los tests"""
    print("=" * 60)
    print("VALIDACIÓN DEL DASHBOARD DE REGRESIÓN DE DURACIÓN")
    print("=" * 60)
    
    tests = [
        ("Imports", test_imports),
        ("Service Creation", test_service_creation),
        ("Predicción Básica", test_prediccion),
        ("Controller", test_controller_imports),
    ]
    
    resultados = {}
    for nombre, test_func in tests:
        try:
            resultados[nombre] = test_func()
        except Exception as e:
            print(f"\n✗ Test {nombre} falló: {e}")
            resultados[nombre] = False
    
    # Resumen
    print("\n" + "=" * 60)
    print("RESUMEN DE TESTS")
    print("=" * 60)
    
    total = len(resultados)
    exitosos = sum(1 for v in resultados.values() if v)
    
    for nombre, resultado in resultados.items():
        estado = "✓ PASS" if resultado else "✗ FAIL"
        print(f"{estado}: {nombre}")
    
    print(f"\nResultado: {exitosos}/{total} tests exitosos")
    
    if exitosos == total:
        print("\n🎉 ¡TODOS LOS TESTS PASARON!")
        return 0
    else:
        print("\n⚠️  Algunos tests fallaron. Revisar errores arriba.")
        return 1

if __name__ == '__main__':
    exit(main())
