import pygame, multiprocessing, math, sys
from main.ui.containers import UIZoomableContainer
from main.ui.elements import UIElement
from main.ui.helpers import UIPositioner

class DiagnosisView(UIElement):
    def __init__(self, rect):
        super().__init__(rect)
        self.bg_color = (255, 255, 255)
        self.positioner = UIPositioner(rect)
        self.scroll_container = UIZoomableContainer(rect, (255, 255, 255))
        self.scroll_container.set_scroll_size_ratio(0.016, 0.016)
        self._margins = 14
        self._spacing = 10
        
        self.generate_diagnosis_template()
        self.set_font(size = 18)

    def render(self, surface):
        self.scroll_container.render(surface)

    def tick(self, mouse):
        self.scroll_container.tick(mouse)

    def on_event(self, event, mouse):
        self.scroll_container.on_event(event, mouse)
    
    def generate_diagnosis_template(self):
        self.header = pygame.Surface(self.positioner.get_relative_rect(0, 0, 1, 0.48).size).convert_alpha()
        self.footer = pygame.Surface(self.positioner.get_relative_rect(0, 0, 1, 0.14).size).convert_alpha()
        self.body = pygame.Surface((0, 0))
    
    def load_diagnosis(self, metadata: dict, diagnosis: str):
        if not metadata or not diagnosis: raise ValueError("Must pass patient data and diagnosis!")
        self._draw_header(metadata)
        self._generate_body(diagnosis)  
        self._draw_footer()
        
        width, height = self.rect.width, (self.header.get_height() + self.body.get_height() + self.footer.get_height())
        temp_surf = pygame.Surface((width, height))
        temp_surf.blit(self.header, (0, 0))
        temp_surf.blit(self.body, (0, self.header.get_height()))
        temp_surf.blit(self.footer, (0, self.header.get_height() + self.body.get_height()))

        self.scroll_container.load_content(temp_surf)

    def _draw_header(self, metadata: dict):
        font = pygame.font.SysFont("Arial", self.font.get_height() + 6, True)
        
        header = font.render("Pregled i dijagnoza", True, (0, 0, 0))
        pos = self.rect.width // 2 - header.get_width() // 2, 10
        self.header.fill(self.bg_color)
        self.header.blit(header, pos)

        offset = header.get_height() * 2
        pos = pos[0], pos[1] + offset
        pygame.draw.line(self.header, (0, 0, 0), (self._margins, pos[1]), (self.rect.width - self._margins, pos[1]))
        
        pos = pos[0], pos[1] + header.get_height()
        section_height = 0
        lines = [
            f"Ime i prezime: {metadata['prezime']} {metadata['ime']}",
            f"Adresa: {metadata['adresa_stanovanja']}",
            f"Datum rođenja: {metadata['datum_rođenja']}"
        ]
        self._layout_text_fields(lines, (self._margins, pos[1]), "left")
        
        section_height = max(section_height, len(lines))
        lines = [
            f"JMBG: {metadata['jmbg']}",
            f"Spol: {metadata['spol']}",
            f"Broj kartona: {metadata['broj_kartona']}"
        ]
        self._layout_text_fields(lines, (self._margins, pos[1]), "right")
        
        section_height = max(section_height, len(lines))
        pos = pos[0], pos[1] + (self.font.get_linesize() * section_height * 2)
        pygame.draw.line(self.header, (0, 0, 0), (self._margins, pos[1]), (self.rect.width - self._margins, pos[1]))

        pos = pos[0], pos[1] + header.get_height()
        section_height = 0
        lines = [
            f"Doktor: {metadata['doktor']}",
            f"Datum pregleda: {metadata['datum_pregleda']}",
        ]
        self._layout_text_fields(lines, (self._margins, pos[1]), "left")
        
        section_height = max(section_height, len(lines))
        lines = [
            f"Broj pregleda: {metadata['broj_pregleda']}"
        ]
        self._layout_text_fields(lines, (self._margins, pos[1]), "right")
        
        section_height = max(section_height, len(lines))
        pos = pos[0], pos[1] + (self.font.get_linesize() * section_height * 2)
        pygame.draw.line(self.header, (0, 0, 0), (self._margins, pos[1]), (self.rect.width - self._margins, pos[1]))

    def _layout_text_fields(self, lines: list, pos: tuple, side: str = "left"):
        for i, line in enumerate(lines):
            text = self.font.render(line, True, (0, 0, 0))
            match(side):
                case "left": self.header.blit(text, (pos[0], pos[1] + (self.font.get_linesize() * i * 2)))
                case "right": self.header.blit(text, (self.rect.width - text.get_width() - pos[0], pos[1] + (self.font.get_linesize() * i * 2)))
                    
    def _generate_body(self, diagnosis: str):
        diagnosis = diagnosis.replace("<n>", " ")
        diagnosis = diagnosis.split(" ")
        width = self.rect.width
        line_breaks = []
        line_length = self._margins
        for i, word in enumerate(diagnosis):
            line_length += self.get_text_size(word + " ")[0]
            if line_length >= width - self._margins * 4 or word == "<n>":
                line_breaks.append(i)
                line_length = self._margins
        height = self.font.get_linesize() * len(line_breaks) + (self.font.get_linesize() * 4)
        
        min_height = self.positioner.get_relative_rect(0, 0, 1, 0.38).size[1]
        self.body = pygame.Surface((width, max(min_height, height))).convert_alpha()
        self.body.fill(self.bg_color)

        font = pygame.font.SysFont("Arial", self.font.get_height() + 4, True)
        text = font.render("Mišljenje, dijagnoza i terapija:", True, (0, 0, 0))
        self.body.blit(text, (10, 0))
        
        w, h = 10, text.get_height() + 10
        if len(line_breaks) > 0:
            c = 0
            for i in range(len(diagnosis)):
                #print(diagnosis[i], " ")
                text = self.font.render(diagnosis[i] + " ", True, (0, 0, 0))
                self.body.blit(text, (w, h))
                w += text.get_width()
                if i == line_breaks[c]:
                    w = 10
                    h += self.font.get_linesize()
                    if c < len(line_breaks)-1: 
                        c += 1
        else:
            text = self.font.render(" ".join(diagnosis), True, (0, 0, 0))
            self.body.blit(text, (w, h))
    
    def _draw_footer(self):
        self.footer.fill(self.bg_color)
        y = self.footer.get_height() // 2
        pygame.draw.line(self.footer, (0, 0, 0), (self._margins, y), (self.footer.get_width() - self._margins, y))

    def get_text_size(self, text: str):
        return self.font.size(text) if text else 0


