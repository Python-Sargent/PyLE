# ./games/model_viewer_demo/debug_hud.py
# Debug HUD API for model viewer

from pyle_driver.render.text import TextRenderable
from hashlib import blake2b
from pylon.logger.log import LogLevel

class hashable_list(list):
    def __init__(self, *args):
        super().__init__(*args)

    def __hash__(self):
        h = blake2b(digest_size=16)
        for item in self:
            raw = item if isinstance(item, (bytes, bytearray)) else str(item).encode("utf-8")
            h.update(len(raw).to_bytes(8, "big"))
            h.update(raw)
        return int.from_bytes(h.digest(), "big")

class _DebugMessage:
    def __init__(self, message, loglevel):
        self.message = message
        self.loglevel = loglevel
    
    def __hash__(self):
        return hash(hash(self.message) + hash(str(self.loglevel)))

class DebugHUD:
    def __init__(self, logger, max_debug=6):
        logger.add_hook(self.debug_message)
        self.debug = hashable_list()
        self.cached_renderables = []
        self.last_state = None
        self.max_debug = max_debug
    
    def debug_message(self, entry, loglevel):
        self.debug.append(_DebugMessage(entry, loglevel))
        if len(self.debug) > self.max_debug:
            self.debug.pop(0)
    
    def get_debug(self, renderer):
        if hash(self.debug) == self.last_state:
            return self.cached_renderables
        self.cached_renderables = []
        self.last_state = hash(self.debug)
        for i in range(len(self.debug)):
            dbg = self.debug[i]
            dbg_msg = dbg.message
            txt = TextRenderable(renderer, dbg_msg, font_size=16, position=(4, 4+24*i))
            match dbg.loglevel:
                case LogLevel.ERROR_FATAL:
                    txt.set_color((255, 32, 32, 200))
                case LogLevel.ERROR:
                    txt.set_color((255, 128, 128, 200))
                case LogLevel.WARNING:
                    txt.set_color((255, 255, 32, 200))
                case LogLevel.DEBUG:
                    txt.set_color((255, 32, 255, 200))
                case LogLevel.NOTICE:
                    txt.set_color((32, 255, 255, 200))
                case LogLevel.INFO:
                    txt.set_color((128, 128, 255, 200))
                case LogLevel.EXTRA:
                    txt.set_color((164, 164, 164, 200))
            self.cached_renderables.append(txt)
        return self.cached_renderables
    
    def get_cached(self):
        return self.cached_renderables
        
