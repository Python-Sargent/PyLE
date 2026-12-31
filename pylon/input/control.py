"""Action based keyboard and controller input.

The application owns the Pygame event queue and passes each frame's events to
``InputManager.update``. Bindings are read after those events have been
processed, so games can combine button, axis, hat, and user-defined sources
under the same named actions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Optional, Protocol

import pygame


DeviceId = Optional[int]


class InputSource(Protocol):
    """A user-defined source can be bound by implementing ``read(manager)``."""

    def read(self, manager: "InputManager") -> float:
        """Return a value in the range -1.0 to 1.0 (or 0.0 to 1.0)."""


@dataclass(frozen=True)
class Key:
    key: int
    modifiers: Optional[int] = None

    def read(self, manager: "InputManager") -> float:
        if self.modifiers is not None and manager.modifiers & self.modifiers != self.modifiers:
            return 0.0
        return float(self.key in manager._keys_down)


@dataclass(frozen=True)
class Button:
    """A joystick/gamepad button; ``controller=None`` matches any device."""

    button: int
    controller: DeviceId = None

    def __post_init__(self):
        if self.button < 0:
            raise ValueError("button index cannot be negative")

    def read(self, manager: "InputManager") -> float:
        return float(manager._controller_button(self.controller, self.button))


@dataclass(frozen=True)
class MouseButton:
    """A mouse button number, using Pygame's 1-based button numbering."""

    button: int

    def __post_init__(self):
        if self.button < 1:
            raise ValueError("mouse button numbers start at 1")

    def read(self, manager: "InputManager") -> float:
        return float(self.button in manager._mouse_buttons)


@dataclass(frozen=True)
class Axis:
    """A joystick/gamepad axis binding.

    ``direction`` selects positive or negative travel. ``None`` preserves the
    signed axis value. ``absolute`` is useful for devices whose input should
    activate in either direction. SDL trigger axes that report -1..1 can use
    ``direction=1`` and ``rest=-1``; triggers reporting 0..1 use ``rest=0``.
    """

    axis: int
    controller: DeviceId = None
    direction: Optional[int] = None
    deadzone: Optional[float] = None
    absolute: bool = False
    rest: float = 0.0
    invert: bool = False
    scale: float = 1.0

    def __post_init__(self):
        if self.axis < 0:
            raise ValueError("axis index cannot be negative")
        if self.direction not in (None, -1, 1):
            raise ValueError("direction must be -1, 1, or None")
        if self.deadzone is not None and not 0.0 <= self.deadzone < 1.0:
            raise ValueError("deadzone must be in the range [0, 1)")

    def read(self, manager: "InputManager") -> float:
        raw = manager._controller_axis(self.controller, self.axis)
        if raw is None:
            return 0.0
        value = raw - self.rest
        if self.invert:
            value = -value
        if self.absolute:
            value = abs(value)
        elif self.direction == -1:
            value = max(0.0, -value)
        elif self.direction == 1:
            value = max(0.0, value)
        value = max(-1.0, min(1.0, value * self.scale))
        deadzone = manager.deadzone if self.deadzone is None else self.deadzone
        magnitude = abs(value)
        if magnitude <= deadzone:
            return 0.0
        # Rescale the active range so the deadzone does not reduce the maximum.
        magnitude = (magnitude - deadzone) / (1.0 - deadzone)
        return (-magnitude if value < 0 else magnitude)


@dataclass(frozen=True)
class Hat:
    """A joystick D-pad/hat direction, expressed as an (x, y) pair."""

    direction: tuple[int, int]
    hat: int = 0
    controller: DeviceId = None

    def __post_init__(self):
        if self.hat < 0:
            raise ValueError("hat index cannot be negative")
        if self.direction not in ((-1, 0), (1, 0), (0, -1), (0, 1),
                                  (-1, -1), (-1, 1), (1, -1), (1, 1)):
            raise ValueError("hat direction must contain -1, 0, or 1 and cannot be (0, 0)")

    def read(self, manager: "InputManager") -> float:
        return float(manager._controller_hat(self.controller, self.hat) == self.direction)


# Explicit names are convenient for callers and preserve the names introduced
# in the initial input work.
class ControllerAxis(Axis):
    """Compatibility spelling using ``(controller, axis, direction)`` order."""

    def __init__(self, controller: DeviceId, axis: int, direction: Optional[int] = None, **options):
        super().__init__(axis=axis, controller=controller, direction=direction, **options)


class ControllerButton(Button):
    """Compatibility spelling using ``(controller, button)`` order."""

    def __init__(self, controller: DeviceId, button: int):
        super().__init__(button=button, controller=controller)


HatDirection = Hat


@dataclass
class _ActionState:
    value: float = 0.0
    previous: float = 0.0

    @property
    def down(self) -> bool:
        return abs(self.value) > 0.0

    @property
    def pressed(self) -> bool:
        return not self.previous and self.down

    @property
    def released(self) -> bool:
        return bool(self.previous) and not self.down


