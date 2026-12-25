# ./pyle_driver/render/pipeline.py
# Render Pipeline and object classes for PyLE

import enum
from pyle_driver.render import graphics

# Worldspace: applies transforms and global world
# coordinate conversions / view offsets
# Screenspace: flat on screen (for HUD, menus, etc.)

class RenderableSurface:
    def __init__(self, surface, shaders):
        self.shaders=shaders
        self.surface=surface

class RenderScene:
    def __init__(self, use_shaders, worldspace=False):
        self.shaders = use_shaders
        if worldspace is True:
            self.render_spaces = (graphics.RenderSpace.WORLD, graphics.RenderSpace.SCREEN)
        else:
            self.render_spaces = (graphics.RenderSpace.SCREEN)