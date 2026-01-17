import os
from datetime import timedelta

basedir = os.path.abspath(os.path.dirname(__file__))


class Config:
    # Configuración básica
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'clinica-medica-secret-key-2024'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
                              'sqlite:///' + os.path.join(basedir, 'clinica.db')
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configuración para la sesión
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=30)

    # Configuración para uploads
    UPLOAD_FOLDER = os.path.join(basedir, 'app/static/uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB

    # Configuración para el entorno de desarrollo
    DEBUG = True

    # Configuración Bootstrap (usaremos CDN)
    BOOTSTRAP_SERVE_LOCAL = False


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False
    # En producción, usar una base de datos más robusta
    # SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL')


config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'default': DevelopmentConfig
}