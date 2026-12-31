"""Wavefront model resources grouped as one scene renderable.

PyWavefront stores vertex streams by material. A ``Model`` keeps those streams
as child renderables so each material remains intact, while presenting one
object to the render scene.
"""

### File Modified by Codex, GPT 6 Luna Medium

from array import array

import glm
import pywavefront

from pyle_driver.render import graphics, material, pipeline


DEFAULT_WAVEFRONT_SHADER = "pyle:wavefront_material"


def load_model(path, **kwargs):
    return pywavefront.Wavefront(path, **kwargs)


class ModelPart:
    """One PyWavefront material stream and its GPU renderable."""

    def __init__(self, surfmat, ctx, scene, shader_name=DEFAULT_WAVEFRONT_SHADER):
        self.source_material = surfmat
        self.id = hash(surfmat)
        self.vert_buffer = None
        self.mat = material.ShaderMaterial.from_wavefront(surfmat)
        self.part = None

        if not surfmat.vertices:
            return

        shader = scene.get_shader(shader_name)
        if shader is None and shader_name == DEFAULT_WAVEFRONT_SHADER:
            shader = graphics.WavefrontMaterialShader()
            scene.resolve_shader(shader)
        if shader is None:
            raise KeyError(f"Scene has no shader named {shader_name!r}")

        self.vert_buffer = ctx.buffer(data=array("f", surfmat.vertices))
        self.part = pipeline.Renderable(
            renderer=scene.renderer,
            shader=shader,
            vertex_buffer=self.vert_buffer,
            vertex_format="2f 3f 3f",
            attributes=("vert_uv", "vert_normal", "vert_pos"),
            vertex_count=len(surfmat.vertices) // 8,
            material=self.mat,
        )

    def render(self, uniforms=None, samplers=None):
        if self.part is not None:
            self.part.render(uniforms=uniforms, samplers=samplers)

    def render_shadow(self, shadow_shader, light_view_projection, uniforms=None):
        if self.part is not None:
            self.part.render_shadow(shadow_shader, light_view_projection, uniforms)

    def release(self):
        if self.part is not None:
            self.part.release()
        if self.vert_buffer is not None:
            self.vert_buffer.release()


class Model:
    """One model object that renders all of its material parts together.

    Call ``convert(ctx, scene)`` after a GL context and render scene exist, then
    add this Model to the scene once. The underlying material sections still
    draw separately with their own shader inputs.
    """

    def __init__(self, path, **kwargs):
        self.path = path
        self.wavefront = load_model(path, **kwargs)
        self.mats = list(self.wavefront.materials.values())
        self.parts = {}
        self.renderer = None
        self.uniforms = {"model": glm.mat4(1.0)}

    def convert(self, ctx, scene, shader_name=None):
        if self.renderer is not None:
            raise RuntimeError("Model is already converted for a render scene")

        shader_name = shader_name or DEFAULT_WAVEFRONT_SHADER
        self.renderer = scene.renderer
        try:
            for surfmat in self.mats:
                if not surfmat.vertices:
                    continue
                part = ModelPart(surfmat, ctx, scene, shader_name)
                self.parts[part.id] = part
        except Exception:
            self.release()
            raise
        return self

    def set_uniform(self, name, value):
        """Set a value shared by all material parts, such as the model matrix."""
        self.uniforms[name] = value
        return self

    @property
    def space(self):
        """Coordinate space used by this model's material renderables."""
        for part in self.parts.values():
            if part.part is not None:
                return part.part.shader.space
        return graphics.RenderSpace.WORLD

    def set_sampler(self, name, texture):
        """Set a sampler shared by all parts; material maps can override it."""
        for part in self.parts.values():
            if part.part is not None:
                part.part.set_sampler(name, texture)
        return self

    def set_casts_shadows(self, enabled):
        for part in self.parts.values():
            if part.part is not None:
                part.part.casts_shadows = bool(enabled)
        return self

    def set_receives_shadows(self, enabled):
        for part in self.parts.values():
            if part.part is not None:
                part.part.receives_shadows = bool(enabled)
        return self

    def render(self, uniforms=None, samplers=None):
        if self.renderer is None:
            raise RuntimeError("Call Model.convert(ctx, scene) before rendering")
        values = dict(self.uniforms)
        values.update(uniforms or {})
        for part in self.parts.values():
            part.render(uniforms=values, samplers=samplers)

    def render_shadow(self, shadow_shader, light_view_projection, uniforms=None):
        if self.renderer is None:
            return
        values = dict(self.uniforms)
        values.update(uniforms or {})
        for part in self.parts.values():
            part.render_shadow(shadow_shader, light_view_projection, values)

    def release(self):
        for part in self.parts.values():
            part.release()
        self.parts.clear()
        self.renderer = None

    def get_by_id(self, part_id):
        return self.parts.get(part_id)

    def get_by_mat_hash(self, surfmat):
        return self.get_by_id(hash(surfmat))

    def get_by_index(self, index):
        return self.get_by_mat_hash(self.mats[index])
