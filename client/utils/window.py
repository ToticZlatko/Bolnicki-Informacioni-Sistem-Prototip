import pygame
from utils import parameters

class Window:
    def __init__(self, width = None, height = None, title = "", icon_path: str = None):
        self.setup_window(width, height, title, icon_path)
    
    def setup_window(self, width, height, title, icon_path):
        self.display = pygame.display

        self.width = width
        self.height = height 

        self.display.set_caption(title) 
        self.surface = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
        #self.buffer_surface = pygame.Surface(self.get_size())

        if icon_path: self.set_icon(icon_path)

        self.dirty_rects: list[pygame.Rect] = []
        self.callback_render_queue: list = []

        self.delayed_renders: list[tuple] = []

        self.clear_surface((255, 255, 255))
    
    def set_title(self, title):
        self.display.set_caption(title) 
    
    def set_view_context(self, view):
        self.current_view_context = view
    
    def clear_surface(self, color: tuple = (255, 255, 255)):
        self.surface.fill(color)
        #self.buffer_surface.fill(color)

    def update(self):
        self.display.update(self.dirty_rects)
        self._clear_queues()
    
    def flip(self):
        self.display.flip()
        self.process_delayed()
        self._clear_queues()
    
    def refresh(self):
        self.clear_surface((255, 255, 255))
        self.update()
    
    def add_to_callback_render_queue(self, rect: pygame.Rect, callback):
        self.add_dirty_rect(rect)
        self.callback_render_queue.append(callback)

    def add_dirty_rect(self, rect: pygame.Rect):
        self.dirty_rects.append(rect)
        return self
    
    #renders that have to be processed at the end, eg after all other elements. Skips layout hierarchy and allows stuff like list menus to always be visible
    def add_delay_render(self, object: tuple = []):
        self.delayed_renders.append(object)
    
    def process_delayed(self):
        for rect, callback in self.delayed_renders:
            callback(self.surface)
            self.display.update(rect)
        self.delayed_renders.clear()
    
    def update_dirty_rects(self):
        if len(self.dirty_rects) != 0:
            for render_callback in self.callback_render_queue:
                render_callback(self.surface)
            self.update()
    
    def _clear_queues(self):
        self.dirty_rects.clear()
        self.callback_render_queue.clear()

    def set_icon(self, path):
        icon = pygame.image.load(parameters.Path(path)).convert_alpha()
        self.display.set_icon(icon)

    def get_surface(self): return self.surface
    # def get_buffer_surface(self): return self.buffer_surface
    def get_size(self): return (self.width, self.height)
    def get_width(self): return self.width
    def get_height(self): return self.height
    def get_rect(self): return self.surface.get_rect()#(0, 0, self.width, self.height)
    
    def resize(self, width, height):
        old_size = self.get_size()
        self.width = width
        self.height = height
        self.surface = pygame.display.set_mode((self.width, self.height), pygame.RESIZABLE)
