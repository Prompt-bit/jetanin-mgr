from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin

db = SQLAlchemy()

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)

class Record(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    embryo_grade = db.Column(db.String(50))
    notes = db.Column(db.Text)
    pdf_file = db.Column(db.String(200))
    patient_id = db.Column(db.Integer, db.ForeignKey('user.id'))
