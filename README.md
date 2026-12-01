# SmartAttend - Sistem Inteligent de Gestiune a Prezențelor cu QR Dinamic

**SmartAttend** este o aplicație web modernă dezvoltată în **Flask** și **SQLAlchemy**, destinată optimizării și automatizării procesului de introducere a prezențelor în cadrul cursurilor universitare și seminariilor. Sistemul elimină procesul manual pe hârtie și previne frauda prin utilizarea unui cod QR dinamic, securizat, care se reîmprospătează la fiecare 20 de secunde.

---

## Funcționalități Principale

### Module pentru Profesori (Dashboard Dedicat)
* **Controlul Sesiunilor de Curs:** Porniți sau opriți sesiunea de prezență pentru materia curentă printr-un singur click.
* **Cod QR Dinamic Anti-Fraudă:** Generare de coduri QR unice cu auto-refresh la fiecare 20 de secunde. Codurile vechi expiră automat, prevenind distribuirea fotografiilor cu codul QR către studenții absenți.
* **Statistici în Timp Real:** 
  * Indicatori vizuali comparativi (ex: *„Azi sunt cu X mai mulți studenți decât la cursul precedent”*).
  * Numărător în timp real al studenților prezenți în cadrul sesiunii active.
* **Export de Date:** Descărcare directă a listei de prezență în format `.CSV` pentru integrare rapidă în cataloage sau fișiere Excel.

### Module pentru Studenți (Experiență Fluidă)
* **Autentificare și Scanare Rapidă:** Acces direct la camera telefonului/scanner pentru logare rapidă la curs.
* **Confirmare Instantanee:** Notificare vizuală imediată în momentul înregistrării cu succes a prezenței.
* **Progres Personal:** Afișarea numărului total de prezențe acumulate și a unui **Progress Bar** interactiv care indică evoluția raportată la cerințele minime ale cursului.

---

## Tehnologii Utilizate

* **Backend:** Python 3.14, Flask, Flask-SQLAlchemy (SQLite)
* **Frontend:** HTML5, CSS3, JavaScript, Jinja2 Templates
* **Securitate & Rețea:** Ngrok (pentru expunerea securizată a serverului local pe mobil)

---

## Structura Proiectului

```text
SmartAttend/
├── app.py                  # Aplicația principală Flask (rute, logică QR și autentificare)
├── populeaza.py            # Script utilitar pentru generarea datelor inițiale de test
├── requirements.txt        # Dependențele Python ale proiectului
├── instance/
│   └── smartattend.db      # Baza de date SQLite
├── static/
│   ├── css/
│   │   └── style.css       # Stiluri UI custom (design responsive)
│   └── js/
│       └── script.js       # Logica de auto-refresh QR și comunicare asincronă (AJAX)
└── templates/
    ├── login.html          # Autentificare
    ├── register.html       # Înregistrare utilizatori
    ├── dashboard.html      # Panoul de control al profesorului
    └── succes_prezenta.html # Ecranul de confirmare și progres pentru student
```

---

## Instalare și Rulare Locală

### 1. Clonarea repozitoriului
```bash
git clone https://github.com/utilizator/SmartAttend.git
cd SmartAttend
```

### 2. Crearea și activarea mediului virtual
* **Windows:**
  ```bash
  python -m venv venv
  venv\Scripts\activate
  ```
* **Linux / macOS:**
  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

### 3. Instalarea dependențelor
```bash
pip install -r requirements.txt
```

### 4. Popularea bazei de date (Opțional)
Pentru a încărca date demo (materii, profesori, studenți de test):
```bash
python populeaza.py
```

### 5. Rularea aplicației
```bash
python app.py
```
Aplicația va fi accesibilă în browser la adresa: `http://127.0.0.1:5000`

---

## Accesul de pe Dispozitive Mobile (Scanare QR)

Deoarece studenții trebuie să scaneze codul QR cu propriile telefoane mobile în timpul cursului, aplicația trebuie să fie accesibilă în rețeaua locală sau prin internet:

1. Rulați utilitarul `ngrok` pus la dispoziție în proiect sau instalat separat:
   ```bash
   ngrok http 5000
   ```
2. Folosiți URL-ul securizat `https://...ngrok-free.app` furnizat de ngrok pentru a deschide dashboard-ul pe laptopul de la catedră.

---

## Protecție Anti-Fraudă

Sistemul rezolvă problema clasică a „prezenței prin procură” folosind două mecanisme cheie:
1. **Regenerare la 20s:** Token-ul criptat din interiorul codului QR este actualizat dinamic pe ecranul profesorului la fiecare 20 de secunde.
2. **Expirare Token:** Dacă un student face o poză codului QR și o trimite unui coleg, token-ul devine invalid înainte ca poza să poată fi procesată pe alt telefon.