import pygame, math

from main.ui.elements import UIElement, UIScrollBar
from main.ui.helpers import UIPositioner, MouseWrapper

#klasa koristena za lakse pozicioniranje i grupisanje elementa unutar pogleda
class UIContainer(UIElement):
    __slots__ = ('rect', 'background_color', 'background_image', 'ui_elements')
    def __init__(self, rect: tuple, background_color = None):
        super().__init__()
        self.rect = pygame.Rect(rect)
        self.background_color = background_color
        self.background_image = None
        self.ui_elements = []

    def render(self, surface: pygame.Surface):
        if self.background_color:
            pygame.draw.rect(surface, self.background_color, self.rect, self.border_width, self.border_radius, *self.border)
        elif self.background_image:
            surface.blit(self.background_image, self.rect)

        for el in self.ui_elements:
            el: UIElement
            el.render(surface)

    def tick(self, mouse): 
        for el in self.ui_elements:
            el: UIElement
            el.tick(mouse)

    def on_event(self, event, mouse): 
        for el in self.ui_elements:
            el: UIElement
            el.on_event(event, mouse)
            if el.has_processed_event(): 
                self.flag_event_processed()
                return

    def is_clicked(self, mouse):
        return self.rect.collidepoint(mouse.get_pos())
    
    def set_background_image(self, image, scale = (1, 1)):
        self.background_image = pygame.transform.scale(
            image, 
            (self.rect.width * max(0, scale[0]), self.rect.height * max(0, scale[1]))
        )
        return self
    
    def set_borders(self, top_left = -1, top_right = -1, bottom_left = -1, bottom_right = -1):
        self.border = (top_left, top_right, bottom_left, bottom_right)
        return self

    def set_border_radius(self, border_radius):
        self.border_radius = border_radius
        return self
    
    def set_background_color(self, color: tuple):
        self.background_color = color
        return self
    
    def add_element(self, element):
        self.ui_elements.append(element)
        return self
    
    def remove_element(self, element):
        if element in self.ui_elements:
            self.ui_elements.remove(element)
        return self
    
    def insert_element(self, index, element):
        if index < 0 or index >= len(self.ui_elements): raise Exception("Index out of bounds!")
        self.ui_elements.insert(index, element)
        return self
    
    def clear_elements(self) -> bool:
        try:
            self.ui_elements.clear()
            return len(self.ui_elements) == 0
        except:
            return False
    
    def hard_cleanup(self):
        try:
            for element in self.ui_elements:
                if isinstance(element, UIContainer):
                    element.hard_cleanup()
            return self.clear_elements()
        except:
            return False
    
    def get_elements(self):
        return self.ui_elements

    def get_last_element(self):
        return self.ui_elements[len(self.ui_elements)-1] if len(self.ui_elements) > 0 else None
    
    def get_element_by_index(self, index):
        return self.ui_elements[index] if index >= 0 and index < len(self.ui_elements) and len(self.ui_elements) > 0 else None
    
    def get_element_count(self):
        return len(self.ui_elements)
    
    def resize(self, old_window_size, window): 
        dx = window.get_width() / old_window_size[0]
        dy = window.get_height() / old_window_size[1]

        for el in self.get_elements():
            if isinstance(el, UIContainer):
                el.resize(old_window_size, window)
            else:
                r = el.rect
                x, y, width, height = r.x, r.y, r.width, r.height
                x *= dx
                y *= dy
                width *= dx
                height *= dy
                el.set_rect((x, y, width, height))


class UIRotatingImageContainer(UIContainer):
    __slots__ = ('original_image', 'image_rect', 'background_image', 'angle', 'rotation_speed')
    def __init__(self, rect, background_color = None, image: pygame.Surface = None):
        if not image: raise Exception("Missing image")
        
        super().__init__(rect, background_color)
        
        self.original_image = pygame.transform.scale(
            image, 
            (self.rect.width, self.rect.height)
        )
        self.image_rect = self.original_image.get_rect(center = self.rect.center)
        self.background_image = None
        self.angle = 0
        self.rotation_speed = 1

    def tick(self, mouse):
        super().tick(mouse)
        self.angle += self.rotation_speed
        if self.angle >= 360: self.angle -= 360
        
        scale = abs(math.sin(math.radians(self.angle)))
        scale = max(scale, 0.01)

        new_width = int(self.original_image.get_width() * scale)
        self.background_image = pygame.transform.smoothscale(self.original_image, (new_width, self.original_image.get_height()))
        self.rect = self.background_image.get_rect(center = self.rect.center)



