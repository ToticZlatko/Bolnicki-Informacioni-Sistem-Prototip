from main.ui.elements import RetractableButton, UILabel, BasicButton
from main.ui.helpers import UIPositioner
from main.views.abstract_view import UIAbstractView
from main.ui.composites import *
from utils import parameters

BIRTHDAY_YEARS = (1900, datetime.datetime.now().year)

class UITabbedView(UIAbstractView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.main_container = UIContainer(rect, (255, 255, 255))
        self.last_tab_btn = None
        self.tabs = {}
        self.active_tab = None
        self.tab_switched = False
    
    def construct(self, container: UIContainer):
        self.positioner = UIPositioner(container.rect)
        self.construct_tabs()
        self.construct_tab_buttons(container, [tab_name for tab_name in self.tabs.keys()])

    def render(self, surface): 
        self.main_container.render(surface)

    def tick(self, mouse): 
        self.main_container.tick(mouse)
    
    def on_event(self, event, mouse): 
        self.main_container.on_event(event, mouse)
        if self.main_container.has_processed_event():
            self.flag_event_processed()
        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                for btn in self.get_tab_buttons():
                    if btn.is_clicked(mouse):
                        self.last_tab_btn = self.toggle_btn_lock(self.last_tab_btn, btn)
                        self.set_active_tab(btn.get_text())
                        self.flag_event_processed()
    
    def construct_tabs(self): pass

    def add_tab(self, tab_name: str, tab):
        if tab:
            self.tabs[tab_name] = tab

    def construct_tab_buttons(self, container: UIContainer, button_names = []):
        self.topbar = UIContainer(
            (
                container.rect.x, 
                0, 
                int(container.rect.width), 
                self.window.get_height() - container.rect.height
            )
        )
        container.add_element(self.topbar)
        container.set_borders(top_left = 28)

        btn_width, btn_height = int(self.topbar.rect.width * 0.09), int(self.topbar.rect.height * 0.44)
        btn_x, btn_y = self.topbar.rect.x + 36, self.topbar.rect.height - btn_height
        sep_dist = (btn_width + 10)

        for i in range(len(button_names)):
            temp = RetractableButton((btn_x  + sep_dist*i, btn_y, btn_width, btn_height), button_names[i], color = (0, 200, 0), hover_color = (32, 220, 96), text_color = (255, 255, 255), max_size=int(self.topbar.rect.height * 0.6), direction = 1)
            temp.set_borders(top_left = 10, top_right = 10)
            temp.set_font(size = int(temp.rect.height * 0.42), bold = True)
            temp.toggle_text_permanence()
            self.topbar.add_element(temp)
        
        return self
    
    def load_tab_button_icons(self, icon_names: list[str]):
        images_path = parameters.Path(f"{parameters.ROOT_DIR}/assets/images/")
        for i, path in enumerate(icon_names):
            self.topbar.ui_elements[i].load_icon(str(parameters.Path(f"{images_path}/{path}")))
    
    def get_tab_buttons(self):
        return self.topbar.ui_elements
    
    def get_active_tab(self):
        return self.tabs[self.active_tab]
    
    def toggle_btn_lock(self, last, new):
        try:
            if last: last.toggle_lock()
            if new: new.toggle_lock()
            return new
        except:
            return None
    
    def set_active_tab(self, tab_name: str):
        if tab_name and isinstance(tab_name, str) and tab_name in self.tabs.keys():
            if self.active_tab:
                self.main_container.remove_element(self.tabs[self.active_tab])
            self.active_tab = tab_name
            self.main_container.add_element(self.tabs[self.active_tab])
            self.tab_switched = True
        return self    
    
    def has_tab_switched(self):
        if self.tab_switched:
            self.tab_switched = False
            return True
        return False
    
    def resize(self, old_window_size, window):
        self.main_container.resize(old_window_size, window)

class UITab(UIElement):
    def __init__(self, rect: tuple, tab_container: UITabbedView):
        super().__init__(rect)
        self.tabs = tab_container
        self.main_container = UIContainer(rect)
        self.positioner = UIPositioner(rect)

        self.form = None
        self.util_buttons = None
    
    def construct(self, rect): pass

    def render(self, surface):
        self.main_container.render(surface)
    
    def tick(self, mouse):
        self.main_container.tick(mouse)
    
    def on_event(self, event, mouse):
        self.main_container.on_event(event, mouse)
        if self.main_container.has_processed_event():
            self.flag_event_processed()
    
    def construct_form(self, rect: pygame.Rect, spacing: int = 28, rows: int = 3, columns: int = 2, field_names: list[str] = []):
        form_container = UIContainer((rect.x, rect.y, rect.width, rect.height), (240, 240, 240)).set_borders(top_left = 28, top_right = 28)
        positioner = UIPositioner(form_container.rect)
        for name in field_names:
            form_container.add_element(
                TextInputField(
                (0, 0, form_container.rect.width, form_container.rect.height), 
                name,
                color = (220, 220, 220),
                active_color = (255, 255, 255),
                window = self.tabs.window
                ).set_border_radius(6).set_border_width(1)
            )
        positioner.grid_layout(form_container.ui_elements, spacing, rows, columns)
        return form_container
    
    def alter_form(self, form: UIContainer): pass
    
    def construct_util_buttons(self, rect: tuple[int, int, int, int], btn_txt: str):
        util_buttons_container = UIContainer(rect)
        p = UIPositioner(rect)
        self.util_btn = BasicButton(
            p.center_rects(p.get_relative_rect(0, 0, 0.18, 0.5)),
            btn_txt,
            (47, 141, 255),
            (64, 200, 200)
        ).set_borders(top_left = 20, top_right = 20)#.set_border_radius(12)
        self.util_btn.set_pos((self.util_btn.rect.x, util_buttons_container.rect.bottom - self.util_btn.rect.height))
        util_buttons_container.add_element(self.util_btn)
        return util_buttons_container
    
    def get_form_fields(self):
        return [(field.message_text, field.text) for field in self.form] if self.form else None


class WelcomeUserSubview(UIAbstractView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.main_container = UIContainer(rect, (255, 255, 255))
        self.construct(self.main_container)
    
    def construct(self, container: UIContainer):
        self.welcome_msg_txt = ""

        self.welcome_message = UILabel(
            (0, 0, container.rect.width, container.rect.height // 3), 
            self.welcome_msg_txt, 
            (0, 0, 0)
        ).set_font(size = 40)
        self.welcome_message.rect.center = (container.rect.centerx, container.rect.height // 3)
        
        container.add_element(self.welcome_message)
        container.set_borders(top_left = 28)
    
    def render(self, surface): 
        self.main_container.render(surface)

    def tick(self, mouse): 
        self.main_container.tick(mouse)

    def on_event(self, event, mouse): 
        self.main_container.on_event(event, mouse)

    def has_tab_switched(self): pass

    def set_username(self, user_name: str = ""):
        self.welcome_message.set_text(f"Dobro došli, {user_name}!")
        return self


class PatientTab(UITab):
    def __init__(self, rect, tab_container: UITabbedView):
        super().__init__(rect, tab_container)
        self.construct(rect)
        self.state = 0

    def construct(self, rect):
        self.patient_info_fields = ["Ime: ", "Prezime: ", "Datum rođenja: ", "Broj kartona: ", "JMBG: ", "Spol: ", "Adresa stanovanja: ", "Osiguranje: "]
        
        self._construct_patient_search(rect)
        self._construct_patient_data(rect)
    
    def _construct_patient_search(self, rect):
        self.search_container = UIContainer(rect)
        self.util_buttons = self.construct_util_buttons(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, 0, 1, 0.118)), "Pretraži"
        )

        self.form = self.construct_form(
            self.positioner.center_rect_by(self.positioner.get_relative_rect(0, self.util_buttons.rect.height, 1, 0.32), cx = True), 
            field_names = ["Ime", "Prezime", "Broj kartona", "JMBG", "Datum rođenja", "Adresa stanovanja"],
            spacing = 26
        )
        self.alter_form(self.form)
        
        y_offset = self.form.rect.height + self.util_buttons.rect.height
        self.chart_table = UIOptionTable(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, y_offset, 1, 0.52))
        )
        self.chart_table.add_columns(["Rbr.", "Ime", "Prezime", "Datum rođenja", "Broj kartona"])
        
        self.search_container.add_element(self.form)
        self.search_container.add_element(self.util_buttons)
        self.search_container.add_element(self.chart_table)
        self.main_container.add_element(self.search_container)
    
    def alter_form(self, form):
        r = form.ui_elements[4].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window, year_range = BIRTHDAY_YEARS, placeholder = "Datum rođenja"
        ).set_border_radius(6).set_border_width(1).construct()
        tmp = form.ui_elements[4]
        form.ui_elements[4] = dropdown_field
        del tmp
    
    def _construct_patient_data(self, rect):
        self.patient_data_container = UIContainer(rect)
        pos = UIPositioner(self.positioner.get_relative_rect(0, 0, 1, 0.1))
        self.back_btn = BasicButton(
            pos.get_relative_rect(14, 10, 0, 0.64),
            "<",
            (47, 141, 255),
            (64, 200, 200)
        ).set_border_radius(50)
        self.back_btn.set_size((self.back_btn.rect.height, self.back_btn.rect.height)).set_font(size = math.floor(self.back_btn.rect.height * 0.86))
        
        self.search_diagnosis_btn = BasicButton(
            pos.center_rect_by(pos.get_relative_rect(pos.rect.height, 0, 0.18, 0.58), cx = True),
            "Pretraži",
            (47, 141, 255),
            (64, 200, 200)
        ).set_borders(top_left = 20, top_right = 20)
        s = self.search_diagnosis_btn.rect
        self.search_diagnosis_btn.set_pos((s.x, pos.rect.y + pos.rect.height - s.height)).set_font(size = s.height // 2, bold = True)

        y_clip = pos.rect.height
        self.patient_data_display = self.construct_data_display_fields(
            self.positioner.get_relative_rect(0, y_clip, 0.5, 0.34), 
            names = self.patient_info_fields,
            spacing = 8,
            rows = len(self.patient_info_fields), columns = 1
        )
        self.record_search_form = self.construct_form(
            self.positioner.get_relative_rect(self.patient_data_display.rect.width, y_clip, 0.5, 0.34), 
            field_names = ["Datum", "Doktor", "Broj pregleda", "Šifra"],
            spacing = 14,
            rows = 4, columns = 1
        ).set_borders(top_left = -1, top_right = 26).set_background_color((240, 240, 240))
        self.alter_form2(self.record_search_form)

        y_offset = pos.rect.height + self.patient_data_display.rect.height
        self.diagnosis_table = UIFilterableTable(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, y_offset, 1, 0.52))
        )
        self.diagnosis_table.add_columns(["Rbr.", "Datum", "Doktor", "Broj pregleda", "Šifra"])
        
        self.patient_data_container.add_element(self.back_btn)
        self.patient_data_container.add_element(self.search_diagnosis_btn)
        self.patient_data_container.add_element(self.patient_data_display)
        self.patient_data_container.add_element(self.record_search_form)
        self.patient_data_container.add_element(self.diagnosis_table)
    
    def construct_data_display_fields(self, rect: pygame.Rect, spacing: int = 28, rows: int = 4, columns: int = 2, names: list[str] = []):
        container = UIContainer(rect, (240, 240, 240)).set_borders(top_left = 26, top_right = 0)
        positioner = UIPositioner(container.rect)
        for name in names:
            container.add_element(UILabel((0, 0, *container.rect.size), name, (64, 64, 64)).set_border_radius(4).set_text_pos("left"))
        positioner.grid_layout(container.get_elements(), spacing, rows, columns)
        for el in container.get_elements():
            el.set_font(size = el.rect.height)
        return container
    
    def alter_form2(self, form):
        r = form.ui_elements[0].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[0] = dropdown_field
    
    def to_patient_screen(self):
        if self.state == 1: return
        self.main_container.remove_element(self.search_container)
        self.main_container.add_element(self.patient_data_container)
        self.state = 1
        return self
    
    def to_main_tab_screen(self):
        if self.state == 0: return
        self.main_container.remove_element(self.patient_data_container)
        self.main_container.add_element(self.search_container)
        self.state = 0
        self.diagnosis_table.clear_rows()
        for i, field in enumerate(self.patient_data_display.get_elements()):
            field.set_text(self.patient_info_fields[i])
        return self
    
    def load_patient(self, patient_data: dict, records: list):
        self.diagnosis_table.clear_rows()
        fields = self.patient_data_display.get_elements()
        dob = patient_data["datum_rođenja"]
        if dob:
            patient_data["datum_rođenja"] = dob.strftime("%Y-%m-%d")
        for i, patient_info in enumerate(patient_data.values()):
            fields[i].set_text(f"{self.patient_info_fields[i]}{patient_info}")

        for i, row in enumerate(records):
            row: dict
            self.diagnosis_table.add_row([f"{i+1}. ", row.get("datum_pregleda").strftime("%Y-%m-%d"), row.get("doktor"), str(row.get("broj_pregleda")), row.get("šifra")])
        self.diagnosis_table.filter_rows()
    
    def get_chart_num(self):
        chart_num: str = self.patient_data_display.get_elements()[3].get_text()
        chart_num = chart_num.split(":")
        if len(chart_num) == 2:
            return chart_num[1].replace(" ", "")
        return ""
    
    def get_patient_data(self) -> list:
        return self.patient_data_display.get_elements()

