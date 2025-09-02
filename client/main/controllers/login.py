import pygame

from main.controllers.abstract_controller import *
from main.controllers.dashboard import MainScreenController
from main.views.login_screen import LogInView

class LoginScreenController(AbstractController):
    SERVER_EVENTS = MethodRegistry()

    def __init__(self, app):
        super().__init__(app)
        self.login_view = LogInView(app.window.get_rect(), app.window)

    def render(self, surface): 
        self.login_view.render(surface)
    
    def tick(self, mouse): 
        self.login_view.tick(mouse)
        self._process_server_events()

    def on_event(self, event, mouse, app): 
        self.login_view.on_event(event, mouse)

        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                if self.login_view.login_btn.is_clicked(mouse):
                    app.play_audio("button_click1")
                    self._send_login_request(app)
            case pygame.KEYDOWN:
                match(event.key):
                    case pygame.K_RETURN:
                        if self.login_view.login_btn.is_enabled():
                            self._send_login_request(app)

    def _send_login_request(self, app):
        worker_number, password = self.login_view.worker_number_field.get_text(False), self.login_view.password_field.get_text(False)
        if worker_number == "" or password == "": 
            self.login_view.display_warning("Polja ne smiju biti prazna!")
            app.play_audio("error")
        else:
            self._disable_button("login", self.login_view.login_btn)
            self.send_server_request(app, "login", REQUEST_TYPES.READ, "request_login", {'username': worker_number, 'password': password})

    @SERVER_EVENTS.register("login")
    def _handle_login(self, response: ServerResponse):
        app = self.app
        app.client_connection.save_login_token(response.get_token())
        self.login_view.worker_number_field.clear_text()
        self.login_view.password_field.show(False).clear_text()
        self.login_view.clear_warning()
        if not app.has_controller("main-screen"):
            app.load_controller("main-screen", MainScreenController(app, response.get_content()))
        else:
            app.get_controller("main-screen").load_user_data(response.get_content())
        app.change_controller_context("main-screen")
        app.play_audio("login_sound1")
        app.trigger_rerender()

    @SERVER_EVENTS.register("error")
    def _handle_server_error(self, response):
        if isinstance(response, ServerResponse):
            self.login_view.display_warning(response.get_content())
        elif isinstance(response, str):
            error_message = response
            self.login_view.display_warning(error_message)
        self.app.play_audio("error")

    def resize(self, old_window_size, window): 
        self.login_view.resize(old_window_size, window)