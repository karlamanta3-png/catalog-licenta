from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    
    profesor = db.relationship('Profesor', backref='user', uselist=False)
    elev = db.relationship('Elev', backref='user', uselist=False)

class Profesor(db.Model):
    __tablename__ = 'profesori'
    
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(100), nullable=False)
    prenume = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    materii = db.relationship('Materie', backref='profesor', lazy=True)

class Elev(db.Model):
    __tablename__ = 'elevi'
    
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(100), nullable=False)
    prenume = db.Column(db.String(100), nullable=False)
    data_nastere = db.Column(db.Date)
    clasa_id = db.Column(db.Integer, db.ForeignKey('clase.id'))
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    note = db.relationship('Nota', backref='elev', lazy=True)
    absente = db.relationship('Absenta', backref='elev', lazy=True)

class Clasa(db.Model):
    __tablename__ = 'clase'
    
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(20), unique=True, nullable=False)
    an_scolar = db.Column(db.String(20))
    
    elevi = db.relationship('Elev', backref='clasa', lazy=True)
    materii = db.relationship('Materie', backref='clasa', lazy=True)

class Materie(db.Model):
    __tablename__ = 'materii'
    
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(100), nullable=False)
    profesor_id = db.Column(db.Integer, db.ForeignKey('profesori.id'))
    clasa_id = db.Column(db.Integer, db.ForeignKey('clase.id'))
    
    note = db.relationship('Nota', backref='materie', lazy=True)

class Nota(db.Model):
    __tablename__ = 'note'
    
    id = db.Column(db.Integer, primary_key=True)
    valoare = db.Column(db.Integer, nullable=False)
    data = db.Column(db.DateTime, default=datetime.utcnow)
    semestru = db.Column(db.Integer, default=1)
    teza = db.Column(db.Boolean, default=False)
    elev_id = db.Column(db.Integer, db.ForeignKey('elevi.id'))
    materie_id = db.Column(db.Integer, db.ForeignKey('materii.id'))

class Absenta(db.Model):
    __tablename__ = 'absente'
    
    id = db.Column(db.Integer, primary_key=True)
    data = db.Column(db.DateTime, default=datetime.utcnow)
    motivata = db.Column(db.Boolean, default=False)
    elev_id = db.Column(db.Integer, db.ForeignKey('elevi.id'))
    materie_id = db.Column(db.Integer, db.ForeignKey('materii.id'))