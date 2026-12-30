"""PyLE's small ModernGL rendering API.

Create one :class:`Renderer` for a ModernGL context, make renderables with a
shader and vertex buffer, then call ``renderable.render()`` or
``scene.render()``. Renderables keep their own uniforms and samplers; a scene
can pass shared values such as camera matrices to every draw.
"""

from .graphics import (
    AmbientOcclusionShader,
    BasicShader,
    DepthOfFieldShader,
    FlatShader,
    HeightmapShader,
    NormalTextureShader,
    RenderSpace,
    ShaderDef,
    ShaderObject,
    ShaderType,
    ScreenShader,
    ShadowDepthShader,
    VertexShape,
    WavefrontMaterialShader,
    MotionBlurShader,
    WorldShader,
    WorldTextureShader,
)
from .material import ShaderMaterial
from .camera import Camera, DirectionalLight, PointLight
from .effects import AmbientOcclusion, DepthOfField, MotionBlur, PostProcessEffect
from .postprocess import PostProcessPipeline
from .pipeline import Renderable, Renderer, RenderScene

__all__ = [
    "BasicShader",
    "AmbientOcclusion",
    "AmbientOcclusionShader",
    "Camera",
    "DepthOfField",
    "DepthOfFieldShader",
    "DirectionalLight",
    "FlatShader",
    "HeightmapShader",
    "NormalTextureShader",
    "MotionBlur",
    "MotionBlurShader",
    "PostProcessEffect",
    "PostProcessPipeline",
    "PointLight",
    "Renderable",
    "Renderer",
    "RenderScene",
    "RenderSpace",
    "ShaderDef",
    "ShaderObject",
    "ShaderType",
    "ScreenShader",
    "ShadowDepthShader",
    "ShaderMaterial",
    "WorldShader",
    "WorldTextureShader",
    "VertexShape",
    "WavefrontMaterialShader",
]
