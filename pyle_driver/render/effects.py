"""Built-in scene and camera post-processing effects."""

from pyle_driver.render.graphics import (
    AmbientOcclusionShader,
    DepthOfFieldShader,
    MotionBlurShader,
)


class PostProcessEffect:
    """A full-screen effect pass. Attach it to a scene or camera."""

    def __init__(self, shader, enabled=True):
        self.shader = shader
        self.enabled = bool(enabled)

    def shader_inputs(self, camera=None):
        return {}


class AmbientOcclusion(PostProcessEffect):
    """Small screen-space depth AO pass, suitable for a first renderer path."""

    def __init__(self, strength=0.45, radius=2.0, enabled=True):
        super().__init__(AmbientOcclusionShader(), enabled)
        self.strength = float(strength)
        self.radius = float(radius)

    def shader_inputs(self, camera=None):
        return {"strength": self.strength, "radius": self.radius}


class DepthOfField(PostProcessEffect):
    """Depth-based camera blur around a focus distance in world units."""

    def __init__(self, focus_distance=8.0, focus_range=3.0, blur_strength=5.0, enabled=True):
        super().__init__(DepthOfFieldShader(), enabled)
        self.focus_distance = float(focus_distance)
        self.focus_range = float(focus_range)
        self.blur_strength = float(blur_strength)

    def shader_inputs(self, camera=None):
        return {
            "near_plane": camera.near if camera is not None else 0.1,
            "far_plane": camera.far if camera is not None else 1000.0,
            "focus_distance": self.focus_distance,
            "focus_range": self.focus_range,
            "blur_strength": self.blur_strength,
        }


class MotionBlur(PostProcessEffect):
    """Camera-motion blur, or blur along an explicitly supplied UV direction."""

    def __init__(self, direction=None, strength=1.0, enabled=True):
        super().__init__(MotionBlurShader(), enabled)
        self.direction = (
            None if direction is None else tuple(float(value) for value in direction)
        )
        self.strength = float(strength)
        if self.direction is not None and len(self.direction) != 2:
            raise ValueError("motion blur direction must contain two values")

    def shader_inputs(self, camera=None):
        direction = self.direction
        if direction is None:
            direction = getattr(camera, "motion_vector", (0.0, 0.0))
        return {"blur_direction": direction, "strength": self.strength}
