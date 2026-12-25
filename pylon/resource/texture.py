# ./pylon/resource/texture.py
# Texture resource loading and caching

from pygame.image import load
from pylon.logger import pyle_logger
from pylon.logger.log import LogLevel
from pygame.surface import Surface

broken_texture = None
try:
    broken_texture = load("assets/load_failure.png").convert()
except FileNotFoundError:
    broken_texture = Surface((1, 1))

def load_texture_surface(path, transform, colormode):
    surface = None
    try:
        if colormode == "ARGB":
            surface = load(path).convert_alpha()
        else:
            surface = load(path).convert()
    except FileNotFoundError as error:
        pyle_logger.log(error, LogLevel.ERROR)
        surface = broken_texture
    if surface is None:
        raise ResourceWarning("Internal Error, failed to load texture as surface")

