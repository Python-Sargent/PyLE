# ./pylon/logger/log.py
# Logging and debug messaging API including log file support

from os import linesep
from datetime import datetime
import enum
from pylon.helper import Callback

class LogLevel(enum.Enum):
    ERROR_FATAL = "FATAL" # using vscode's .log severity codes
    ERROR = "ERROR" #       for highlighting, you may use this
    WARNING = "WARNING" #   enum for your own IDE by inheriting
    NOTICE = "NOTICE" #     from LogLevel and creating your own
    DEBUG = "DEBUG" #       severity levels.
    INFO = "INFO"
    EXTRA = "TRACE"

class LogMode(enum.Enum):
    VERBOSE = (
        LogLevel.ERROR_FATAL,
        LogLevel.ERROR,
        LogLevel.WARNING,
        LogLevel.NOTICE,
        LogLevel.DEBUG,
        LogLevel.INFO,
        LogLevel.EXTRA
    )
    DEV_VERBOSE = (
        LogLevel.ERROR_FATAL,
        LogLevel.ERROR,
        LogLevel.WARNING,
        LogLevel.NOTICE,
        LogLevel.DEBUG,
        LogLevel.INFO
    )
    DEV = (
        LogLevel.ERROR_FATAL,
        LogLevel.ERROR,
        LogLevel.WARNING,
        LogLevel.NOTICE,
        LogLevel.DEBUG
    )
    STANDARD = (
        LogLevel.ERROR_FATAL,
        LogLevel.ERROR,
        LogLevel.WARNING,
        LogLevel.NOTICE
    )
    PRODUCTION = (
        LogLevel.ERROR_FATAL,
        LogLevel.ERROR,
        )
    LESS = (
        LogLevel.ERROR_FATAL
    )

class Logger:
    def __init__(self, mode=LogMode.VERBOSE, logpath="debug.log", reopen=False):
        self.mode = mode
        self.path = logpath
        self.file = open(self.path, 'a', encoding="utf-8")
        self.reopen_file = reopen
        # Log hooks are subscriptions, so keep them registered after dispatch.
        self.__log_hook_handler = []

        self.log_silent("Logging started!", LogLevel.INFO)

    def reopen(self, force=False):
        if force is True:
            self.close() # close if it is not closed yet
            self.file = open(self.path, 'a', encoding="utf-8")
        elif self.file.closed:
            self.file = open(self.path, 'a', encoding="utf-8")

    def close(self):
        if not self.file.closed:
            self.file.close()

    def _create_entry_(self, message, loglevel):
        instant = datetime.now()
        out = str(instant.strftime("(%m-%d-%Y %H:%M:%S)[")) + str(loglevel.value) + "]: " + str(message)
        return out
    
    def __enabled__(self, loglevel):
        return loglevel in self.mode.value

    def __run_hooks__(self, entry, loglevel):
        for hook in tuple(self.__log_hook_handler):
            hook.call(entry, loglevel)

    def __to_file__(self, entry):
        if self.file.closed:
            if self.reopen_file:
                self.reopen()
                self.log_silent("Logger file reopened.", LogLevel.NOTICE)
            else:
                raise Warning("Logger File closed, reopen before attempting to log to file")
        self.file.write(entry + linesep)
    
    def log_nofile(self, message, loglevel=LogLevel.EXTRA):
        entry = self._create_entry_(message, loglevel)
        if self.__enabled__(loglevel):
            self.__run_hooks__(entry, loglevel)
            print(entry)

    def log_silent(self, message, loglevel=LogLevel.EXTRA):
        entry = self._create_entry_(message, loglevel)
        if self.__enabled__(loglevel):
            self.__run_hooks__(entry, loglevel)
            self.__to_file__(entry)
    
    def log(self, message, loglevel=LogLevel.EXTRA):
        entry = self._create_entry_(message, loglevel)
        if self.__enabled__(loglevel):
            self.__run_hooks__(entry, loglevel)
            print(entry)
            self.__to_file__(entry)

    def add_hook(self, func): # TODO: implement arguments: tofile=True, toconsole=True
        self.__log_hook_handler.append(Callback(func))

    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, traceback):
        self.close()

    
