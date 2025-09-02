from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]

WINDOW_WIDTH = 1536
WINDOW_HEIGHT = 800

#WINDOW_WIDTH = 900
#WINDOW_HEIGHT = 600

class TAB_BUTTONS:
    class PATIENTS_SUBVIEW:
        SEARCH = "Pretraga"
        ENTER_DIAGNOSIS = "Unos pregleda"
        MAKE_CHART = "Napravi karton"
    
    class APPOINTMENT_SUBVIEW:
        SEARCH = "Termini"
        NEW_APPOINTMENT = "Novi termin"
    
    class ROOMS_SUBVIEW:
        CHECK_IN = "Prijava"
        CHECK_OUT = "Odjava"  

    class ADMIN_SUBVIEW:
        MAKE_ACCOUNT = "Napravi račun"   

