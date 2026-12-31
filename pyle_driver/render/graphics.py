"""Shader descriptions and the standard PyLE shader collection.

Shader definitions describe GLSL and list the uniform and sampler names a
renderable must provide. They do not compile anything; compilation belongs to
the Renderer because it needs an active ModernGL context.
"""

from enum import Enum
from pathlib import Path


_SHADER_DIR = Path(__file__).resolve().parent / "shaders"

class VertexShape:
    Quad = [
        -1.0, -1.0, 0.0, 0.0, 0.0,
        1.0, -1.0, 0.0, 1.0, 0.0,
        -1.0, 1.0, 0.0, 0.0, 1.0,
        1.0, 1.0, 0.0, 1.0, 1.0,
    ]

def _names(values):
    if values is None:
        return ()
    if isinstance(values, str):
        return (values,)
    return tuple(values)


class RenderSpace(Enum):
    """Coordinate space expected by a shader."""

    WORLD = "world"
    SCREEN = "screen"


class ShaderType(Enum):
    STANDARD = "standard"
    COMPUTE = "compute"


def _read_source(source):
    """Return GLSL source text, accepting either inline source or a file path."""
    if isinstance(source, Path):
        return source.read_text(encoding="utf-8")
    if not isinstance(source, str):
        raise TypeError("Shader source must be GLSL text or a path string")

    if "\n" in source or source.lstrip().startswith("#version"):
        return source
    return Path(source).read_text(encoding="utf-8")


class ShaderDef:
    """Description of a vertex/fragment shader pair.

    ``uniforms`` lists required shader member names. ``samplers`` lists
    supported sampler names and controls their stable texture-unit order;
    ``required_samplers`` selects which samplers every draw must provide.
    """

    def __init__(
        self,
        name,
        vertex,
        fragment,
        uniforms=(),
        samplers=(),
        space=RenderSpace.SCREEN,
        required_samplers=None,
    ):
        self.name = name or "unknown:unnamed"
        self.vertex = vertex
        self.fragment = fragment
        self.uniforms = _names(uniforms)
        self.samplers = _names(samplers)
        self.required_samplers = (
            self.samplers if required_samplers is None else _names(required_samplers)
        )
        self.space = space

    def vertex_source(self):
        return _read_source(self.vertex)

    def fragment_source(self):
        return _read_source(self.fragment)

    def __repr__(self):
        return f"ShaderDef({self.name!r}, space={self.space.value!r})"


class BasicShader(ShaderDef):
    """A shader pair with an explicit coordinate-space declaration."""


class ScreenShader(BasicShader):
    """Screen shader; optional sampler names belong in required_samplers."""

    def __init__(self, name, vert, frag, uniforms=(), samplers=(), required_samplers=None):
        super().__init__(
            name,
            vert,
            frag,
            uniforms,
            samplers,
            RenderSpace.SCREEN,
            required_samplers,
        )


class WorldShader(BasicShader):
    """World shader; optional sampler names belong in required_samplers."""

    def __init__(self, name, vert, frag, uniforms=(), samplers=(), required_samplers=None):
        super().__init__(
            name,
            vert,
            frag,
            uniforms,
            samplers,
            RenderSpace.WORLD,
            required_samplers,
        )


class ShaderObject:
    """Small path helper retained for code that groups stages by a base path."""

    def __init__(self, path, inputs=(), shadertype=ShaderType.STANDARD):
        path = Path(path)
        self.shadertype = shadertype
        self.inputs = _names(inputs)
        if shadertype is ShaderType.STANDARD:
            self.vertex_shader = path.with_suffix(".vert")
            self.fragment_shader = path.with_suffix(".frag")
        elif shadertype is ShaderType.COMPUTE:
            self.compute_shader = path.with_suffix(".comp")
        else:
            raise ValueError(f"Unsupported shader type: {shadertype!r}")


class FlatShader(ScreenShader):
    """Screen-space textured shader using ``transform`` and ``tex``."""

    def __init__(self, name="pyle:flat"):
        super().__init__(
            name,
            _SHADER_DIR / "screen_texture.vert",
            _SHADER_DIR / "texture.frag",
            uniforms=("transform",),
            samplers=("tex",),
        )


class TextShader(ScreenShader):
    """Pixel-positioned screen text with a tint uniform."""

    def __init__(self, name="pyle:text"):
        super().__init__(
            name,
            _SHADER_DIR / "text.vert",
            _SHADER_DIR / "text.frag",
            uniforms=("viewport_size", "position", "size", "tint"),
            samplers=("tex",),
        )


