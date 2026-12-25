from importlib.metadata import version as package_version
from pylon.config import Configuration
from os.path import dirname, abspath

config.load()

def version():
    ver = package_version()
    #prodmode = config.get("debug_level") or "production" # defaults to prod if no debug level
    #if config.get("prodmode") == "development":
    #    ver += "-dev"
    #elif prodmode == "production":
    #    pass
    return ver