# ./pylon/config/configure.py
# PyLE configuration API handling file saving and settings

from os.path import splitext as pathsplit
from pylon.config import _yml_
from pylon.config import _json_
from pylon.logger.log import LogLevel

_supported_filetypes = {
    ".yml": "text/plain",
    ".yaml": "text/plain", 
    ".conf": "text/plain",
    ".toml": "text/plain",
    ".json": "application/json",
    ".xml": "application/xml"
}

def _open_as_(file, ftype, config):
    match ftype:
        case ".yml":
            return _yml_._load_yaml(file.read())
        case ".yaml":
            return _yml_._load_yaml(file.read())
        case ".json":
            return _json_._load_json(file.read())
        case ".conf":
            return _load_conf(file.read())

def _save_as_(path, ftype):
    try:
        match ftype:
            case ".yml":
                _yml_._save_yaml(path, config.settings_cache)
            case ".yaml":
                _yml_._save_yaml(path, config.settings_cache)
            case ".json":
                _json_._save_json(path, config.settings_cache)
            case ".conf":
                _save_conf_(path, config.settings_cache)
    except AttributeError as e:
        pass #TODO: implement logging and handling

class Configuration:

    def __init__(self, path, context=None):
        _, ftype = pathsplit(path)
        if (not (ftype in _supported_filetypes)):
            raise ValueError("Unsupported filetype: " + str(ftype))
        self.filetype = ftype

        self.id = hash(str(path)+str(ftype))
        self.filepath = path
        self.settings_cache = {}

        self.app_ctx = context

        self.load()
    
    def get(self, key):
        if self.filetype == ".conf":
            return self.settings_cache[key] or None
        elif self.filetype == ".yml" or self.filetype == ".yaml" or self.filetype == ".json":
            return self.settings_cache.get(key) or None
    
    def get_or_default(self, key, default: None):
        try:
            return self.get(key)
        except IndexError as e:
            if self.app_ctx is not None:
                self.app_ctx.logger.log(e, LogLevel.ERROR)
            return default

    def load(self):
        with open(self.filepath, 'r') as file:
            self.settings_cache = _open_as_(file, self.filetype, self)

    def save(self):
        with open(self.filepath, "w") as file:
            _save_as_(file, self.filetype, self)
            

    
