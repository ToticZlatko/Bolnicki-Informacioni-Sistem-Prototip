class PersonModel():
    def __init__(self, db):
        self._db = db
        super().__init__()
    
    def is_chart_num_valid(self, chart_num: int = None):
        if not chart_num: return False
        query = "SELECT brojKartona FROM ZdravstveniKarton WHERE brojKartona = %s; "
        return self._db.fetch_one(query, (chart_num,)) != None

    def get_person_id(self, ssn: str):
        if not ssn: return None
        query = "SELECT id FROM Osoba WHERE JMBG = %s; "
        result = self._db.fetch_one(query, (ssn,))
        return result['id'] if result else None
    
    def is_person_stored(self, ssn):
        return self.get_person_id(ssn) != None
    
    def get_person(self, uuid: str | int):
        if not uuid: return None
        query = "SELECT * FROM Osoba WHERE id = %s; "
        person = self._db.fetch_one(query, (uuid,))
        return person