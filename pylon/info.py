# ./pylon/info.py
# System information APIs

from importlib.metadata import version as package_version
from pylon.config import global_config
from os.path import dirname, abspath

def version():
    ver = package_version()
    #prodmode = config.get("debug_level") or "production" # defaults to prod if no debug level
    #if config.get("prodmode") == "development":
    #    ver += "-dev"
    #elif prodmode == "production":
    #    pass
    return ver