class WorldTextShader(WorldShader):
    """Text on a world-space XY plane, viewed through the scene camera."""

    def __init__(self, name="pyle:world_text"):
        super().__init__(
            name,
            _SHADER_DIR / "world_text.vert",
            _SHADER_DIR / "world_text.frag",
            uniforms=("position", "size", "view", "projection", "tint"),
            samplers=("tex",),
        )


class WorldTextureShader(WorldShader):
    """World-space textured shader with model/view/projection transforms."""

    def __init__(self, name="pyle:world_texture"):
        super().__init__(
            name,
            _SHADER_DIR / "world_texture.vert",
            _SHADER_DIR / "texture.frag",
            uniforms=("model", "view", "projection"),
            samplers=("tex",),
        )


class NormalTextureShader(WorldShader):
    """World-space textured shader with vertex normals and diffuse lighting."""

    def __init__(self, name="pyle:normal_texture"):
        super().__init__(
            name,
            _SHADER_DIR / "world_normal.vert",
            _SHADER_DIR / "lit_texture.frag",
            uniforms=("model", "view", "projection", "light_dir", "ambient"),
            samplers=("tex",),
        )


class HeightmapShader(WorldShader):
    """World-space grid displacement from a height texture, then texture draw."""

    def __init__(self, name="pyle:heightmap"):
        super().__init__(
            name,
            _SHADER_DIR / "world_heightmap.vert",
            _SHADER_DIR / "texture.frag",
            uniforms=("model", "view", "projection", "height_scale"),
            samplers=("heightmap", "tex"),
        )


class ShadowDepthShader(WorldShader):
    """Depth-only shader used by the directional shadow-map scene pass."""

    def __init__(self, name="pyle:shadow_depth"):
        super().__init__(
            name,
            _SHADER_DIR / "shadow_depth.vert",
            _SHADER_DIR / "shadow_depth.frag",
            uniforms=("model", "light_view_projection"),
        )


class PostProcessShader(ShaderDef):
    """Full-screen shader definition used by camera post-processing effects."""

    def __init__(self, name, fragment, uniforms=(), samplers=("scene_color", "scene_depth")):
        super().__init__(
            name,
            _SHADER_DIR / "postprocess.vert",
            _SHADER_DIR / fragment,
            uniforms=uniforms,
            samplers=samplers,
            space=RenderSpace.SCREEN,
        )


class AmbientOcclusionShader(PostProcessShader):
    def __init__(self):
        super().__init__(
            "pyle:ambient_occlusion",
            "ambient_occlusion.frag",
            uniforms=("strength", "radius", "texel_size"),
        )


class DepthOfFieldShader(PostProcessShader):
    def __init__(self):
        super().__init__(
            "pyle:depth_of_field",
            "depth_of_field.frag",
            uniforms=(
                "near_plane",
                "far_plane",
                "focus_distance",
                "focus_range",
                "blur_strength",
                "texel_size",
            ),
        )


class MotionBlurShader(PostProcessShader):
    def __init__(self):
        super().__init__(
            "pyle:motion_blur",
            "motion_blur.frag",
            uniforms=("blur_direction", "strength"),
            samplers=("scene_color",),
        )


class WavefrontMaterialShader(WorldShader):
    """Blinn-Phong shader for Wavefront MTL colors, maps, and shininess."""

    def __init__(self, name="pyle:wavefront_material"):
        super().__init__(
            name,
            _SHADER_DIR / "wavefront_material.vert",
            _SHADER_DIR / "wavefront_material.frag",
            uniforms=(
                "model",
                "view",
                "projection",
                "camera_position",
                "light_count",
                "light_kind",
                "light_position",
                "light_direction",
                "light_color",
                "ambient_light",
                "light_attenuation",
                "shadow_light_index",
                "material_ambient",
                "material_diffuse",
                "material_specular",
                "material_emissive",
                "material_shininess",
                "material_opacity",
                "material_bump_scale",
                "has_diffuse_map",
                "has_specular_map",
                "has_normal_map",
                "has_bump_map",
                "has_shadow_map",
                "receives_shadows",
                "shadow_matrix",
            ),
            samplers=(
                "map_diffuse",
                "map_specular",
                "map_normal",
                "map_bump",
                "shadow_map",
            ),
            required_samplers=(),
        )
