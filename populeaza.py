from app import app, db, User, Sesiune, Prezenta
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import secrets
import random

def populeaza_pentru_prezentare_extins():
    with app.app_context():
        # 1. Curățăm tot pentru a evita duplicatele
        db.drop_all()
        db.create_all()

        # 2. Cele 7 Materii și cei 7 Profesori
        materii = [
            "Dezvoltarea Aplicatiilor WEB",
            "Calcul Numeric",
            "Sisteme de Gestiune a Bazelor de Date",
            "Limbaje Formale si Compilatoare",
            "Tehnici Avansate de Programare",
            "Tehnici de Optimizare",
            "Practica de Specializare"
        ]

        nume_profesori = [
            "Ion Popescu", "Maria Ionescu", "Andrei Radu", "Elena Marin",
            "Cristian Stan", "Ana Dobre", "Mihai Neagu"
        ]

        profesori = []
        for i in range(7):
            # Creăm conturile: prof1@universitate.ro, prof2@universitate.ro, etc.
            prof = User(nume=nume_profesori[i], email=f'profesor{i+1}@universitate.ro', parola=generate_password_hash("123"), rol='profesor')
            db.session.add(prof)
            profesori.append(prof)
        db.session.commit()

        # 3. Cei 30 de Studenți
        nume_studenti = [
            'Alexandru Radu', 'Elena Popa', 'Andrei Vasile', 'Ioana Marin', 'Mihai Stan',
            'Ana Dobre', 'Cristian Neagu', 'Diana Albu', 'Bogdan Iancu', 'Florina Toma',
            'George Vasile', 'Carmen Dumitru', 'Marian Stoica', 'Alina Munteanu', 'Vasile Lupu',
            'Roxana Florea', 'Adrian Tudor', 'Mihaela Enache', 'Cosmin Petrescu', 'Laura Dinu',
            'Stefan Barbu', 'Simona Rusu', 'Paul Diaconu', 'Andreea Gherghe', 'Nicolae Sava',
            'Monica Iacob', 'Dan Cojocaru', 'Valentina Nita', 'Gabriel Voinea', 'Daniela Macovei'
        ]
        
        studenti = []
        for i, nume in enumerate(nume_studenti):
            # Creăm conturile: student1@universitate.ro ... student30@universitate.ro
            student = User(nume=nume, email=f'student{i+1}@universitate.ro', parola=generate_password_hash('123'), rol='student')
            db.session.add(student)
            studenti.append(student)
        db.session.commit()

        # 4. Generăm 7 Săptămâni de istoric pentru FIECARE materie
        acum = datetime.now()

        for saptamana in range(7, 0, -1): # De la 7 săptămâni în urmă, până la 1 săptămână în urmă
            zile_in_urma = saptamana * 7
            data_baza_sesiune = acum - timedelta(days=zile_in_urma)

            for i, materie in enumerate(materii):
                # Distribuim materiile în zile/ore diferite ca să pară un orar real
                data_sesiune = data_baza_sesiune + timedelta(days=i, hours=random.randint(8, 16))

                sesiune = Sesiune(
                    materie=materie,
                    token_qr=secrets.token_hex(16),
                    profesor_id=profesori[i].id, # Legăm profesorul specific de materia lui
                    activa=False,
                    data_creare=data_sesiune
                )
                db.session.add(sesiune)
                db.session.commit()

                # Prezență: între 18 și 29 de studenți prezenți din totalul de 30 (simulăm absențe random)
                numar_prezenti = random.randint(18, 29)
                studenti_prezenti = random.sample(studenti, numar_prezenti)

                for stud in studenti_prezenti:
                    # Simulăm scanarea între 1 și 20 de minute de la începerea cursului
                    ora_scanare = data_sesiune + timedelta(minutes=random.randint(1, 20), seconds=random.randint(0, 59))
                    prezenta = Prezenta(student_id=stud.id, sesiune_id=sesiune.id, ora_scanare=ora_scanare)
                    db.session.add(prezenta)
        
        db.session.commit()
        print("✅ SUCCESS: Baza de date a fost populată masiv!")
        print("🧑‍🏫 Conturi profesori: profesor1@universitate.ro până la profesor7@universitate.ro | Parola pentru toți: 123")
        print("🎓 Conturi studenți: student1@universitate.ro până la student30@universitate.ro | Parola pentru toți: 123")

if __name__ == '__main__':
    populeaza_pentru_prezentare_extins()