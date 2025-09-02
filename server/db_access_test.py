import datetime
#print(datetime.date(2000, 14, 14).strftime("%Y-%M-%D"))

from models.account_model import *
from models.patient_model import *
from utils.pooled_database import PooledDatabase

db = PooledDatabase(
    user = "root",
    password = "password",
    host = "localhost",
    database = "BIS",
    port = 3306
).create_pool()

#print(AccountModel(db).get_user("root-admin", "password"))

datum_rodjenja = datetime.datetime(2000, 10, 14)#.strftime("%Y-%M-%D %H:%M:%S")
new_chart = {
    'ime': "Neka",
    'prezime': "Osoba",
    'jmbg': "4444444444444",
    'datum_rođenja': datum_rodjenja,
    'spol': "Drugo",
    'adresa_stanovanja': "Neka ulica",
    'osiguranje': 'N/A'
}

#print(PatientModel(db).create_patient_chart(new_chart))

new_chart2 = {
    'broj_kartona': "1"
}

#print(PatientModel(db).get_patient_charts(new_chart2))

#print(PatientModel(db).get_diagnosis(4))

