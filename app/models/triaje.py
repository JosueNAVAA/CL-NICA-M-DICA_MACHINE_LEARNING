from app.extensions import db
from datetime import datetime

class Triaje(db.Model):
    __tablename__ = 'triajes'

    id = db.Column(db.Integer, primary_key=True)
    paciente_id = db.Column(db.Integer, db.ForeignKey('pacientes.id'), nullable=False)
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow)
    sintomas = db.Column(db.Text, nullable=False)
    nivel_urgencia = db.Column(db.String(20), nullable=False)
    presion_arterial = db.Column(db.String(20))
    frecuencia_cardiaca = db.Column(db.Integer)
    temperatura = db.Column(db.Float)
    saturacion_oxigeno = db.Column(db.Integer)
    observaciones = db.Column(db.Text)

    def __repr__(self):
        return f'<Triaje {self.id} - Paciente {self.paciente_id} - Urgencia {self.nivel_urgencia}>'