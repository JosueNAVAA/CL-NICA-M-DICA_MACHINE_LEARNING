from flask import Flask
from config import config
from app.extensions import db
from flask_login import LoginManager
import random
from datetime import datetime


def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Inicializar extensiones
    db.init_app(app)
    
    # Inicializar Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Debes iniciar sesión para acceder a esta página'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        from app.models.usuario import Usuario
        return Usuario.query.get(int(user_id))

    # --- Filtros Personalizados y Procesadores de Contexto ---

    @app.template_filter('random_int')
    def random_int_filter(min_val=1, max_val=100):
        return random.randint(min_val, max_val)

    @app.context_processor
    def inject_now():
        # Esto soluciona el error de 'now' en base.html
        return {
            'now': datetime.utcnow(),
            'random_int': lambda min_val=1, max_val=100: random.randint(min_val, max_val)
        }

    # --- Registrar Blueprints ---
    from app.controllers.main_controller import main_bp
    from app.controllers.pacientes_controller import pacientes_bp
    from app.controllers.medicos_controller import medicos_bp
    from app.controllers.citas_controller import citas_bp
    from app.controllers.triaje_controller import triaje_bp
    from app.controllers.reportes_clinicos import reportes_bp
    from app.controllers.agenda_optimizer_controller import agenda_optimizer_bp
    from app.controllers.api_medical_controller import api_bp
    from app.controllers.auth_controller import auth_bp

    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(main_bp)
    app.register_blueprint(pacientes_bp, url_prefix='/pacientes')
    app.register_blueprint(medicos_bp, url_prefix='/medicos')
    app.register_blueprint(citas_bp, url_prefix='/citas')
    app.register_blueprint(triaje_bp, url_prefix='/triaje')
    app.register_blueprint(reportes_bp, url_prefix='/reportes')
    app.register_blueprint(agenda_optimizer_bp, url_prefix='/agenda')
    app.register_blueprint(api_bp, url_prefix='/api')

    # Crear tablas si no existen
    with app.app_context():
        db.create_all()
        # Crear usuario admin por defecto si no existe
        from app.models.usuario import Usuario
        if not Usuario.query.filter_by(email='admin@proyectoia.com').first():
            admin = Usuario(
                nombre='Administrador',
                email='admin@proyectoia.com',
                rol='admin',
                activo=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()


    return app