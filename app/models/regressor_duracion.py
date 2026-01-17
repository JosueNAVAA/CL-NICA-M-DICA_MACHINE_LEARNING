from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score
from .dataset_manager import DatasetManager
import joblib

class RegressorDuracion:
    """Regresor para estimar la duración de una consulta"""

    def __init__(self):
        self.model = RandomForestRegressor(n_estimators=100, random_state=42)
        self.mae = None
        self.r2 = None
        self.is_trained = False

    def entrenar(self, datos_consultas, duraciones):
        """Entrena el modelo con datos de consultas y duraciones"""
        if len(datos_consultas) < 10:
            print("No hay suficientes datos para entrenar el modelo.")
            return False

        # Dividir en entrenamiento y prueba
        X_train, X_test, y_train, y_test = train_test_split(
            datos_consultas, duraciones, test_size=0.2, random_state=42
        )

        # Entrenar el modelo
        self.model.fit(X_train, y_train)

        # Evaluar
        y_pred = self.model.predict(X_test)
        self.mae = mean_absolute_error(y_test, y_pred)
        self.r2 = r2_score(y_test, y_pred)
        self.is_trained = True

        # Guardar el modelo
        DatasetManager.guardar_modelo(self.model, 'regressor_duracion.pkl')

        print(f"Modelo de duración entrenado. MAE: {self.mae:.2f}, R2: {self.r2:.2f}")

        return True

    def predecir(self, datos_consulta):
        """Predice la duración de una consulta en minutos"""
        if not self.is_trained:
            # Intentar cargar un modelo previamente entrenado
            self.model = DatasetManager.cargar_modelo('regressor_duracion.pkl')
            if self.model is None:
                print("El modelo no está entrenado. Por favor, entrénelo primero.")
                return None
            self.is_trained = True

        # Realizar predicción
        prediccion = self.model.predict(datos_consulta)

        return prediccion