@dataclass
class _Action:
    name: str
    bindings: list[Any] = field(default_factory=list)
    state: _ActionState = field(default_factory=_ActionState)


class InputMap:
    """Named actions and bindings that can be reused in an input context."""

    def __init__(self):
        self.actions: dict[str, _Action] = {}

    def add_action(self, name: str) -> _Action:
        if name not in self.actions:
            self.actions[name] = _Action(name)
        return self.actions[name]

    def bind(self, name: str, source: Any) -> Any:
        """Bind an input source, or a callable/readable custom source, to an action."""
        if not isinstance(name, str) or not name:
            raise ValueError("action name must be a non-empty string")
        if not (callable(source) or callable(getattr(source, "read", None))):
            raise TypeError("input source must be callable or implement read(manager)")
        self.add_action(name).bindings.append(source)
        return source

    def unbind(self, name: str, source: Any = None) -> None:
        action = self.actions.get(name)
        if action is None:
            return
        if source is None:
            action.bindings.clear()
        else:
            action.bindings[:] = [binding for binding in action.bindings if binding is not source]

    def get_bindings(self, name: str) -> tuple[Any, ...]:
        action = self.actions.get(name)
        return tuple(action.bindings) if action else ()


class InputContext(InputMap):
    """An input map that can be activated/deactivated as a group."""

    def __init__(self, name: str, *, enabled: bool = True, priority: int = 0):
        super().__init__()
        self.name = name
        self.enabled = enabled
        self.priority = priority

    def activate(self) -> None:
        self.enabled = True

    def deactivate(self) -> None:
        self.enabled = False


@dataclass(frozen=True)
class ControllerInfo:
    instance_id: int
    name: str
    device_index: Optional[int] = None


