"""Small ModernGL draw API: Renderer, Renderable, and RenderScene."""

import struct

import moderngl

from pyle_driver.render.graphics import ShaderDef
from pylon.resource.model import Model


MAX_SCENE_LIGHTS = 16
_IDENTITY_MAT4 = struct.pack(
    "16f",
    1.0, 0.0, 0.0, 0.0,
    0.0, 1.0, 0.0, 0.0,
    0.0, 0.0, 1.0, 0.0,
    0.0, 0.0, 0.0, 1.0,
)


class Renderer:
    """Owns the GL context reference and caches compiled shader programs."""

    def __init__(self, ctx):
        self.ctx = ctx
        self._programs = {}

    def program(self, shader):
        if not isinstance(shader, ShaderDef):
            raise TypeError("shader must be a ShaderDef")
        try:
            return self._programs[shader]
        except KeyError:
            pass

        try:
            program = self.ctx.program(
                vertex_shader=shader.vertex_source(),
                fragment_shader=shader.fragment_source(),
            )
        except Exception as error:
            raise RuntimeError(
                f"Could not compile shader {shader.name!r}: {error}"
            ) from error

        self._programs[shader] = program
        return program

    def release(self):
        """Release cached programs. The context remains owned by the caller."""
        for program in self._programs.values():
            program.release()
        self._programs.clear()


