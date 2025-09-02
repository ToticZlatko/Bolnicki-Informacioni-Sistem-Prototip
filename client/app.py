import pygame, socket, gc
from pygame.time import Clock
from pygame.mixer import Sound
from time import time

from utils.window import Window
from utils.client_networking import ClientConnection
from utils.sound_player import SoundPlayer
from utils import parameters
from main.controllers.login import LoginScreenController
from main.ui.helpers import MouseWrapper


class App():
    def __init__(self):
        pygame.init()
        pygame.font.init()
        pygame.key.set_repeat(200, 50)
        
        self._cleanup_events = []
        self.min_delta = 0.36
        self.persistent_render: bool = 1
        self.tick_speed = 30
        self.last_activity_tstmp = time()
        self.running = True

        self.window = Window(parameters.WINDOW_WIDTH, parameters.WINDOW_HEIGHT, "BIS - Prototip", f"{parameters.ROOT_DIR}/assets/images/Logo-PTF-2.jpg")
        self.mouse = MouseWrapper(pygame.mouse)

        self._controllers = {}
        self.load_controller("login-screen", LoginScreenController(self))
        self.current_controller = "login-screen"

        self.client_connection = ClientConnection(socket.gethostbyname(socket.gethostname()))
        self.load_sound_effects()

    def run(self):
        while(self.is_running()):
            self.update()
            self.clock(self.tick_speed)

    def update(self):
        self.event_listener()
        self.tick()
        self.render()
        self.mouse.clear_hover_block()
        self.execute_cleanup()

    def render(self):
        if not self.has_elapsed(self.last_activity_tstmp, self.min_delta) or self.persistent_render:
            self.window.clear_surface()
            self._controllers[self.current_controller].render(self.window.get_surface())
            self.window.flip()
        else:
            self.window.update_dirty_rects()

    def tick(self):
        self._controllers[self.current_controller].tick(self.mouse)
        self.mouse.tick()

    def event_listener(self):
        for event in pygame.event.get():
            match(event.type):
                case pygame.QUIT:
                    self.running = False
                    return

                case pygame.KEYDOWN:
                    match(event.key):
                        case pygame.K_LCTRL | pygame.K_RCTRL:
                            pass

                case pygame.VIDEORESIZE:
                    self.resize(event)
                    return
            
            self.trigger_rerender()
            self._controllers[self.current_controller].on_event(event, self.mouse, self)
    
    def load_sound_effects(self):
        audio_path = parameters.Path(f"{parameters.ROOT_DIR}/assets/audio/")
        self.audio = SoundPlayer(
            login_sound1 = Sound(str(parameters.Path(f"{audio_path}/login_sound1.wav"))),
            button_click1 = Sound(str(parameters.Path(f"{audio_path}/button_click1.wav"))),
            error = Sound(str(parameters.Path(f"{audio_path}/mixkit-click-error.wav"))),
            success = Sound(str(parameters.Path(f"{audio_path}/success_bell.wav"))),
            shutter_click = Sound(str(parameters.Path(f"{audio_path}/shutter_click_button.wav")))
        )
        self.audio.get_sound("shutter_click").set_volume(1)
        self.audio.get_sound("success").set_volume(0.5)
    
    def play_audio(self, name):
        self.audio.play_sound(name)
        return self
    
    def change_controller_context(self, controller: str, persistent_render = False):
        self.current_controller = controller
        self.persistent_render = persistent_render
        return self
    
    def load_controller(self, name: str = None, controller = None):
        if not name or not controller: return False
        if name in self._controllers.keys(): return False
        self._controllers[name] = controller
        return True
    
    def has_controller(self, controller_name: str = None):
        return controller_name in self._controllers.keys() if controller_name else False
    
    def get_controller(self, controller_name: str):
        return self._controllers.get(controller_name, None)

    def remove_controller(self, controller_name: str = ""):
        controller = self._controllers.pop(controller_name, None)
        if controller:
            del controller
            self.add_cleanup(self._garbage_collect)
    
    def execute_cleanup(self):
        for callback in self._cleanup_events:
            try: 
                callback()
            except: 
                print("Error while doing cleanup event.")
            finally:
                self._cleanup_events.remove(callback)
                print(f"Cleanup event count: {len(self._cleanup_events)}")
    
    def add_cleanup(self, callback):
        self._cleanup_events.append(callback)
    
    def _garbage_collect(self):
        gc.collect()
        print("Executed garbage collection.")

    def clock(self, ticks: int):
        return Clock().tick(ticks)
    
    def is_running(self):
        return self.running
    
    def has_elapsed(self, last_activity, time_delta = 2) -> bool:
        return time() - last_activity > time_delta
    
    def toggle_persistent_render(self) -> bool:
        self.persistent_render = not self.persistent_render
        return self.persistent_render
    
    def trigger_rerender(self):
        self.last_activity_tstmp = time()

    def set_tick_speed(self, ticks = 30):
        self.tick_speed = ticks
        return self
    
    def resize(self, event):
        old_window_size = self.window.get_size()
        self.window.resize(event.w, event.h)
        #self._controllers[self.current_controller].resize(old_window_size, self.window)

    def __del__(self):
        pygame.quit()
        pygame.font.quit()


if __name__ == "__main__":
    from utils.logger import Logger
    from traceback import format_exception

    try:
        app = App()
        app.run()
    except Exception as e:
        print(format_exception(e))
        #Logger.log(str(format_exception(e)))
        #Logger.save_to_file(log_folder = ROOT_DIR + "/logs")
    finally:
        del app