class EnterDiagnosisTab(UITab): 
    def __init__(self, rect, tab_container):
        super().__init__(rect, tab_container)
        self.construct(rect)

    def construct(self, rect):
        self.util_buttons = self.construct_util_buttons(UIPositioner(self.positioner.get_relative_rect(0, 0, 1, 0.12)).get_rect_tuple(), "Unesi")

        r = self.positioner.center_rect_by(self.positioner.get_relative_rect(0, self.util_buttons.rect.height, 1, 0.2), cx = True)
        bg = UIContainer(UIPositioner(r).get_rect_tuple(), (240, 240, 240)).set_borders(top_left = 28, top_right = 28)
        field_container = UIPositioner(r).center_rects(UIPositioner(r).get_relative_rect(0, 0, 0.8, 0.48))
        self.form = self.construct_form(
            field_container, 
            field_names = ["Broj kartona", "Šifra dijagnoze"],
            spacing = 14,
            rows = 1,
            columns = 2
        )
        ub = self.util_buttons.rect
        ti = self.positioner.get_relative_rect(0, r.height + ub.height, 1, 0.68)
        self.diagnosis_input = UITextArea((ti.x, ti.y, ti.width, ti.height), 10, self.tabs.window)
        self.diagnosis_input.set_first_line_text("Mišljenje, dijagnoza i terapija...")
        
        self.main_container.add_element(bg)
        self.main_container.add_element(self.form)
        self.main_container.add_element(self.util_buttons)
        self.main_container.add_element(self.diagnosis_input)

