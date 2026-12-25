# ./pylon/application/handler.py
# External Application Interface handlers

import pygame
import moderngl
from pylon.application.window import Window
from pylon.logger.log import LogLevel

class PygameHandler:
    window = NotImplemented

    def __init__(self, context):
        pygame.init()
        self.clock = pygame.Clock()
        self.app_ctx = context
    
    def create_window(self, options):
        self.window = Window(options["display_options"])

class ModernGLHandler:
    def __init__(self, window, app_context):
        self.ctx = moderngl.get_context()
        self.ctx.screen.use()
        try:
            self.ctx.viewport = (window.window.get_rect().topleft[0], window.window.get_rect().topleft[1], *window.window.get_size())
        except IndexError:
            self.ctx.viewport = (0, 0, *window.window.get_size())
        self.app_ctx = app_context
    
    def enable_options(self, options):
        for opt in options:
            try:
                self.ctx.enable(opt)
            except:
                self.app_ctx.logger.log("Failed to enable gl_option: " + str(opt), LogLevel.ERROR)
    
    def close(self):
        self.ctx.release()