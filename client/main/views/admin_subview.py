import datetime

from main.views.main_subviews import UITabbedView, UITab
from main.ui.helpers import UIPositioner
from main.ui.containers import UIContainer
from main.ui.composites import DropdownField, DateSelectionField
from utils import parameters

BIRTHDAY_YEARS = (1900, datetime.datetime.now().year)

class MakeAccountTab(UITab):    
    def __init__(self, rect, tab_container):
        super().__init__(rect, tab_container)
        self.construct(rect)
    
    def construct(self, rect):
        self.util_buttons = self.construct_util_buttons(self.positioner.get_relative_rect(0, 0, 1, 0.12), "Napravi")
        self.bg = UIContainer(self.positioner.get_relative_rect(0, self.util_buttons.rect.height, 1, 0.988), (240, 240, 240))
        self.bg.set_borders(top_left = 28, top_right = 28)

        p = UIPositioner(self.bg.get_rect())
        form_bounds = p.get_relative_rect(0, 20, 1, 0.5)
        self.form = self.construct_form(
            form_bounds, 
            field_names = ["Ime", "Prezime", "JMBG", "Radni ID", "Spol", "Datum rođenja", "Uloga", "Datum zaposlenja", "Lozinka", "Potvrda lozinke"],
            spacing = 22,
            rows = 5,
            columns = 2
        )
        self.alter_form(self.form)
        self.main_container.add_element(self.bg)
        self.main_container.add_element(self.form)
        self.main_container.add_element(self.util_buttons)
    
    def alter_form(self, form: UIContainer):
        r = form.ui_elements[4].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), placeholder = "Spol", options = ['Drugo', 'Ženski', 'Muški'], window = self.tabs.window, color = (220, 220, 220)
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[4] = dropdown_field

        r = form.ui_elements[5].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window, year_range = BIRTHDAY_YEARS, placeholder = "Datum rođenja"
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[5] = dropdown_field

        r = form.ui_elements[6].rect
        dropdown_field = DropdownField(
            UIPositioner(r).get_rect_tuple(), placeholder = "Uloga", options = ['Administrator', 'Direktor', 'Doktor', 'Medicinska sestra', 'Medicinski tehničar'], window = self.tabs.window, color = (220, 220, 220)
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[6] = dropdown_field

        r = form.ui_elements[7].rect
        dropdown_field = DateSelectionField(
            UIPositioner(r).get_rect_tuple(), window = self.tabs.window, year_range = BIRTHDAY_YEARS, placeholder = "Datum zaposlenja"
        ).set_border_radius(6).set_border_width(1).construct()
        form.ui_elements[7] = dropdown_field


class AdminSubview(UITabbedView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.construct(self.main_container)

        self.last_tab_btn = self.topbar.ui_elements[0]
        self.last_tab_btn.fully_retract()

    def construct_tabs(self):
        self.add_tab(parameters.TAB_BUTTONS.ADMIN_SUBVIEW.MAKE_ACCOUNT, MakeAccountTab(self.main_container.rect, self))
        self.set_active_tab(parameters.TAB_BUTTONS.ADMIN_SUBVIEW.MAKE_ACCOUNT).has_tab_switched()