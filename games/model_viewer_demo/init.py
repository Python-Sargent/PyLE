# ./games/model_viewer_demo/init.py
# Setup and interface initialization for PyLE Demo: Model Viewer

from pylon.application import handler
from pylon.application import window
from pylon.logger import log
from pylon.application import context
from os.path import dirname, abspath, join
from begin import start_game
import traceback

logger = log.Logger(logpath=join(dirname(abspath(__file__)), "viewer.log"))
app_context = context.AppContext(logger=logger)

pyhandler = handler.PygameHandler(app_context)

pyhandler.create_window({
    "display_options": window.DisplayOptions()
})

app_context.set_window(pyhandler.window)

glhandler = handler.ModernGLHandler(pyhandler.window, app_context)

try:
    logger.log("Welcome to PyLE Demo: Model Viewer")
    start_game(app_context, pyhandler, glhandler)
except Exception as error:
    app_context.logger.log_silent(traceback.format_exc(), log.LogLevel.ERROR_FATAL)
    app_context.logger.log_nofile(str(error) + " - read logfile for more", log.LogLevel.ERROR_FATAL)
finally:
    logger.log("Viewer exited.", log.LogLevel.INFO)
    
    glhandler.close()

    logger.close()