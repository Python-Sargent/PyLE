"""Pygame-font-backed screen and world text renderables."""

from array import array
from os import PathLike, fspath

import moderngl
import pygame

from pyle_driver.render.graphics import TextShader, WorldTextShader
from pyle_driver.render.pipeline import Renderable


_TEXT_SHADER = TextShader()
_WORLD_TEXT_SHADER = WorldTextShader()
_TEXT_QUAD = array(
    "f",
    (
        0.0, 0.0, 0.0, 1.0,
        1.0, 0.0, 1.0, 1.0,
        1.0, 1.0, 1.0, 0.0,
        0.0, 0.0, 0.0, 1.0,
        1.0, 1.0, 1.0, 0.0,
        0.0, 1.0, 0.0, 0.0,
    ),
)


def _rgba(color):
    values = tuple(color)
    if len(values) == 3:
        values += (255,)
    if len(values) != 4:
        raise ValueError("text color must have three or four components")
    return tuple(float(value) / 255.0 for value in values)


class TextRenderable(Renderable):
    """A screen-space or world-space text object rendered from a Pygame font.

    In screen space, ``position`` is in pixels from the viewport's top-left.
    In world space, it is a point on the XY plane and the text extends toward
    positive X and Y. ``world_size`` sets the plane's width and height in world
    units; by default its height is one world unit and its width follows the
    rendered text's aspect ratio. Call ``set_text()`` to update the glyph
    texture in place.
    """

    def __init__(
        self,
        renderer,
        text,
        font=None,
        font_size=24,
        *,
        position=None,
        color=(255, 255, 255, 255),
        antialias=True,
        background=None,
        space="screen",
        world_size=None,
    ):
        if not pygame.font.get_init():
            pygame.font.init()
        if isinstance(font, (str, bytes, PathLike)) or font is None:
            font_path = None if font is None else fspath(font)
            self.font = pygame.font.Font(font_path, font_size)
        elif hasattr(font, "render"):
            self.font = font
        else:
            raise TypeError("font must be a Pygame Font, font path, or None")

        self.space = str(space).lower()
        if self.space not in ("screen", "world"):
            raise ValueError("space must be 'screen' or 'world'")
        self.text = ""
        self.position = self._coerce_position(position)
        self.color = _rgba(color)
        self.antialias = bool(antialias)
        self.background = background
        self.text_size = (0.0, 0.0)
        self.texture = None
        self.world_size = self._coerce_world_size(world_size)

        ctx = renderer.ctx
        self.vertex_buffer = ctx.buffer(data=_TEXT_QUAD)
        super().__init__(
            renderer,
            _TEXT_SHADER if self.space == "screen" else _WORLD_TEXT_SHADER,
            self.vertex_buffer,
            "2f 2f",
            ("vert_pos", "vert_uv"),
            6,
            uniforms={
                "position": self.position,
                "size": self._current_size(),
                "tint": self.color,
                **({"viewport_size": (1.0, 1.0)} if self.space == "screen" else {}),
            },
            samplers={},
        )
        self.set_text(text)

    def _coerce_position(self, position):
        expected = 2 if self.space == "screen" else 3
        if position is None:
            return (0.0,) * expected
        if len(position) != expected:
            raise ValueError(f"{self.space} text position needs {expected} components")
        return tuple(float(value) for value in position)

    @staticmethod
    def _coerce_world_size(size):
        if size is None:
            return None
        if len(size) != 2 or float(size[0]) <= 0 or float(size[1]) <= 0:
            raise ValueError("world_size must contain positive width and height")
        return (float(size[0]), float(size[1]))

    def _current_size(self):
        if self.space == "screen":
            return self.text_size
        if self.world_size is not None:
            return self.world_size
        width, height = self.text_size
        return (height / width if width else 0.0, 1.0 if height else 0.0)

    def _make_texture(self, text):
        if text:
            surface = self.font.render(
                text,
                self.antialias,
                (255, 255, 255),
                self.background,
            )
            self.text_size = tuple(float(value) for value in surface.get_size())
        else:
            surface = pygame.Surface((1, 1), pygame.SRCALPHA, 32)
            surface.fill((0, 0, 0, 0))
            self.text_size = (0.0, 0.0)

        pixels = pygame.image.tobytes(surface, "RGBA", True)
        texture = self.renderer.ctx.texture(surface.get_size(), 4, pixels, alignment=1)
        texture.filter = (moderngl.LINEAR, moderngl.LINEAR)
        texture.repeat_x = False
        texture.repeat_y = False
        return texture

    def set_text(self, text):
        if self._released:
            raise RuntimeError("Cannot update a released TextRenderable")
        text = str(text)
        if text == self.text and self.texture is not None:
            return self

        new_texture = self._make_texture(text)
        old_texture = self.texture
        self.texture = new_texture
        self.text = text
        self.uniforms["size"] = self._current_size()
        self.samplers["tex"] = self.texture
        if old_texture is not None:
            old_texture.release()
        return self

    def set_position(self, position):
        self.position = self._coerce_position(position)
        self.uniforms["position"] = self.position
        return self

    def set_world_size(self, size):
        if self.space != "world":
            raise RuntimeError("set_world_size() is only available for world text")
        self.world_size = self._coerce_world_size(size)
        self.uniforms["size"] = self._current_size()
        return self

    def set_color(self, color):
        self.color = _rgba(color)
        self.uniforms["tint"] = self.color
        return self

    def set_font(self, font, font_size=24):
        if self._released:
            raise RuntimeError("Cannot update a released TextRenderable")
        if isinstance(font, (str, bytes, PathLike)) or font is None:
            font_path = None if font is None else fspath(font)
            new_font = pygame.font.Font(font_path, font_size)
        elif hasattr(font, "render"):
            new_font = font
        else:
            raise TypeError("font must be a Pygame Font, font path, or None")
        self.font = new_font
        new_texture = self._make_texture(self.text)
        old_texture = self.texture
        self.texture = new_texture
        self.uniforms["size"] = self._current_size()
        self.samplers["tex"] = self.texture
        if old_texture is not None:
            old_texture.release()
        return self

    def render(self, uniforms=None, samplers=None):
        viewport = self.renderer.ctx.viewport
        values = dict(uniforms or {})
        if self.space == "screen":
            values["viewport_size"] = (float(viewport[2]), float(viewport[3]))
        self.renderer.ctx.enable(moderngl.BLEND)
        self.renderer.ctx.blend_func = (
            moderngl.SRC_ALPHA,
            moderngl.ONE_MINUS_SRC_ALPHA,
        )
        super().render(uniforms=values, samplers=samplers)

    def release(self):
        if self._released:
            return
        super().release()
        if self.texture is not None:
            self.texture.release()
            self.texture = None
        self.vertex_buffer.release()
