# ./pylon/application/context.py
# Application context that is instantiated and handed to APIs

from pylon.logger import log

class AppContext:
    def __init__(self, window=None, logger=log.Logger()):
        self.logger = logger
        self.window = window
    
    def set_window(self, window):
        self.window = window