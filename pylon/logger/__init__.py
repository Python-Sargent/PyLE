"""Logging and Debug API"""

from .log import Logger
from pylon.config import global_config
from .log import LogMode
logmode = global_config.get_or_default("log_mode", "STANDARD")
try:
    logmode = LogMode[logmode]
except IndexError:
    logmode = LogMode.STANDARD

pyle_logger = Logger(mode=logmode)

__all__ = ["Logger"]