class InputManager(InputMap):
    """Read Pygame input and expose named action state.

    Pass the complete event batch from the application's one event-queue read
    to ``update`` once each frame. Joystick state is sampled after processing
    that batch. Custom sources may implement ``read(manager)`` or be callables
    that accept the manager.
    """

    def __init__(self, *, deadzone: float = 0.15, context: Any = None,
                 auto_open_controllers: bool = True):
        super().__init__()
        if not 0.0 <= deadzone < 1.0:
            raise ValueError("deadzone must be in the range [0, 1)")
        self.deadzone = deadzone
        self.app_context = context
        self.contexts: dict[str, InputContext] = {}
        self.controllers: dict[int, pygame.joystick.Joystick] = {}
        self._controller_indices: dict[int, int] = {}
        self._keys_down: set[int] = set()
        self._mouse_buttons: set[int] = set()
        self.modifiers = 0
        self._device_buttons: dict[tuple[int, int], bool] = {}
        self._device_axes: dict[tuple[int, int], float] = {}
        self._device_hats: dict[tuple[int, int], tuple[int, int]] = {}
        self._auto_open_controllers = auto_open_controllers
        if pygame.joystick.get_init() is False:
            pygame.joystick.init()
        if auto_open_controllers:
            for device_index in range(pygame.joystick.get_count()):
                self._open_controller(device_index)

    def add_context(self, context: InputContext) -> InputContext:
        if not isinstance(context, InputContext):
            raise TypeError("context must be an InputContext")
        self.contexts[context.name] = context
        return context

    def new_context(self, name: str, *, enabled: bool = True,
                    priority: int = 0) -> InputContext:
        return self.add_context(InputContext(name, enabled=enabled, priority=priority))

    def new_action(self, name: str) -> _Action:
        """Create an action explicitly (normally ``bind`` creates it as needed)."""
        return self.add_action(name)

    def bind(self, name: str, source: Any, *, context: Optional[str] = None) -> Any:
        if context is None:
            return super().bind(name, source)
        try:
            return self.contexts[context].bind(name, source)
        except KeyError as error:
            raise KeyError(f"unknown input context: {context}") from error

    def get_bindings(self, name: str, *, context: Optional[str] = None) -> tuple[Any, ...]:
        if context is None:
            return super().get_bindings(name)
        item = self.contexts.get(context)
        return item.get_bindings(name) if item else ()

    def update(self, events: Iterable[pygame.event.Event]) -> None:
        """Consume already-retrieved Pygame events and refresh action states."""
        for event in events:
            if event.type == pygame.KEYDOWN:
                self._keys_down.add(event.key)
                self.modifiers = getattr(event, "mod", pygame.key.get_mods())
            elif event.type == pygame.KEYUP:
                self._keys_down.discard(event.key)
                self.modifiers = getattr(event, "mod", pygame.key.get_mods())
            elif event.type == pygame.WINDOWFOCUSLOST:
                self._keys_down.clear()
                self._mouse_buttons.clear()
                self.modifiers = 0
            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._mouse_buttons.add(event.button)
            elif event.type == pygame.MOUSEBUTTONUP:
                self._mouse_buttons.discard(event.button)
            elif event.type == pygame.JOYDEVICEADDED and self._auto_open_controllers:
                self._open_controller(event.device_index)
            elif event.type == pygame.JOYDEVICEREMOVED:
                self._close_controller(event.instance_id)
            elif event.type == pygame.JOYBUTTONDOWN:
                self._device_buttons[(event.instance_id, event.button)] = True
            elif event.type == pygame.JOYBUTTONUP:
                self._device_buttons[(event.instance_id, event.button)] = False
            elif event.type == pygame.JOYAXISMOTION:
                self._device_axes[(event.instance_id, event.axis)] = max(-1.0, min(1.0, event.value))
            elif event.type == pygame.JOYHATMOTION:
                self._device_hats[(event.instance_id, event.hat)] = tuple(event.value)

        for action in self._all_actions():
            action.state.previous = action.state.down
            values = [self._read_source(source) for source in action.bindings]
            action.state.value = max(values, key=abs, default=0.0)

    def down(self, name: str) -> bool:
        return self._state(name).down

    def pressed(self, name: str) -> bool:
        return self._state(name).pressed

    def released(self, name: str) -> bool:
        return self._state(name).released

    def value(self, name: str) -> float:
        return self._state(name).value

    def controller_list(self) -> tuple[ControllerInfo, ...]:
        return tuple(ControllerInfo(instance_id, joy.get_name(), self._controller_indices.get(instance_id))
                     for instance_id, joy in self.controllers.items())

    def open_controller(self, device_index: int) -> Optional[ControllerInfo]:
        """Open a controller by its current device index, if possible."""
        self._open_controller(device_index)
        for instance_id, index in self._controller_indices.items():
            if index == device_index:
                return ControllerInfo(instance_id, self.controllers[instance_id].get_name(), index)
        return None

    def close_controller(self, instance_id: int) -> None:
        """Close a controller using its stable instance ID."""
        self._close_controller(instance_id)

    def close(self) -> None:
        for instance_id in tuple(self.controllers):
            self._close_controller(instance_id)

    def _state(self, name: str) -> _ActionState:
        action = self.actions.get(name)
        if action is not None:
            return action.state
        for context in sorted(self.contexts.values(), key=lambda item: item.priority, reverse=True):
            if context.enabled and name in context.actions:
                return context.actions[name].state
        return _ActionState()

    def _all_actions(self) -> list[_Action]:
        actions = list(self.actions.values())
        for context in sorted(self.contexts.values(), key=lambda item: item.priority, reverse=True):
            if context.enabled:
                actions.extend(context.actions.values())
            else:
                for action in context.actions.values():
                    action.state.previous = action.state.down
                    action.state.value = 0.0
        return actions

    def _read_source(self, source: Any) -> float:
        try:
            result = source.read(self) if callable(getattr(source, "read", None)) else source(self)
            result = float(result)
        except (TypeError, ValueError):
            return 0.0
        if result != result:  # NaN
            return 0.0
        return max(-1.0, min(1.0, result))

    def _open_controller(self, device_index: int) -> None:
        try:
            joystick = pygame.joystick.Joystick(device_index)
            if not joystick.get_init():
                joystick.init()
            instance_id = joystick.get_instance_id()
            self.controllers[instance_id] = joystick
            self._controller_indices[instance_id] = device_index
        except pygame.error:
            # A device can disappear between the add event and opening it.
            return

    def _close_controller(self, instance_id: int) -> None:
        joystick = self.controllers.pop(instance_id, None)
        self._controller_indices.pop(instance_id, None)
        if joystick is not None:
            joystick.quit()
        self._device_buttons = {key: value for key, value in self._device_buttons.items() if key[0] != instance_id}
        self._device_axes = {key: value for key, value in self._device_axes.items() if key[0] != instance_id}
        self._device_hats = {key: value for key, value in self._device_hats.items() if key[0] != instance_id}

    def _matching_ids(self, controller: DeviceId) -> tuple[int, ...]:
        if controller is not None:
            return (controller,) if controller in self.controllers else ()
        return tuple(self.controllers)

    def _controller_button(self, controller: DeviceId, button: int) -> bool:
        for instance_id in self._matching_ids(controller):
            joy = self.controllers[instance_id]
            if button < joy.get_numbuttons() and joy.get_button(button):
                return True
            if self._device_buttons.get((instance_id, button), False):
                return True
        return False

    def _controller_axis(self, controller: DeviceId, axis: int) -> Optional[float]:
        values = []
        for instance_id in self._matching_ids(controller):
            joy = self.controllers[instance_id]
            if axis < joy.get_numaxes():
                values.append(float(joy.get_axis(axis)))
            elif (instance_id, axis) in self._device_axes:
                values.append(self._device_axes[(instance_id, axis)])
        return max(values, key=abs) if values else None

    def _controller_hat(self, controller: DeviceId, hat: int) -> tuple[int, int]:
        for instance_id in self._matching_ids(controller):
            joy = self.controllers[instance_id]
            if hat < joy.get_numhats():
                value = tuple(joy.get_hat(hat))
            else:
                value = self._device_hats.get((instance_id, hat), (0, 0))
            if value != (0, 0):
                return value
        return (0, 0)
