from app.extensions import db
from datetime import datetime

class Cita(db.Model):
    __tablename__ = 'citas'

    id = db.Column(db.Integer, primary_key=True)
    paciente_id = db.Column(db.Integer, db.ForeignKey('pacientes.id'), nullable=False)
    medico_id = db.Column(db.Integer, db.ForeignKey('medicos.id'), nullable=False)
    fecha_hora = db.Column(db.DateTime, nullable=False)
    duracion_estimada = db.Column(db.Integer, default=30)
    duracion_real = db.Column(db.Integer)
    motivo = db.Column(db.Text, nullable=False)
    estado = db.Column(db.String(20), default='programada')
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(db.DateTime, onupdate=datetime.utcnow)

    # Campos para el modelo de no-show
    temperatura = db.Column(db.Float)
    condiciones_climaticas = db.Column(db.String(50))
    dia_semana = db.Column(db.String(10))
    historial_no_show = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f'<Cita {self.id} - Paciente {self.paciente_id} con {self.medico_id}>'