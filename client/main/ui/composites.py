import pygame, math, datetime, sys, weakref

from main.ui.elements import UIElement, TextInputField, UIScrollBar, UILabel
from main.ui.helpers import UIPositioner, MouseWrapper
from main.ui.containers import UIContainer


class UITextArea(UIElement):
    def __init__(self, rect: tuple, padding: int = 0, window = None):
        super().__init__(rect, window)
        self.bg = UIContainer(rect, (200, 200, 200) if padding > 0 else None).set_border_width(padding // 2) #(245, 245, 245)
        self.padding = padding
        self.pos = UIPositioner((0, 0, *self.rect.size))
        self.inner_container = UIContainer(
            self.pos.center_rects(
                self.pos.get_relative_rect(
                    self.padding, self.padding, 1 - self.padding / self.rect.width , 1 - self.padding / self.rect.height
                )
            ),
            (255, 255, 255)
        )
        self.scroll_surface = pygame.Surface(self.rect.size).convert()#_alpha()
        self.scrollbar = UIScrollBar(self.inner_container.rect)
        self.lines = []
        self.line_height = 24
        self.curr_line = -1
        
        self.add_new_line()
        self.lines[self.curr_line].set_selection(False)

        self._ctrl = False

    def render(self, surface):
        self.scroll_surface.fill((200, 200, 200))
        self.inner_container.render(self.scroll_surface)
        for i in range(*self.get_visible_lines()):
            self.lines[i].render(self.scroll_surface)
        self.scrollbar.render(self.scroll_surface)
        surface.blit(self.scroll_surface, (self.rect.x, self.rect.y))
        self.bg.render(surface)

    def tick(self, mouse: MouseWrapper):
        r = self.inner_container.rect
        mouse = MouseWrapper(mouse).set_global_offsets(-self.rect.x, -self.rect.y)
        self.scrollbar.tick(mouse)
        for i in range(*self.get_visible_lines()):
            self.lines[i].set_pos((r.x, r.y + self.line_height * i + self.scrollbar.get_scroll_delta()))
            self.lines[i].tick(mouse)
    
        self.move_overflow()
        
        if self.is_active_line_selected():
            self.add_to_render()
    
    def move_overflow(self):
        while self.is_wider_than_container():
            ctrl = self.lines[self.curr_line]._ctrl
            self.lines[self.curr_line]._ctrl = False
            tmp1 = self.lines[self.curr_line].get_text(False)
            while self.is_wider_than_container():
                self.lines[self.curr_line].remove_last()
            tmp2 = self.lines[self.curr_line].get_text(False)
            self.add_new_line()
            self.lines[self.curr_line]._ctrl = ctrl
            self.lines[self.curr_line].set_text(tmp1[len(tmp2):])
    
    def move_overflow2(self):
        if not self.is_wider_than_container(): return
        r = self.inner_container.rect
        lwidth = r.width - self.scrollbar.track.get_width()
        dummy_line = TextInputField(
            (0, 0, lwidth, self.line_height), color = (255, 255, 255), active_color = (250, 250, 250)
            ).set_font(size = self.line_height
            ).can_overflow(True
            ).set_cursor_font_size(self.line_height)
        tmp = self.lines[self.curr_line].get_text(False)
        
    def on_event(self, event, mouse: MouseWrapper):  
        offset_mouse = MouseWrapper(mouse).set_global_offsets(-self.rect.x, -self.rect.y)
        offset_mouse.set_hover_block(mouse.is_hover_blocked())
        last_txt_length = self.lines[self.curr_line].get_text_length()
        for line in self.lines: line.on_event(event, offset_mouse)
        
        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                self.scrollbar.on_event(event, offset_mouse)
                for i, line in enumerate(self.lines):
                    if line.is_selected():
                        if self.curr_line != -1 and self.curr_line != i:
                            self.lines[self.curr_line].set_selection(False)
                        self.curr_line = i
                        return
                self.curr_line = -1

            case pygame.MOUSEBUTTONUP:
                self.scrollbar.on_event(event, offset_mouse)

            case pygame.MOUSEWHEEL:
                if self.is_hovered(offset_mouse.get_adjusted_pos(self.rect.x, self.rect.y)):
                    self.scrollbar.on_event(event, offset_mouse)

            case pygame.KEYDOWN:
                if event.key == pygame.K_RETURN and self.is_active_line_selected():
                    self.add_new_line()

                if self.curr_line == -1: return
                match(event.key):
                    case pygame.K_BACKSPACE:
                        if last_txt_length == 0 and self.curr_line > 0:
                            self.remove_line()
                            #self.lines[self.curr_line].on_event(event, offset_mouse)
                    
                    case pygame.K_UP: 
                        self.switch_lines(-1)
                    case pygame.K_DOWN: 
                        self.switch_lines(1)
        
        mouse.set_hover_block(offset_mouse.is_hover_blocked())

    def switch_lines(self, direction: int = 0): #-1 up, 1 down
        s = self.curr_line
        j = max(0, min(s + direction, len(self.lines)-1))
        if j != s:
            self.lines[j].set_selection(True)
            self.curr_line = j
            self.move_viewport(self.curr_line)
            try: self.lines[s].set_selection(False) 
            except: return

    def get_visible_lines(self):
        scroll = -self.scrollbar.get_scroll_delta()
        start = math.floor(scroll / self.line_height) - 1
        line_num = math.ceil(self.inner_container.rect.height / self.line_height)
        end = min(start + line_num, len(self.lines)-1)
        return end, start, -1
    
    def move_viewport(self, curr_index: int):
        start, end = self.get_visible_lines()[:2][::-1]
        if curr_index <= start + 1:
            self.scrollbar.scroll_delta += int(self.line_height * 1.5)
            self.scrollbar.scroll_delta = min(0, self.scrollbar.scroll_delta)
            self._resposition()
        elif curr_index > end:
            self.scrollbar.scroll_delta -= int(self.line_height * 1.5)
            self.scrollbar.scroll_delta = max(-self.scrollbar.max_scroll_delta - self.line_height, self.scrollbar.scroll_delta)
            self._resposition()
    
    def is_wider_than_container(self):
        return  self.lines[self.curr_line].is_text_overflow() if self.curr_line != -1 else False

    def is_vertical_overflow(self):
        return len(self.lines) * self.line_height > self.inner_container.rect.height
    
    def add_new_line(self): 
        if self.curr_line != -1:
            self.lines[self.curr_line].set_selection(False)
        r = self.inner_container.rect
        vertical_point = self.curr_line * self.line_height
        lwidth = r.width - self.scrollbar.track.get_width()
        self.lines.insert(
            self.curr_line + 1, 
            TextInputField((r.x, r.y + vertical_point, lwidth, self.line_height), color = (255, 255, 255), active_color = (250, 250, 250))
                .set_font(size = self.line_height)
                .can_overflow(True)
                .set_cursor_font_size(self.line_height)
        )
        self.switch_lines(1)
        self._resposition()
        self._update_scroll_bar()

    def remove_line(self):
        if len(self.lines) > 1:
            del self.lines[self.curr_line]
            self.switch_lines(-1)
            self._resposition()
            self._update_scroll_bar()
            #del tmp
    
    def _resposition(self):
        r = self.inner_container.rect
        for i, line in enumerate(self.lines):
            line.set_pos((r.x, r.y + self.line_height * i + self.scrollbar.get_scroll_delta()))
    
    def _update_scroll_bar(self):
        self.scrollbar.show_scroll(self.is_vertical_overflow())
        self.scrollbar.update_thumb_size(self.inner_container.rect.height, len(self.lines) * self.line_height)
        self.scrollbar.set_max_scroll_y(len(self.lines) * self.line_height - self.inner_container.rect.height)
    
    def is_active_line_selected(self):
        return self.lines[self.curr_line].is_selected() if self.curr_line != -1 else False
    
    def get_text(self, clear: bool = True):
        text = ""
        for line in self.lines:
            text += line.get_text(clear) + "<n>"
        return text
    
    def load_text(self, text: str):
        self.clear_text()
        lines = text.split("<n>")
        for i, line in enumerate(lines[:-1]):
            self.lines[i].add_text(line)
            self.add_new_line()
        self.remove_line()
        return self
    
    def clear_text(self):
        if len(self.lines) > 0:
            self.lines[0].clear_text()
            self.lines = self.lines[0:1]
            self.scrollbar.scroll_delta = 0
            self.curr_line = 0
            self._resposition()
            self._update_scroll_bar()
        return self
    
    def set_first_line_text(self, text: str):
        if not text or len(self.lines) != 1: return
        self.lines[0].placeholder_text = text
        return self

    def resize(self, old_window_size, window): pass


class UIOptionList(UIElement):
    HOVER_OVERLAY = None
    class Row(UIElement):
        __slots__ = ('table', 'index', 'entries', 'positioner', 'background_color', 'text_color', 'hovered')
        def __init__(self, rect, index, entries, table, background_color, txt_color):
            super().__init__(rect)
            self.index = index
            self.entries = entries

            self.positioner = UIPositioner(rect)
            self.background_color = background_color
            self.text_color = txt_color
            self.hovered = False

        def render(self, surface: pygame.Surface): 
            pygame.draw.rect(surface, self.background_color, self.rect)
            self._render_text(surface)
            self._highlight(surface)
            self._render_border(surface)
                        
        def tick(self, mouse: MouseWrapper):
            self.hovered = self.is_hovered(mouse.get_pos()) and not mouse.is_hover_blocked()
        
        def _render_text(self, surface: pygame.Surface):
            txt = self.font.render(self.entries, True, self.text_color)
            surface.blit(txt, (self.rect.x + self.rect.width // 2 - txt.get_width() // 2, self.rect.y + self.rect.height // 2 - txt.get_height() // 2)) 
            del txt
        
        def _render_border(self, surface):
            if self.border_width > 0:
                pygame.draw.rect(
                    surface, 
                    (220, 220, 220), 
                    (self.rect.x, self.rect.y, self.rect.width, self.rect.height), 
                    self.border_width, self.border_radius, *self.border
                )

        def _highlight(self, surface: pygame.Surface):
            if self.hovered:
                tmp = pygame.transform.scale(UIOptionList.HOVER_OVERLAY, self.rect.size)
                surface.blit(tmp, (self.rect.x, self.rect.y))
                del tmp
        
        def set_entry_data(self, data):
            self.entries = data
            return self

        def set_background_color(self, color: tuple):
            self.background_color = color
            return self

        def set_text_color(self, color: tuple):
            self.text_color = color
            return self
        
        def set_colors(self, bg_color: tuple, txt_color: tuple):
            return self.set_background_color(bg_color).set_text_color(txt_color)

        def on_event(self, event, mouse): pass
        def resize(self, old_window_size, window): pass


    def __init__(self, rect: tuple, padding: int = 0, background_color: tuple = (250, 250, 250), window = None):
        super().__init__(rect, window)
        self.background_color = background_color
        self.padding = padding

        self.row_height = 30
        self._row_font_size = int(self.row_height * 0.75)
        self.curr_row = -1

        self.rows = []
        self._row_entries: list[list] = []
        self._row_metadata: list = []

        self.set_row_colors(((94, 181, 250), (240, 240, 240))) #((47, 141, 255), (240, 240, 240))
        self.set_text_colors(((255, 255, 255), (0, 0, 0)))
        self._hover_color = (0, 32, 32, 96)

        if not UIOptionList.HOVER_OVERLAY:
            UIOptionList.HOVER_OVERLAY = pygame.Surface((1, 1)).convert_alpha()
            UIOptionList.HOVER_OVERLAY.fill(self._hover_color)
        self.hover_overlay = UIOptionList.HOVER_OVERLAY
        #self.construct()
    
    def construct(self):        
        #self.bg = UIContainer(self.rect, self.background_color) #(245, 245, 245)
        self.pos = UIPositioner((0, 0, *self.rect.size))
        self.inner_container = UIContainer(
            self.pos.center_rects(
                self.pos.get_relative_rect(
                    self.padding, self.padding, 1, 1)
            ),
            self.background_color
        )
        self.scroll_surface = pygame.Surface(self.rect.size).convert()
        self.scrollbar = UIScrollBar(self.inner_container.rect)
        
        self._generate_row_holders()
        self.locked = False

        return self
    
    def render(self, surface: pygame.Surface):
        #self.bg.render(surface)
        self.scroll_surface.fill(self.background_color)
        self.inner_container.render(self.scroll_surface)
        if len(self._row_entries) > 0 and not self.locked:
            for i in range(*self.get_visible_rows()):
                self.rows[i].render(self.scroll_surface)
            self.scrollbar.render(self.scroll_surface)
        surface.blit(self.scroll_surface, (self.rect.x, self.rect.y))
    
    def tick(self, mouse: MouseWrapper):
        if self.locked: return
        mouse2 = MouseWrapper(mouse).set_global_offsets(-self.rect.x, -self.rect.y) #adjusting mouse to UIOptionList relative coords since the rows are blitted onto a container surface so the coords start from its (0, 0) instead of screens
        mouse2.set_hover_block(mouse.is_hover_blocked())
        self.scrollbar.tick(mouse2)
        r = self.inner_container.rect
        row_index_range = self.get_visible_rows()
        hovered = self.is_hovered(mouse.get_pos())
        for i in range(*row_index_range):
            self.rows[i].tick(mouse2)
            start = row_index_range[0]
            self.rows[i].set_pos((r.x, r.y + self.row_height * (i - start) - (-self.scrollbar.get_scroll_delta() % (self.row_height))))
            if hovered and self.rows[i].is_hovered(mouse2.get_pos()) and not mouse2.is_hover_blocked():
                mouse.set_cursor("hand")
        del mouse2
        self.map_data()
        
    def on_event(self, event, mouse): 
        hlock = mouse.is_hover_blocked() 
        mouse = MouseWrapper(mouse).set_global_offsets(-self.rect.x, -self.rect.y)
        mouse.set_hover_block(hlock)
        
        match(event.type):
            case pygame.MOUSEBUTTONUP:
                self.scrollbar.on_event(event, mouse)
            
            case pygame.KEYDOWN:
                match(event.key):
                    case pygame.K_UP:
                        self.scrollbar.scroll_delta = max(self.scrollbar.scroll_delta - self.row_height, -self.scrollbar.get_max_scroll_delta())
                        self.flag_event_processed()
                    
                    case pygame.K_DOWN:
                        self.scrollbar.scroll_delta = min(self.scrollbar.scroll_delta + self.row_height, 0)
                        self.flag_event_processed()
            case _:
                if self.is_hovered(mouse.get_adjusted_pos(self.rect.x, self.rect.y)):
                    self.scrollbar.on_event(event, mouse)
                    if self.scrollbar.has_processed_event():
                        self.flag_event_processed()
                
                for i in range(*self.get_visible_rows()):
                    self.rows[i].on_event(event, mouse)
    
    def _generate_row_holders(self):
        r = self.inner_container.rect
        row_count = math.ceil(self.inner_container.rect.height / self.row_height) + 2
        lwidth = r.width - self.scrollbar.track.get_width() + 1
        
        for index in range(row_count):
            background_color = self.row_colors[index % 2]  #(47, 141, 255) if index % 2 == 0 else (240, 240, 240)
            txt_color = self.text_colors[index % 2]#(255, 255, 255) if index % 2 == 0 else (0, 0, 0)
            vertical_point = index * self.row_height
            self.rows.insert(
                index,
                self.Row(
                    (r.x, r.y + vertical_point, lwidth, self.row_height),
                    index, "", self, background_color, txt_color
                ).set_font(size = self._row_font_size)
            )
    
    def add_row(self, row: list[str]):
        self._row_entries.append(row)
        self._update_scroll_bar()
        
    def add_rows(self, rows: list):
        for row in rows:
            self.add_row(row)
        self.map_data()
    
    def add_row_metadata(self, data):
        self._row_metadata.append(data)

    def get_row_metadata(self, index: int):
        return self._row_metadata[index] if len(self._row_metadata) > 0 and index >= 0 and index < len(self._row_metadata) else None
    
    def map_data(self):
        self._map_row_entries(self.get_visible_entry_index_range())
        return self

    def remove_row(self, row_num: int):
        if len(self.rows) > 1 and row_num > 0:
            self.rows.pop(row_num)
            self._update_scroll_bar()
            return True
        return False
    
    def is_vertical_overflow(self):
        return len(self._row_entries) * self.row_height > self.inner_container.rect.height

    def _map_row_entries(self, index_range: tuple):
        if len(self._row_entries) == 0: 
            return
        elif len(self._row_entries) < len(self.rows):
            row_i, max_i = self.get_visible_rows()
            for i in range(*index_range):
                self.rows[row_i].set_entry_data(self._row_entries[i]).set_colors(self.row_colors[i % 2], self.text_colors[i % 2])
                self.rows[row_i].index = i
                row_i = (row_i + 1) % max_i
        else:
            for row_i, i in enumerate(list(range(*index_range))):
                self.rows[row_i].set_entry_data(self._row_entries[i]).set_colors(self.row_colors[i % 2], self.text_colors[i % 2])
                self.rows[row_i].index = i
    
    def _resposition(self):
        r = self.inner_container.rect
        for i, row in enumerate(self.rows):
            row.set_pos((r.x, r.y + self.row_height * i + self.scrollbar.get_scroll_delta()))
    
    def _update_scroll_bar(self):
        self.scrollbar.show_scroll(self.is_vertical_overflow())
        self.scrollbar.update_thumb_size(self.inner_container.rect.height, self.get_total_row_height())
        self.scrollbar.set_max_scroll_y(self.get_total_row_height() - self.rect.height)
    
    def set_row_colors(self, colors: tuple = ((94, 181, 250), (240, 240, 240))):
        self.row_colors = colors
        return self
    
    def set_text_colors(self, colors: tuple = ()):
        self.text_colors = colors
        return self
    
    def set_row_borders(self, top_left=-1, top_right=-1, bottom_left=-1, bottom_right=-1):
        for row in self.rows:
            row: UIOptionList.Row
            row.set_borders(top_left, top_right, bottom_left, bottom_right)
        return self
    
    def set_row_border_width(self, width: int = 0):
        for row in self.rows:
            row: UIOptionList.Row
            row.set_border_width(width)
        return self

    def set_row_height(self, height: int = 30):
        self.row_height = height
        self.set_row_font_size(int(height * 0.75))
        return self
    
    def set_row_font_size(self, font_size: int = 20):
        self._row_font_size = font_size
        return self
    
    def get_visible_entry_index_range(self):
        scroll = -self.scrollbar.get_scroll_delta()
        start = math.floor(scroll / self.row_height)
        row_num = len(self.rows) - 1
        total_rows = len(self._row_entries)
        if (total_rows > row_num) and (start + row_num > total_rows): 
            start = total_rows - row_num
        start = max(0, start)
        end = min(start + row_num, len(self._row_entries))
        return start, end
    
    def get_visible_rows(self):
        scroll = -self.scrollbar.get_scroll_delta()
        start = math.floor(scroll / self.row_height)
        row_num = len(self.rows) - 1
        end = min(start + row_num, len(self._row_entries))
        diff = abs(start - end)
        start = row_num - diff
        return start, row_num
    
    def get_clicked_row(self, mouse: MouseWrapper) -> tuple[int, list[str]]:
        if not self.is_clicked(mouse): return None
        self.flag_event_processed()
        mouse = MouseWrapper(mouse).set_global_offsets(-self.rect.x, -self.rect.y)
        for i in range(*self.get_visible_rows()):
            if self.rows[i].is_clicked(mouse):
                return (self.rows[i].index, self.rows[i].entries)
        return None
    
    def get_entry(self, index: int):
        if index >= 0 and index < len(self._row_entries):
            return self._row_entries[index]
        return None
    
    def clear_rows(self):
        self._row_entries.clear()
        self._row_entries = []
        self._row_metadata = []
        self.scrollbar.scroll_delta = 0
        self.set_lock()
        return self

    def get_total_row_height(self):
        return len(self._row_entries) * self.row_height
    
    def get_entry_num(self) -> int:
        return len(self._row_entries)
    
    def get_row_height(self):
        return self.row_height
    
    def toggle_lock(self):
        self.locked = not self.locked
        return self
    
    def set_lock(self, state: bool = True):
        self.locked = state
        return self
            
    def resize(self, old_window_size, window): pass


class UIOptionTable(UIOptionList):
    class Row(UIOptionList.Row):
        def __init__(self, rect, index, entires, table, background_color, txt_color):
            super().__init__(rect, index, entires, table, background_color, txt_color)
            self.table = weakref.ref(table)
        
        def _render_text(self, surface: pygame.Surface):
            for i, entry in enumerate(self.entries):
                txt = self.font.render(entry, True, self.text_color)
                surface.blit(txt, (self.rect.x + self.table().column_width * i, self.rect.y + self.rect.height // 2 - txt.get_height() // 2)) 
                del txt

    def __init__(self, rect, padding = 0, background_color = (250, 250, 250)):
        super().__init__(rect, padding, background_color)
        self.columns = None
        self.column_width = 0
        self.construct()
    
    def construct(self):
        self.rect.y += self.row_height
        super().construct()
        self.locked = True
        return self
    
    def render(self, surface):
        self.columns.render(surface)
        super().render(surface)
    
    def add_columns(self, column_names: list[str]):
        if not self.columns:
            self.columns = self.Row(
                (self.rect.x, self.rect.y - self.row_height, self.rect.width, self.row_height), 
                -1, 
                column_names,
                self,
                background_color = (180, 180, 180),
                txt_color = (0, 0, 0)
            ).set_font(size = int(self.row_height * 0.75))
        else:
            self.columns.entries.extend(column_names)
        scrollbar_w = self.scrollbar.track.get_width()
        self.column_width = (self.rect.width - scrollbar_w) / len(self.columns.entries)
    
    def get_column_index_by_name(self, column_name: str):
        for i, column in enumerate(self.columns.entries):
            if column == column_name:
                return i
        return None
    
    def get_column_name_by_index(self, index: int) -> str:
        for i, column in enumerate(self.columns.entries):
            if index == i:
                return column
        return ""

    def add_row(self, entries: list[str]):
        if not self.columns: raise Exception("You need a header row to define the columns first!")
        super().add_row(entries)
        
    def add_rows(self, rows):
        if not self.columns: raise Exception("You need a header row to define the columns first!")
        super().add_rows(rows)
    
    def _update_scroll_bar(self):
        super()._update_scroll_bar()
        self.scrollbar.set_max_scroll_y(self.get_total_row_height() - self.row_height)
    
    def get_column_count(self):
        return len(self.columns.entries)

class UIFilterableTable(UIOptionTable):
    def __init__(self, rect, padding=0, background_color=(250, 250, 250)):
        super().__init__(rect, padding, background_color)
        self._unfiltered_rows = []
        self._search_params = None
    
    def add_columns(self, column_names: list[str]):
        super().add_columns(column_names)
        self._search_params = ['' for i in range(self.get_column_count())]
    
    def add_row(self, row: list[str]):
        super().add_row(row)
        self._unfiltered_rows.append(row)
    
    def add_rows(self, rows):
        super().add_rows(rows)
        self.filter_rows()
    
    def _all_search_params_empty(self, search_params: list):
        return len(search_params) == search_params.count('')
    
    def _count_non_empty(self, search_params: list):
        return max(len(search_params) - search_params.count(''), 0)

    def filter_rows(self, search_params: list = []):
        if search_params and len(search_params) != self.get_column_count():
            raise ValueError("Number of search parameters has to equal number of columns.")
        if search_params: self._search_params = search_params
        if not self._search_params: return self
        
        self.locked = True
        if self._all_search_params_empty(self._search_params):
            self._row_entries = self._unfiltered_rows.copy()
        else:
            self._row_entries = []
            param_num = self._count_non_empty(self._search_params)
            for row in self._unfiltered_rows:
                match_counter = 0
                for i, entry in enumerate(row):
                    if self._search_params[i].lower() and self._search_params[i].lower() in entry.lower():
                        match_counter += 1
                if match_counter == param_num:
                    self._row_entries.append(row)
        if self.get_total_row_height() > 0:
            self.scrollbar.scroll_delta = 0
            self._update_scroll_bar()
            self.locked = False
        return self

    def clear_rows(self):
        self._unfiltered_rows.clear()
        self._unfiltered_rows = []
        super().clear_rows()
        return self


class UIDropdownMenu(UIOptionList):
    ROWS = []
    
    def __init__(self, rect: tuple = (0, 0, 0, 0), background_color: tuple = (255, 255, 255), button_color: tuple = (250, 250, 250), text_color = (0, 0, 0), button_names: list[str] = [], window = None):
        super().__init__(rect, window = window)
        self.rows = UIDropdownMenu.ROWS
        self._button_names = button_names

        self.background_color = background_color
        self.button_color = button_color
        self.text_color = text_color

        self.max_menu_height = 200
        self.row_height = 40

        self.rect.height = min(self.row_height * len(self._button_names), self.max_menu_height) if self._button_names else 0

        super(
        ).set_row_colors((self.button_color, self.button_color)
        ).set_text_colors((self.text_color, self.text_color)
        ).set_row_font_size(20
        ).set_row_border_width(1)

    def construct(self):
        if len(self._button_names) == 0: return self  
        super().construct()
        self.add_rows(self._button_names)
        self.set_lock(False)        
        return self

    def tick(self, mouse):
        super().tick(mouse)
        self.add_to_delay()
    
    #So rows adjust to individual dropdown calling objects since all of them share the same set of ROW objects
    #Prilagođavanje za svaki poziv dropdown-a jer svi dropdowni dijele zajednički skup Redova (Rows), pa se moraju prilagođavati dimenzijama dropdown-a koji mogu biti raličitih dimenzija
    def adjust_rows(self):
        if self.hover_overlay.get_rect().size != self.rect.size:
            r = self.inner_container.rect
            lwidth = r.width - self.scrollbar.track.get_width() + 1
            for row in self.rows:
                row: UIOptionList.Row
                row.set_size((lwidth, self.row_height)).set_font(size = self._row_font_size)
        return self
    
    def on_event(self, event, mouse):
        if self.is_hovered(mouse.get_pos()):
            super().on_event(event, mouse)
    
    def _generate_row_holders(self):
        r = self.inner_container.rect
        height = min(self.row_height * len(self._button_names), self.max_menu_height) if len(self._button_names) > 0 else 0
        row_count = math.ceil(height / self.row_height) + 2
        if row_count > len(self.rows):
            lwidth = r.width - self.scrollbar.track.get_width() + 1
            max_rows = row_count - len(self.rows)
            for index in range(max_rows):
                background_color = self.row_colors[index % 2]
                txt_color = self.text_colors[index % 2] 
                vertical_point = index * self.row_height
                self.rows.append(
                    self.Row(
                        (r.x, r.y + vertical_point, lwidth, self.row_height),
                        index, "", None, background_color, txt_color
                    ).set_font(size = self._row_font_size)
                )
        #size_bytes = asizeof.asizeof(self.rows)
        #print(f"Rows size: {size_bytes / 1024:.2f} KB", id(self.rows), len(self.rows), id(self))
    
    def load_buttons(self, button_names: list[str] = []):
        if self._button_names:
            self._button_names.extend(button_names)
        else:
            self._button_names.append(button_names)
        self.rect.height = min(self.row_height * len(self._button_names), self.max_menu_height) if len(self._button_names) > 0 else 0
        return self
    
    def get_clicked_button(self, mouse):
        clicked = self.get_clicked_row(mouse)
        if self.has_processed_event():
            self.flag_event_processed()
        if clicked:
            return clicked[1]
        return None
    
    def add_to_delay(self):
        if self.window:
            r = self.rect
            size_offset = 1
            offset_rect = (r.x - size_offset, r.y - size_offset, r.width + size_offset, r.height + size_offset)
            self.window.add_delay_render((offset_rect, self.render))

class DropdownField(UIElement):
    LAST_SELECTED = []

    def __init__(self, rect = (0, 0, 1, 1), placeholder: str = "", color = (255, 255, 255), border_color = (128, 128, 128), active_color = (255, 255, 255), text_color: tuple = (0, 0, 0), options: list[str] = [], window = None):
        super().__init__(rect)
        self.window = window
        self._options = options
        self.color = color
        self.border_color = border_color
        self.active_color = active_color
        self.text_color = text_color
        
        self.text =  ""
        self.placeholder = placeholder
        self.text_alignment = "left"
        
        self.selected = False
        self.arrow = None
        
        self.row_height = 40
        self.max_menu_height = 200
    
    def construct(self):
        self.dropdown = UIDropdownMenu(
            (self.rect.x, self.rect.bottom, *self.rect.size), 
            background_color = self.active_color, 
            button_names = self._options, 
            window = self.window
        ).construct()
        self.set_font(size = self.rect.height // 2)
        self.arrow = self.font.render("v", True, (64, 64, 64))
        del self._options
        self._options = None
        return self
    
    def render(self, surface: pygame.Surface): 
        self._render_background(surface)
        self._render_inactive_border(surface)
        self._render_text(surface)
        self._render_placeholder_text(surface)
        self._render_drop_arrow(surface)
    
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
                self.border_color, 
                (self.rect.x - self.border_width, self.rect.y - self.border_width, self.rect.width + self.border_width, self.rect.height + self.border_width), 
                self.border_width, self.border_radius, *self.border
            )

    def _render_text(self, surface):
        txt = self.font.render(self.text, True, self.text_color)
        surface.blit(txt, self.position_text(txt, self.text_alignment))
        del txt
    
    def _render_placeholder_text(self, surface):
        if not self.selected and len(self.text) == 0: 
            txt = self.font.render(self.placeholder, True, self.border_color)
            surface.blit(txt, self.position_text(txt, "left"))
            del txt
    
    def _render_drop_arrow(self, surface):
        if not self.selected:
            surface.blit(self.arrow, self.position_text(self.arrow, "right"))
    
    def tick(self, mouse):
        self.selected = self.is_selected()
        if self.is_selected():
            self.dropdown.tick(mouse)
        elif self.is_hovered(mouse.get_pos()):
            mouse.set_cursor("ibeam")
    
    def on_event(self, event, mouse):
        if self.is_selected():
            self.dropdown.on_event(event, mouse)
            if self.dropdown.has_processed_event():
                self.flag_event_processed()

        match(event.type):
            case pygame.MOUSEBUTTONDOWN:
                if not mouse.get_pressed()[0]: return
                if self.is_selected() and self.dropdown.is_clicked(mouse):
                    option = self.dropdown.get_clicked_button(mouse)
                    if option and option != self.text: 
                        self.text = option
                        self.close()
                    
                    if self.dropdown.has_processed_event():
                        self.flag_event_processed()
                    
                if self.is_selected() and self.is_clicked(mouse):
                        self.text = ""
                        self.close()
                else:
                    self.selected = self.is_clicked(mouse)
                    if self.selected:
                        self.dropdown.adjust_rows()
                        self.open()
                    else:
                        self.close()
            
            case pygame.MOUSEWHEEL: 
                pass
    
    def is_selected(self) -> bool:
        return DropdownField.LAST_SELECTED[0] == self if DropdownField.LAST_SELECTED else False

    def open(self):
        if DropdownField.LAST_SELECTED:
            DropdownField.LAST_SELECTED.pop()
        DropdownField.LAST_SELECTED.append(self)
        return self

    def close(self):
        if DropdownField.LAST_SELECTED and self in self.LAST_SELECTED:
            DropdownField.LAST_SELECTED.remove(self)

    def get_text(self, clear: bool = True) -> str: 
        tmp = self.text
        if clear: self.clear_text()
        return tmp

    def clear_text(self): 
        self.text = ""
        return self
    
    def set_selection(self, state: bool = False): 
        self.selected = state
        return self
    
    def get_placeholder(self):
        return self.placeholder



class DateSelectionField(UIElement):
    YEARS = [sys.intern(str(year)) for year in range(1900, datetime.datetime.now().year + 76)]
    MONTHS = [sys.intern(str(month)) for month in range(1, 13)]
    DAYS = [sys.intern(str(day)) for day in range(1, 32)]
    
    def __init__(self, rect: tuple = (0, 0, 0, 0), placeholder = "", year_range: tuple = None, window = None):
        super().__init__(rect, window)
        self.placeholder = placeholder
        self.year_range = year_range
        self._reversed = True
        self.border_color = (128, 128, 128)
    
    def construct(self):
        self.main_container = UIContainer(self.rect)
        self.date_container = UIContainer(self.rect)
        self.positiner = UIPositioner(self.rect)
        self.padding = 5

        if not self.year_range:
            current_year = datetime.datetime.now().year
            self.year_range = (current_year, current_year + 21)
            self._reversed = False
        
        s, e = self.get_year_index_range(self.year_range)
        self._year = DropdownField(window = self.window, options = DateSelectionField.YEARS[e:s:-1] if self._reversed else self.YEARS[s:e], placeholder = "Godina")
        self._month = DropdownField(window = self.window, options = DateSelectionField.MONTHS, placeholder = "Mjesec")
        self._day = DropdownField(window = self.window, options = DateSelectionField.DAYS, placeholder = "Dan")

        r = self.rect.copy()
        if self.placeholder:
            self.label = UILabel(
                (self.rect.x + self.border_radius, self.rect.y - self.rect.height // 4, self.rect.width // 2, self.rect.height // 2), 
                label_text = self.placeholder,
                background_color = (240, 240, 240)
            )
            self.label.set_text_pos("left").set_font(size = self.label.rect.height).construct()
            self.label.text_color = self.border_color
            self.label.margin_offset = 0
            self.label.rect.width = self.label.font.size(self.label.text)[0]
            self.main_container.add_element(self.label)
            r.height -= self.label.rect.height // 2
            r.y += self.label.rect.height // 2
        
        self.date_container.add_element(self._day)
        self.date_container.add_element(self._month)
        self.date_container.add_element(self._year)
        self.main_container.add_element(self.date_container)
        
        UIPositioner(r).grid_layout(self.get_date_parts(), 0, rows = 1, columns = len(self.get_date_parts()))
        for part in self.get_date_parts():
            part: UIDropdownMenu
            part.set_border_radius(self.border_radius).set_border_width(self.border_width)
            part.set_font(size = int(part.rect.height * 0.74) if self.placeholder else part.rect.height // 2)
        
        return self
    
    def get_year_index_range(self, year_range: tuple = ()):
        year_range = tuple([str(y) for y in year_range])
        start_index = self.YEARS.index(max(year_range[0], min(self.YEARS)))
        end_index = self.YEARS.index(min(year_range[1], max(self.YEARS)))
        return start_index, end_index

    def render(self, surface):
        self._render_border(surface)
        self.main_container.render(surface)

    def tick(self, mouse):
        self.main_container.tick(mouse)
    
    def on_event(self, event, mouse):
        self.main_container.on_event(event, mouse)
        if self.main_container.has_processed_event():
            self.flag_event_processed()

    def _render_border(self, surface):
        if self.border_width > 0:
            pygame.draw.rect(
                surface, 
                self.border_color, 
                (self.rect.x - self.border_width, self.rect.y - self.border_width, self.rect.width + self.border_width, self.rect.height + self.border_width), 
                self.border_width, self.border_radius, *self.border
            )

    def get_date_parts(self):
        return self.date_container.get_elements()
    
    def get_text(self, clear: bool = True):
        tmp = ""
        c = 0
        for i, date_part in enumerate(reversed(self.get_date_parts())):
            dp = date_part.get_text(False)
            if dp != '' and i == c:
                if len(dp) == 1: tmp += "0"
                tmp += dp + "-"
                c += 1
        return tmp.removesuffix("-") if tmp == "" or c > 0 else self.get_date(clear).strftime("%Y-%m-%d")
    
    def clear_text(self):
        for date_part in self.date_container.get_elements():
            date_part.clear_text()

    def get_date(self, clear: bool = True) -> datetime:
        return datetime.datetime(*self.get_date_tuple(clear))
    
    def get_date_tuple(self, clear: bool = True) -> tuple[int, int, int]:
        year = int(self._year.get_text(clear))
        month = int(self._month.get_text(clear))
        day = int(self._day.get_text(clear))
        return (year, month, day)
    
    def get_placeholder(self):
        return self.placeholder

class TimeSelectionField(UIElement):
    HOURS = [sys.intern(str(hour)) for hour in range(0, 24)]
    MINUTES = [sys.intern(str(minute)) for minute in range(0, 60)]

    def __init__(self, rect: tuple = (0, 0, 0, 0), placeholder = "Vrijeme", window = None):
        super().__init__(rect, window)
        self.placeholder = placeholder
        self.border_color = (128, 128, 128)
    
    def construct(self):
        self.main_container = UIContainer(self.rect)
        self.positiner = UIPositioner(self.rect)
        self.padding = 0

        self._hours = DropdownField(window = self.window, options = TimeSelectionField.HOURS, placeholder = "Sat")
        self._minutes = DropdownField(window = self.window, options = TimeSelectionField.MINUTES, placeholder = "Minuta")

        self.main_container.add_element(self._hours)
        self.main_container.add_element(self._minutes)

        for part in self.get_time_parts():
            part: UIDropdownMenu
            part.set_border_radius(self.border_radius).set_border_width(self.border_width)

        self.positiner.grid_layout(self.get_time_parts(), self.padding, rows = 1, columns = len(self.get_time_parts()))
        
        return self

    def render(self, surface):
        self.main_container.render(surface)
        self._render_border(surface)

    def tick(self, mouse):
        self.main_container.tick(mouse)
    
    def on_event(self, event, mouse):
        self.main_container.on_event(event, mouse)
        if self.main_container.has_processed_event():
            self.flag_event_processed()

    def _render_border(self, surface):
        if self.border_width > 0:
            pygame.draw.rect(
                surface, 
                self.border_color, 
                (self.rect.x - self.border_width, self.rect.y - self.border_width, self.rect.width + self.border_width, self.rect.height + self.border_width), 
                self.border_width, self.border_radius, *self.border
            )

    def get_time_parts(self):
        return self.main_container.get_elements()
    
    def get_text(self, clear: bool = True):
        tmp = ""
        c = 0
        for i, time_part in enumerate(self.get_time_parts()):
            tp = time_part.get_text(False)
            if tp != '' and i == c:
                if len(tp) == 1: tmp += "0"
                tmp += tp + ":"
                c += 1
        return tmp.removesuffix(":") if tmp == "" or c > 0 else self.get_time(clear).strftime("%H:%M")
    
    def clear_text(self):
        for time_part in self.get_time_parts():
            time_part.clear_text()

    def get_time(self, clear: bool = True) -> datetime:
        return datetime.datetime(0, 0, 0, *self.get_time_tuple(clear))
    
    def get_time_tuple(self, clear: bool = True) -> tuple[int, int, int]:
        hours = int(self._hours.get_text(clear))
        minutes = int(self._minutes.get_text(clear))
        return (hours, minutes)
    
    def get_placeholder(self):
        return self.placeholder