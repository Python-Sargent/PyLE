from os.path import splitext as pathsplit
from _json_ import _load_json
from _yml_ import _load_yaml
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
            return _load_yaml(file.read())
        case ".yaml":
            return _load_yaml(file.read())
        case ".json":
            return _load_json(file.read())
        case ".conf":
            return file.read()
        case None:
            break
    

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

    def load(self):
        with open(self.filepath, 'r') as file:
            _open_as_(file, self.filetype, self)

    def save(self):
        with open(self.filepath, "w") as file:
            _save_as_(file, self.filetype, self)
            

    