class MakePatientHealthChartTab(UITab):
    def __init__(self, rect, tab_container):
        super().__init__(rect, tab_container)
        self.construct(rect)
    
    def construct(self, rect):
        self.util_buttons = self.construct_util_buttons(self.positioner.get_relative_rect(0, 0, 1, 0.12), "Napravi")
        self.bg = UIContainer(self.positioner.get_relative_rect(0, self.util_buttons.rect.height, 1, 0.988), (240, 240, 240))
        self.bg.set_borders(top_left = 28, top_right = 28)

        p = UIPositioner(self.bg.get_rect())
        form_bounds = p.get_relative_rect(0, 20, 1, 0.36)
        self.form = self.construct_form(
            form_bounds, 
            field_names = ["Ime", "Prezime", "JMBG", "Datum rođenja", "Spol", "Adresa stanovanja", "Osiguranje"],
            spacing = 16,
            rows = 4,
            columns = 3
        )
        self.alter_form(self.form)
        
        self.main_container.add_element(self.bg)
        self.main_container.add_element(self.form)
        self.main_container.add_element(self.util_buttons)
    
    def alter_form(self, form: UIContainer):
        r = form.ui_elements[3].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window, year_range = BIRTHDAY_YEARS, placeholder = "Datum rođenja"
        ).set_border_radius(6).set_border_width(1).construct()
        tmp = form.ui_elements[3]
        form.ui_elements[3] = dropdown_field
        del tmp

        r = form.ui_elements[4].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), placeholder = "Spol", options = ['Drugo', 'Ženski', 'Muški'], window = self.tabs.window, color = (220, 220, 220)
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[4] = dropdown_field

