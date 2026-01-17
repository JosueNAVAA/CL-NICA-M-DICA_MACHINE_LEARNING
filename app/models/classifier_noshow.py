import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
from .dataset_manager import DatasetManager


class ClassifierNoShow:
    """
    Predictor de inasistencias (No-Show) basado en Random Forest.
    Implementa una arquitectura de carga perezosa (lazy loading) y validación de features.
    """

    def __init__(self):
        # Parámetros optimizados para evitar sobreajuste (overfitting)
        self.model = RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            random_state=42,
            class_weight='balanced'
        )
        self.accuracy = None
        self.is_trained = False
        self.label_encoders = None

    def entrenar(self, app):
        """Entrena el modelo utilizando el contexto de la aplicación Flask."""
        with app.app_context():
            # Convirtiendo variables a snake_case según PEP 8
            x_data, y_data, label_encoders = DatasetManager.cargar_datos_citas(app.app_context())

            if x_data is None or len(x_data) < 10:
                app.logger.warning("Dataset insuficiente para entrenamiento.")
                return False

            self.label_encoders = label_encoders

            # División estratificada para mantener la proporción de clases
            x_train, x_test, y_train, y_test = train_test_split(
                x_data, y_data, test_size=0.2, random_state=42, stratify=y_data
            )

            self.model.fit(x_train, y_train)

            y_pred = self.model.predict(x_test)
            self.accuracy = accuracy_score(y_test, y_pred)
            self.is_trained = True

            DatasetManager.guardar_modelo(self.model, 'classifier_noshow.pkl', app)

            # Registro profesional de métricas
            app.logger.info(f"Modelo No-Show entrenado con precisión: {self.accuracy:.4f}")
            return True

    def predecir(self, datos, app):
        """
        Realiza una inferencia basada en un diccionario de entrada.
        Maneja valores fuera de vocabulario (OOV) de forma segura.
        """
        if not self.is_trained:
            self._intentar_cargar_modelo(app)

        df = pd.DataFrame([datos])

        # Aplicación segura de transformaciones
        if self.label_encoders:
            for col, le in self.label_encoders.items():
                if col in df.columns:
                    # Uso de mapeo para evitar fallos por categorías nuevas
                    df[col] = df[col].astype(str).apply(
                        lambda x: le.transform([x])[0] if x in le.classes_ else -1
                    )

        try:
            prediccion = self.model.predict(df)[0]
            probabilidad = self.model.predict_proba(df)[0]
            return prediccion, probabilidad
        except ValueError as e:
            app.logger.error(f"Error de consistencia en features: {e}")
            return None, None

    def _intentar_cargar_modelo(self, app):
        """Método privado para recuperación de estado del modelo."""
        modelo_cargado = DatasetManager.cargar_modelo('classifier_noshow.pkl', app)
        if modelo_cargado:
            self.model = modelo_cargado
            self.is_trained = True
        else:
            raise RuntimeError("Inferencia abortada: El modelo no existe en el almacenamiento.")

    def obtener_importancia_caracteristicas(self):
        """Retorna la importancia relativa de cada variable en la decisión del modelo."""
        if not self.is_trained:
            return None
        return self.model.feature_importances_