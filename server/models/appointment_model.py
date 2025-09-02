from models.account_model import AccountModel
from models.patient_model import PatientModel

class AppointmentModel(AccountModel, PatientModel):
    def __init__(self, db):
        super().__init__(db)
    
    def save_appointment(self, data: dict):
        if not data: return False
        #data = {'datum': None, 'vrijeme': None, 'pacijent_id': None, 'doktor_id': None, 'hitnost': None}
        date_time = data['datum_vrijeme']
        chart_num = data['pacijent_id']
        doctor_id = data['doktor_id']
        urgency = data['hitnost']
        status = "Zakazan"
        
        if not urgency or urgency == '': urgency = 'rutina'
        if not self.is_chart_num_valid(chart_num) or not self.is_employee(doctor_id): 
            return False

        query = "INSERT INTO Termin (datum_vrijeme, brojKartona, doktorID, hitnost, status_t) \
                 VALUES (%s, %s, %s, %s, %s); "
        
        self._db.update_data(query, (date_time, chart_num, doctor_id, urgency, status))

        return True
    
    #pacijent, doktor, datum, vrijeme
    TRANSLATION_TABLE = {'datum_vrijeme': "t.datum_vrijeme", 'status': "IF (NOW() > t.datum_vrijeme AND t.status_t = 'Zakazan', 'Propušten', t.status_t)"}
    def get_appointments(self, search_params: dict):
        query = "SELECT t.id AS appointment_id, CONCAT(o_pacijent.ime, ' ', o_pacijent.prezime) AS pacijent, CONCAT(o_doktor.ime, ' ', o_doktor.prezime) AS doktor, t.datum_vrijeme AS datum_vrijeme, IF (NOW() > t.datum_vrijeme AND t.status_t = 'Zakazan', 'Propušten', status_t) AS status \
                 FROM Termin AS t \
                 INNER JOIN ZdravstveniKarton AS zk ON t.brojKartona = zk.brojKartona \
                 INNER JOIN Osoba AS o_pacijent ON o_pacijent.id = zk.osobaID \
                 INNER JOIN Korisnicki_racun AS kr ON  kr.id = t.doktorID\
                 INNER JOIN Radnik AS r ON r.id = kr.radnikID \
                 INNER JOIN Osoba AS o_doktor ON o_doktor.id = r.osobaID "

        conditions = []
        values = []
        for key, value in search_params.items():
            if value:
                column_name = AppointmentModel.TRANSLATION_TABLE.get(key) if key not in ["doktor", "pacijent"] else None
                if column_name:
                    conditions.append(f"{column_name} LIKE %s")
                    values.append(f"%{value}%")

        worker_ids = self.get_worker_ids(search_params['doktor'])
        if worker_ids:
            placeholders = ", ".join(['%s'] * len(worker_ids))
            conditions.append(f"t.doktorID IN ({placeholders})")
            values.extend([row['work_id'] for row in worker_ids])
        
        patient_chart_nums = self.get_patient_chart_nums(search_params['pacijent'])
        if patient_chart_nums:
            placeholders = ", ".join(['%s'] * len(patient_chart_nums))
            conditions.append(f"zk.brojKartona IN ({placeholders})")
            values.extend([row['chart_num'] for row in patient_chart_nums])

        if conditions:
            query += " WHERE " + " AND ".join(conditions) 
        query += "; "
        try:
            result = self._db.fetch_all(query, tuple(values))
            return result
        except: 
            return None
    
    def mark_appointment_status(self, appointment_id: str, status: str = "Završen"):
        if not appointment_id: (1, "Termin ne postoji.")
        if status not in ["Završen", "Otkazan"]: return (1, "Pogrešan status za termin.")
        query = "UPDATE Termin \
                 SET status_t = %s \
                 WHERE id = %s; "

        self._db.update_data(query, (status, appointment_id))
        return (0, "Termin ažuriran.")
    

    #Room check ins and outs and appointments.
    def get_rooms(self):
        query = "SELECT s.id AS room_id, brojSobe, kapacitet, brojZauzetihKreveta, naziv AS odjel, IF (brojZauzetihKreveta < kapacitet, 'Slobodna', 'Zauzeta') AS status_ \
                 FROM Soba AS s  \
                 INNER JOIN Odjel AS o ON o.id = s.odjelID; "
        result = self._db.fetch_all(query)
        return result
    
    def get_room(self, room_id: str):
        if not room_id: return None
        query = "SELECT s.id AS room_id, brojSobe, kapacitet, brojZauzetihKreveta, naziv as odjel\
                 FROM Soba AS s  \
                 INNER JOIN Odjel AS o ON o.id = s.odjelID \
                 WHERE s.id = %s; "
        result = self._db.fetch_one(query, (room_id,))
        return result
    
    def is_room(self, room_id: str):
        return self.get_room(room_id) != None
    
    def get_room_id(self, room_num: str, department: str):
        if not room_num or not department: return None
        query = "SELECT s.id AS id\
                 FROM Soba AS s \
                 INNER JOIN Odjel AS o ON o.id = s.odjelID \
                 WHERE s.brojSobe = %s AND o.naziv = %s; "
        result = self._db.fetch_one(query, (room_num, department))
        return result['id'] if result else None

    def get_active_patient_profile(self, chart_num):
        query = "SELECT * FROM Pacijent_Profil \
                 WHERE brojKartona = %s AND datumOdjave IS NULL; "
        result = self._db.fetch_one(query, (chart_num,))
        return result
    
    def is_patient_checked_in(self, chart_num: str):
        result = self.get_active_patient_profile(chart_num)
        return len(result) > 0 if result else False
    
    def is_patient_in_room(self, chart_num: str, room_id: str):
        query = "SELECT * FROM Pacijent_Profil \
                 WHERE brojKartona = %s AND sobaID = %s; "
        result = self._db.fetch_one(query, (chart_num, room_id))
        return result != None

    def check_in_room(self, data: dict):
        try:
            chart_num = data['chart_num']
            if not self.is_chart_num_valid(chart_num): return (1, "Broj kartona ne postoji!")
            if self.is_patient_checked_in(chart_num): return  (1, "Pacijent je već prijavljen u sobu.")
            admission_date = data['admission_date']
            reason = data['reason']
            doctor_id = data['doctor_id']
            room_num = data['room_num']
            department = data['department']
            room_id = self.get_room_id(room_num, department)
            if not room_id: return (1, "Soba ne postoji")

            query_values = [
                ("INSERT INTO Pacijent_Profil (brojKartona, datumPrijema, razlogSmjestaja, doktorID, sobaID) \
                 VALUES (%s, %s, %s, %s, %s); ", (chart_num, admission_date, reason, doctor_id, room_id)),
                ("UPDATE Soba SET brojZauzetihKreveta = LEAST(brojZauzetihKreveta + 1, kapacitet) WHERE id = %s", (room_id,))
            ]
            self._db.process_batch(query_values)
            return (0, "Soba rezervisana i pacijent prijavljen.")
        except:
            return (1, "Nepoznata greška prilikom rezervisanja sobe i prijavljivanja pacijenta.")
    
    def check_out_patient(self, data: dict):
        try:
            chart_num = data['chart_num']
            if not self.is_chart_num_valid(chart_num): return (1, "Broj kartona ne postoji.")
            if not self.is_patient_checked_in(chart_num): return  (1, "Pacijent nije prijavljen.")
            checkout_date = data['checkout_date']
            patient_profile = self.get_active_patient_profile(chart_num)
            room_data = self.get_room(patient_profile['sobaID'])

            query1 = "UPDATE Pacijent_Profil \
                      SET datumOdjave = %s \
                      WHERE id = %s; "
            
            query2 = "UPDATE Soba SET brojZauzetihKreveta = GREATEST(brojZauzetihKreveta - 1, 0) WHERE id = %s"

            self._db.process_batch([
                (query1, (checkout_date, patient_profile['id'])),
                (query2, (room_data['room_id'],))
            ])
            return (0, f"Pacijent (Karton: {patient_profile['brojKartona']}) odjavljen iz sobe {room_data['odjel']} - {room_data['brojSobe']}.") 
        except:
            return (1, "Nepoznata greška prilikom odjavljivanja pacijenta.")