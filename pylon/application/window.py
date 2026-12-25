# ./pylon/application/window.py
# Display window classes

import pygame.display as pydisplay
from pygame import OPENGL
from pygame import DOUBLEBUF

class DisplayOptions:
    mode_size = (16*80, 9*80)
    mode_flags = OPENGL | DOUBLEBUF
    title = "PyLE Window"

    def __init__(self, **overrides):
        unknown = overrides.keys() - vars(type(self)).keys()
        if unknown:
            raise TypeError(f"Unknown option(s): {', '.join(sorted(unknown))}")
        self.__dict__.update(overrides)

class Window:
    def __init__(self, options: DisplayOptions):
        self.window = pydisplay.set_mode(options.mode_size, options.mode_flags)
        pydisplay.set_caption(options.title)

