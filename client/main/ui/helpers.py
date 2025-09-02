import pygame, math, time

class MouseWrapper():
    CURSORS = {}
    CURSORS["default"] = pygame.cursors.Cursor(pygame.SYSTEM_CURSOR_ARROW)
    CURSORS["ibeam"] = pygame.cursors.Cursor(pygame.SYSTEM_CURSOR_IBEAM)
    CURSORS["hand"] = pygame.cursors.Cursor(pygame.SYSTEM_CURSOR_HAND)

    def __init__(self, mouse: pygame.mouse):
        self.mouse = mouse
        
        self.offset_x = 0
        self.offset_y = 0

        self._timer = time.time()
        self._cooldown_delta = 0.05

        self._current_cursor = "default"
        self._hover_block = False
    
    def tick(self): 
        if time.time() - self._timer > self._cooldown_delta and self.mouse.get_cursor().data[0] != pygame.SYSTEM_CURSOR_ARROW:
            self.reset_cursor()

    def reset_cursor(self):
        if self._hover_block: return
        self.mouse.set_cursor(MouseWrapper.CURSORS["default"])
        self._current_cursor = "default"

    def set_global_offsets(self, offset_x: int = 0, offset_y: int = 0):
        self.offset_x = offset_x
        self.offset_y = offset_y
        return self

    def get_pressed(self):
        return self.mouse.get_pressed()
    
    def get_pos(self):
        mx, my = self.mouse.get_pos()
        return (mx + self.offset_x, my + self.offset_y)
    
    def get_adjusted_pos(self, offset_x: int = 0, offset_y:int = 0):
        omx, omy = self.get_pos()
        return (omx + offset_x, omy + offset_y)
    
    def set_cursor(self, cursor_name: str = "default"):
        if self._hover_block: return
        if cursor_name in MouseWrapper.CURSORS.keys():
            self.mouse.set_cursor(MouseWrapper.CURSORS[cursor_name])
            self._timer = time.time()
            self._hover_block = True
            self._current_cursor = cursor_name
    
    def get_core_mouse(self):
        return self.mouse
    
    def get_cursor(self):
        return self._current_cursor
    
    def block_hover(self):
        self._hover_block = True
    
    def clear_hover_block(self):
        self._hover_block = False

    def is_hover_blocked(self):
        return self._hover_block
    
    def set_hover_block(self, state: bool = False):
        self._hover_block = state
        return self
    
class UIPositioner():
    def __init__(self, rect: tuple | pygame.Rect):
        
        if isinstance(rect, tuple):
            self.rect = pygame.Rect(rect)
        elif isinstance(rect, pygame.Rect):
            self.rect = rect
        else:
            raise ValueError("Invalid or non-existant rect parameter passed!")
    
    def grid_layout(self, elements: list = [], spacing: int = 0, rows: int = 1, columns: int = 1):
        if rows < 1 or columns < 1: raise ValueError("Rows and columns have to be positive, non-zero, integer!")
        num_of_elements = len(elements)
        columns = math.ceil(math.sqrt(num_of_elements / columns)) if (rows * columns) < num_of_elements else columns
        rows = math.ceil(num_of_elements / rows) if (rows * columns) < num_of_elements else rows
        total_spacingx = (columns + 1) * spacing 
        total_spacingy = (rows + 1) * spacing
        rect_width = (self.rect.width - total_spacingx) / columns
        rect_height = (self.rect.height - total_spacingy) / rows

        for i, element in enumerate(elements):
            row = math.floor(i / columns)
            col = i % columns
            element.set_rect(
                self.get_rect_tuple_from(
                    self.get_relative_rect(spacing + (rect_width + spacing) * col, spacing + (rect_height + spacing) * row, rect_width / self.rect.width, rect_height / self.rect.height)
                )
            ).construct()
    
    def get_relative_rect(self, x_offset: int = 0, y_offset: int = 0, width_offset: int = 1, height_offset: int = 1):
        r = self.rect
        return pygame.Rect(int(r.x + x_offset), int(r.y + y_offset), int(r.width * width_offset), int(r.height * height_offset))
    
    def get_rel_pos(self, pos: tuple):
        return self.rect.x + pos[0], self.rect.y + pos[1]
    
    def get_centered_rect(self, rect):
        temp_r = pygame.Rect((rect.x, rect.y, rect.width, rect.height))
        temp_r.center = self.rect.center
        return temp_r
    
    def get_rect_tuple(self):
        rect = self.rect
        return (rect.x, rect.y, rect.width, rect.height)
    
    def modify_rect(self, rect: pygame.Rect):
        r = self.rect
        rect.x = r.x
        rect.y = r.y
        rect.width = r.width
        rect.height = r.height
        return rect

    def center_rects(self, rect: pygame.Rect):
        rect.center = self.rect.center
        return rect
    
    def center_rect_by(self, rect: pygame.Rect, cx: bool = False, cy: bool = False):
        if cx: rect.centerx = self.rect.centerx
        if cy: rect.centery = self.rect.centery
        return rect
    
    @staticmethod
    def position_center_rel_to(first, second):
        second.center = first.center
        return second
    
    @staticmethod
    def center_rect_rel_to(first: pygame.Rect, second: pygame.Rect, cx: bool = False, cy: bool = False):
        if cx: second.centerx = first.centerx
        if cy: second.centery = first.centery
        return second
    
    @staticmethod
    def modify_rect_rel_to(first: pygame.Rect, second: pygame.Rect):
        second.x += first.x
        second.y += first.y
        second.width *= first.width
        second.height *= first.height
        return second
    
    @staticmethod
    def get_rect_tuple_from(rect: pygame.Rect):
        return (rect.x, rect.y, rect.width, rect.height)
    
    @staticmethod
    def get_rel_pos_to(target: pygame.Rect, pos: tuple):
        return pos[0] - target.x, pos[1] - target.y


class UIFont():
    def __init__(self, name: str = "Arial", size: int = 10, bold: bool = False, italic: bool = False):
        self.name = name
        self.size = size
        self.bold = bold
        self.italic = italic

        self.file_path = None

        self.font_object = self.get_font()
    
    @property 
    def font(self):
        return self.font_object

    def get_font(self):
        if not self.file_path:
            return pygame.font.SysFont(self.name, self.size, self.bold, self.italic)
        else:
            return pygame.font.Font()
    
    def get_font_atrr(self):
        return (self.name, self.size, self.bold, self.italic)
    
    def modify_font(self, name: str = None, size: int = None, bold: bool = None, italic: bool = None):
        if name: self.name = name
        if size: self.size = size
        if bold: self.bold = bold
        if italic: self.italic = italic
        self.font_object = self.get_font()
        return self
    
    def set_size(self, size: int):
        self.size = size
        return self
    
    def load_font_from_file(self, file_path: str = None):
        self.file_path = file_path
        return self


class UITextHandler():
    def __init__(self):
        pass

class ViewManager():
    def __init__(self):
        self.elements = []
    
    def add_element(self, e):
        self.elements.append(e)
        return e
    
    def render(self, surface):
        for e in self.elements:
            if e.is_dynamic():
                e.render(surface)
    
    def tick(self, mouse):
        for e in self.elements:
            e.tick(mouse)
    
    def on_event(self, event, mouse):
        for e in self.elements:
            e.on_event(event, mouse)
    
    def resize(self, old_window_size, window):
        pass