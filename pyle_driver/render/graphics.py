# ./pyle_driver/render/graphics.py
# Graphics API and supporting classes for use in the gl pipeline

from os.path import dirname, abspath, join

__this_path__ = dirname(abspath(__file__)) # package path

class RenderSpace(enum.Enum):
    WORLD = enum.auto()
    SCREEN = enum.auto()

class ShaderDef: # basic shader format to extend, not for common use
    name = None # basic colon namespaced naming "package:shader"
    vertex = None # path to vertex shader
    fragment = None # path to fragment shader
    inputs = None # list of inputs for the vertex shader ("in1", "in2")
    space = None # screenspace or worldspace

class BasicShader(ShaderDef):
    def __init__(self, name, vert, frag, inputs, space):
        self.name = name or "unknown:unnamed"
        self.vertex = vert
        self.fragment = frag
        self.inputs = inputs
        self.space = space

class ScreenShader(BasicShader):
    def __init__(self, name, vert, frag, inputs):
        super().__init__(name, vert, frag, inputs, RenderSpace.SCREEN)

class WorldShader(BasicShader):
    def __init__(self, name, vert, frag, inputs):
        super().__init__(name, vert, frag, inputs, RenderSpace.WORLD)


### Builtin Shaders ###

class FlatShader(ScreenShader):
    def __init__(self):
        vert = __this_path__+"/shaders/screen_texture.vert"
        frag = __this_path__+"/shaders/texture.frag."
        inputs = ("transform", "pos", "uv")
        super().__init__(name, vert, frag, inputs)