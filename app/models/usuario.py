"""Modelo de Usuario para autenticación"""

from app.extensions import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin


class Usuario(UserMixin, db.Model):
    """Modelo para usuarios del sistema (staff médico y administradores)"""
    
    __tablename__ = 'usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    rol = db.Column(db.String(20), default='staff', nullable=False)  # 'admin', 'medico', 'recepcionista', 'staff'
    activo = db.Column(db.Boolean, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    ultimo_acceso = db.Column(db.DateTime)
    
    # Relación con médico (opcional)
    medico_id = db.Column(db.Integer, db.ForeignKey('medicos.id'), nullable=True)
    medico = db.relationship('Medico', backref='usuario', uselist=False)
    
    def __repr__(self):
        return f'<Usuario {self.email} ({self.rol})>'
    
    def set_password(self, password):
        """Genera hash de contraseña"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verifica contraseña"""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """Verifica si es administrador"""
        return self.rol == 'admin'
    
    def is_medico(self):
        """Verifica si es médico"""
        return self.rol == 'medico'
    
    def registrar_acceso(self):
        """Registra último acceso"""
        self.ultimo_acceso = datetime.utcnow()
        db.session.commit()
