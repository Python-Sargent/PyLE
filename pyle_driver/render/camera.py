"""World-space camera and light objects for render-scene uniforms."""

import math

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
    """Perspective camera with world position and quaternion orientation.

    Rotation is a PyGLM quaternion. World and camera space use +Y as up, +X as
    right, and -Z as the camera's default forward direction. The XZ plane is
    the horizontal ground plane. ``look_at`` can orient toward a world point.
    """

    def __init__(
        self,
        position=(0.0, 0.0, 5.0),
        rotation=None,
        *,
        fov_y=60.0,
        aspect=16 / 9,
        near=0.1,
        far=1000.0,
    ):
        self.position = _vec3(position)
        glm = _glm()
        self.rotation = glm.quat(1.0, 0.0, 0.0, 0.0) if rotation is None else glm.quat(rotation)
        self._locked_rotation_origin = glm.normalize(self.rotation)
        self._locked_yaw = 0.0
        self._locked_pitch = 0.0
        self._locked_roll = 0.0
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
        orientation = glm.mat4_cast(glm.normalize(self.rotation))
        return glm.inverse(glm.translate(glm.mat4(1.0), self.position) * orientation)

    @property
    def forward(self):
        return _glm().normalize(self.rotation * _glm().vec3(0.0, 0.0, -1.0))

    def look_at(self, target, up=(0.0, 1.0, 0.0)):
        """Rotate this camera to face a world-space target point."""
        glm = _glm()
        direction = _vec3(target) - self.position
        if glm.length(direction) == 0.0:
            raise ValueError("camera target must differ from camera position")
        self.rotation = glm.quatLookAt(glm.normalize(direction), glm.normalize(_vec3(up)))
        return self

    def move_screen(self, right=0.0, up=0.0, forward=0.0):
        """Move along camera-oriented screen axes: right, up, and forward.

        Positive up follows camera-local +Y and positive forward follows -Z.
        These are camera-relative 3D axes, not 2D pixel coordinates.
        """
        glm = _glm()
        camera_delta = glm.vec3(float(right), float(up), -float(forward))
        self.position += self.rotation * camera_delta
        return self

    def move_world(self, x=0.0, y=0.0, z=0.0):
        """Move along world axes; Y is up and XZ is the horizontal plane."""
        glm = _glm()
        self.position += glm.vec3(float(x), float(y), float(z))
        return self

    def move_offset_world(self, x=0.0, y=0.0, z=0.0, *, offset_axes=()):
        """Move in world directions with a yaw-only camera offset on named axes.

        ``offset_axes`` selects which input directions are turned by the
        camera's horizontal heading. Pitch and roll never change this movement;
        world Y remains vertical and horizontal movement stays on the XZ plane.
        This differs from ``move_screen``, which follows the full camera
        orientation.
        """
        glm = _glm()
        axes = {str(axis).lower() for axis in offset_axes}
        if not axes <= {"x", "y", "z"}:
            raise ValueError("offset_axes may only contain 'x', 'y', or 'z'")

        # Derive heading from the camera's right vector. This remains defined
        # when the camera looks nearly straight up or down, where forward's
        # horizontal projection has almost no length.
        camera_right = self.rotation * glm.vec3(1.0, 0.0, 0.0)
        yaw = math.atan2(-float(camera_right.z), float(camera_right.x))
        heading = glm.angleAxis(yaw, glm.vec3(0.0, 1.0, 0.0))
        movement = glm.vec3(0.0)
        for index, (axis, amount) in enumerate((("x", x), ("y", y), ("z", z))):
            direction = glm.vec3(0.0)
            direction[index] = 1.0
            if axis in axes:
                direction = heading * direction
            movement += direction * float(amount)
        self.position += movement
        return self

    def move_local(self, right=0.0, up=0.0, forward=0.0):
        """Compatibility alias for ``move_screen``."""
        return self.move_screen(right, up, forward)

    def move(self, right=0.0, up=0.0, forward=0.0):
        """Legacy world movement; forward is toward world -Z."""
        return self.move_world(right, up, -forward)

    def rotate_local(self, yaw=0.0, pitch=0.0, roll=0.0):
        """Apply yaw, pitch, and roll in radians around camera-local axes."""
        glm = _glm()
        delta = (
            glm.angleAxis(float(yaw), glm.vec3(0.0, 1.0, 0.0))
            * glm.angleAxis(float(pitch), glm.vec3(1.0, 0.0, 0.0))
            * glm.angleAxis(float(roll), glm.vec3(0.0, 0.0, -1.0))
        )
        self.rotation = glm.normalize(self.rotation * delta)
        return self

    def rotate(self, yaw=0.0, pitch=0.0, roll=0.0):
        """Apply yaw, pitch, and roll in radians around fixed world axes.

        Yaw uses world Y, pitch uses world X, and roll uses world Z. Unlike
        ``rotate_local``, these axes do not turn with the camera.
        """
        glm = _glm()
        delta = (
            glm.angleAxis(float(yaw), glm.vec3(0.0, 1.0, 0.0))
            * glm.angleAxis(float(pitch), glm.vec3(1.0, 0.0, 0.0))
            * glm.angleAxis(float(roll), glm.vec3(0.0, 0.0, 1.0))
        )
        self.rotation = glm.normalize(delta * self.rotation)
        return self

    def rotate_local_clamped(
        self, yaw=0.0, pitch=0.0, roll=0.0, *, pitch_limit=1.5533430342749532
    ):
        """Rotate around locked camera-relative axes, keeping angles independent.

        Arguments are radian deltas. Pitch clamps to +/- 89 degrees by default.
        Yaw and pitch updates cannot introduce roll. The locked axes are based
        on the orientation at construction or the last ``reset_rotation_axes``.
        """
        glm = _glm()
        pitch_limit = abs(float(pitch_limit))
        if pitch_limit >= glm.pi() / 2.0:
            raise ValueError("pitch_limit must be less than 90 degrees")

        self._locked_yaw += float(yaw)
        self._locked_pitch = glm.clamp(
            self._locked_pitch + float(pitch), -pitch_limit, pitch_limit
        )
        self._locked_roll += float(roll)
        yaw_q = glm.angleAxis(self._locked_yaw, glm.vec3(0.0, 1.0, 0.0))
        pitch_q = glm.angleAxis(self._locked_pitch, glm.vec3(1.0, 0.0, 0.0))
        roll_q = glm.angleAxis(self._locked_roll, glm.vec3(0.0, 0.0, -1.0))
        self.rotation = glm.normalize(
            self._locked_rotation_origin * yaw_q * pitch_q * roll_q
        )
        return self

    def reset_rotation_axes(self):
        """Anchor locked local rotation to the camera's current orientation."""
        glm = _glm()
        self._locked_rotation_origin = glm.normalize(self.rotation)
        self._locked_yaw = self._locked_pitch = self._locked_roll = 0.0
        return self

    @property
    def projection_matrix(self):
        glm = _glm()
        self._validate_projection()
        return glm.perspective(glm.radians(self.fov_y), self.aspect, self.near, self.far)

    def shader_inputs(self):
        glm = _glm()
        forward = self.forward
        right = glm.normalize(self.rotation * glm.vec3(1.0, 0.0, 0.0))
        camera_up = glm.normalize(self.rotation * glm.vec3(0.0, 1.0, 0.0))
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
        self._last_forward = glm.normalize(self.forward)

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
        intensity=1.0,
        shadows=True,
        shadow_map_size=2048,
        shadow_extent=20.0,
    ):
        self.direction = _vec3(direction)
        self.color = _vec3(color)
        self.intensity = float(intensity)
        self.shadows = bool(shadows)
        self.shadow_map_size = int(shadow_map_size)
        self.shadow_extent = float(shadow_extent)
        if self.shadow_map_size <= 0 or self.shadow_extent <= 0:
            raise ValueError("shadow map size and extent must be positive")

    def set_direction(self, direction):
        """Change the direction this directional light shines from."""
        self.direction = _vec3(direction)
        return self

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
        intensity=1.0,
        attenuation=(1.0, 0.09, 0.032),
    ):
        self.position = _vec3(position)
        self.color = _vec3(color)
        self.intensity = float(intensity)
        self.attenuation = tuple(float(v) for v in attenuation)
        if len(self.attenuation) != 3:
            raise ValueError("attenuation must contain constant, linear, quadratic values")

    def set_position(self, position):
        """Move this point light to a new world-space position."""
        self.position = _vec3(position)
        return self

    def shader_inputs(self):
        return {
            "light_kind": 1,
            "light_position": _tuple3(self.position),
            "light_direction": (0.0, -1.0, 0.0),
            "light_color": _tuple3(self.color * self.intensity),
            "light_attenuation": self.attenuation,
            "has_shadow_map": False,
            "shadow_matrix": _glm().mat4(1.0),
        }
