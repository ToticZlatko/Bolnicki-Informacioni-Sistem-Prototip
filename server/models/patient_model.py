from models.person_model import PersonModel

class PatientModel(PersonModel):
    def __init__(self, db):
        super().__init__(db)
    
    def is_chart_num_valid(self, chart_num: int = None):
        if not chart_num: return False
        query = "SELECT brojKartona FROM ZdravstveniKarton WHERE brojKartona = %s; "
        return self._db.fetch_one(query, (chart_num,)) != None

    #ime, prezime, datum_rodjenja, broj_kartona, jmbg, adresa_stanovanja
    #"Ime", "Prezime", "Broj kartona", "JMBG", "Datum rođenja", "Adresa stanovanja"
    TRANSLATION_TABLE = {'ime': 'ime', 'prezime': 'prezime', 'broj_kartona': 'brojKartona', 'jmbg': 'JMBG', 'datum_rođenja': 'datumRodjenja', 'adresa_stanovanja': 'adresaStanovanja'}
    def get_patient_charts(self, search_params: dict):
        query = "SELECT o.ime AS ime, o.prezime AS prezime, o.datumRodjenja AS datum_rođenja, zk.brojKartona AS broj_kartona \
                 FROM ZdravstveniKarton AS zk \
                 INNER JOIN Osoba AS o ON o.id = zk.osobaID"
        
        conditions = []
        values = []
        for key, value in search_params.items():
            if value:
                column_name = PatientModel.TRANSLATION_TABLE.get(key)
                if column_name:
                    conditions.append(f"{column_name} LIKE %s")
                    values.append(f"%{value}%" if key == "datum_rođenja" else f"{value}%")
                    
        if conditions:
            query += " WHERE " + " AND ".join(conditions) 
        query += "; "
        try:
            result = self._db.fetch_all(query, tuple(values))
            return result
        except: 
            return None
    
    #"Ime: ", "Prezime: ", "Datum rođenja: ", "Broj kartona: ", "JMBG: ", "Spol: ", "Adresa stanovanja: ", "Osiguranje: "
    def get_patient(self, chart_num: str | int): 
        query = "SELECT o.ime, o.prezime, o.datumRodjenja AS datum_rođenja, zk.brojKartona, o.JMBG, o.spol, o.adresaStanovanja, zk.osiguranje \
                 FROM ZdravstveniKarton AS zk \
                 INNER JOIN Osoba AS o ON zk.osobaID = o.id \
                 WHERE zk.brojKartona = %s; "
        patient = self._db.fetch_one(query, (chart_num, ))
        if patient:
            records = self.get_patient_records(chart_num)
            return {'patient': patient, 'records': records}
        else:
            return None
        
    #datum, doktor, broj_pregleda, sifra
    def get_patient_records(self, chart_num: str | int):
        if not chart_num: return None
        query = "SELECT p.datumPregleda AS datum_pregleda, CONCAT(o.ime, ' ', o.prezime) as doktor, p.pregledID AS broj_pregleda, p.sifraDijagnoze AS šifra \
                 FROM Pregled AS p \
                 INNER JOIN Korisnicki_racun AS kr ON p.doktorID = kr.id \
                 INNER JOIN Radnik AS r ON kr.radnikID = r.id \
                 INNER JOIN Osoba AS o ON r.osobaID = o.id\
                 WHERE brojKartona = %s; "
        records = self._db.fetch_all(query, (chart_num,))
        return records

    def get_diagnosis(self, checkup_num: int):
        if not checkup_num: return
        query = "SELECT dijagnoza_opis FROM Pregled WHERE pregledID = %s; "
        result = self._db.fetch_one(query, (checkup_num,))
        return result['dijagnoza_opis'] if result else None

    def enter_diagnosis(self, checkup: dict):
        if not checkup: return (1, "Nema podataka.")
        chart_num = checkup.get("chart_num")
        diagnosis_code = checkup.get("diagnosis_code")
        diagnosis = checkup.get("diagnosis")
        urgency = checkup.get("urgency")
        doctor_work_id = checkup.get("doctorID")

        if not self.is_chart_num_valid(chart_num): return (1, "Broj kartona ne postoji")

        query = "INSERT INTO Pregled (brojKartona, hitnost, doktorID, dijagnoza_opis, sifraDijagnoze) \
                 VALUES (%s, %s, %s, %s, %s); "
        self._db.update_data(query, (chart_num, urgency, doctor_work_id, diagnosis, diagnosis_code))
        return (0, "Dijagnoza uspješno unesena.")
    
    #Ime, Prezime, JMBG, Datum rodjenja, Spol, Adresa stanovanja, Osiguranje
    def create_patient_chart(self, patient_data: dict = None):
        if not patient_data: return None
        name = patient_data['ime']
        surname = patient_data['prezime']
        ssn = patient_data['jmbg']
        dob = patient_data['datum_rođenja']
        gender = patient_data['spol']
        adress = patient_data['adresa_stanovanja']
        ensurance = patient_data['osiguranje']

        person_id = self.get_person_id(ssn)
        if person_id:
            query = "INSERT INTO ZdravstveniKarton (osobaID, osiguranje) VALUES (%s, %s); "
            self._db.update_data(query, (person_id, ensurance))
        else:
            query_values =[
                ("INSERT INTO Osoba (ime, prezime, JMBG, datumRodjenja, spol, adresaStanovanja) VALUES (%s, %s, %s, %s, %s, %s); ", (name, surname, ssn, dob, gender, adress)),
                ("INSERT INTO ZdravstveniKarton (osobaID, osiguranje) VALUES ((SELECT id FROM Osoba WHERE JMBG = %s), %s); ", (ssn, ensurance))
            ]
            self._db.process_batch(query_values)
        
        query = "SELECT brojKartona FROM ZdravstveniKarton WHERE osobaID = (SELECT id FROM Osoba WHERE JMBG = %s); "
        result = self._db.fetch_one(query, (ssn,))
        return result['brojKartona'] if result else None
    
    def get_patient_chart_nums(self, person_data: str):
        #Searches by name, surname, both or chart_num
        if not person_data or person_data == "": return None
        query = "SELECT zk.brojKartona AS chart_num\
                 FROM Osoba AS o \
                 INNER JOIN ZdravstveniKarton AS zk ON o.id = zk.osobaID "

        values = person_data.split(" ")
        if len(values) == 2:
            query += "WHERE o.ime LIKE %s AND o.prezime LIKE %s; "
            name, surname = values
            values = f"{name}%", f"{surname}%"
        else:
            query += "WHERE o.ime LIKE %s OR o.prezime LIKE %s OR zk.brojKartona LIKE %s; "
            values = (f"{person_data}%", f"{person_data}%", f"{person_data}%")
        try:
            results = self._db.fetch_all(query, values)
            return results
        except:
            return None