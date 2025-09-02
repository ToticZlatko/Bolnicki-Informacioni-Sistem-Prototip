import pygame, datetime
from time import sleep as time_sleep
from threading import Thread

from main.controllers.abstract_controller import *
from main.views.main_screen import MainView, BUTTON_LABELS
from main.views.diagnosis_window import open_diagnosis_window, terminate_window
from utils import parameters

class MainScreenController(AbstractController):
    SERVER_EVENTS = MethodRegistry()

    def __init__(self, app, user_data):
        super().__init__(app)
        self.main_screen_view = MainView(app.window.get_rect(), app.window)

        self.load_user_data(user_data)
        self.send_server_request(app, "load_rooms", REQUEST_TYPES.READ, "request_rooms", {'data': None})
        
        self.skip = False
        self._clicked_appointment_index = None
        self._shift = False
    
    def render(self, surface): 
        self.main_screen_view.render(surface)

    def tick(self, mouse): 
        self.main_screen_view.tick(mouse)
        self._process_server_events()

    def on_event(self, event, mouse, app): 
        self.main_screen_view.on_event(event, mouse)
        self.skip = self.main_screen_view.has_processed_event()
        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                if not self._check_for_subview_context_change(event, mouse, app):
                    self._process_subview_interactions(event, mouse, app)

                if self.main_screen_view and self.main_screen_view.get_active_subview().has_tab_switched():
                    app.play_audio("shutter_click")
            
            case pygame.KEYDOWN:
                if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT): self._shift = True
            
            case pygame.KEYUP:
                if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT): self._shift = False
        self.skip = False
    
    def load_user_data(self, user_data: dict):
        self._user_data = user_data
        self.main_screen_view.welcome_subview.set_username(f"{user_data['ime']} {user_data['prezime']}")
        return self

    #method for checking if UI activity happened to prevent event bleeding into controller 
    #metoda za provjeru aktivnosti u UI da se spriječi prelaženje događaja obrađenog u pogledu u kontroler.
    def _ui_event_processed(self):
        return self.skip
    
    def _process_subview_interactions(self, event, mouse, app):
        match(self.main_screen_view.get_active_subview()):
            case self.main_screen_view.health_charts:
                self._process_health_charts(event, mouse, app)
            
            case self.main_screen_view.appointments:
                self._process_appointments(event, mouse, app)
            
            case self.main_screen_view.rooms:
                self._process_rooms(event, mouse, app)
            
            case self.main_screen_view.admin:
                self._process_admin(event, mouse, app)
                        
    def _check_for_subview_context_change(self, event, mouse, app):
        for btn in self.main_screen_view.get_tab_buttons():
            if btn.is_clicked(mouse):
                app.play_audio("button_click1")
                match(btn.get_text()):
                    case BUTTON_LABELS.PACIJENTI: 
                        self.main_screen_view.switch_subview_context(self.main_screen_view.health_charts)
                    
                    case BUTTON_LABELS.TERMINI:
                        self.main_screen_view.switch_subview_context(self.main_screen_view.appointments)
                    
                    case BUTTON_LABELS.SOBE:
                        #self.main_screen_view.switch_subview_context(self.main_screen_view.welcome_subview)
                        self.main_screen_view.switch_subview_context(self.main_screen_view.rooms)
                    
                    case "Admin":
                        self.main_screen_view.switch_subview_context(self.main_screen_view.admin)
                    
                    case BUTTON_LABELS.ODJAVA:
                        self._process_log_out()
                return True
        return False
    
    #-------------------PATIENTS/PACIJENTI-------------------
    def _process_health_charts(self, event, mouse, app):
        health_charts = self.main_screen_view.health_charts
        match(health_charts.active_tab):
            case parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.SEARCH: 
                tab = health_charts.get_active_tab()  
                match(tab.state):              
                    case 0:
                        if tab.util_btn.is_clicked(mouse): #Search / Pretraži
                            tab.chart_table.clear_rows()
                            self._get_patient_charts(tab, app)
                        
                        elif health_charts.get_active_tab().util_btn.is_right_clicked(mouse):
                            tab.chart_table.clear_rows()
                        
                        elif not self._ui_event_processed():
                            record = tab.chart_table.get_clicked_row(mouse)
                            if record: 
                                self.send_server_request(app, "fetched_patient", REQUEST_TYPES.READ, "request_patient", {'chart_num': record[1][4]})
                    case 1:
                        if tab.back_btn.is_clicked(mouse):
                            tab.to_main_tab_screen()
                        
                        elif tab.search_diagnosis_btn.is_clicked(mouse):
                            fields = tab.record_search_form.get_elements()
                            search_params = [""]
                            search_params.extend([field.get_text(False) for field in fields])
                            tab.diagnosis_table.filter_rows(search_params)

                        else: 
                            record = tab.diagnosis_table.get_clicked_row(mouse)
                            if record:
                                data = {
                                    'datum_pregleda': record[1][1],
                                    'doktor': record[1][2],
                                    'checkup_num': record[1][3],
                                    'šifra': record[1][4]
                                }
                                self.send_server_request(app, "diagnosis_retrieved", REQUEST_TYPES.READ, "request_diagnosis", data)
            
            case parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.ENTER_DIAGNOSIS:
                tab = health_charts.get_active_tab() 
                if tab.util_btn.is_clicked(mouse):
                    if self._user_data['uloga_naziv'] not in ["doktor", "administrator"]:
                        self.display_message("Nemate ovlasti za unošenje dijagnoze!")
                        return
                    fields = tab.form.get_elements()
                    chart_num, diagnosis_code = fields[0].get_text(False), fields[1].get_text(False)
                    if not chart_num.isdigit():
                        self.display_message("Unesite broj kartona (samo brojevi)!")
                        return
                    diagnosis = tab.diagnosis_input.get_text(False)
                    if diagnosis.strip("<n>").strip(" ")  == '':
                        self.display_message("Dijagnoza ne smije biti prazna!")
                        return
                    patient_checkup = {
                        'chart_num': chart_num,
                        'diagnosis_code': diagnosis_code if diagnosis_code != '' else "N/A",
                        'diagnosis': diagnosis,
                        'urgency': "rutina",
                        "doctorID": self._user_data['radni_id']
                    }
                    self._disable_button("diagnosis_insert_success", tab.util_btn)
                    self.send_server_request(app, "diagnosis_insert_success", REQUEST_TYPES.UPDATE, "enter_diagnosis", patient_checkup)
            
            #"Ime", "Prezime", "JMBG", "Datum rođenja", "Spol", "Adresa stanovanja", "Osiguranje"
            case parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.MAKE_CHART:
                tab = health_charts.get_active_tab()
                if tab.util_btn.is_clicked(mouse):
                    try:
                        make_chart = {}
                        for text_field in tab.form.get_elements():
                            value = text_field.get_text(False)
                            field_name = text_field.get_placeholder().lower().replace(" ", "_")
                            if value == "" and field_name != "osiguranje":
                                self.display_message(f"Morate popuniti sva obavezna polja!")
                                return
                            make_chart[field_name] = value
                        
                        date = make_chart['datum_rođenja']
                        date = tuple([int(part) for part in date.split("-")])
                        make_chart['datum_rođenja'] = datetime.datetime(*date, *(0, 0, 0))
                        
                        if make_chart['osiguranje'] == '': make_chart['osiguranje'] = "N/A"
                        if not make_chart['jmbg'].isdigit() or len(make_chart['jmbg']) != 13:
                            self.display_message(f"Nepravilan format za JMBG.")
                            return
                        
                        self._disable_button("chart_success", tab.util_btn)
                        self.send_server_request(app, "chart_success", REQUEST_TYPES.UPDATE, "make_chart", make_chart)
                    except ValueError as ve:
                        print(ve)
                        self.display_message(f"Netačan format za datum, format je (YYYY-MM-DD).")
                    except Exception as e:
                        print(e)
                        self.display_message(f"Greška prilikom unosa kartona, pokušajte ponovo!")
    
    def add_date_time(self, date: str, time: str):
        if not date or not time: return ""
        date = [int(d) for d in date.split("-")]
        time = [int(t) for t in time.split(":")]
        return datetime.datetime(*date, *time)#.strftime("%Y-%m-%d %H:%M") 

    #"Ime", "Prezime", "Broj kartona", "JMBG", "Datum rođenja", "Adresa stanovanja"
    def _get_patient_charts(self, tab, app):
        ct = tab.chart_table
        ct.clear_rows()
        name_translate = {'Ime': "ime", 'Prezime': "prezime", 'Broj kartona': "broj_kartona", 'JMBG': "jmbg", 'Datum rođenja': "datum_rođenja", 'Adresa stanovanja': "adresa_stanovanja"}
        search_params = {}
        for text_field in tab.form.get_elements():
            value = text_field.get_text(False).replace("%", "")
            field_name = text_field.get_placeholder()
            if value != "":
                search_params[name_translate[field_name]] = value
        if search_params:
            self._disable_button("fetched_charts", tab.util_btn)
            self.send_server_request(app, "fetched_charts", REQUEST_TYPES.READ, "request_patient_charts", search_params)
            self.main_screen_view.display_loading_message()
        else:
            self.display_message("Polja ne smiju biti prazna!")
    
    @SERVER_EVENTS.register("fetched_charts")
    def _fetched_charts_handler(self, response: ServerResponse):
        charts: dict = response.get_content(self.app.client_connection.get_token())
        Thread(target = self._loading_charts_thread, args = [charts], daemon = True).start()
    
    def _loading_charts_thread(self, charts: dict):
        if not charts: return
        try:
            ct = self.main_screen_view.health_charts.tabs[parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.SEARCH].chart_table
            self.main_screen_view.display_loading_message()
            ct.clear_rows()
            for i, chart, in enumerate(charts):
                if chart['datum_rođenja']:
                    chart['datum_rođenja'] = chart['datum_rođenja'].strftime("%Y-%m-%d")
                ct.add_row([f"{i+1}.", *[str(column) for column in chart.values()]])
            ct.set_lock(False)
            self.app.trigger_rerender()
        except Exception as e:
            print(f"Loading error: {e.with_traceback(e.__traceback__)}")
        finally:
            self.main_screen_view.remove_loading_message()

    @SERVER_EVENTS.register("fetched_patient")
    def _fetched_patient_handler(self, response: ServerResponse):
        content: dict = response.get_content(self.app.client_connection.get_token())
        patient = content.get("patient")
        records = content.get("records")
        Thread(target = self._loading_patient_data_thread, args = [patient, records], daemon = True).start()

    def _loading_patient_data_thread(self, patient_data: dict, records: dict):
        try:
            self.main_screen_view.display_loading_message()
            diagnosis_subtab = self.main_screen_view.health_charts.tabs[parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.SEARCH]
            diagnosis_subtab.load_patient(patient_data, records)
            diagnosis_subtab.to_patient_screen()
            self.app.trigger_rerender()
        except Exception as e:
            self.display_message("Greška prilikom učitavanja pacijenta.")
            print(f"Loading error: {e.with_traceback(e.__traceback__)}")
        finally:
            self.main_screen_view.remove_loading_message()

    @SERVER_EVENTS.register("diagnosis_retrieved") #request_diagnosis
    def _opening_external_diagnosis_window_handler(self, response: ServerResponse):
        content: dict = response.get_content(self.app.client_connection.get_token())
        checkup_num = content.get("checkup_num")
        diagnosis = content.get("diagnosis")
        if not diagnosis: return
        metadata = {}
        tab = self.main_screen_view.health_charts.tabs["Pretraga"]
        for text_field in tab.get_patient_data():
            field_name, value = text_field.get_text().split(":")[0:2]
            field_name = field_name.lower().replace(" ", "_")
            metadata[field_name] = value
        metadata['broj_pregleda'] = checkup_num
        metadata['doktor'] = content.get("doktor")
        metadata['datum_pregleda'] = content.get("datum_pregleda")
        data = {
            'metadata': metadata,
            'diagnosis': diagnosis
        }
        open_diagnosis_window(data)

    @SERVER_EVENTS.register("diagnosis_insert_success")
    def _diagnosis_insert_success_handler(self, response: ServerResponse):
        tab = self.main_screen_view.health_charts.tabs[parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.ENTER_DIAGNOSIS]
        fields = tab.form.get_elements()
        for field in fields:
            field.clear_text()
        tab.diagnosis_input.clear_text()
        content: dict = response.get_content(self.app.client_connection.get_token())
        self.display_message(content.get("message"), "green")
        
        tab = self.main_screen_view.health_charts.tabs[parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.SEARCH]
        if tab.state == 1 and tab.get_chart_num() == content.get("chart_num"):
            self.send_server_request(self.app, "fetched_patient", REQUEST_TYPES.READ, "request_patient", {'chart_num': content.get("chart_num")})
    
    @SERVER_EVENTS.register("chart_success")
    def _handle_chart_success(self, response: ServerResponse):
        tab = self.main_screen_view.health_charts.tabs[parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.MAKE_CHART]
        fields = tab.form.get_elements()
        for field in fields:
            field.clear_text()
        self.display_message(response.get_content(self.app.client_connection.get_token()), "green")


    #-------------------APPOINTMENTS/TERMINI-------------------
    def _process_appointments(self, event, mouse, app):
        appointments = self.main_screen_view.appointments    
        match(appointments.active_tab):
            case parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.SEARCH:
                tab = appointments.get_active_tab()
                if tab.util_btn.is_clicked(mouse):
                    if tab.util_btn.get_text() == "Pretraži":
                        self._request_filtered_appointments(app, tab)
                    else:
                        appointment_id = tab.appointments_table.get_row_metadata(self._clicked_appointment_index)
                        data = {'appointment_id': appointment_id, 'status': "Završen" if tab.util_btn.get_text() == "Označi" else "Otkazan"}
                        self._disable_button("appointment_marked", tab.util_btn)
                        self.send_server_request(app, "appointment_marked", REQUEST_TYPES.UPDATE, "mark_appointment_status", data)
                        tab.util_btn.modify(text = "Pretraži", color = (47, 141, 255), hover_color = (64, 200, 200))
                    return

                if self._ui_event_processed(): return
                record = tab.appointments_table.get_clicked_row(mouse)
                if record:
                    status_index = tab.appointments_table.get_column_index_by_name("Status")
                    if status_index and record[1][status_index] in ('Zakazan', 'Propušten'):
                        if self._shift:
                            tab.util_btn.modify(text = "Otkaži", color = (200, 0, 0), hover_color = (250, 0, 0))
                        else:
                            tab.util_btn.modify(text = "Označi", color = (0, 200, 0), hover_color = (0, 250, 0))
                        self._clicked_appointment_index = record[0]
                        return   
                tab.util_btn.modify(text = "Pretraži", color = (47, 141, 255), hover_color = (64, 200, 200))
                self._clicked_appointment_index = None
            
            case parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.NEW_APPOINTMENT: 
                tab = appointments.get_active_tab()
                if tab.util_btn.is_clicked(mouse) and not self._ui_event_processed(): #Zakaži
                    try:
                        fields = tab.form.get_elements()
                        data = {'datum': None, 'vrijeme': None, 'pacijent_id': None, 'doktor_id': None, 'hitnost': ''}
                        if len(fields) != len(data.keys()): raise Exception("Incorrect number of form fields.")
                        for i, key in enumerate(data.keys()):
                            data[key] = fields[i].get_text(False)
                            if not data[key]:
                                self.display_message("Morate popuniti sva polja!")
                                return
                        date = data['datum'] 
                        time = data['vrijeme']
                        data['datum_vrijeme'] = self.add_date_time(date, time)
                        self._disable_button("appointment_success", tab.util_btn)
                        self.send_server_request(app, "appointment_success", REQUEST_TYPES.UPDATE, "make_appointment", data)
                        return True
                    except ValueError as ve:
                        print(ve)
                        self.display_message(f"Netačan format za datum, format je (YYYY-MM-DD)!")
                    except Exception as e:
                        print(f"Error: {e}")
                        self.display_message(f"Nepoznata greška.")
        return False
    
    def _request_filtered_appointments(self, app, tab):
        try:
            data = {'pacijent': None, 'doktor': None, 'datum': "", 'vrijeme': "00:00", 'status': ''}
            search_fields = tab.form.get_elements()
            for i, key in enumerate(data.keys()):
                data[key] = search_fields[i].get_text(False)
            date = data['datum']
            time = data['vrijeme']
            data['datum_vrijeme'] = date + time
            self._disable_button("appointments_retrieved", tab.util_btn)
            self.send_server_request(app, "appointments_retrieved", REQUEST_TYPES.READ, "request_appointments", data)
            self.main_screen_view.display_loading_message()
            return True
        except ValueError as ve:
            print(ve)
            self.display_message(f"Netačan format za datum, format je (YYYY-MM-DD)!")
        except Exception as e:
            print(f"Error: {e}")
            self.display_message(f"Nepoznata greška.")

    
    @SERVER_EVENTS.register("appointments_retrieved") #request_appointments
    def _handle_appointments(self, response: ServerResponse):
        appointments: dict = response.get_content(self.app.client_connection.get_token())
        if not appointments: return
        try:
            self.main_screen_view.display_loading_message()
            tab = self.main_screen_view.appointments.tabs["Termini"]
            at = tab.appointments_table
            at.clear_rows()
            for i, appointment in enumerate(appointments): #["Rbr.", "Pacijent", "Doktor", "Datum", "Vrijeme", "Status"]
                appointment: dict
                date = appointment['datum_vrijeme'].strftime("%Y-%m-%d")
                time = appointment['datum_vrijeme'].strftime("%H:%M")
                at.add_row([f"{i+1}.", str(appointment['pacijent']), str(appointment['doktor']), date, time, appointment['status']])
                at.add_row_metadata(appointment['appointment_id'])
            at.set_lock(False)
        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.main_screen_view.remove_loading_message()
    
    @SERVER_EVENTS.register("appointment_marked")
    def _handle_appointment_marked(self, response: ServerResponse):
        try:
            tab = self.main_screen_view.appointments.tabs[parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.SEARCH]
            self._request_filtered_appointments(self.app, tab)
            self.display_message(response.get_content(self.app.client_connection.get_token()), "green")
        except: pass
    
    @SERVER_EVENTS.register("appointment_success") #make_appointment
    def _handle_appointment_success(self, response: ServerResponse):
        try:
            tab = self.main_screen_view.appointments.tabs[parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.NEW_APPOINTMENT]
            fields = tab.form.get_elements()
            for field in fields:
                field.clear_text()
            self.display_message(response.get_content(self.app.client_connection.get_token()), "green")
        except: pass


    #-------------------ROOMS/SOBE-------------------
    def _process_rooms(self, event, mouse, app):
        rooms = self.main_screen_view.rooms

        if self.main_screen_view.is_room_modal_open():
            rrm = self.main_screen_view.reserve_room_modal
            if rrm.is_confirmed(mouse):#check_in_room
                room_num, department = rrm.get_room_info()
                data = {
                    'chart_num': rrm.get_chart_number(False),
                    'reason': rrm.reason_txt.get_text(False),
                    'admission_date': datetime.datetime.now(),
                    'room_num': room_num,
                    'department': department,
                    'doctor_id': self._user_data['radni_id']
                }
                self._disable_button("room_reserved", rrm.confirm_button)
                self.send_server_request(app, "room_reserved", REQUEST_TYPES.UPDATE, "check_in_room", data)
            return
    
        match(rooms.active_tab):
            case parameters.TAB_BUTTONS.ROOMS_SUBVIEW.CHECK_IN:
                tab = rooms.get_active_tab()

                if tab.util_btn.is_clicked(mouse) and tab.util_btn.get_text() == "Prijavi":
                    self.main_screen_view.display_room_reservation_modal()
                    tab.util_btn.modify(text = "Pretraži", color = (47, 141, 255), hover_color = (64, 200, 200))
                
                elif tab.util_btn.is_clicked(mouse) and tab.util_btn.get_text() == "Pretraži":
                    fields = tab.form.get_elements()
                    search_params = ["", fields[0].get_text(False), fields[1].get_text(False), "", fields[2].get_text(False)]
                    tab.rooms_table.filter_rows(search_params)

                if self._ui_event_processed(): return
                record = tab.rooms_table.get_clicked_row(mouse)
                if record:
                    if record[1][4] == "Slobodna":
                        tab.util_btn.modify(text = "Prijavi", color = (0, 200, 0), hover_color = (0, 250, 0))
                        room_num, department = record[1][1], record[1][2]
                        self.main_screen_view.reserve_room_modal.set_room_num_and_department(f"{room_num}", f"{department}")
                        return
                tab.util_btn.modify(text = "Pretraži", color = (47, 141, 255), hover_color = (64, 200, 200))
            
            case parameters.TAB_BUTTONS.ROOMS_SUBVIEW.CHECK_OUT:
                tab = rooms.get_active_tab()
                if tab.util_btn.is_clicked(mouse): #Odjavi
                    fields = tab.form.get_elements()
                    name_translate = {'Broj kartona': 'chart_num'}
                    data = {}
                    for field in fields:
                        field_name = field.get_placeholder()
                        value = field.get_text(False).replace("%", "")
                        data[name_translate[field_name]] = value
                    data['checkout_date'] = datetime.datetime.now()
                    self._disable_button("patient_checked_out", tab.util_btn)
                    self.send_server_request(app, "patient_checked_out", REQUEST_TYPES.UPDATE, "check_out_patient", data)

    @SERVER_EVENTS.register("load_rooms")
    def _load_room_handler(self, response: ServerResponse):
        try:
            self.main_screen_view.display_loading_message()
            rt = self.main_screen_view.rooms.tabs["Prijava"].rooms_table
            rooms = response.get_content(self.app.client_connection.get_token())
            rt.clear_rows()
            for i, room in enumerate(rooms):
                rt.add_row([f"{i+1}.", f"{room['brojSobe']}", f"{room['odjel']}", f"{room['kapacitet']}", f"{room['status_']}"])
            rt.set_lock(False)
            rt.filter_rows()
        finally:
            self.main_screen_view.remove_loading_message()
    
    @SERVER_EVENTS.register("room_reserved")
    def _room_reservation_success_handler(self, response: ServerResponse):
        try:
            rrm = self.main_screen_view.reserve_room_modal
            rrm.clear_fields()
            msg = response.get_content(self.app.client_connection.get_token())
            self.display_message(msg, "green")
            self.send_server_request(self.app, "load_rooms", REQUEST_TYPES.READ, "request_rooms", {'data': None})
            time_sleep(0.3)
            self.main_screen_view.close_room_modal()
            self.app.trigger_rerender()
        except:
            self.display_message("Greška prilikom rezervacije sobe!")

    @SERVER_EVENTS.register("patient_checked_out")
    def _patient_checkout_success_handler(self, response: ServerResponse):
        try:
            msg = response.get_content(self.app.client_connection.get_token())
            tab = self.main_screen_view.rooms.tabs[parameters.TAB_BUTTONS.ROOMS_SUBVIEW.CHECK_OUT]
            for field in tab.form.get_elements():
                field.clear_text()
            self.send_server_request(self.app, "load_rooms", REQUEST_TYPES.READ, "request_rooms", {'data': None})
            self.display_message(msg, "green")
        except Exception as e:
            print(f"Error: {e}")
            self.display_message("Greška prilikom odjavljivanja pacijenta!")
    

    #-------------------ADMIN-------------------
    def _process_admin(self, event, mouse, app):
        admin = self.main_screen_view.admin
        match(admin.active_tab):
            case parameters.TAB_BUTTONS.ADMIN_SUBVIEW.MAKE_ACCOUNT:
                tab = admin.get_active_tab()
                if tab.util_btn.is_clicked(mouse):
                    name_translation = {
                        'Ime': "ime", 'Prezime': "prezime", 'JMBG': "jmbg", 'Radni ID': "radni_id", 'Spol': "spol", 'Datum rođenja': "datum_rođenja", 'Adresa stanovanja': "adresa_stanovanja", 
                        'Datum zaposlenja': "datum_zaposlenja",'Uloga': "uloga", 'Lozinka': "lozinka", "Potvrda lozinke": 'potvrda_lozinke'
                    }
                    data = {}
                    for field in tab.form.get_elements():
                        name = field.get_placeholder()
                        value = field.get_text(False).replace("%", "")
                        if not value: 
                            self.display_message("Morate popuniti sva polja!")
                            return
                        data[name_translation[name]] = value
                    
                    if len(data['radni_id']) > 10:
                        self.display_message("Radni id ne smije biti duži od 10 karaktera!")
                        return
                    if len(data['jmbg']) != 13:
                        self.display_message("JMBG mora biti imati biti dužine 13!")
                        return
                    
                    if data['lozinka'] == data['potvrda_lozinke']:
                        self._disable_button("account_made", tab.util_btn)
                        self.send_server_request(app, "account_made", REQUEST_TYPES.UPDATE, "make_user_account", data)
                    else:
                        self.display_message("Morate unijeti istu lozinku u potvrdi!")

    @SERVER_EVENTS.register("account_made")
    def _account_success_handler(self, response: ServerResponse):
        try:
            message = response.get_content(self.app.client_connection.get_token())
            tab = self.main_screen_view.admin.tabs[parameters.TAB_BUTTONS.ADMIN_SUBVIEW.MAKE_ACCOUNT]
            for field in tab.form.get_elements():
                field.clear_text()
            self.display_message(message, "green")
        except Exception as e:
            print(e)
            self.display_message("Nepoznata greška.")
    
    def _process_log_out(self):
        terminate_window()
        self.main_screen_view.cleanup()
        self.main_screen_view = None
        self._user_data = None
        self.SERVER_EVENTS.clear()
        self.app.client_connection.stop_token_tracker()
        self.app.change_controller_context("login-screen", True)
        self.app.remove_controller("main-screen")
        self.app = None
    
    @SERVER_EVENTS.register("error")
    def _handle_server_error(self, response: ServerResponse):
        self.main_screen_view.remove_loading_message()
        if isinstance(response, ServerResponse):
            content: dict = response.get_content(self.app.client_connection.get_token())
            self.display_message(content)
        elif isinstance(response, str):
            error_message = response
            self.display_message(error_message)
        self.main_screen_view.remove_loading_message()
        self.app.trigger_rerender()
    
    def display_message(self, message: str = "", color: str = "red"):
        self.main_screen_view.display_warning_message(message, color)
        match(color):
            case "red": self.app.play_audio("error")
            case "green": self.app.play_audio("success")
        return self
    
    def resize(self, old_window_size, window): 
        self.main_screen_view.resize(old_window_size, window)