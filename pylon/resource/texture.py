from pygame.image import load
from pylon.logger import pyle_logger

def load_texture_surface(path, transform, colormode):
    surface = None
    try:
        if colormode == "ARGB":
            surface = load().convert_alpha()
        else:
            surface = load().convert()
    except IOError as error:
        pyle_logger.log()
