import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
import joblib
import os


class DatasetManager:
    """Clase para gestionar conjuntos de datos para los modelos de ML"""

    @staticmethod
    def cargar_datos_citas(app_context):
        """Carga los datos de citas desde la base de datos"""
        from app.models.cita import Cita

        with app_context:
            # Consultar todas las citas
            citas = Cita.query.all()

            # Convertir a DataFrame
            datos = []
            for cita in citas:
                datos.append({
                    'id': cita.id,
                    'paciente_id': cita.paciente_id,
                    'medico_id': cita.medico_id,
                    'fecha_hora': cita.fecha_hora,
                    'duracion_estimada': cita.duracion_estimada,
                    'duracion_real': cita.duracion_real,
                    'motivo': cita.motivo,
                    'estado': cita.estado,
                    'temperatura': cita.temperatura,
                    'condiciones_climaticas': cita.condiciones_climaticas,
                    'dia_semana': cita.dia_semana,
                    'historial_no_show': cita.historial_no_show
                })

            df = pd.DataFrame(datos)

            if df.empty:
                return None, None, None

            # Crear variable objetivo
            df['no_show'] = df['estado'].apply(lambda x: 1 if x == 'no_show' else 0)

            # Extraer características de fecha_hora
            df['fecha_hora'] = pd.to_datetime(df['fecha_hora'])
            df['hora_dia'] = df['fecha_hora'].dt.hour
            df['dia_mes'] = df['fecha_hora'].dt.day
            df['mes'] = df['fecha_hora'].dt.month

            # Codificar variables categóricas
            label_encoders = {}
            categorical_cols = ['condiciones_climaticas', 'dia_semana', 'motivo']

            for col in categorical_cols:
                if col in df.columns and df[col].dtype == 'object':
                    le = LabelEncoder()
                    df[col] = le.fit_transform(df[col].astype(str))
                    label_encoders[col] = le

            # Seleccionar características
            features = ['temperatura', 'condiciones_climaticas', 'dia_semana',
                        'historial_no_show', 'hora_dia', 'dia_mes', 'mes']
            features = [f for f in features if f in df.columns]

            X = df[features].fillna(0)
            y = df['no_show']

            return X, y, label_encoders

    @staticmethod
    def guardar_modelo(modelo, nombre_archivo, app):
        """Guarda el modelo entrenado en un archivo"""
        models_dir = os.path.join(app.root_path, 'models', 'saved_models')
        os.makedirs(models_dir, exist_ok=True)

        ruta = os.path.join(models_dir, nombre_archivo)
        joblib.dump(modelo, ruta)

    @staticmethod
    def cargar_modelo(nombre_archivo, app):
        """Carga un modelo entrenado desde un archivo"""
        ruta = os.path.join(app.root_path, 'models', 'saved_models', nombre_archivo)
        if os.path.exists(ruta):
            return joblib.load(ruta)
        return None