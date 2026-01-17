from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from .dataset_manager import DatasetManager
import joblib

class ClassifierUrgencia:
    """Clasificador para prioridad de pacientes según síntomas"""

    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.accuracy = None
        self.is_trained = False

    def entrenar(self, datos_sintomas, etiquetas_urgencia):
        """Entrena el modelo con datos de síntomas y urgencia"""
        if len(datos_sintomas) < 10:
            print("No hay suficientes datos para entrenar el modelo.")
            return False

        # Dividir en entrenamiento y prueba
        X_train, X_test, y_train, y_test = train_test_split(
            datos_sintomas, etiquetas_urgencia, test_size=0.2, random_state=42, stratify=etiquetas_urgencia
        )

        # Entrenar el modelo
        self.model.fit(X_train, y_train)

        # Evaluar
        y_pred = self.model.predict(X_test)
        self.accuracy = accuracy_score(y_test, y_pred)
        self.is_trained = True

        # Guardar el modelo
        DatasetManager.guardar_modelo(self.model, 'classifier_urgencia.pkl')

        print(f"Modelo de urgencia entrenado. Accuracy: {self.accuracy:.2f}")
        print(classification_report(y_test, y_pred))

        return True

    def predecir(self, datos_sintomas):
        """Predice el nivel de urgencia (verde, amarillo, rojo)"""
        if not self.is_trained:
            # Intentar cargar un modelo previamente entrenado
            self.model = DatasetManager.cargar_modelo('classifier_urgencia.pkl')
            if self.model is None:
                print("El modelo no está entrenado. Por favor, entrénelo primero.")
                return None
            self.is_trained = True

        # Realizar predicción
        prediccion = self.model.predict(datos_sintomas)
        probabilidad = self.model.predict_proba(datos_sintomas)

        return prediccion, probabilidad