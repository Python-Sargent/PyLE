from pylon.resource import texture, audio, model

class ResourceOptions:
    def __init__(self, path):
        self.path = path

class TextureOptions(ResourceOptions):
    def __init__(self, path, colormode, ctx, transform=None):
        super().__init__(path)
        self.colormode = colormode
        self.transform = transform
        self.mgl_ctx = ctx

class ModelOptions(ResourceOptions):
    def __init__(self, path, ctx, scene, shader_name=None, **kwargs):
        super().__init__(path)
        self.ctx = ctx
        self.scene = scene
        self.shader_name = shader_name
        self.kwargs = kwargs

class ResourceCache:
    def __init__(self):
        self.texture_cache = {}
        self.model_cache = {}
        self.resource_pointers = []
    
    def load(self):
        for options in self.resource_pointers:
            if isinstance(options, TextureOptions):
                self.texture_cache[options.path] = texture.load_tex(options.path, options.colormode, options.mgl_ctx, options.transform)
        #elif isinstance(options, AudioOptions):
            elif isinstance(options, ModelOptions):
                mdl = model.Model(options.path, **options.kwargs)
                mdl.convert(options.ctx, options.scene, options.shader_name)
                self.model_cache[options.path] = mdl
    
    def add_resource(self, options: ResourceOptions):
        self.resource_pointers.append(options)
    
    def get(self, path):
        if path in self.texture_cache:
            return self.texture_cache[path] or texture._broken_texture()
        elif path in self.model_cache:
            return self.model_cache[path]