class HealthChartsSubview(UITabbedView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.construct(self.main_container)

        self.last_tab_btn = self.topbar.ui_elements[0]
        self.last_tab_btn.fully_retract()

    def construct_tabs(self):
        self.add_tab(parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.SEARCH, PatientTab(self.main_container.rect, self))
        self.add_tab(parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.ENTER_DIAGNOSIS, EnterDiagnosisTab(self.main_container.rect, self))
        self.add_tab(parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.MAKE_CHART, MakePatientHealthChartTab(self.main_container.rect, self))
        self.set_active_tab(parameters.TAB_BUTTONS.PATIENTS_SUBVIEW.SEARCH).has_tab_switched()


class AppointmentsTab(UITab):
    def __init__(self, rect, tab_container: UITabbedView):
        super().__init__(rect, tab_container)
        self.construct(rect)

    def construct(self, rect):
        self.util_buttons = self.construct_util_buttons(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, 0, 1, 0.12)), "Pretraži"
        )

        r = self.positioner.center_rect_by(self.positioner.get_relative_rect(0, self.util_buttons.rect.height, 1, 0.22), cx = True)
        bg = UIContainer(UIPositioner(r).get_rect_tuple(), (240, 240, 240)).set_borders(top_left = 28, top_right = 28)
        field_container = UIPositioner(r).center_rects(UIPositioner(r).get_relative_rect(0, 0, 0.98, 1))
        self.form = self.construct_form(
            field_container,
            field_names = ["Pacijent", "Doktor", "Datum", "Vrijeme", "Status"],
            spacing = 12,
            rows = 3,
            columns = 2 
        )
        self.alter_form(self.form)
        
        y_offset = self.form.rect.height + self.util_buttons.rect.height
        self.appointments_table = UIOptionTable(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, y_offset, 1, 0.66))
        )
        self.appointments_table.add_columns(["Rbr.", "Pacijent", "Doktor", "Datum", "Vrijeme", "Status"])
        
        self.main_container.add_element(bg)
        self.main_container.add_element(self.form)
        self.main_container.add_element(self.util_buttons)
        self.main_container.add_element(self.appointments_table) 
    
    def alter_form(self, form):
        r = form.ui_elements[2].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window
        ).set_border_radius(6).set_border_width(1).construct()
        tmp = form.ui_elements[2]
        form.ui_elements[2] = dropdown_field
        del tmp

        r = form.ui_elements[3].rect
        dropdown_field = TimeSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[3] = dropdown_field

        r = form.ui_elements[4].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window, placeholder = "Status", options = ["Zakazan", "Završen", "Propušten", "Otkazan"]
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[4] = dropdown_field

