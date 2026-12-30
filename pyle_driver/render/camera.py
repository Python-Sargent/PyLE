"""World-space camera and light objects for render-scene uniforms."""

def _glm():
    try:
        import glm
    except ImportError as error:
        raise RuntimeError("Camera requires PyGLM (the 'glm' Python module)") from error
    return glm


def _vec3(value):
    glm = _glm()
    if hasattr(value, "x") and hasattr(value, "y") and hasattr(value, "z"):
        return glm.vec3(value)
    return glm.vec3(*value)


def _tuple3(value):
    value = _vec3(value)
    return (float(value.x), float(value.y), float(value.z))


class Camera:
    """Perspective camera described by world-space position and target."""

    def __init__(
        self,
        position=(0.0, 0.0, 5.0),
        target=(0.0, 0.0, 0.0),
        up=(0.0, 1.0, 0.0),
        *,
        fov_y=60.0,
        aspect=16 / 9,
        near=0.1,
        far=1000.0,
    ):
        self.position = _vec3(position)
        self.target = _vec3(target)
        self.up = _vec3(up)
        self.fov_y = float(fov_y)
        self.aspect = float(aspect)
        self.near = float(near)
        self.far = float(far)
        self.effects = []
        self.motion_vector = (0.0, 0.0)
        self._last_position = None
        self._last_forward = None
        self._validate_projection()

    def _validate_projection(self):
        if self.aspect <= 0.0:
            raise ValueError("camera aspect must be greater than zero")
        if not 0.0 < self.fov_y < 180.0:
            raise ValueError("camera fov_y must be between 0 and 180 degrees")
        if self.near <= 0.0 or self.far <= self.near:
            raise ValueError("camera needs 0 < near < far")

    def resize(self, width, height):
        if width <= 0 or height <= 0:
            raise ValueError("camera viewport dimensions must be positive")
        self.aspect = width / height
        return self

    @property
    def view_matrix(self):
        glm = _glm()
        return glm.lookAt(self.position, self.target, self.up)

    @property
    def projection_matrix(self):
        glm = _glm()
        self._validate_projection()
        return glm.perspective(glm.radians(self.fov_y), self.aspect, self.near, self.far)

    def shader_inputs(self):
        glm = _glm()
        forward = glm.normalize(self.target - self.position)
        right = glm.normalize(glm.cross(forward, self.up))
        camera_up = glm.normalize(glm.cross(right, forward))
        if self._last_position is None:
            self.motion_vector = (0.0, 0.0)
        else:
            position_delta = self.position - self._last_position
            forward_delta = self._last_forward - forward
            motion_x = -glm.dot(position_delta, right) * 0.02
            motion_y = glm.dot(position_delta, camera_up) * 0.02
            motion_x += glm.dot(forward_delta, right) * 0.35
            motion_y += glm.dot(forward_delta, camera_up) * 0.35
            self.motion_vector = (float(motion_x), float(motion_y))
        return {
            "view": self.view_matrix,
            "projection": self.projection_matrix,
            "camera_position": _tuple3(self.position),
        }

    def commit_frame(self):
        glm = _glm()
        self._last_position = glm.vec3(self.position)
        self._last_forward = glm.normalize(self.target - self.position)

    def add_effect(self, effect):
        self.effects.append(effect)
        return effect

    def remove_effect(self, effect):
        self.effects.remove(effect)


class DirectionalLight:
    """Directional light; direction points from a surface toward the light."""

    def __init__(
        self,
        direction=(-0.5, -1.0, -0.5),
        color=(1.0, 1.0, 1.0),
        ambient=(0.12, 0.12, 0.12),
        intensity=1.0,
        shadows=True,
        shadow_map_size=1024,
        shadow_extent=20.0,
    ):
        self.direction = _vec3(direction)
        self.color = _vec3(color)
        self.ambient = _vec3(ambient)
        self.intensity = float(intensity)
        self.shadows = bool(shadows)
        self.shadow_map_size = int(shadow_map_size)
        self.shadow_extent = float(shadow_extent)
        if self.shadow_map_size <= 0 or self.shadow_extent <= 0:
            raise ValueError("shadow map size and extent must be positive")

    def shadow_view_projection(self, center=(0.0, 0.0, 0.0)):
        glm = _glm()
        center = _vec3(center)
        direction = glm.normalize(self.direction)
        up = glm.vec3(0.0, 1.0, 0.0)
        if abs(glm.dot(direction, up)) > 0.98:
            up = glm.vec3(0.0, 0.0, 1.0)
        eye = center + direction * self.shadow_extent * 2.0
        view = glm.lookAt(eye, center, up)
        extent = self.shadow_extent
        projection = glm.ortho(
            -extent,
            extent,
            -extent,
            extent,
            0.1,
            extent * 4.0,
        )
        return projection * view

    def shader_inputs(self):
        return {
            "light_kind": 0,
            "light_position": (0.0, 0.0, 0.0),
            "light_direction": _tuple3(self.direction),
            "light_color": _tuple3(self.color * self.intensity),
            "ambient_light": _tuple3(self.ambient),
            "light_attenuation": (1.0, 0.0, 0.0),
            "has_shadow_map": False,
            "shadow_matrix": _glm().mat4(1.0),
        }


class PointLight:
    """Point light with a world-space position and constant/linear/quadratic attenuation."""

    def __init__(
        self,
        position=(0.0, 2.0, 0.0),
        color=(1.0, 1.0, 1.0),
        ambient=(0.05, 0.05, 0.05),
        intensity=1.0,
        attenuation=(1.0, 0.09, 0.032),
    ):
        self.position = _vec3(position)
        self.color = _vec3(color)
        self.ambient = _vec3(ambient)
        self.intensity = float(intensity)
        self.attenuation = tuple(float(v) for v in attenuation)
        if len(self.attenuation) != 3:
            raise ValueError("attenuation must contain constant, linear, quadratic values")

    def shader_inputs(self):
        return {
            "light_kind": 1,
            "light_position": _tuple3(self.position),
            "light_direction": (0.0, -1.0, 0.0),
            "light_color": _tuple3(self.color * self.intensity),
            "ambient_light": _tuple3(self.ambient),
            "light_attenuation": self.attenuation,
            "has_shadow_map": False,
            "shadow_matrix": _glm().mat4(1.0),
        }
