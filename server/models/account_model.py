from models.person_model import PersonModel

class AccountModel(PersonModel):
    def __init__(self, db):
        super().__init__(db)
    
    def get_user(self, work_id: str, password: str):
        if not work_id or not password: return (1, "Radni id i lozinka ne smiju biti prazni.")
        query = "SELECT o.ime AS ime, o.prezime AS prezime, u.naziv AS uloga_naziv, kr.lozinka AS lozinka, kr.id AS radni_id \
                FROM Uloga AS u \
                INNER JOIN Korisnicki_racun AS kr ON u.id = kr.ulogaID \
                INNER JOIN Radnik AS r ON kr.radnikID = r.id \
                INNER JOIN Osoba AS o ON o.id = r.osobaID \
                WHERE kr.id = %s; "
        try:
            result = self._db.fetch_one(query, (work_id,))
            if not result: 
                return (1, "Neispravan korisnički ID i/ili lozinka.")
            
            if self.verify_credentials(work_id, password, result['radni_id'], result['lozinka']):
                return (0, result)
            else:
                return (1, "Neispravan korisnički ID i/ili lozinka.")
        except: 
            return (1, "Nepoznata greška prilikom prijave.")
    
    def verify_credentials(self, work_id: str, password: str, fetched_id: str, fetched_password: str):
        if not fetched_id or not fetched_password: return False
        if fetched_id == work_id and fetched_password == password:
            return True
        return False

    def get_worker_ids(self, person_data: str):
        if not person_data or person_data == "": return None
        query = "SELECT kr.id as work_id\
                 FROM Osoba AS o \
                 INNER JOIN Radnik AS r ON o.id = r.osobaID \
                 INNER JOIN Korisnicki_racun AS kr ON r.id = kr.radnikID "

        values = person_data.split(" ")
        if len(values) == 2:
            query += "WHERE o.ime LIKE %s AND o.prezime LIKE %s; "
            name, surname = values
            values = f"{name}%", f"{surname}%"
        else:
            query += "WHERE o.ime LIKE %s OR o.prezime LIKE %s OR kr.id LIKE %s; "
            values = (f"{person_data}%", f"{person_data}%", f"{person_data}%")
        try:
            results = self._db.fetch_all(query, values)
            return results
        except:
            return None
    
    def get_role_name(self, role_id: str):
        if not role_id and not role_id.isnumeric(): return ""
        query = "SELECT naziv FROM Uloga WHERE id = %s; "
        result = self._db.fetch_one(query, (role_id,))
        return result['naziv'] if result else ""
    
    def get_role_id(self, role_name: str):
        if not role_name and not role_name.isnumeric(): return ""
        query = "SELECT id FROM Uloga WHERE naziv = %s; "
        result = self._db.fetch_one(query, (role_name.lower(),))
        return result['id'] if result else ""
       
    def is_employee(self, work_id: str | int):
        if not work_id: return False
        query = "SELECT id FROM Korisnicki_racun WHERE id = %s; "
        result = self._db.fetch_one(query, (work_id,))
        return result != None
    
    def get_account_data(self, work_id: str):
        if not work_id: return None
        query = "SELECT * FROM Korisnicki_racun WHERE id = %s; "
        result = self._db.fetch_one(query, (work_id,))
        return result

    def make_account(self, data: dict):
        if not data: return (1, "Greška, nisu poslani podaci.")
        work_id = data['radni_id']
        if self.is_employee(work_id): return (1, f"Radni id {work_id} za račun je već uzet.")
        ssn = data['jmbg']
        role = data['uloga']
        password = data['lozinka']
        employment_date = data['datum_zaposlenja']

        person_id = self.get_person_id(ssn)
        if not person_id:
            name = data['ime']
            surname = data['prezime']
            gender = data['spol']
            birthdate = data['datum_rođenja']
            self._db.update_data("INSERT INTO Osoba (ime, prezime, JMBG, datumRodjenja, spol) VALUES (%s, %s, %s, %s, %s); ", (name, surname, ssn, birthdate, gender))
            person_id = self.get_person_id(ssn)
        
        query_values = [
                ("INSERT INTO Radnik (plata, osobaID, datumZaposlenja) VALUES (%s, %s, %s); ", (0, person_id, employment_date)),
                ("INSERT INTO Korisnicki_racun (id, lozinka, ulogaID, radnikID) VALUES (%s, %s, %s, (SELECT id FROM Radnik WHERE osobaID = %s)); ", (work_id, password, self.get_role_id(role), person_id))
            ]
        self._db.process_batch(query_values)
        return (0, f"Korisnički račun za {work_id} uspješno napravljen!")