class NewAppointmentTab(UITab):
    def __init__(self, rect, tab_container: UITabbedView):
        super().__init__(rect, tab_container)
        self.construct(rect)

    def construct(self, rect):
        r = self.positioner.center_rect_by(self.positioner.get_relative_rect(0, 0, 0.86, 0.8), cx = True)
        field_container = UIPositioner(r).center_rects(UIPositioner(r).get_relative_rect(0, 0, 0.4, 0.8))
        self.form = self.construct_form(
            field_container, 
            field_names = ["Datum", "Vrijeme", "Broj kartona", "Doktor (radni ID)", "Hitnost"],
            spacing = 40,
            rows = 5,
            columns = 1
        ).set_borders().set_border_radius(14)

        self.alter_form(self.form)

        self.util_buttons = self.construct_util_buttons(self.positioner.get_relative_rect(0, r.height, 1, 0.12), "Zakaži")
        self.util_btn.set_borders().set_border_radius(12)
    
        self.main_container.add_element(self.form)
        self.main_container.add_element(self.util_buttons)
    
    def alter_form(self, form: UIContainer):
        r = form.ui_elements[0].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[0] = dropdown_field

        r = form.ui_elements[1].rect
        dropdown_field = TimeSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[1] = dropdown_field
    
        r = form.ui_elements[4].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), placeholder = "Hitnost", options = ['rutina', 'hitno'], window = self.tabs.window, color = (220, 220, 220)
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[4] = dropdown_field
        

