import logger

class AppContext:
    def __init__(self, window, logger=logger.log.Logger()):
        self.logger = logger
        self.window = window