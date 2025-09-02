import time

from main.views.main_subviews import *
from main.views.admin_subview import AdminSubview
from main.ui.composites import UITextArea
from utils import parameters

class BUTTON_LABELS:
    PACIJENTI = "Pacijenti"
    TERMINI = "Termini"
    SOBE = "Sobe"
    ODJAVA = "Odjava"

class RoomReservationModalView(UIAbstractView):
    def __init__(self, rect, window):
        super().__init__(rect, window)
        self.main_container = UIContainer((0, 0, self.rect.width, self.rect.height))
        self.positioner = UIPositioner(rect)
        self._room_num = None
        self._room_department = ""
        self.construct(self.main_container)

    def construct(self, container):
        self.background = pygame.Surface(self.rect.size).convert_alpha()
        self.background.fill((0, 0, 0, 64))

        self.modal_positioner = UIPositioner(self.positioner.center_rects(self.positioner.get_relative_rect(0, 0, 0.4, 0.6)))
        self.modal_bg = UIContainer(self.modal_positioner.rect, (240, 240, 240))
        self.modal_bg.set_border_radius(14)
        
        self.modal_header = UILabel(self.modal_positioner.get_relative_rect(0, 0, 1, 0.2), "", (255, 255, 255), (64, 64, 220))
        self.modal_header.set_borders(top_left = 14, top_right = 14).set_font(size = math.floor(self.modal_header.rect.height * 0.36))
        
        y_offset = 14
        self.input_chart_number = TextInputField(
            self.modal_positioner.center_rect_by(self.modal_positioner.get_relative_rect(0, 0, 0.9, 0.1), cx = True),
            "Unesite broj kartona...",
            (248, 248, 248),
            window = self.window
        ).set_border_radius(12).set_border_width(1)
        self.input_chart_number.set_pos((self.input_chart_number.rect.x, self.modal_header.rect.bottom + y_offset))

        self.reason_txt = UITextArea(
            self.modal_positioner.center_rect_by(
                self.modal_positioner.get_relative_rect(0, 0, 0.9, 0.4), cx = True
            ), 
            padding = 4,
            window = self.window
        )
        self.reason_txt.set_pos((self.reason_txt.rect.x, self.input_chart_number.rect.bottom + y_offset))
        self.reason_txt.bg.set_pos(self.reason_txt.get_pos())
        self.reason_txt.set_first_line_text("Razlog prijema...")

        self.confirm_button = BasicButton(
            self.modal_positioner.center_rect_by(self.modal_positioner.get_relative_rect(0, 0, 0.25, 0.12), cx = True),
            "Prijavi",
            (47, 141, 255),
            (64, 200, 200),
        ).set_border_radius(14)
        self.confirm_button.set_pos((self.confirm_button.rect.x, self.modal_positioner.rect.bottom - self.confirm_button.rect.height - 20))

        self.main_container.add_element(self.modal_bg)
        self.main_container.add_element(self.modal_header)
        self.main_container.add_element(self.input_chart_number)
        self.main_container.add_element(self.reason_txt)
        self.main_container.add_element(self.confirm_button)

    def render(self, surface: pygame.Surface): 
        surface.blit(self.background, (0, 0))
        self.main_container.render(surface)

    def tick(self, mouse): 
        self.main_container.tick(mouse)

    def on_event(self, event, mouse): 
        self.main_container.on_event(event, mouse)

    def is_confirmed(self, mouse):
        return self.confirm_button.is_clicked(mouse)

    def get_chart_number(self, clear: bool = True):
        return self.input_chart_number.get_text(clear)
    
    def is_clicked(self, mouse: MouseWrapper):
        return self.modal_positioner.rect.collidepoint(mouse.get_pos())
    
    def set_room_num_and_department(self, room_num: str, department: str):
        self._room_num = room_num
        self._room_department = department
        self.set_header_text(f"Odjel - {department} | Soba broj - {room_num}")
        return self
    
    def get_room_info(self):
        return (self._room_num, self._room_department)
    
    def clear_fields(self):
        self.input_chart_number.clear_text()
        self.reason_txt.clear_text()

    def set_header_text(self, text: str = ""):
        self.modal_header.set_text(text)
        return self