class Renderable:
    """One drawable VAO plus the uniforms and textures used to draw it.

    ``vertex_buffer`` is a ModernGL buffer. ``vertex_format`` and
    ``attributes`` use ModernGL's vertex-array format, for example
    ``"3f 2f"`` and ``("vert_pos", "vert_uv")``.
    """

    def __init__(
        self,
        renderer,
        shader,
        vertex_buffer,
        vertex_format,
        attributes,
        vertex_count,
        *,
        material=None,
        uniforms=None,
        samplers=None,
        mode=None,
        index_buffer=None,
        index_element_size=4,
    ):
        if not isinstance(renderer, Renderer):
            raise TypeError("renderer must be a Renderer; use scene.renderer")
        if not isinstance(shader, ShaderDef):
            raise TypeError("shader must be a ShaderDef")
        if vertex_count < 0:
            raise ValueError("vertex_count must be zero or greater")

        self.renderer = renderer
        self.shader = shader
        self.material = material
        self.vertex_buffer = vertex_buffer
        self.vertex_format = vertex_format
        self.attributes = (attributes,) if isinstance(attributes, str) else tuple(attributes)
        self.index_buffer = index_buffer
        self.index_element_size = index_element_size
        self.casts_shadows = True
        self.receives_shadows = bool(getattr(material, "receives_shadows", True))
        self._shadow_vaos = {}
        material_inputs = {}
        if material is not None:
            if not hasattr(material, "shader_inputs"):
                raise TypeError("material must provide shader_inputs()")
            material_inputs = material.shader_inputs()

        self.uniforms = dict(material_inputs.get("uniforms", {}))
        self.uniforms.update(uniforms or {})
        self.samplers = dict(material_inputs.get("samplers", {}))
        self.samplers.update(samplers or {})
        self.mode = mode
        self.vertex_count = vertex_count
        self._program = renderer.program(shader)
        self._released = False

        content = [(vertex_buffer, vertex_format, *self.attributes)]
        try:
            self._vao = renderer.ctx.vertex_array(
                self._program,
                content,
                index_buffer=index_buffer,
                index_element_size=index_element_size,
            )
        except Exception as error:
            raise ValueError(
                f"Could not create vertex array for shader {shader.name!r}: {error}"
            ) from error

    def set_uniform(self, name, value):
        """Set or replace a persistent uniform value for this renderable."""
        self.uniforms[name] = value
        return self

    def set_sampler(self, name, texture):
        """Set or replace a persistent ModernGL texture for this renderable."""
        self.samplers[name] = texture
        return self

    def _program_member(self, name):
        member = self._program.get(name, None)
        if member is None and name in self.shader.uniforms:
            # OpenGL may expose an array using its first-element name.
            member = self._program.get(f"{name}[0]", None)
        return member

    @staticmethod
    def _write_uniform(name, member, value):
        if not isinstance(value, (int, float, bool)) and hasattr(value, "to_bytes"):
            member.write(value.to_bytes())
        elif isinstance(value, (bytes, bytearray, memoryview)):
            member.write(bytes(value))
        elif hasattr(value, "tobytes"):
            member.write(value.tobytes())
        else:
            if isinstance(value, list):
                value = tuple(value)
            try:
                member.value = value
            except (TypeError, ValueError):
                try:
                    member.value = tuple(value)
                except (TypeError, ValueError) as error:
                    raise TypeError(
                        f"Unsupported value for shader uniform {name!r}"
                    ) from error

    def _set_uniforms(self, values):
        missing = set(self.shader.uniforms) - values.keys()
        if missing:
            names = ", ".join(sorted(missing))
            raise ValueError(f"Renderable {self.shader.name!r} needs uniforms: {names}")

        for name, value in values.items():
            member = self._program_member(name)
            if member is None:
                raise KeyError(
                    f"Shader {self.shader.name!r} has no active uniform {name!r}"
                )
            self._write_uniform(name, member, value)

    def _bind_samplers(self, values):
        missing = set(self.shader.required_samplers) - values.keys()
        if missing:
            names = ", ".join(sorted(missing))
            raise ValueError(f"Renderable {self.shader.name!r} needs samplers: {names}")

        # Keep declared sampler locations stable, then append custom samplers.
        names = list(self.shader.samplers)
        names.extend(name for name in values if name not in names)
        for location, name in enumerate(names):
            if name not in values:
                continue
            uniform = self._program_member(name)
            if uniform is None:
                raise KeyError(
                    f"Shader {self.shader.name!r} has no active sampler {name!r}"
                )
            texture = values[name]
            if not hasattr(texture, "use"):
                raise TypeError(f"Sampler {name!r} needs a ModernGL texture")
            texture.use(location=location)
            uniform.value = location

    def render(self, uniforms=None, samplers=None):
        """Bind this object's inputs and draw it once.

        Per-call values override persistent values. A game loop can supply
        common camera uniforms here while each object keeps its own model data.
        """
        if self._released:
            raise RuntimeError("Cannot render a released Renderable")

        uniform_values = dict(self.uniforms)
        # Scene-level values are shared across shader families. Only apply a
        # shared value when this program declares an active member by that name.
        uniform_values.update(
            {
                name: value
                for name, value in (uniforms or {}).items()
                if name is not None and self._program_member(name) is not None
            }
        )
        if self._program.get("receives_shadows", None) is not None:
            uniform_values["receives_shadows"] = self.receives_shadows
        sampler_values = dict(self.samplers)
        sampler_values.update(
            {
                name: value
                for name, value in (samplers or {}).items()
                if name is not None and self._program_member(name) is not None
            }
        )

        self._set_uniforms(uniform_values)
        self._bind_samplers(sampler_values)
        if self.mode is None:
            self._vao.render(vertices=self.vertex_count)
        else:
            self._vao.render(mode=self.mode, vertices=self.vertex_count)

    def render_shadow(self, shadow_shader, light_view_projection, uniforms=None):
        """Draw this mesh into a depth-only directional shadow framebuffer."""
        if not self.casts_shadows or "vert_pos" not in self.attributes:
            return
        if self.shader.space.value != "world":
            return

        program = self.renderer.program(shadow_shader)
        shadow_vao = self._shadow_vaos.get(program)
        if shadow_vao is None:
            content = [(self.vertex_buffer, self.vertex_format, *self.attributes)]
            shadow_vao = self.renderer.ctx.vertex_array(
                program,
                content,
                index_buffer=self.index_buffer,
                index_element_size=self.index_element_size,
                skip_errors=True,
            )
            self._shadow_vaos[program] = shadow_vao

        values = dict(self.uniforms)
        values.update(uniforms or {})
        model = values.get("model")
        if model is None:
            return
        self._write_uniform("model", program["model"], model)
        self._write_uniform(
            "light_view_projection",
            program["light_view_projection"],
            light_view_projection,
        )
        if self.mode is None:
            shadow_vao.render(vertices=self.vertex_count)
        else:
            shadow_vao.render(mode=self.mode, vertices=self.vertex_count)

    def release(self):
        """Release this renderable's VAO. Buffers and textures remain caller-owned."""
        if not self._released:
            self._vao.release()
            for shadow_vao in self._shadow_vaos.values():
                shadow_vao.release()
            self._shadow_vaos.clear()
            self._released = True


