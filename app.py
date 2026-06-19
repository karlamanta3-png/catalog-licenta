from flask import Flask, render_template, redirect, url_for, request, flash
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from models import db, User, Profesor, Elev, Clasa, Materie, Nota, Absenta
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'cheie-secreta-licenta-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///catalog.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Te rog sa te autentifici!'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def role_required(role):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.role != role:
                flash('Nu ai permisiunea necesara!', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user)
            flash(f'Bine ai venit, {username}!', 'success')
            next_page = request.args.get('next')
            if next_page:
                return redirect(next_page)
            return redirect(url_for('dashboard'))
        else:
            flash('Username sau parola incorecte!', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Te-ai deconectat cu succes!', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif current_user.role == 'profesor':
        return redirect(url_for('profesor_dashboard'))
    elif current_user.role == 'elev':
        return redirect(url_for('elev_dashboard'))
    return redirect(url_for('logout'))

@app.route('/admin')
@role_required('admin')
def admin_dashboard():
    stats = {
        'elevi': Elev.query.count(),
        'profesori': Profesor.query.count(),
        'clase': Clasa.query.count(),
        'materii': Materie.query.count()
    }
    return render_template('admin/dashboard.html', stats=stats)

@app.route('/admin/elevi', methods=['GET', 'POST'])
@role_required('admin')
def admin_elevi():
    if request.method == 'POST':
        nume = request.form.get('nume')
        prenume = request.form.get('prenume')
        clasa_id = request.form.get('clasa_id')
        
        username = f"{prenume.lower()}.{nume.lower()}"
        
        if User.query.filter_by(username=username).first():
            flash(f'Utilizatorul {username} exista deja!', 'warning')
        else:
            try:
                password_hash = generate_password_hash('123456')
                user = User(username=username, password=password_hash, role='elev')
                db.session.add(user)
                db.session.flush()
                
                elev = Elev(nume=nume, prenume=prenume, clasa_id=clasa_id, user_id=user.id)
                db.session.add(elev)
                db.session.commit()
                flash(f'Elevul {nume} {prenume} a fost adaugat! Parola: 123456', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'Eroare: {str(e)}', 'danger')
        
        return redirect(url_for('admin_elevi'))
    
    sort_by = request.args.get('sort', 'nume')
    if sort_by == 'clasa':
        elevi = Elev.query.join(Clasa).order_by(Clasa.nume, Elev.nume, Elev.prenume).all()
    else:
        elevi = Elev.query.order_by(Elev.nume, Elev.prenume).all()
    clase = Clasa.query.all()
    return render_template('admin/elevi.html', elevi=elevi, clase=clase)

@app.route('/admin/elevi/delete/<int:id>')
@role_required('admin')
def delete_elev(id):
    elev = db.session.get(Elev, id)
    user = db.session.get(User, elev.user_id)
    db.session.delete(elev)
    db.session.delete(user)
    db.session.commit()
    flash('Elev sters!', 'success')
    return redirect(url_for('admin_elevi'))

@app.route('/admin/profesori', methods=['GET', 'POST'])
@role_required('admin')
def admin_profesori():
    if request.method == 'POST':
        nume = request.form.get('nume')
        prenume = request.form.get('prenume')
        email = request.form.get('email')
        
        username = f"prof.{prenume.lower()}.{nume.lower()}"
        
        if User.query.filter_by(username=username).first():
            flash(f'Utilizatorul {username} exista deja!', 'warning')
        else:
            try:
                password_hash = generate_password_hash('prof123')
                user = User(username=username, password=password_hash, role='profesor')
                db.session.add(user)
                db.session.flush()
                
                profesor = Profesor(nume=nume, prenume=prenume, email=email, user_id=user.id)
                db.session.add(profesor)
                db.session.commit()
                flash(f'Profesorul {nume} {prenume} a fost adaugat! Parola: prof123', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'Eroare: {str(e)}', 'danger')
        
        return redirect(url_for('admin_profesori'))
    
    profesori = Profesor.query.all()
    return render_template('admin/profesori.html', profesori=profesori)

@app.route('/admin/clase', methods=['GET', 'POST'])
@role_required('admin')
def admin_clase():
    if request.method == 'POST':
        nume = request.form.get('nume')
        an_scolar = request.form.get('an_scolar')
        
        if Clasa.query.filter_by(nume=nume).first():
            flash(f'Clasa {nume} exista deja!', 'warning')
        else:
            clasa = Clasa(nume=nume, an_scolar=an_scolar)
            db.session.add(clasa)
            db.session.commit()
            flash(f'Clasa {nume} a fost adaugata!', 'success')
        
        return redirect(url_for('admin_clase'))
    
    clase = Clasa.query.all()
    return render_template('admin/clase.html', clase=clase)

@app.route('/admin/materii', methods=['GET', 'POST'])
@role_required('admin')
def admin_materii():
    if request.method == 'POST':
        nume = request.form.get('nume')
        profesor_id = request.form.get('profesor_id')
        clasa_id = request.form.get('clasa_id')
        
        try:
            materie = Materie(nume=nume, profesor_id=profesor_id, clasa_id=clasa_id)
            db.session.add(materie)
            db.session.commit()
            flash(f'Materia {nume} a fost adaugata!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Eroare: {str(e)}', 'danger')
        
        return redirect(url_for('admin_materii'))
    
    materii = Materie.query.all()
    profesori = Profesor.query.all()
    clase = Clasa.query.all()
    return render_template('admin/materii.html', materii=materii, profesori=profesori, clase=clase)

@app.route('/admin/materii/auto-add', methods=['POST'])
@role_required('admin')
def auto_add_materii():
    clasa_id = request.form.get('clasa_id')
    profesor_id = request.form.get('profesor_id')
    
    clasa = db.session.get(Clasa, clasa_id)
    
    if clasa and clasa.nume[0] in ['1', '2', '3', '4']:
        materii_primare = ['Matematica', 'Romana', 'Stiinte', 'Muzica', 'AVAP']
        
        for nume_materie in materii_primare:
            if not Materie.query.filter_by(nume=nume_materie, clasa_id=clasa_id).first():
                materie = Materie(nume=nume_materie, profesor_id=profesor_id, clasa_id=clasa_id)
                db.session.add(materie)
        
        db.session.commit()
        flash(f'Materii adaugate automat pentru {clasa.nume}!', 'success')
    else:
        flash('Adaugarea automata functioneaza doar pentru clasele 1-4!', 'warning')
    
    return redirect(url_for('admin_materii'))

@app.route('/admin/raport')
@role_required('admin')
def admin_raport():
    clase = Clasa.query.all()
    raport = []
    
    for clasa in clase:
        elevi = Elev.query.filter_by(clasa_id=clasa.id).all()
        medii_elevi = []
        for elev in elevi:
            note_elev = Nota.query.filter_by(elev_id=elev.id).all()
            if note_elev:
                valori = [n.valoare for n in note_elev]
                medii_elevi.append(sum(valori) / len(valori))
        
        media_clasei = round(sum(medii_elevi) / len(medii_elevi), 2) if medii_elevi else 0
        
        raport.append({
            'clasa': clasa.nume,
            'nr_elevi': len(elevi),
            'media': media_clasei
        })
    
    return render_template('admin/raport.html', raport=raport)

@app.route('/profesor')
@role_required('profesor')
def profesor_dashboard():
    profesor = Profesor.query.filter_by(user_id=current_user.id).first()
    
    if not profesor:
        flash('Profil de profesor negasit!', 'danger')
        return redirect(url_for('logout'))
    
    materii = Materie.query.filter_by(profesor_id=profesor.id).all()
    return render_template('profesor/dashboard.html', profesor=profesor, materii=materii)

@app.route('/profesor/catalog/<int:materie_id>', methods=['GET', 'POST'])
@role_required('profesor')
def profesor_catalog(materie_id):
    materie = db.session.get(Materie, materie_id)
    
    profesor = Profesor.query.filter_by(user_id=current_user.id).first()
    if materie.profesor_id != profesor.id:
        flash('Nu ai acces la aceasta materie!', 'danger')
        return redirect(url_for('profesor_dashboard'))
    
    if request.method == 'POST':
        try:
            elev_id = request.form.get('elev_id')
            valoare = int(request.form.get('valoare'))
            teza = 'teza' in request.form
            
            if valoare < 1 or valoare > 10:
                flash('Nota trebuie sa fie intre 1 si 10!', 'warning')
                return redirect(url_for('profesor_catalog', materie_id=materie_id))
            
            nota = Nota(valoare=valoare, teza=teza, elev_id=elev_id, materie_id=materie_id)
            db.session.add(nota)
            db.session.commit()
            flash('Nota adaugata cu succes!', 'success')
        except Exception as e:
            flash(f'Eroare: {str(e)}', 'danger')
        
        return redirect(url_for('profesor_catalog', materie_id=materie_id))
    
    elevi = Elev.query.filter_by(clasa_id=materie.clasa_id).order_by(Elev.nume).all()
    return render_template('profesor/catalog.html', materie=materie, elevi=elevi)

@app.route('/profesor/absenta/<int:materie_id>', methods=['POST'])
@role_required('profesor')
def add_absenta(materie_id):
    try:
        elev_id = request.form.get('elev_id')
        motivata = 'motivata' in request.form
        
        absenta = Absenta(elev_id=elev_id, materie_id=materie_id, motivata=motivata)
        db.session.add(absenta)
        db.session.commit()
        flash('Absenta inregistrata!', 'info')
    except Exception as e:
        flash(f'Eroare: {str(e)}', 'danger')
    
    return redirect(url_for('profesor_catalog', materie_id=materie_id))

@app.route('/elev')
@role_required('elev')
def elev_dashboard():
    elev = Elev.query.filter_by(user_id=current_user.id).first()
    
    if not elev:
        flash('Datele elevului nu au fost gasite!', 'danger')
        return redirect(url_for('logout'))
    
    materii = Materie.query.filter_by(clasa_id=elev.clasa_id).all()
    
    situatie = []
    for materie in materii:
        note_elev = Nota.query.filter_by(elev_id=elev.id, materie_id=materie.id).all()
        
        note_normale = [n.valoare for n in note_elev if not n.teza]
        note_teza = [n.valoare for n in note_elev if n.teza]
        
        if note_normale:
            media_note = sum(note_normale) / len(note_normale)
            if note_teza:
                medie = round((media_note + note_teza[0]) / 2, 2)
            else:
                medie = round(media_note, 2)
        else:
            medie = 0
        
        absente = Absenta.query.filter_by(elev_id=elev.id, materie_id=materie.id).count()
        
        situatie.append({
            'materie': materie.nume,
            'profesor': f"{materie.profesor.nume} {materie.profesor.prenume}",
            'note': note_normale,
            'teza': note_teza[0] if note_teza else 0,
            'medie': medie if medie > 0 else '-',
            'absente': absente
        })
    
    return render_template('elev/dashboard.html', elev=elev, situatie=situatie)

def init_database():
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                password=generate_password_hash('admin123'),
                role='admin'
            )
            db.session.add(admin)
            db.session.commit()
            print("=" * 50)
            print("Baza de date creata!")
            print("Cont admin: admin / admin123")
            print("=" * 50)

if __name__ == '__main__':
    init_database()
    print("\n" + "=" * 50)
    print("Server: http://127.0.0.1:5000")
    print("Admin: admin / admin123")
    print("=" * 50 + "\n")
    app.run(debug=True, host='127.0.0.1', port=5000)