from main.ui.elements import UIElement

#from utils.ui import UIElement, BasicButton, UILabel, TextInputField, RetractableButton, UIPositioner, UIScrollBar, MouseWrapper

class UIAbstractView(UIElement):
    def __init__(self, rect: tuple, window):
        super().__init__(rect)
        self.window = window

    def construct(self, container): pass