class MainView(UITabbedView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.background_color = (0, 0, 220) #(0, 0, 164)  (44, 123, 229)
        self.main_container = UIContainer((0, 0, self.rect.width, self.rect.height), self.background_color)
        self.pos = UIPositioner(rect)
        self.last_tab_btn = None
        self.construct(self.main_container)

        self.warning_timer = 0
        self.warning_display_time = 3

        self._modal_open = False

    def construct(self, container: UIContainer):
        self.construct_tab_buttons(container, [BUTTON_LABELS.PACIJENTI, BUTTON_LABELS.TERMINI, BUTTON_LABELS.SOBE, "Admin"])
        self.construct_tabs(container)
        self.load_tab_button_icons(["patient-icon-inv.png", "clock-icon-inv.png", "room-bed-icon-inv.png", "icon-admin-inv.png"])
        self._generate_warning_message(container)
        self._generate_loading_message(container)

        self.current_subview = self.welcome_subview
        self.subview_container.add_element(self.current_subview)

    def construct_tab_buttons(self, container: UIContainer, button_names: list):
        self.side_bar = UIContainer((0, int(container.rect.height * 0.16), int(container.rect.width * 0.16), int(container.rect.height * 0.84)))
        self.main_container.add_element(self.side_bar)

        btn_width, btn_height = int(self.side_bar.rect.width * 0.34), int(self.side_bar.rect.height * 0.1)
        btn_x, btn_y = self.side_bar.rect.width - btn_width, self.side_bar.rect.y + 4
        sep_dist = (btn_height + 10)

        for i in range(len(button_names)): #(0, 0, 200)
            temp = RetractableButton((btn_x, btn_y + sep_dist*i, btn_width, btn_height), button_names[i], color = (0, 0, 180), hover_color = (32, 96, 220), text_color = (255, 255, 255), max_size=int(self.side_bar.rect.width * 0.6))
            temp.set_borders(top_left = 10, bottom_left = 10)
            temp.set_font(size = int(temp.rect.height * 0.32), bold = True)
            self.side_bar.add_element(temp)
        
        self.logout_btn = BasicButton((self.side_bar.rect.x, self.side_bar.rect.height, self.side_bar.rect.width // 2, int(self.side_bar.rect.height * 0.08)), BUTTON_LABELS.ODJAVA, color = (0, 0, 140), hover_color = (32, 96, 220), text_color = (255, 255, 255))
        self.logout_btn.rect.centerx = self.side_bar.rect.centerx
        self.logout_btn.set_border_radius(12)
        self.logout_btn.set_font(size = self.logout_btn.rect.height // 2)
        self.side_bar.add_element(self.logout_btn)

    def load_tab_button_icons(self, icon_names: list[str]):
        images_path = parameters.Path(f"{parameters.ROOT_DIR}/assets/images/")
        for i, path in enumerate(icon_names):
            self.side_bar.ui_elements[i].load_icon(str(parameters.Path(f"{images_path}/{path}")))
    
    def construct_tabs(self, container: UIContainer):
        self.subview_container = UIContainer((int(container.rect.width * 0.16), int(container.rect.height * 0.12), int(container.rect.width * 0.84), int(container.rect.height * 0.88)), (255, 255, 255))
        self.subview_container.set_borders(top_left = 28)
        self.main_container.add_element(self.subview_container)

        r: pygame.Rect = container.rect#self.window.get_rect()
        subview_rect = int(r.width * 0.16), int(r.height * 0.12), int(r.width * 0.84), int(r.height * 0.88)
        self.welcome_subview = WelcomeUserSubview(subview_rect, self.window)
        self.health_charts = HealthChartsSubview(subview_rect, self.window)
        self.appointments = AppointmentsSubview(subview_rect, self.window)
        self.rooms = RoomsSubview(subview_rect, self.window)
        self.admin = AdminSubview(subview_rect, self.window)

        self.reserve_room_modal = RoomReservationModalView(self.window.get_rect(), self.window)
    
    def render(self, surface): 
        self.main_container.render(surface)
        if self._modal_open:
            self.reserve_room_modal.render(surface)

    def tick(self, mouse): 
        if self._modal_open:
            self.reserve_room_modal.tick(mouse)
        else:
            self.main_container.tick(mouse)
        
        self._remove_warning()

    def on_event(self, event, mouse): 
        if self._modal_open:
            self.reserve_room_modal.on_event(event, mouse)
            match(event.type):
                case pygame.MOUSEBUTTONDOWN:
                    if not self.reserve_room_modal.is_clicked(mouse):
                        self.close_room_modal()
                
                case pygame.KEYDOWN:
                    match(event.key):
                        case pygame.K_ESCAPE:
                            self.close_room_modal()
        else:
            super().on_event(event, mouse)
    
    def get_tab_buttons(self):
        return self.side_bar.get_elements()
    
    def switch_subview_context(self, subview):
        self.subview_container.remove_element(self.current_subview)
        self.subview_container.add_element(subview)
        self.current_subview = subview
            
    def is_active_subview(self, view):
        return view == self.current_subview
    
    def get_active_subview(self):
        return self.current_subview
    
    def _generate_warning_message(self, container: UIContainer):
        r = self.pos.get_relative_rect(0, 20, 0.48, 0)
        r = self.pos.center_rect_by(r, cx = True)
        self._warning_message = UILabel(self.pos.get_rect_tuple_from(r), "", (254, 0, 0), (0, 0, 0, 64))
        self._warning_message.set_size((self._warning_message.rect.width, 40)) #int(container.rect.height * 0.05)
        self._warning_message.set_font(size = math.floor(self._warning_message.rect.height * 0.5), bold = True)
        self._warning_message.set_border_radius(20)
    
    def display_warning_message(self, text: str = "", color: str = "red"):
         self.main_container.remove_element(self._warning_message)
         self._warning_message.text_color = (0, 254, 0) if color == "green" else (254, 0, 0)
         self._warning_message.set_text(text)
         self.main_container.add_element(self._warning_message)
         self.warning_timer = time.time()
         self._warning_message.add_to_render()
         return self
    
    def _remove_warning(self):
        if time.time() - self.warning_timer > self.warning_display_time and self._warning_message.get_text() != "":
            self.main_container.remove_element(self._warning_message)
            self._warning_message.set_text("")
            
            if self.window: #ponovno crtanje ekrana na lokaciji elementa kada poruka istekne
                r = self._warning_message.rect
                size_offset = 1
                offset_rect = (r.x - size_offset, r.y - size_offset, r.width + size_offset, r.height + size_offset)
                self.window.add_to_callback_render_queue(offset_rect, self.render)
            return True
        return False  

    def _generate_loading_message(self, container: UIContainer):
        r = self.pos.get_relative_rect(0, 0, 0.12, 0)
        r = self.pos.center_rect_by(r, cx = True)
        message = "Učitavanje..."
        self._loading_message = UILabel(self.pos.get_rect_tuple_from(r), message, (254, 254, 254), (0, 0, 0, 64))
        self._loading_message.set_size((self._loading_message.rect.width, 40))
        self._loading_message.set_borders(bottom_left = 14, bottom_right = 14)
        self._loading_message.set_font(size = math.floor(self._loading_message.rect.height * 0.5), bold = True) 
        self._loading_message.set_text(message) 

    def display_loading_message(self):
        if self._loading_message not in self.main_container.ui_elements:
            self.main_container.add_element(self._loading_message)
        return self
    
    def remove_loading_message(self):
        self.main_container.remove_element(self._loading_message)
        if self.window:
            r = self._loading_message.rect
            size_offset = 1
            offset_rect = (r.x - size_offset, r.y - size_offset, r.width + size_offset, r.height + size_offset)
            self.window.add_to_callback_render_queue(offset_rect, self.render)
        return self
    
    def display_room_reservation_modal(self):
        self._modal_open = True
    
    def close_room_modal(self):
        self.reserve_room_modal.input_chart_number.clear_text()
        self.reserve_room_modal.input_chart_number.set_selection()
        self._modal_open = False
    
    def is_room_modal_open(self):
        return self._modal_open

    def resize(self, old_window_size, window): 
        self.main_container.resize(old_window_size, window)
    
    def cleanup(self):
        self.main_container.hard_cleanup()
        self.reserve_room_modal = None
        self.window = None