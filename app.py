from flask import Flask, render_template, request, session, redirect, url_for, jsonify, Response
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import secrets
import qrcode
import base64
from io import BytesIO

app = Flask(__name__)
# Cheie secretă actualizată pentru securitate
app.secret_key = 'smart_attend_2026_master_key' 
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///smartattend.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- MODELE BAZĂ DE DATE (Din V2 - Structură robustă cu Sesiuni) ---
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nume = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    parola = db.Column(db.String(200), nullable=False) # Aici vom salva hash-ul (din V3)
    rol = db.Column(db.String(20), nullable=False, default='student')

class Sesiune(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    materie = db.Column(db.String(100), nullable=False)
    data_creare = db.Column(db.DateTime, default=datetime.now)
    token_qr = db.Column(db.String(64), unique=True, nullable=False)
    profesor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    activa = db.Column(db.Boolean, default=True)
    target_prezente = db.Column(db.Integer, default=14)

class Prezenta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    sesiune_id = db.Column(db.Integer, db.ForeignKey('sesiune.id'), nullable=False)
    ora_scanare = db.Column(db.DateTime, default=datetime.now)
    student = db.relationship('User', backref='prezente_efectuate')


# --- RUTE AUTENTIFICARE (Securitate din V3) ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        nume_introdus = request.form.get('nume')
        email_introdus = request.form.get('email').lower()
        parola_introdusa = request.form.get('parola')
        rol_introdus = request.form.get('rol', 'student') # Permite selectarea rolului în formular
        
        user_existent = User.query.filter_by(email=email_introdus).first()
        if user_existent:
            return render_template('register.html', eroare="Acest email este deja folosit!")
            
        # Securitate V3: Criptăm parola înainte de a o salva
        parola_hash = generate_password_hash(parola_introdusa)
        
        nou_user = User(nume=nume_introdus, email=email_introdus, parola=parola_hash, rol=rol_introdus)
        db.session.add(nou_user)
        db.session.commit()
        
        return redirect(url_for('login'))
        
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email_introdus = request.form.get('email').lower()
        parola_introdusa = request.form.get('parola')
        
        user = User.query.filter_by(email=email_introdus).first()
        
        # Securitate V3: Verificăm parola criptată
        if user and check_password_hash(user.parola, parola_introdusa):
            session['user_id'] = user.id
            session['rol'] = user.rol
            
            # --- MODIFICARE NOUĂ: Verificăm dacă avem un ID de sesiune în așteptare ---
            pending_id = session.pop('pending_sesiune_id', None)
            if pending_id and user.rol == 'student':
                return redirect(url_for('proceseaza_prezenta_id', sesiune_id=pending_id))
                
            return redirect(url_for('acasa'))
        else:
            return render_template('login.html', eroare="Email sau parolă incorectă!")
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# --- RUTE PRINCIPALE & LOGICĂ PROFESOR (Din V2 - Analiză și Dashboard) ---
@app.route('/')
def acasa():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    utilizator_curent = User.query.get(session['user_id'])
    
    if utilizator_curent.rol == 'student':
        # Logica simplă pentru student
        prezente_student = Prezenta.query.filter_by(student_id=utilizator_curent.id).all()
        return render_template('dashboard_student.html', utilizator=utilizator_curent, prezente=prezente_student)

    # LOGICA PENTRU PROFESOR
    sesiune_activa = Sesiune.query.filter_by(profesor_id=utilizator_curent.id, activa=True).first()
    
    qr_b64 = None
    link_prezenta = None
    prezente_curente = []
    
    numar_sesiune = 0
    prezente_anterioare = 0
    trend = 0

    if sesiune_activa:
        prezente_curente = Prezenta.query.filter_by(sesiune_id=sesiune_activa.id).all()
        # Generare dinamică a link-ului (fără IP hardcodat)
        link_prezenta = f"{request.host_url}prezenta/{sesiune_activa.token_qr}"
        
        qr = qrcode.make(link_prezenta)
        buffer = BytesIO()
        qr.save(buffer, format="PNG")
        qr_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')

        toate_sesiunile = Sesiune.query.filter_by(materie=sesiune_activa.materie).order_by(Sesiune.data_creare).all()
        numar_sesiune = len(toate_sesiunile)
        
        if numar_sesiune > 1:
            sesiune_anterioara = toate_sesiunile[-2]
            prezente_anterioare = Prezenta.query.filter_by(sesiune_id=sesiune_anterioara.id).count()
            trend = len(prezente_curente) - prezente_anterioare
        else:
            prezente_anterioare = 0
            trend = len(prezente_curente)

    return render_template('dashboard.html', 
                           utilizator=utilizator_curent, 
                           lista_prezente=prezente_curente,
                           sesiune_activa=sesiune_activa, 
                           qr_code=qr_b64, 
                           link=link_prezenta,
                           numar_sesiune=numar_sesiune,
                           prezente_anterioare=prezente_anterioare,
                           trend=trend)

@app.route('/genereaza_qr', methods=['POST'])
def genereaza_qr():
    if session.get('rol') != 'profesor':
        return redirect(url_for('acasa'))
        
    profesor_curent = User.query.get(session['user_id'])
    nume_materie = request.form.get('materie', 'Curs Fără Nume')
    # Citim target-ul ales de profesor
    target = int(request.form.get('target_prezente', 14)) 
    
    sesiune_existenta = Sesiune.query.filter_by(profesor_id=profesor_curent.id, activa=True).first()
    if sesiune_existenta:
         return redirect(url_for('acasa'))
    
    token = secrets.token_hex(16)
    # Salvăm target-ul în baza de date
    sesiune_noua = Sesiune(materie=nume_materie, token_qr=token, profesor_id=profesor_curent.id, activa=True, target_prezente=target)
    
    db.session.add(sesiune_noua)
    db.session.commit()
    
    return redirect(url_for('acasa'))

@app.route('/api/refresh_qr')
def refresh_qr():
    if 'user_id' not in session or session.get('rol') != 'profesor':
        return jsonify({'eroare': 'Neautorizat'}), 403
        
    ultima_sesiune = Sesiune.query.filter_by(profesor_id=session['user_id'], activa=True).order_by(Sesiune.id.desc()).first()
    if not ultima_sesiune:
        return jsonify({'eroare': 'Nicio sesiune activa'}), 404

    token_nou = secrets.token_hex(16)
    ultima_sesiune.token_qr = token_nou
    db.session.commit()
    
    link_prezenta = f"{request.host_url}prezenta/{token_nou}"
    qr = qrcode.make(link_prezenta)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    imagine_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
    
    return jsonify({'nou_qr': imagine_b64, 'nou_link': link_prezenta})

@app.route('/inchide_sesiune', methods=['POST'])
def inchide_sesiune():
    sesiune = Sesiune.query.filter_by(profesor_id=session['user_id'], activa=True).first()
    if sesiune:
        sesiune.activa = False 
        db.session.commit()
    return redirect(url_for('acasa'))


# --- RUTE SCANARE STUDENT (Rezolvare Bug QR Expirat & Target Dinamic) ---
@app.route('/prezenta/<token>')
def inregistrare_prezenta(token):
    # 1. Căutăm sesiunea MAI ÎNTÂI
    sesiune = Sesiune.query.filter_by(token_qr=token, activa=True).first()
    
    if not sesiune:
        return render_template('succes_prezenta.html', eroare="Cod QR invalid, expirat sau sesiunea a fost închisă!")
        
    if 'user_id' not in session:
        # MAGIC FIX: Salvăm ID-ul Sesiunii în memorie, nu token-ul care expiră!
        session['pending_sesiune_id'] = sesiune.id
        return redirect(url_for('login'))
        
    # Dacă e deja logat, îl trimitem direct la confirmare folosind ID-ul Sesiunii
    return redirect(url_for('proceseaza_prezenta_id', sesiune_id=sesiune.id))

@app.route('/prezenta_id/<int:sesiune_id>')
def proceseaza_prezenta_id(sesiune_id):
    if 'user_id' not in session or session.get('rol') != 'student':
        return redirect(url_for('login'))
        
    student_curent = User.query.get(session['user_id'])
    sesiune = Sesiune.query.get(sesiune_id)
    
    if not sesiune or not sesiune.activa:
        return render_template('succes_prezenta.html', eroare="Sesiunea a fost închisă între timp de către profesor!")
        
    deja_prezent = False
    prezenta_existenta = Prezenta.query.filter_by(student_id=student_curent.id, sesiune_id=sesiune.id).first()
    
    if prezenta_existenta:
        deja_prezent = True
    else:
        noua_prezenta = Prezenta(student_id=student_curent.id, sesiune_id=sesiune.id)
        db.session.add(noua_prezenta)
        db.session.commit()
    
    numar_prezente = db.session.query(Prezenta).join(Sesiune).filter(
        Prezenta.student_id == student_curent.id, 
        Sesiune.materie == sesiune.materie
    ).count()

    # Preia target-ul dinamic
    target_prezente = getattr(sesiune, 'target_prezente', 14) 
    procentaj = min(int((numar_prezente / target_prezente) * 100), 100)
    
    return render_template('succes_prezenta.html', 
                           student=student_curent, 
                           materie=sesiune.materie, 
                           deja_prezent=deja_prezent,
                           numar_prezente=numar_prezente,
                           target_prezente=target_prezente,
                           procentaj=procentaj)


# --- API STATISTICI ȘI EXPORT (Din V2) ---
@app.route('/api/prezente')
def api_prezente():
    if 'user_id' not in session or session.get('rol') != 'profesor':
        return jsonify([])
        
    ultima_sesiune = Sesiune.query.filter_by(profesor_id=session['user_id'], activa=True).order_by(Sesiune.id.desc()).first()
    
    if not ultima_sesiune:
        return jsonify([])
        
    prezente_curente = Prezenta.query.filter_by(sesiune_id=ultima_sesiune.id).all()
    
    rezultat = [{
        'nume': p.student.nume,
        'email': p.student.email,
        'ora': p.ora_scanare.strftime('%H:%M:%S')
    } for p in prezente_curente]
        
    return jsonify(rezultat)

@app.route('/api/statistici')
def api_statistici():
    if 'user_id' not in session or session.get('rol') != 'profesor':
        return jsonify({'etichete': [], 'valori': []})

    # Găsim ultima sesiune a profesorului pentru a ști despre ce materie vorbim
    ultima_sesiune = Sesiune.query.filter_by(profesor_id=session['user_id']).order_by(Sesiune.id.desc()).first()
    if not ultima_sesiune:
        return jsonify({'etichete': [], 'valori': []})

    materie_curenta = ultima_sesiune.materie
    sesiuni_materie = Sesiune.query.filter_by(profesor_id=session['user_id'], materie=materie_curenta).order_by(Sesiune.data_creare).all()

    etichete = [] 
    valori = []   

    for ses in sesiuni_materie:
        data_scurta = ses.data_creare.strftime("%d %b")
        numar_prezenti = Prezenta.query.filter_by(sesiune_id=ses.id).count()

        etichete.append(data_scurta)
        valori.append(numar_prezenti)

    return jsonify({'etichete': etichete, 'valori': valori})

@app.route('/export_csv')
def export_csv():
    if 'user_id' not in session or session.get('rol') != 'profesor':
        return redirect(url_for('login'))
        
    ultima_sesiune = Sesiune.query.filter_by(profesor_id=session['user_id']).order_by(Sesiune.id.desc()).first()
    
    if not ultima_sesiune:
        return "Nu există nicio sesiune de exportat.", 404
        
    prezente = Prezenta.query.filter_by(sesiune_id=ultima_sesiune.id).all()
    
    linii_csv = []
    
    # 1. Adăugăm BOM-ul (\ufeff) pentru diacritice românești
    # 2. Adăugăm comanda sep=; care FORȚEAZĂ Excel să pună datele pe coloane separate
    linii_csv.append('\ufeffsep=;\n') 
    linii_csv.append('Nume Student;Email;Ora Scanării\n')
    
    for p in prezente:
        ora_formatata = p.ora_scanare.strftime('%H:%M:%S')
        linii_csv.append(f"{p.student.nume};{p.student.email};{ora_formatata}\n")
        
    csv_final = "".join(linii_csv)
        
    nume_fisier = f"Prezenta_{ultima_sesiune.materie.replace(' ', '_')}_{ultima_sesiune.data_creare.strftime('%d-%m-%Y')}.csv"
    
    return Response(
        csv_final,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': f'attachment; filename={nume_fisier}'}
    )
    
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)