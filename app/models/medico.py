from app.extensions import db
from datetime import time

class Medico(db.Model):
    __tablename__ = 'medicos'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    especialidad = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20))
    email = db.Column(db.String(120), unique=True, nullable=False)
    horario_inicio = db.Column(db.Time, nullable=False, default=time(8, 0))
    horario_fin = db.Column(db.Time, nullable=False, default=time(17, 0))
    activo = db.Column(db.Boolean, default=True)

    # Relaciones
    citas = db.relationship('Cita', backref='medico', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Medico {self.nombre} {self.apellido} - {self.especialidad}>'