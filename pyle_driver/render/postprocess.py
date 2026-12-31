"""Framebuffer ping-pong pipeline for full-screen camera effects."""

import moderngl


class PostProcessPipeline:
    """Render the scene to color/depth textures and apply ordered effects."""

    def __init__(self, renderer):
        self.renderer = renderer
        self.ctx = renderer.ctx
        self.size = None
        self.scene_color = None
        self.scene_depth = None
        self.scene_fbo = None
        self._ping_textures = []
        self._ping_fbos = []
        self._vaos = {}

    def _release_targets(self):
        if self.scene_fbo is not None:
            self.scene_fbo.release()
        if self.scene_color is not None:
            self.scene_color.release()
        if self.scene_depth is not None:
            self.scene_depth.release()
        for framebuffer in self._ping_fbos:
            framebuffer.release()
        for texture in self._ping_textures:
            texture.release()
        self.scene_fbo = self.scene_color = self.scene_depth = None
        self._ping_fbos.clear()
        self._ping_textures.clear()

    def _ensure_targets(self, size):
        if self.size == size and self.scene_fbo is not None:
            return
        self._release_targets()
        self.size = size
        self.scene_color = self.ctx.texture(size, 4, dtype="f1")
        self.scene_color.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.scene_color.repeat_x = False
        self.scene_color.repeat_y = False
        self.scene_depth = self.ctx.depth_texture(size)
        self.scene_depth.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.scene_depth.repeat_x = False
        self.scene_depth.repeat_y = False
        self.scene_fbo = self.ctx.framebuffer(
            color_attachments=[self.scene_color],
            depth_attachment=self.scene_depth,
        )
        for _ in range(2):
            texture = self.ctx.texture(size, 4, dtype="f1")
            texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
            texture.repeat_x = False
            texture.repeat_y = False
            self._ping_textures.append(texture)
            self._ping_fbos.append(self.ctx.framebuffer(color_attachments=[texture]))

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
                    raise TypeError(f"Unsupported post-process uniform {name!r}") from error

    def _effect_vao(self, effect):
        program = self.renderer.program(effect.shader)
        vao = self._vaos.get(effect.shader)
        if vao is None:
            vao = self.ctx.vertex_array(program, [])
            self._vaos[effect.shader] = vao
        return program, vao

    def _apply_effect(self, effect, source_color, target, depth, camera, size):
        program, vao = self._effect_vao(effect)
        if target is None:
            self.ctx.screen.use()
            # The scene target is transparent where no world geometry was
            # drawn. Composite it over the caller's screen clear color instead
            # of replacing that background with transparent black.
            self.ctx.enable(moderngl.BLEND)
            self.ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        else:
            target.use()
            self.ctx.disable(moderngl.BLEND)

        self.ctx.disable(moderngl.DEPTH_TEST)
        uniforms = effect.shader_inputs(camera)
        if "texel_size" in effect.shader.uniforms:
            uniforms["texel_size"] = (1.0 / size[0], 1.0 / size[1])
        for name, value in uniforms.items():
            if program.get(name, None) is not None:
                self._write_uniform(name, program[name], value)

        for unit, name in enumerate(effect.shader.samplers):
            if name == "scene_color":
                texture = source_color
            elif name == "scene_depth":
                texture = depth
            else:
                continue
            texture.use(location=unit)
            program[name].value = unit
        vao.render(vertices=3)
        if target is None:
            self.ctx.disable(moderngl.BLEND)

    def render(
        self,
        objects,
        effects,
        uniforms,
        samplers,
        camera,
        *,
        screen_uniforms=None,
        screen_samplers=None,
    ):
        viewport = self.ctx.viewport
        size = (viewport[2], viewport[3])
        self._ensure_targets(size)

        if screen_uniforms is None:
            screen_uniforms = uniforms
        if screen_samplers is None:
            screen_samplers = samplers

        world_objects = []
        screen_objects = []
        for obj in objects:
            shader_space = getattr(
                getattr(obj, "shader", None),
                "space",
                getattr(obj, "space", None),
            )
            space = getattr(shader_space, "value", shader_space)
            (world_objects if space == "world" else screen_objects).append(obj)

        self.scene_fbo.use()
        self.ctx.viewport = (0, 0, *size)
        self.ctx.clear(0.0, 0.0, 0.0, 0.0, depth=1.0)
        for renderable in world_objects:
            renderable.render(uniforms=uniforms, samplers=samplers)

        source_color = self.scene_color
        for index, effect in enumerate(effects):
            last = index == len(effects) - 1
            target = None if last else self._ping_fbos[index % len(self._ping_fbos)]
            self._apply_effect(effect, source_color, target, self.scene_depth, camera, size)
            if target is not None:
                source_color = self._ping_textures[index % len(self._ping_textures)]

        self.ctx.viewport = viewport
        # UI and other screen-space drawables sit on top of the processed
        # camera image and are never included in its effects. Bypass world
        # depth here so camera projection and geometry cannot clip the overlay.
        self.ctx.disable(moderngl.DEPTH_TEST)
        for renderable in screen_objects:
            renderable.render(uniforms=screen_uniforms, samplers=screen_samplers)
        self.ctx.enable(moderngl.DEPTH_TEST)

    def release(self):
        self._release_targets()
        for vao in self._vaos.values():
            vao.release()
        self._vaos.clear()
