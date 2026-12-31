"""Material values and conversion from PyWavefront MTL materials."""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def _rgb(value, default):
    if value is None:
        return default
    values = tuple(float(component) for component in value)
    if len(values) < 3:
        return default
    return values[:3]


def _texture_path(texture):
    if texture is None:
        return None
    if isinstance(texture, (str, Path)):
        return Path(texture)
    path = getattr(texture, "path", None)
    return Path(path) if path else None


@dataclass(slots=True)
class ShaderMaterial:
    """Wavefront-style material values for :class:`WavefrontMaterialShader`.

    Texture paths are asset references. The ``*_handle`` fields hold loaded
    ModernGL textures and are passed to the renderable as samplers.
    """

    name: str
    ambient: tuple[float, float, float] = (0.0, 0.0, 0.0)
    diffuse: tuple[float, float, float] = (0.8, 0.8, 0.8)
    specular: tuple[float, float, float] = (0.0, 0.0, 0.0)
    emissive: tuple[float, float, float] = (0.0, 0.0, 0.0)
    shininess: float = 32.0
    opacity: float = 1.0
    diffuse_texture: Path | None = None
    specular_texture: Path | None = None
    normal_texture: Path | None = None
    bump_texture: Path | None = None
    bump_scale: float = 1.0
    receives_shadows: bool = True
    texture_handle: Any = field(default=None, repr=False)
    diffuse_handle: Any = field(default=None, repr=False)
    specular_handle: Any = field(default=None, repr=False)
    normal_handle: Any = field(default=None, repr=False)
    bump_handle: Any = field(default=None, repr=False)

    @classmethod
    def from_wavefront(
        cls,
        material,
        *,
        diffuse_handle=None,
        specular_handle=None,
        normal_handle=None,
        bump_handle=None,
    ):
        """Copy the common Ka/Kd/Ks/Ke/Ns/d fields from a PyWavefront material.

        ``*_handle`` arguments are already-loaded ModernGL textures. PyWavefront
        stores material values and texture assets, while the renderer owns GPU
        texture creation.
        """
        diffuse = getattr(material, "diffuse", None)
        source_opacity = getattr(material, "transparency", None)
        if source_opacity is None:
            source_opacity = diffuse[3] if diffuse is not None and len(diffuse) > 3 else 1.0

        return cls(
            name=getattr(material, "name", "unnamed"),
            ambient=_rgb(getattr(material, "ambient", None), (0.0, 0.0, 0.0)),
            diffuse=_rgb(diffuse, (0.8, 0.8, 0.8)),
            specular=_rgb(getattr(material, "specular", None), (0.0, 0.0, 0.0)),
            emissive=_rgb(getattr(material, "emissive", None), (0.0, 0.0, 0.0)),
            shininess=float(getattr(material, "shininess", 32.0) or 0.0),
            opacity=float(source_opacity),
            diffuse_texture=_texture_path(getattr(material, "texture", None)),
            specular_texture=_texture_path(
                getattr(material, "texture_specular_color", None)
            ),
            normal_texture=_texture_path(getattr(material, "texture_normal", None)),
            bump_texture=_texture_path(getattr(material, "texture_bump", None)),
            diffuse_handle=diffuse_handle,
            specular_handle=specular_handle,
            normal_handle=normal_handle,
            bump_handle=bump_handle,
        )

    def shader_inputs(self):
        """Return uniform and sampler dictionaries accepted by ``Renderable``."""
        diffuse_handle = (
            self.diffuse_handle
            if self.diffuse_handle is not None
            else self.texture_handle
        )
        samplers = {}
        if diffuse_handle is not None:
            samplers["map_diffuse"] = diffuse_handle
        if self.specular_handle is not None:
            samplers["map_specular"] = self.specular_handle
        if self.normal_handle is not None:
            samplers["map_normal"] = self.normal_handle
        if self.bump_handle is not None:
            samplers["map_bump"] = self.bump_handle

        return {
            "uniforms": {
                "material_ambient": self.ambient,
                "material_diffuse": self.diffuse,
                "material_specular": self.specular,
                "material_emissive": self.emissive,
                "material_shininess": self.shininess,
                "material_opacity": self.opacity,
                "material_bump_scale": self.bump_scale,
                "has_diffuse_map": diffuse_handle is not None,
                "has_specular_map": self.specular_handle is not None,
                "has_normal_map": self.normal_handle is not None,
                "has_bump_map": self.bump_handle is not None,
                "receives_shadows": self.receives_shadows,
            },
            "samplers": samplers,
        }


class BSF:
    """Base placeholder for future bidirectional scattering functions."""

    def __init__(self, material):
        self.material = material


class Material:
    """Small wrapper retained for game-defined material behavior."""

    def __init__(self, bsf, texture=None):
        self.bsf = bsf
        self.texture = texture
