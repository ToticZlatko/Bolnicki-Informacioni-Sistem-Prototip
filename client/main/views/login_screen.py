from main.views.abstract_view import UIAbstractView
from main.ui.containers import *
from main.ui.elements import BasicButton, UILabel, TextInputField, PasswordInputField
from utils import parameters

class LogInView(UIAbstractView):
    def __init__(self, rect: tuple, window):
        super().__init__(rect, window)
        self.main_container = UIContainer((self.rect.x, self.rect.y, *self.rect.size))
        self.construct(self.main_container)

    def construct(self, container: UIContainer): 
            self.image_container = UIRotatingImageContainer(
                (
                    0,
                    0,
                    self.rect.width * 0.4,
                    self.rect.height * 0.65
                ),
                image = pygame.image.load(parameters.Path(f"{parameters.ROOT_DIR}/assets/images/system_logo.jpg")).convert_alpha()
            ).align_center_to_pos((container.rect.width // 4, container.rect.height // 2))
            self.main_container.add_element(self.image_container)

            self.container = UIContainer(
                (
                    0,
                    0,
                    self.rect.width * 0.3,
                    self.rect.height * 0.64
                ),
                background_color = (250, 250, 250)
            ).set_border_radius(40).align_center_to_pos((self.rect.width // 2 + self.rect.width * 0.2, self.rect.height // 2))
            self.main_container.add_element(self.container)

            width, height = self.main_container.rect.width // 2, self.container.rect.height * 0.15
            self.header_label = UILabel(
                (
                    0, 0, width, height
                ),
                label_text = "Bolnički informacioni sistem - Prototip",
                text_color = (0, 128, 0)
            ).set_font(size = round(height // 2), bold = True).align_center_to_pos((self.rect.width // 4, height))
            self.main_container.add_element(self.header_label)

            width, height = self.container.rect.width * 0.75, self.container.rect.height * 0.15
            x, y = self.container.rect.x + self.container.rect.width // 2 - width // 2, self.container.rect.y + height // 3

            self.label = UILabel(
                (
                    x, y, width, height
                ),
                label_text = "Dobro došli!",
                text_color = (0, 128, 0)
            ).set_font(size = round(height // 2), bold = True)
            self.container.add_element(self.label)

            width, height = self.container.rect.width * 0.75, self.container.rect.height * 0.1
            x, y = self.container.rect.x + self.container.rect.width // 2 - width // 2, self.container.rect.y + int(height * 2.5)

            self.worker_number_field = TextInputField(
                (
                    x, y, width, height
                ),
                placeholder_text = "Radni ID...",
                color = self.container.background_color,
                active_color = (214, 214, 214)
            ).set_border_width(2).set_border_radius(8)
            #self.worker_number_field.set_text("zlatko123")
            self.container.add_element(self.worker_number_field)

            self.password_field = PasswordInputField(
                (
                    self.worker_number_field.rect.x,
                    self.worker_number_field.rect.y + self.worker_number_field.rect.height * 2,
                    self.worker_number_field.rect.width,
                    self.worker_number_field.rect.height
                ),
                placeholder_text = "Lozinka...",
                color = self.container.background_color,
                active_color = (214, 214, 214)
            ).set_border_width(2).set_border_radius(8)
            #self.password_field.set_text("lozinka")
            self.container.add_element(self.password_field)

            self.warning_label = UILabel(
                (
                    self.container.rect.x + self.container.rect.width // 2 - self.container.rect.width * 0.2,
                    self.container.rect.y + self.container.rect.height - self.container.rect.height * 0.35,
                    self.container.rect.width * 0.42,
                    self.container.rect.height * 0.08
                ),
                label_text = "",
                text_color = (200, 0, 0)
            ).set_font(size = round(height // 2))

            self.login_btn = BasicButton(
                rect = (
                    self.container.rect.x + self.container.rect.width // 2 - self.worker_number_field.rect.width // 2,
                    self.container.rect.y + self.container.rect.height - self.container.rect.height * 0.2,
                    self.worker_number_field.rect.width,
                    self.container.rect.height * 0.08
                ),
                text = "Prijava",
                color = (32, 96, 200),
                hover_color = (32, 96, 255),
                text_color = (255, 255, 255)
            ).set_border_radius(30)
            self.container.add_element(self.login_btn)
        
    def render(self, surface):
        self.main_container.render(surface)

    def tick(self, mouse): 
        self.main_container.tick(mouse)

    def on_event(self, event, mouse):
        self.main_container.on_event(event, mouse) 

    def display_warning(self, txt: str = ""):
        self.clear_warning()
        self.warning_label.set_text(txt)
        self.main_container.add_element(self.warning_label)
        return self

    def clear_warning(self):
        self.main_container.remove_element(self.warning_label)
            
    def resize(self, old_window_size, window): pass