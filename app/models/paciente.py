from app.extensions import db
from datetime import datetime, date

class Paciente(db.Model):
    __tablename__ = 'pacientes'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    fecha_nacimiento = db.Column(db.Date, nullable=False)
    genero = db.Column(db.String(10), nullable=False)
    telefono = db.Column(db.String(20))
    email = db.Column(db.String(120), unique=True)
    direccion = db.Column(db.Text)
    ciudad = db.Column(db.String(100))
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)
    activo = db.Column(db.Boolean, default=True)

    # Campos médicos adicionales
    grupo_sanguineo = db.Column(db.String(5))
    alergias = db.Column(db.Text)
    condiciones_cronicas = db.Column(db.Text)
    medicamentos_actuales = db.Column(db.Text)

    # Relaciones
    citas = db.relationship('Cita', backref='paciente', lazy=True, cascade="all, delete-orphan")
    triajes = db.relationship('Triaje', backref='paciente', lazy=True, cascade="all, delete-orphan")

    def __repr__(self):
        return f'<Paciente {self.nombre} {self.apellido}>'

    def edad(self):
        today = date.today()
        age = today.year - self.fecha_nacimiento.year
        # Ajustar si aún no ha pasado el cumpleaños este año
        if (today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day):
            age -= 1
        return age