class RenderScene:
    """A list of renderables sharing one Renderer."""

    max_lights = MAX_SCENE_LIGHTS

    def __init__(self, renderer_or_context):
        self.renderer = (
            renderer_or_context
            if isinstance(renderer_or_context, Renderer)
            else Renderer(renderer_or_context)
        )
        self.ctx = self.renderer.ctx
        self.objects = []
        self.lights = []
        self.ambient_light = (0.12, 0.12, 0.12)
        self.auto_emissive_lighting = True
        self.cameras = []
        self.shaders = {}
        self._shadow_shader = None
        self._shadow_fbo = None
        self._shadow_depth = None
        self._shadow_size = None
        self.effects = []
        self._postprocess = None

    def add_object(self, renderable):
        if not callable(getattr(renderable, "render", None)):
            raise TypeError("scene objects must provide render()")
        object_renderer = getattr(renderable, "renderer", self.renderer)
        if object_renderer is not self.renderer:
            raise ValueError("Renderable and scene must share the same Renderer")
        self.objects.append(renderable)
        return renderable

    def remove_object(self, renderable):
        self.objects.remove(renderable)

    def add_light(self, light):
        """Add a light provider to this scene.

        A light provider implements ``shader_inputs()``. Up to
        ``max_lights`` explicit and automatically generated lights are sent to
        the built-in Wavefront material shader for each frame.
        """
        if not callable(getattr(light, "shader_inputs", None)):
            raise TypeError("scene lights must provide shader_inputs()")
        self.lights.append(light)
        return light

    def remove_light(self, light):
        """Remove a light previously added to this scene."""
        self.lights.remove(light)

    def get_object(self, index):
        return self.objects[index]

    def get_index(self, renderable):
        if isinstance(renderable, Renderable) or isinstance(renderable, Model):
            for i in range(len(self.objects)):
                if self.objects[i] == renderable:
                    return i

    def add_effect(self, effect):
        if not callable(getattr(effect, "shader_inputs", None)) or not hasattr(effect, "shader"):
            raise TypeError("effect must provide shader and shader_inputs()")
        self.effects.append(effect)
        return effect

    def remove_effect(self, effect):
        self.effects.remove(effect)
    
    def resolve_shader(self, shader):
        self.shaders[shader.name] = shader
    
    def get_shader(self, shader_name):
        return self.shaders.get(shader_name)

    @staticmethod
    def _emissive_center(source_material):
        """Return the local-space center of a Wavefront material section."""
        vertices = getattr(source_material, "vertices", ())
        positions = [
            vertices[offset + 5:offset + 8]
            for offset in range(0, len(vertices) - 7, 8)
        ]
        if not positions:
            return (0.0, 0.0, 0.0)
        count = float(len(positions))
        return tuple(
            sum(float(position[axis]) for position in positions) / count
            for axis in range(3)
        )

    @staticmethod
    def _world_position(local_position, model_matrix):
        if model_matrix is None:
            return local_position
        try:
            import glm

            position = model_matrix * glm.vec4(*local_position, 1.0)
            divisor = position.w if position.w else 1.0
            return tuple(float(position[axis] / divisor) for axis in range(3))
        except (AttributeError, TypeError, ValueError):
            return local_position

    def _emissive_lights(self, explicit_uniforms):
        """Build point lights for emissive Wavefront material sections."""
        from pyle_driver.render.camera import PointLight

        generated = []
        for renderable in self.objects:
            if isinstance(renderable, Model):
                model_matrix = explicit_uniforms.get(
                    "model", renderable.uniforms.get("model")
                )
                for part in renderable.parts.values():
                    if part.part is None:
                        continue
                    self._append_emissive_light(
                        generated,
                        part.mat,
                        self._emissive_center(part.source_material),
                        model_matrix,
                        PointLight,
                    )
                continue

            material = getattr(renderable, "material", None)
            if material is None:
                continue
            model_matrix = explicit_uniforms.get(
                "model", getattr(renderable, "uniforms", {}).get("model")
            )
            self._append_emissive_light(
                generated,
                material,
                (0.0, 0.0, 0.0),
                model_matrix,
                PointLight,
            )
        return generated

    @classmethod
    def _append_emissive_light(
        cls, generated, material, local_position, model_matrix, point_light_type
    ):
        try:
            emissive = tuple(float(value) for value in material.emissive[:3])
        except (AttributeError, TypeError, ValueError):
            return
        if len(emissive) != 3 or not any(value > 0.0 for value in emissive):
            return
        position = cls._world_position(local_position, model_matrix)
        generated.append(
            point_light_type(
                position=position,
                color=emissive,
            )
        )

    def _collect_lights(self, light, lights, explicit_uniforms):
        providers = list(self.lights)
        if light is not None:
            providers.append(light)
        if lights is not None:
            if callable(getattr(lights, "shader_inputs", None)):
                providers.append(lights)
            else:
                try:
                    providers.extend(lights)
                except TypeError as error:
                    raise TypeError("lights must be a light or an iterable of lights") from error

        unique_providers = []
        seen = set()
        for provider in providers:
            identity = id(provider)
            if identity not in seen:
                seen.add(identity)
                unique_providers.append(provider)
        if len(unique_providers) > self.max_lights:
            raise ValueError(f"a scene supports at most {self.max_lights} explicit lights")

        if self.auto_emissive_lighting and len(unique_providers) < self.max_lights:
            available = self.max_lights - len(unique_providers)
            unique_providers.extend(
                self._emissive_lights(explicit_uniforms)[:available]
            )
        return unique_providers

    def _light_uniforms(self, lights):
        light_inputs = []
        for light in lights:
            shader_inputs = getattr(light, "shader_inputs", None)
            if not callable(shader_inputs):
                raise TypeError("scene lights must provide shader_inputs()")
            values = shader_inputs()
            if not isinstance(values, dict):
                raise TypeError("light shader_inputs() must return a dictionary")
            light_inputs.append(values)

        defaults = {
            "light_kind": 0,
            "light_position": (0.0, 0.0, 0.0),
            "light_direction": (0.0, -1.0, 0.0),
            "light_color": (1.0, 1.0, 1.0),
            "light_attenuation": (1.0, 0.0, 0.0),
        }
        packed = {"light_count": len(light_inputs)}
        kinds = [
            int(values.get("light_kind", defaults["light_kind"]))
            for values in light_inputs
        ]
        kinds.extend([0] * (self.max_lights - len(kinds)))
        packed["light_kind"] = struct.pack(f"{self.max_lights}i", *kinds)

        for name in (
            "light_position",
            "light_direction",
            "light_color",
            "light_attenuation",
        ):
            components = []
            for values in light_inputs:
                vector = tuple(values.get(name, defaults[name]))
                if len(vector) != 3:
                    raise ValueError(f"light uniform {name!r} must contain three values")
                components.extend(float(value) for value in vector)
            components.extend([0.0] * (3 * (self.max_lights - len(light_inputs))))
            packed[name] = struct.pack(f"{self.max_lights * 3}f", *components)

        ambient = tuple(float(value) for value in self.ambient_light)
        if len(ambient) != 3:
            raise ValueError("scene ambient_light must contain three values")
        packed["ambient_light"] = ambient

        packed.update(
            {
                "has_shadow_map": False,
                "shadow_light_index": -1,
                "shadow_matrix": _IDENTITY_MAT4,
            }
        )
        return packed

    def _render_shadow_map(self, light, center, uniforms):
        from pyle_driver.render.graphics import ShadowDepthShader

        size = light.shadow_map_size
        if self._shadow_fbo is None or self._shadow_size != size:
            if self._shadow_fbo is not None:
                self._shadow_fbo.release()
                self._shadow_depth.release()
            self._shadow_depth = self.ctx.depth_texture((size, size))
            self._shadow_depth.filter = (moderngl.NEAREST, moderngl.NEAREST)
            self._shadow_depth.repeat_x = False
            self._shadow_depth.repeat_y = False
            self._shadow_fbo = self.ctx.framebuffer(depth_attachment=self._shadow_depth)
            self._shadow_size = size

        if self._shadow_shader is None:
            self._shadow_shader = ShadowDepthShader()

        light_matrix = light.shadow_view_projection(center)
        original_viewport = self.ctx.viewport
        self._shadow_fbo.use()
        self.ctx.viewport = (0, 0, size, size)
        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.clear(depth=1.0)
        for renderable in self.objects:
            shadow_render = getattr(renderable, "render_shadow", None)
            if shadow_render is not None:
                shadow_render(self._shadow_shader, light_matrix, uniforms)

        self.ctx.screen.use()
        self.ctx.viewport = original_viewport
        return self._shadow_depth, light_matrix

    def render(
        self, uniforms=None, samplers=None, *, camera=None, light=None, lights=None
    ):
        """Draw the scene with optional camera and one or more light objects.

        Lights added with :meth:`add_light`, ``light``, and ``lights`` are
        combined. Emissive Wavefront materials add point lights automatically.
        Camera and light inputs apply to world-space shaders; explicit
        ``uniforms`` override them and remain available to both spaces. Shader
        programs receive only names they actually declare.
        """
        explicit_uniforms = dict(uniforms or {})
        scene_lights = self._collect_lights(light, lights, explicit_uniforms)
        provider_uniforms = self._light_uniforms(scene_lights)
        if camera is not None:
            if not callable(getattr(camera, "shader_inputs", None)):
                raise TypeError("camera must provide shader_inputs()")
            provider_uniforms.update(camera.shader_inputs())

        world_uniforms = dict(provider_uniforms)
        world_uniforms.update(explicit_uniforms)
        # Camera and light inputs describe world space. Keep explicit scene
        # uniforms available to screen shaders, including custom projections.
        screen_uniforms = explicit_uniforms

        explicit_samplers = dict(samplers or {})
        world_samplers = dict(explicit_samplers)
        screen_samplers = explicit_samplers
        shadow_light_index = next(
            (
                index
                for index, candidate in enumerate(scene_lights)
                if getattr(candidate, "shadows", False)
                and callable(getattr(candidate, "shadow_view_projection", None))
            ),
            None,
        )
        if shadow_light_index is not None:
            shadow_light = scene_lights[shadow_light_index]
            center = (
                camera.position + camera.forward * 10.0
                if camera is not None
                else (0.0, 0.0, 0.0)
            )
            shadow_depth, shadow_matrix = self._render_shadow_map(
                shadow_light, center, world_uniforms
            )
            world_uniforms["has_shadow_map"] = True
            world_uniforms["shadow_light_index"] = shadow_light_index
            world_uniforms["shadow_matrix"] = shadow_matrix
            world_samplers["shadow_map"] = shadow_depth

        active_effects = [effect for effect in self.effects if effect.enabled]
        if camera is not None:
            active_effects.extend(
                effect for effect in getattr(camera, "effects", ()) if effect.enabled
            )

        if active_effects:
            if self._postprocess is None:
                from pyle_driver.render.postprocess import PostProcessPipeline

                self._postprocess = PostProcessPipeline(self.renderer)
            self._postprocess.render(
                self.objects,
                active_effects,
                world_uniforms,
                world_samplers,
                camera,
                screen_uniforms=screen_uniforms,
                screen_samplers=screen_samplers,
            )
        else:
            world_objects = []
            screen_objects = []
            for renderable in self.objects:
                shader_space = getattr(
                    getattr(renderable, "shader", None),
                    "space",
                    getattr(renderable, "space", None),
                )
                space = getattr(shader_space, "value", shader_space)
                (world_objects if space == "world" else screen_objects).append(renderable)

            for renderable in world_objects:
                renderable.render(uniforms=world_uniforms, samplers=world_samplers)
            # Screen-space geometry is an overlay. World depth values must not
            # hide it or make its visibility depend on the camera projection.
            self.ctx.disable(moderngl.DEPTH_TEST)
            for renderable in screen_objects:
                renderable.render(uniforms=screen_uniforms, samplers=screen_samplers)
            self.ctx.enable(moderngl.DEPTH_TEST)
        if camera is not None:
            commit_frame = getattr(camera, "commit_frame", None)
            if commit_frame is not None:
                commit_frame()

    def release(self):
        for renderable in self.objects:
            release = getattr(renderable, "release", None)
            if release is not None:
                release()
        self.objects.clear()
        if self._shadow_fbo is not None:
            self._shadow_fbo.release()
            self._shadow_depth.release()
            self._shadow_fbo = None
            self._shadow_depth = None
        if self._postprocess is not None:
            self._postprocess.release()
            self._postprocess = None
