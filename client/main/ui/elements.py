import pygame
from abc import ABC, abstractmethod
from time import time
from pyperclip import paste as clipboard_paste


class UIElement(ABC):
    __slots__ = ('rect', 'window', 'border_width', 'border_radius', 'border', 'margin_offset', 'dynamic', 'event_processed', 'font')
    def __init__(self, rect: tuple = (0, 0, 0, 0), window = None):
        self.rect = pygame.Rect(rect)
        self.window = window

        self.border_width = 0
        self.border_radius = -1
        self.border = (-1, -1, -1, -1)

        self.margin_offset = 5

        self.dynamic = False
        self.event_processed = False

        self.set_font()
    
    def construct(self): pass

    @abstractmethod
    def render(self, surface): pass

    #metoda za provjeru i procesiranje pasivnih dogadjaja vezanih za dati grafički element (hover)
    @abstractmethod
    def tick(self, mouse): pass

    #metoda za provjeru i obradi aktivnih korisnickih interakcija (klikovi)
    @abstractmethod
    def on_event(self, event, mouse): pass

    #metoda za rukovodjenje dogadja vezanih za promjenu velicine prozora i promjene raspodjele elemenata
    @abstractmethod
    def resize(self, old_window_size, window): 
        dx = window.get_width() / old_window_size[0]
        dy = window.get_height() / old_window_size[1]
        r = self.rect
        x, y, width, height = r.x, r.y, r.width, r.height
        x *= dx
        y *= dy
        width *= dx
        height *= dy
        self.set_rect((x, y, width, height))
    
    def add_to_render(self):
        if self.window:
            r = self.rect
            size_offset = 1
            offset_rect = (r.x - size_offset, r.y - size_offset, r.width + size_offset, r.height + size_offset)
            self.window.add_to_callback_render_queue(offset_rect, self.render)

    def is_clicked(self, mouse: pygame.mouse): 
        return self.rect.collidepoint(mouse.get_pos()) and mouse.get_pressed()[0]
    
    def is_right_clicked(self, mouse: pygame.mouse): 
        return self.rect.collidepoint(mouse.get_pos()) and mouse.get_pressed()[2]

    def is_clicked_at(self, pos: tuple):
        return self.rect.collidepoint(pos)

    def is_hovered(self, mouse_pos):
        return self.rect.collidepoint(mouse_pos)
    
    def set_pos(self, pos: tuple[int, int]):
        self.rect.x, self.rect.y = pos
        return self

    def set_position(self, pos):
        self.rect = pygame.Rect(*pos, *self.rect.size)
        return self
    
    def set_size(self, size: tuple):
        self.rect = pygame.Rect(self.rect.x, self.rect.y, *size)
        return self
    
    def set_rect(self, rect: tuple):
        self.rect = pygame.Rect(*rect)
        return self

    def set_font(self, font_name: str = "Arial", size: int = 0, bold: bool = False, italic: bool = False):
        self.font = pygame.sysfont.SysFont(font_name, size, bold, italic)
        return self

    def set_borders(self, top_left = -1, top_right = -1, bottom_left = -1, bottom_right = -1):
        self.border = (top_left, top_right, bottom_left, bottom_right)
        return self

    def set_border_radius(self, border_radius):
        self.border_radius = border_radius
        return self

    def set_border_width(self, width):
        self.border_width = width
        return self
    
    def set_rect(self, rect: tuple[int, int, int, int]):
        self.rect = pygame.Rect(rect)
        return self
    
    def has_processed_event(self):
        if self.event_processed:
            self.event_processed = False
            return True
        return False
    
    def flag_event_processed(self):
        self.event_processed = True
        return self

    def is_dynamic(self):
        return self.dynamic
    
    def set_dynamic(self, dynamic: bool = False):
        self.dynamic = dynamic
        return self
    
    def align_center_to_pos(self, pos: tuple):
        self.rect.center = pos
        return self
    
    def get_pos(self):
        return (self.rect.x, self.rect.y)
    
    def get_rect(self) -> tuple:
        return (self.rect.x, self.rect.y, self.rect.width, self.rect.height)
    
    def position_text(self, text: pygame.Surface, position: str = "center", offset: int = 5):
        match(position):
            case "center":
                return (self.rect.x + self.rect.width // 2 - text.get_width() // 2, self.rect.y + self.rect.height // 2 - text.get_height() // 2)
            case "left":
                return (self.rect.x + offset, self.rect.y + self.rect.height // 2 - text.get_height() // 2)
            case "right":
                return ( self.rect.x + self.rect.width - text.get_width() - offset,  self.rect.y + self.rect.height // 2 - text.get_height() // 2)
        return (self.rect.x, self.rect.y)
    
    def get_attribute(self, attribute_name: str):
        if isinstance(attribute_name, str):
            try:
                if not attribute_name.startswith("_"):
                    return self.__getattribute__(attribute_name)
                else: return None
            except:
                return None
        else: return None
    
    def resize(self, old_window_size, window):
        dx = window.get_width() / old_window_size[0]
        dy = window.get_height() / old_window_size[1]

        r = self.rect
        x, y, width, height = r.x, r.y, r.width, r.height
        x *= dx
        y *= dy
        width *= dx
        height *= dy
        self.set_rect((x, y, width, height))
                


class UILabel(UIElement):
    def __init__(self, rect: tuple, label_text: str = "This is a label!", text_color: tuple = (0, 0, 0), background_color: tuple = None):
        super().__init__(rect)
        self.text = label_text
        self.text_color = text_color
        self.text_pos = "center"

        self.background_color = background_color
        self.background = None
        self.construct()
    
    def construct(self):
        if self.background_color:
            if len(self.background_color) == 4:
                self.background = pygame.Surface((self.rect.width, self.rect.height)).convert_alpha()
                self.background.fill((0, 0, 0, 0))
                pygame.draw.rect(self.background, self.background_color, self.background.get_rect(), self.border_width, self.border_radius, *self.border)
        #self.set_font(size = round(self.rect.height * 0.5))
        self.set_text(self.text)
        
    def render(self, surface: pygame.Surface): 
        txt = self.font.render(self.text, True, self.text_color)
        if self.background != None:
            surface.blit(self.background, (self.rect.x, self.rect.y))
        elif self.background_color:
            pygame.draw.rect(surface, self.background_color, self.rect, self.border_width, self.border_radius, *self.border)
            surface.blit(txt, self.position_text(txt, self.text_pos, self.margin_offset))
        else:
            surface.blit(txt, self.position_text(txt, self.text_pos, self.margin_offset))

    def _render_text(self, surface: pygame.Surface):
        txt = self.font.render(self.text, True, self.text_color)
        surface.blit(txt, self.position_text(txt, self.margin_offset))
        del txt

    def tick(self, mouse): pass
    def on_event(self, event, mouse): pass
    
    def set_size(self, size):
        super().set_size(size)
        if self.background:
            self.background = pygame.transform.scale(self.background, size)
        return self

    def set_text(self, txt: str):
        self.text = txt
        if self.background:
            txt = self.font.render(self.text, True, self.text_color)
            bg = self.background.get_rect()
            self.background.fill((0, 0, 0, 0))
            pygame.draw.rect(self.background, self.background_color, bg, self.border_width, self.border_radius, *self.border)
            self.background.blit(txt, (bg.width // 2 - txt.get_width() // 2, bg.height // 2 - txt.get_height() // 2))
        return self
    
    def set_text_pos(self, pos: str = "center"):
        self.text_pos = pos
        return self
    
    def get_text(self):
        return self.text

    def set_borders(self, top_left=-1, top_right=-1, bottom_left=-1, bottom_right=-1):
        super().set_borders(top_left, top_right, bottom_left, bottom_right)
        return self.set_text(self.text)
    
    def set_border_radius(self, border_radius):
        super().set_border_radius(border_radius)
        return self.set_text(self.text)
    
    def clear_text(self):
        self.text = ""
        return self

    def resize(self, old_window_size, window): pass

class BasicButton(UIElement):
    def __init__(self, rect: tuple, text = "", color = (0, 0, 0), hover_color = (255, 255, 255), text_color = (255, 255, 255), icon: str = None):
        super().__init__(rect)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        
        self.icon = None
        if icon:
            self.load_icon(icon)
        
        self.hovered = False
        self._disabled = False
        self.set_font(size = self.rect.height * 2 // 3)
    
    def construct(self):
        self.set_font(size = self.rect.height // 2)

    def render(self, surface: pygame.Surface): 
        if self._disabled:
            self._render_disabled(surface)
        else:
            self._render_body(surface)
            self._render_content(surface)

    def tick(self, mouse): 
        self.hovered = self.is_hovered(mouse.get_pos())
        if self.hovered and not self._disabled:
            mouse.set_cursor("hand")
    
    def on_event(self, event, mouse): pass

    def _render_body(self, surface: pygame.Surface):
        pygame.draw.rect(
            surface, 
            self.hover_color if self.hovered else self.color, 
            self.rect,
            self.border_width,
            self.border_radius,
            *self.border
        )
    
    def _render_content(self, surface: pygame.Surface):
        self._render_icon(surface) if self.icon else self._render_text(surface)
    
    def _render_icon(self, surface: pygame.Surface):
        surface.blit(self.icon, self.icon.get_rect(center = (self.rect.center)))
    
    def _render_text(self, surface: pygame.Surface):
        txt = self.font.render(self.text, True, self.text_color)
        surface.blit(txt, self.position_text(txt))
    
    def _render_disabled(self, surface: pygame.Surface):
        pygame.draw.rect(
            surface, 
            (160, 160, 160), 
            self.rect,
            self.border_width,
            self.border_radius,
            *self.border
        )
        txt = self.font.render(self.text, True, (210, 210, 210))
        surface.blit(txt, self.position_text(txt))

    def get_text(self): return self.text

    def adjust_text_size(self):
        if self.font.size(self.text)[0] >= self.rect.width:
            pass
        
        if self.font.size(self.text)[1] >= self.rect.height:
            pass
    
    def load_icon(self, image_path: str):
        self.icon = pygame.image.load(image_path).convert_alpha()
        icon_size = self.rect.width // 2 if self.direction else self.rect.height // 2
        self.icon = pygame.transform.smoothscale(self.icon, (icon_size, icon_size))
    
    def modify(self, text: str = None, color: tuple = None, hover_color: tuple = None, text_color: tuple = None ):
        if text: self.text = text
        if color: self.color = color
        if hover_color: self.hover_color = hover_color
        if text_color: self.text_color = text_color
        return self
    
    def is_clicked(self, mouse):
        return super().is_clicked(mouse) if not self._disabled else False
    
    def enable(self): 
        self._disabled = False
        return self
    
    def disable(self):
        self._disabled = True
        return self
    
    def is_enabled(self):
        return not self._disabled

    def resize(self, old_window_size, window): pass

    def __del__(self):
        self.icon = None


class RetractableButton(BasicButton):
    def __init__(self, rect: tuple, text = "", color = (0, 0, 0), hover_color = (255, 255, 255), text_color = (0, 0, 0), icon: str = None, max_size: int = 0, direction: int = 0):
        super().__init__(rect, text, color, hover_color, text_color, icon)

        self.min_size = self.rect.height if direction else self.rect.width
        self.max_size = max_size if max_size else self.min_size * 2
        self.retraction_speed = 24
        self.direction = direction #0 = horizontalno, 1 = verticalno

        self.locked = False
        self.always_display_text = False
        
        self.icon = None
        if icon:
            self.load_icon(icon)

        self.set_font(size = self.rect.height // 3)
    
    def render(self, surface: pygame.Surface):
        pygame.draw.rect(
            surface, 
            self.hover_color if self.hovered and self.is_retracted() else self.color, 
            self.rect,
            self.border_width,
            self.border_radius,
            *self.border
        )
        
        if self.is_retracted() or self.always_display_text:
            txt = self.font.render(self.text, True, self.text_color)
            surface.blit(txt, self.position_text(txt))
        elif self.icon:
            surface.blit(self.icon, self.icon.get_rect(center = (self.rect.center)))

    def tick(self, mouse): 
        super().tick(mouse)
        self.change_height(mouse.get_pos()) if self.direction else self.change_width(mouse.get_pos())
    
    def on_event(self, event, mouse):
        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                if self.is_clicked(mouse):
                    self.flag_event_processed()
        
    def is_retracted(self):
        return (self.rect.height >= self.max_size) if self.direction else (self.rect.width >= self.max_size)
    
    def is_locked(self):
        return self.locked
    
    def toggle_lock(self):
        self.locked = not self.locked

    def lock(self, should_lock: bool = True):
        self.locked = should_lock

    def change_width(self, pos):
        if self.rect.width < self.max_size and self.is_hovered(pos):
            self.rect.width += self.retraction_speed
            self.rect.x -= self.retraction_speed
        elif self.rect.width > self.min_size and not self.is_hovered(pos) and not self.locked:
            self.rect.width -= self.retraction_speed
            self.rect.x += self.retraction_speed
    
    def change_height(self, pos):
        if self.rect.height < self.max_size and self.is_hovered(pos):
            self.rect.height += self.retraction_speed
            self.rect.y -= self.retraction_speed
        elif self.rect.height > self.min_size and not self.is_hovered(pos) and not self.locked:
            self.rect.height -= self.retraction_speed
            self.rect.y += self.retraction_speed
    
    def fully_retract(self):
        if self.direction:
            while self.rect.height <= self.max_size:
                self.rect.height += self.retraction_speed
                self.rect.y -= self.retraction_speed
        else:
            while self.rect.width <= self.max_size:
                self.rect.width += self.max_size
                self.rect.x -= self.max_size
        self.locked = True
        return self
    
    def toggle_text_permanence(self):
        self.always_display_text = not self.always_display_text
        return self

class TextCursor(UIElement):
    __slots__ = ('enabled', 'cursor_last', 'cursor_show', 'offset', 'text_left', 'text_right', 'pos')
    def __init__(self, rect = (0, 0, 0, 0), font_size = 0):
        super().__init__(rect)

        if font_size == 0: self.set_font()
        else: self.set_font(size = font_size)

        self.enabled = False
        self.cursor_last = time()
        self.cursor_show = False

        self.offset = int(self.rect.height * 0.18)
        
        self.text_left = ""
        self.text_right = ""
        self.pos = 0
    
    def render(self, surface):
        if self.cursor_show and self.enabled:
            text_size = self.font.size(self.text[:self.pos])[0]
            cursor_x = text_size + self.margin_offset
            pygame.draw.line(
            surface, 
            (0, 0, 0), 
            (self.rect.x + cursor_x, self.rect.y + self.offset), 
            (self.rect.x + cursor_x, self.rect.y + self.rect.height - self.offset),
            self.rect.width
        )

    def tick(self, mouse):
        if (time() - self.cursor_last) > 0.6:
            self.cursor_show = not self.cursor_show
            self.cursor_last = time()

    def on_event(self, event, mouse):
        match(event.type):
            case pygame.KEYDOWN:
                match(event.key):
                    case pygame.K_HOME:
                        self.move_to_start()
                    case pygame.K_END:
                        self.move_to_end()

    def show_cursor(self):
        self.cursor_last = time()
        self.cursor_show = True
        self.enabled = True
    
    def enable_cursor(self, state: bool = False):
        self.enabled = state
        return self
    
    def move_to_click(self, rect: pygame.Rect, mouse):
        if self._is_area_clicked(rect, mouse):
            offset = 1
            for i, char in enumerate(self.text):
                char_width = self.font.size(char)[0]
                if pygame.Rect(rect.x + offset, rect.y, char_width, rect.height).collidepoint(mouse.get_pos()):
                    self.position = i
                    return
                else:
                    offset += char_width
            self.move_to_end()
    
    def _is_area_clicked(self, rect: pygame.Rect, mouse):
        return rect.collidepoint(mouse.get_pos())

    def is_visible(self):
        return self.show_cursor

    @property
    def position(self):
        return self.pos
    
    @position.setter
    def position(self, value: int):
        whole = self.text_left + self.text_right
        value = max(0, min(value, len(whole)))
        self.text_left = whole[:value]
        self.text_right = whole[value:]
        self.pos = value
    
    @property
    def text(self):
        return self.text_left + self.text_right
    
    @text.setter
    def text(self, value: str):
        if not isinstance(value, str): raise ValueError("Passed value has to be a string!")
        self.text_left = value[:self.pos]
        self.text_right = value[self.pos:]
    
    def move_to_start(self):
        self.pos = 0

    def move_to_end(self):
        self.pos = len(self.text_left + self.text_right)
    
    def resize(self, old_window_size, window):
        pass

class TextInputField(UIElement):
    __slots__ = ('color', 'hover_color', 'active_color', 'placeholder_text_color', 'placeholder_text', 'text', 'text_alignment', '_ctrl', 'selected', 'prevent_overflow', 'cursor')
    def __init__(self, rect: tuple, placeholder_text = "", color = (0, 0, 0), hover_color = (0, 0, 0), active_color = (255, 255, 255), placeholder_txt_color = (128, 128, 128), window = None):
        super().__init__(rect, window)
        self.color = color
        self.hover_color = hover_color
        self.active_color = active_color
        self.placeholder_text_color = placeholder_txt_color
        
        self.placeholder_text = placeholder_text
        self.text = ""
        self.text_alignment = "left"
        
        self._ctrl = False
        self.selected = False
        self.prevent_overflow = True
        self.construct()

    def construct(self):
        self.set_font(size = round(self.rect.height * 0.46))
        self.cursor = TextCursor((self.rect.x, self.rect.y, 1, self.rect.height), round(self.rect.height * 0.46))
        return self

    def render(self, surface: pygame.Surface): 
        self._render_background(surface)
        self._render_inactive_border(surface)
        self._render_placeholder_text(surface)
        self._render_text(surface)
        self.cursor.render(surface)
    
    def tick(self, mouse): 
        self.cursor.tick(mouse)
        self.cursor.enable_cursor(self.selected)
        if self.is_hovered(mouse.get_pos()):
            mouse.set_cursor("ibeam")
        
        if self.is_selected():
            self.add_to_render()

    def on_event(self, event, mouse):
        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                if self.is_selected():
                    self.cursor.move_to_click(self.rect, mouse)

                if mouse.get_pressed()[0]:
                    self.selected = self.is_clicked(mouse)
                    self.add_to_render()
                
                if self.is_right_clicked(mouse) and self.is_selected():
                    self.clear_text()
                    self.flag_event_processed()
            
            case pygame.KEYDOWN:
                if self.is_selected():
                    self.cursor.on_event(event, mouse)
                    match(event.key):
                        case pygame.K_LCTRL:
                            self._ctrl = True
                        
                        case pygame.K_v:
                            if self.is_selected() and self._ctrl:
                                self.add_text(clipboard_paste())

                        case pygame.K_TAB:
                            self._process_tab()

                        case pygame.K_BACKSPACE:
                            self._process_backspace()
                        
                        case pygame.K_DELETE:
                            self._process_delete()
    
                        case pygame.K_LEFT:
                            self.cursor.position -= 1
                        
                        case pygame.K_RIGHT:
                            self.cursor.position += 1
                    self.cursor.show_cursor()
                    self.flag_event_processed()
            
            case pygame.KEYUP:
                match(event.key):
                    case pygame.K_LCTRL:
                        self._ctrl = False
            
            case pygame.TEXTINPUT:
                    if self.is_selected():
                        self.add_text(event.text)
                        self.cursor.show_cursor()
                        self.flag_event_processed()
    
    def _render_background(self, surface):
        pygame.draw.rect(
            surface, 
            self.active_color if self.is_selected() else self.color, 
            self.rect,
            0 if self.is_selected() else self.border_width,
            self.border_radius,
            *self.border
        )

    def _render_inactive_border(self, surface):
        if self.border_width > 0 and not self.is_selected():
            pygame.draw.rect(
                surface, 
                self.placeholder_text_color, 
                (self.rect.x - self.border_width, self.rect.y - self.border_width, self.rect.width + self.border_width, self.rect.height + self.border_width), 
                self.border_width, self.border_radius, *self.border
            )

    def _render_placeholder_text(self, surface):
        if not self.selected and len(self.text) == 0: 
            txt = self.font.render(self.placeholder_text, True, self.placeholder_text_color)
            surface.blit(txt, self.position_text(txt, "left", self.margin_offset))
            del txt

    def _render_text(self, surface):
        txt = self.font.render(self.text, True, (0, 0, 0))
        surface.blit(txt, self.position_text(txt, self.text_alignment, self.margin_offset))
        del txt

    def add_text(self, char): 
        self.text = self.text[:self.cursor.position] + char + self.text[self.cursor.position:]
        self.cursor.text = self.text
        self.cursor.position += len(char)
        self.remove_overflow()

    def _process_backspace(self): 
        self.text = self.text[:max(0, self.cursor.position-1)] + self.text[self.cursor.position:]
        self.cursor.text = self.text
        self.cursor.position -= 1
    
    def _process_delete(self):
        self.text = self.text[:self.cursor.position] + self.text[self.cursor.position+1:]
        self.cursor.text = self.text
    
    def remove_overflow(self):
        while self.is_text_overflow() and self.prevent_overflow:
            self._process_backspace()
    
    def _process_tab(self):
        for i in range(4):
            self.add_text(" ")
    
    def can_overflow(self, state = False):
        self.prevent_overflow = not state
        return self

    def set_selection(self, state: bool = False): 
        self.selected = state
        return self
    
    def is_selected(self) -> bool:
        return self.selected

    def set_max_input_size(self, size: int = 10):
        self.max_input_size = size
        return self
    
    def is_text_overflow(self):
        text_font_width = self.get_text_font_size()[0]
        last_letter_width = self.font.size(self.text[self.get_text_length()-1:])[0]
        return text_font_width >= self.rect.width - last_letter_width
    
    def get_cursor_pos(self):
        return self.cursor.position
    
    def get_text(self, clear_text = True) -> str: 
        self.selected = False
        tmp = self.text
        if clear_text: self.clear_text()
        return tmp
    
    def get_placeholder(self) -> str:
        return self.placeholder_text
    
    def get_text_font_size(self):
        return self.font.size(self.text)
    
    def get_text_length(self):
        return len(self.text)
    
    def remove_last(self):
        self.text = self.text[:-1]
        self.cursor.text = self.text
        self.cursor.position -= 1
    
    def clear_text(self):
        self.text = ""
        self.cursor.text = ""
        self.cursor.move_to_start()
    
    def set_text(self, text: str):
        self.text = text
        self.cursor.text = text
        self.cursor.move_to_end()
        return self
    
    def set_cursor_font_size(self, font_size):
        self.cursor.set_font(size = font_size)
        return self
    
    def set_pos(self, pos: tuple[int, int]):
        self.rect.x, self.rect.y = pos
        self.cursor.set_pos(pos)
        return self

    def resize(self, old_window_size, window): pass

class PasswordInputField(TextInputField):
    def __init__(self, rect, placeholder_text="", color=(0, 0, 0), hover_color=(0, 0, 0), active_color=(255, 255, 255), placeholder_txt_color=(128, 128, 128), window=None):
        super().__init__(rect, placeholder_text, color, hover_color, active_color, placeholder_txt_color, window)
        self._reveal = False
    
    def _render_text(self, surface):
        if self._reveal:
            self.cursor.text = self.text
            super()._render_text(surface)
        else:
            dots = "".join(["*" for char in self.text])
            self.cursor.text = dots
            txt = self.font.render(dots, True, (0, 0, 0))
            surface.blit(txt, self.position_text(txt, self.text_alignment))
    
    def on_event(self, event, mouse):
        match(event.type):
            case pygame.KEYDOWN:
                if self.is_selected() and event.key == pygame.K_TAB:
                    self.toggle_reveal()
                    self.flag_event_processed()
                    return
        super().on_event(event, mouse)
    
    def toggle_reveal(self):
        self._reveal = not self._reveal

    def show(self, state: bool = True):
        self._reveal = state
        return self


class UIScrollBar(UIElement):
    HORIZONTAL = 0
    VERTICAL = 1

    def __init__(self, rect: tuple, track_color: tuple = (0, 0, 0, 128), thumb_color: tuple = (64, 64, 64, 254), direction: int = 1):
        super().__init__(rect)
        self.direction = direction
        self.visible = False

        self.scroll_speed = 16        
        self.scroll_delta = 0
        self.max_scroll_delta = 0
        self.min_scroll_delta = 0
        self.mouse_press_pos = -1

        self.track_color = track_color if len(track_color) > 3 else tuple(*track_color, 255)
        self.thumb_color = track_color if len(thumb_color) > 3 else tuple(*thumb_color, 255)

        self.construct()

    def construct(self, size_ratio:  float = 0.012):
        width = int(self.rect.width * size_ratio) if self.direction else self.rect.width
        height = self.rect.height if self.direction else int(self.rect.height * size_ratio)
        self.track = pygame.Surface((width, height)).convert_alpha()
        self.track.set_alpha(self.track_color[3])
        self.track.fill(self.track_color[0:3])

        width, height = (int(self.track.get_width() * 0.96), 1) if self.direction else (1, int(self.track.get_height() * 0.96))
        self.thumb = pygame.Surface((width, height)).convert_alpha()
        self.thumb.set_alpha(self.thumb_color[3])
        self.thumb.fill(self.thumb_color[0:3])
        return self

    def render(self, surface: pygame.Surface):
        if not self.visible: return
        match(self.direction):
            case UIScrollBar.HORIZONTAL:
                self.track.fill(self.track_color)
                surface.blit(self.track, ((self.rect.x, self.rect.y + self.rect.height - self.track.get_height())))
                thumb_pos = (self.rect.x + self.get_downscaled_scroll(self.scroll_delta, self.max_scroll_delta), self.rect.y + self.rect.height - self.thumb.get_height())
                surface.blit(self.thumb, thumb_pos)

            case UIScrollBar.VERTICAL:
                self.track.fill(self.track_color)
                surface.blit(self.track, ((self.rect.x + self.rect.width) - self.track.get_width(), self.rect.y))
                thumb_pos = (self.rect.x + self.rect.width) - self.thumb.get_width(), self.rect.y + self.get_downscaled_scroll(self.scroll_delta, self.max_scroll_delta)
                surface.blit(self.thumb, thumb_pos)
        del thumb_pos
        
    def tick(self, mouse):
        self.drag_scroll(mouse)

    def on_event(self, event: pygame.event.Event, mouse: pygame.mouse):
        match(event.type):
            case pygame.MOUSEWHEEL:
                if self.visible:
                    self.scroll_delta += (event.y * self.scroll_speed)
                    self.scroll_delta = self._keep_scroll_in_bounds(self.scroll_delta)
                    self.flag_event_processed()
                
            case pygame.MOUSEBUTTONDOWN:
                if self.is_thumb_selected(mouse):
                    self.mouse_press_pos = mouse.get_pos()
                    self.flag_event_processed()
            
            case pygame.MOUSEBUTTONUP:
                self.mouse_press_pos = -1
                self.flag_event_processed()
    
    def is_thumb_selected(self, mouse):
        match(self.direction):
            case UIScrollBar.HORIZONTAL:
                x, y = (self.rect.x + self.get_downscaled_scroll(self.scroll_delta, self.max_scroll_delta), self.rect.y + self.rect.height - self.thumb.get_height())
            case UIScrollBar.VERTICAL:
                x, y = (self.rect.x + self.rect.width) - self.thumb.get_width(), self.rect.y + self.get_downscaled_scroll(self.scroll_delta, self.max_scroll_delta)
        return pygame.Rect((x, y, *self.thumb.get_rect().size)).collidepoint(mouse.get_pos())

    def drag_scroll(self, mouse: pygame.mouse):
        if self.mouse_press_pos != -1 and self.visible:
            drag_delta = (self.mouse_press_pos[self.direction] - mouse.get_pos()[self.direction])
            drag_delta = self.get_upscaled_scroll(drag_delta, self.max_scroll_delta)
            self.scroll_delta = self._keep_scroll_in_bounds(self.scroll_delta + drag_delta)
            self.mouse_press_pos = mouse.get_pos()
        else:
            self.mouse_press_pos = -1
    
    def is_thumb_in_bounds(self, current_scroll_delta, offset_scroll_delta):
        offset = current_scroll_delta + offset_scroll_delta
        return -self.max_scroll_delta <= offset and offset <= 0
    
    def _keep_scroll_in_bounds(self, scroll_delta):
        return min(self.min_scroll_delta, max(scroll_delta, -self.max_scroll_delta))
    
    def is_in_drag_reach(self, mouse: pygame.mouse):
        r = self.track.get_rect()
        return pygame.Rect(r.x - r.width * 10, r.y, r.width * 11, r.height).collidepoint(mouse.get_pos())
    
    def set_max_scroll_y(self, max: int = 0):
        self.max_scroll_delta = max
        return self
    
    def set_max_scroll_delta(self, max: int = 0):
        self.max_scroll_delta = max
        return self
    
    def set_min_scroll_delta(self, min: int = 0):
        self.min_scroll_delta = min
        return self

    def update_thumb_size(self, container_size: int, total_size: int):
        match(self.direction):
            case UIScrollBar.HORIZONTAL:
                track_width = self.track.get_width()        
                thumb_height = self.thumb.get_height()
                thumb_width = (container_size / total_size) * track_width
                min_width = 20 #clamp size
                thumb_width = max(min_width, thumb_width)
                self.thumb = pygame.transform.scale(self.thumb, (thumb_width, thumb_height))

            case UIScrollBar.VERTICAL:
                track_height = self.track.get_height()        
                thumb_width = self.thumb.get_width()
                thumb_height = (container_size / total_size) * track_height
                min_height = 20
                thumb_height = max(min_height, thumb_height) #clamp size
                self.thumb = pygame.transform.scale(self.thumb, (thumb_width, thumb_height))
        return self
    
    def toggle_scroll(self):
        self.visible = not self.visible
        return self.visible
    
    def show_scroll(self, state: bool = False):
        self.visible = state
        return self
    
    def get_downscaled_scroll(self, scroll_d, total_scrollable_size): #downscaled
        try:
            delta = self._get_track_minus_thumb_size(self.direction) / total_scrollable_size
            return abs(scroll_d) * delta
        except: return 0

    def get_upscaled_scroll(self, scroll_d, total_scrollable_size):
        try:
            delta = total_scrollable_size / self._get_track_minus_thumb_size(self.direction)
            return scroll_d * delta
        except: return 0
    
    def _get_track_minus_thumb_size(self, direction):
        return self.track.get_rect().size[direction] - self.thumb.get_rect().size[direction]
    
    def get_scroll_delta(self):
        return self.scroll_delta
    
    def get_max_scroll_delta(self):
        return self.max_scroll_delta
    
    def is_visible(self):
        return self.visible
    
    def get_thumb_track_ratio(self):
        return self.track.get_rect().size[self.direction] / self.thumb.get_rect().size[self.direction] 
    
    @property
    def scroll(self):
        return self.scroll_delta
    
    @scroll.setter
    def scroll(self, delta):
        self.scroll_delta = self._keep_scroll_in_bounds(delta)
    
    def resize(self, old_window_size, window):
        super().resize(old_window_size, window)
        self.construct()