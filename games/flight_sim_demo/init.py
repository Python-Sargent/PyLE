from pylon.application import handler
from pylon.application import window
from pylon.logger import log
from os.path import dirname, abspath, join
from pygame import event as pyevent
from pygame import QUIT

pyhandler = handler.PygameHandler()

pyhandler.create_window({
    "display_options": window.DisplayOptions()
})

glhandler = handler.ModernGLHandler(pyhandler.window)

logger = log.Logger(logpath=join(dirname(abspath(__file__)), "game.log"))

running = True

while running is True:
    for event in pyevent.get():
        if event.type == QUIT:
            running = False
            logger.log("Quitting.", log.LogLevel.INFO)
            break
    if running is False: break # idk how to do this otherwise
    
    #glhandler.cls()

logger.close()