class UIScrollableContainer(UIContainer):
    def __init__(self, rect: tuple, background_color: tuple = (255, 255, 255)):
        super().__init__(rect, background_color)
        self.scrollable_surface = pygame.Surface(self.rect.size)
        self.content_surface = pygame.Surface((0, 0))
        
        self.horizontal_scrollbar = UIScrollBar(self.rect, direction = UIScrollBar.HORIZONTAL)
        self.vertical_scrollbar = UIScrollBar(self.rect, direction = UIScrollBar.VERTICAL)

    def render(self, surface: pygame.Surface):
        #super().render(surface)
        self.scrollable_surface.fill(self.background_color)
        self.scrollable_surface.blit(
            self.content_surface, 
            (self.horizontal_scrollbar.get_scroll_delta(), self.vertical_scrollbar.get_scroll_delta())
        )
        surface.blit(self.scrollable_surface, (self.rect.x, self.rect.y))
        self.horizontal_scrollbar.render(surface)
        self.vertical_scrollbar.render(surface)
        
    def tick(self, mouse: MouseWrapper):
        offset_mouse = MouseWrapper(mouse).set_global_offsets(self.horizontal_scrollbar.get_scroll_delta(), self.vertical_scrollbar.get_scroll_delta())
        super().tick(offset_mouse)
        self.horizontal_scrollbar.tick(mouse)
        self.vertical_scrollbar.tick(mouse)

    def on_event(self, event, mouse):
        #super().on_event(event, mouse)
        offset_mouse = MouseWrapper(mouse).set_global_offsets(self.horizontal_scrollbar.get_scroll_delta(), self.vertical_scrollbar.get_scroll_delta())
        super().on_event(event, offset_mouse)
        if self.is_hovered(mouse.get_pos()):
            match(event.type):
                case pygame.MOUSEWHEEL:
                    self.vertical_scrollbar.on_event(event, mouse)
                    self.flag_event_processed()
                case _:
                    self.vertical_scrollbar.on_event(event, mouse)
                    self.horizontal_scrollbar.on_event(event, mouse)
                    self.flag_event_processed()
            
    def is_content_overflow(self, content_size, direction: int = UIScrollBar.VERTICAL):
        return content_size > (self.rect.height if direction else self.rect.width)
    
    def load_content(self, content: pygame.Surface):
        width, height = self._update_scrolls(content)
        self.content_surface = pygame.transform.smoothscale(content, (width, height))
        return self
    
    def _update_scrolls(self, content: pygame.Surface):
        self.horizontal_scrollbar.scroll_delta = 0
        self.horizontal_scrollbar.show_scroll(self.is_content_overflow(content.get_width(), UIScrollBar.HORIZONTAL))
        self.horizontal_scrollbar.set_max_scroll_delta(max(0, content.get_width() - self.scrollable_surface.get_width()))
        self.horizontal_scrollbar.update_thumb_size(self.scrollable_surface.get_width(), content.get_width())
        
        self.vertical_scrollbar.scroll_delta = 0
        self.vertical_scrollbar.show_scroll(self.is_content_overflow(content.get_height(), UIScrollBar.VERTICAL))
        self.vertical_scrollbar.set_max_scroll_delta(max(0, content.get_height() - self.scrollable_surface.get_height()))
        self.vertical_scrollbar.update_thumb_size(self.scrollable_surface.get_height(), content.get_height())

        width = content.get_width() - (self.vertical_scrollbar.track.get_width() * int(self.vertical_scrollbar.is_visible()))
        height = content.get_height() - (self.horizontal_scrollbar.track.get_height() * int(self.horizontal_scrollbar.is_visible()))

        return width, height

    #odnos veličine skrola u odnosu na skrolabilni kontejner | ratio of the scrollbar size to the scroll_container size (or any rect value passed upon initialisation)
    def set_scroll_size_ratio(self, vertical_ratio: float = 0.012, horizontal_ratio: float = 0.012, max_ratio: float = 0.1):
        self.vertical_scrollbar.construct(max(0, min(max_ratio, vertical_ratio)))
        self.horizontal_scrollbar.construct(max(0, min(max_ratio, horizontal_ratio)))
        return self
    
    def resize(self, old_window_size, window):
        super().resize(old_window_size, window)
        self.horizontal_scrollbar.resize(old_window_size, window)
        self.vertical_scrollbar.resize(old_window_size, window)


class UIZoomableContainer(UIScrollableContainer):
    def __init__(self, rect, background_color = (255, 255, 255)):
        super().__init__(rect, background_color)
        self._zoom = 1
        self.zoom_speed = 0.1
        self._max_zoom = 3
        self._shift = False

        self.buffer_surface = pygame.Surface((0, 0))
    
    def on_event(self, event, mouse):
        if self.is_hovered(mouse.get_pos()):
            match(event.type):
                case pygame.KEYDOWN:
                    match(event.key):
                        case pygame.K_LSHIFT:
                            self._shift = not self._shift

                        case pygame.K_PLUS:
                            if self._shift:
                                self.adjust_zoom(mouse, self.zoom_speed)
                        
                        case pygame.K_MINUS:
                            if self._shift:
                                self.adjust_zoom(mouse, -self.zoom_speed)
                        
                        case pygame.K_TAB:
                            self._zoom = 1
                            self.adjust_zoom(mouse)
                
                case pygame.MOUSEWHEEL:
                    if self._shift:
                        self.adjust_zoom(mouse, self.zoom_speed * event.y)
                
            if not self._shift:
                super().on_event(event, mouse)
    
    def load_content(self, content):
        super().load_content(content)
        self.buffer_surface = self.content_surface
        return self

    def adjust_zoom(self, mouse, delta: int = 0):
        self._zoom = max(1, min(self._zoom + delta, self._max_zoom))
        width, height = self.buffer_surface.get_rect().size
        self.content_surface = pygame.transform.smoothscale(self.buffer_surface, (width * self._zoom, height * self._zoom))
        self._update_scrolls(self.content_surface)
        self._center_scrolls(mouse)
        return self
    
    def _center_scrolls(self, mouse):
        self.horizontal_scrollbar.scroll = -(mouse.get_pos()[0] * self.horizontal_scrollbar.get_thumb_track_ratio())
        self.vertical_scrollbar.scroll = -(mouse.get_pos()[1] * self.vertical_scrollbar.get_thumb_track_ratio())
        return self