window_process = None
def run_diagnosis_window(data: dict, size: tuple):
    pygame.init()
    surface = pygame.display.set_mode(size)
    window = pygame.display
    clock = pygame.time.Clock()

    dv = DiagnosisView((0, 0, *size))
    dv.load_diagnosis(
        metadata = data["metadata"],
        diagnosis = data["diagnosis"]
    )
    pygame.display.set_caption(f"Dijagnoza - {data['metadata']['ime']} {data['metadata']['prezime']} - {data['metadata']['broj_kartona']} ")
    running = True
    while running:
        for event in pygame.event.get():
            match(event.type):
                case pygame.QUIT: 
                    running = False
                
                case pygame.KEYDOWN:
                    match(event.key):
                        case pygame.K_ESCAPE:
                            running = False
                
                case pygame.VIDEORESIZE:
                    surface = pygame.display.set_mode((event.w, event.h), pygame.RESIZABLE)
            
            dv.on_event(event, pygame.mouse)
        
        surface.fill((255, 255, 255))
        dv.render(surface)
        dv.tick(pygame.mouse)
        window.flip()
        clock.tick(20)
    pygame.quit()
    
def open_diagnosis_window(data: dict):
        global window_process
        if multiprocessing.get_start_method(allow_none = True) != "spawn":
            multiprocessing.set_start_method("spawn")
        height = 760
        size = (math.floor(height * (1 / 1.15)), height)
        if window_process.is_alive() if window_process else False:
            window_process.terminate()
            window_process.join()
        window_process = multiprocessing.Process(target = run_diagnosis_window, args = [data, size], daemon = True)
        try:
            window_process.start()
        except Exception as e:
            print(e)

def terminate_window():
    global window_process
    if window_process.is_alive() if window_process else False:
        window_process.terminate()
        window_process.join()