class AppointmentsSubview(UITabbedView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.construct(self.main_container)

        self.last_tab_btn = self.topbar.ui_elements[0]
        self.last_tab_btn.fully_retract()
    
    def construct_tabs(self):
        self.add_tab(parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.SEARCH, AppointmentsTab(self.main_container.rect, self))
        self.add_tab(parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.NEW_APPOINTMENT, NewAppointmentTab(self.main_container.rect, self))
        self.set_active_tab(parameters.TAB_BUTTONS.APPOINTMENT_SUBVIEW.SEARCH).has_tab_switched()

class SearchRoomsTab(UITab):
    def __init__(self, rect, tab_container: UITabbedView):
        super().__init__(rect, tab_container)
        self.construct(rect)

    def construct(self, rect):
        self.util_buttons = self.construct_util_buttons(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, 0, 1, 0.12)), "Pretraži"
        )

        self.form = self.construct_form(
            self.positioner.center_rect_by(self.positioner.get_relative_rect(0, self.util_buttons.rect.height, 1, 0.16), cx = True), 
            field_names = ["Broje sobe", "Odjel", "Zauzetost"],
            spacing = 36,
            rows = 1,
            columns = 3 
        )
        self.alter_form(self.form)
        
        y_offset = self.form.rect.height + self.util_buttons.rect.height
        self.rooms_table = UIFilterableTable(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, y_offset, 1, 0.68))
        )
        self.rooms_table.add_columns(["Rbr.", "Broje sobe", "Odjel", "Kapacitet", "Status"])

        self.main_container.add_element(self.form)
        self.main_container.add_element(self.util_buttons)
        self.main_container.add_element(self.rooms_table) 
    
    def alter_form(self, form: UIContainer):
        r = form.ui_elements[1].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), placeholder = "Odjel", options = ['Interna medicina', 'Psihijatrija', 'Dermatovenerologija', 'Onkologija', 'Nuklearna medicina', 'Pedijatrija'], window = self.tabs.window, color = (220, 220, 220)
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[1] = dropdown_field

        r = form.ui_elements[2].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), placeholder = "Status", options = ['Slobodna', 'Zauzeta'], window = self.tabs.window, color = (220, 220, 220)
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[2] = dropdown_field

        #('Interna medicina'), ('Psihijatrija'), ('Dermatovenerologija'), ('Onkologija'), ('Nuklearna medicina'), ('Pedijatrija');

class DischargePatientTab(UITab):
    def __init__(self, rect, tab_container):
        super().__init__(rect, tab_container)
        self.construct(rect)

    def construct(self, rect):  
        r = self.positioner.center_rect_by(self.positioner.get_relative_rect(0, 0, 1, 0.18), cx = True)
        p = UIPositioner(r)
        self.form = self.construct_form(
            p.center_rects(p.get_relative_rect(0, 0, 0.4, 1)), 
            field_names = ["Broj kartona"],
            spacing = 42,
            rows = 1,
            columns = 1
        )
        self.form_container = UIContainer(r, (240, 240, 240)).set_borders(*self.form.border)
        self.form_container.add_element(self.form)

        self.util_buttons = self.construct_util_buttons(
            self.positioner.get_rect_tuple_from(self.positioner.get_relative_rect(0, self.form.rect.height, 1, 0.12)), "Odjavi"
        )
        self.util_btn.set_borders().set_border_radius(12)
        
        self.main_container.add_element(self.form_container)
        self.main_container.add_element(self.util_buttons)

class RoomsSubview(UITabbedView):
    def __init__(self, rect, window):
        super().__init__(rect, window)
        self.construct(self.main_container)

        self.last_tab_btn = self.topbar.ui_elements[0]
        self.last_tab_btn.fully_retract()

    def construct_tabs(self):
        self.add_tab(parameters.TAB_BUTTONS.ROOMS_SUBVIEW.CHECK_IN, SearchRoomsTab(self.main_container.rect, self))
        self.add_tab(parameters.TAB_BUTTONS.ROOMS_SUBVIEW.CHECK_OUT, DischargePatientTab(self.main_container.rect, self))
        self.set_active_tab(parameters.TAB_BUTTONS.ROOMS_SUBVIEW.CHECK_IN).has_tab_switched()