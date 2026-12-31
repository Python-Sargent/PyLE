# Contents
1. Pylon Core
    * Application
        * Context
        * Handler
        * Window
    * Config
    * Input
        * Control
        * Capture
    * Logger
    * Resource
        * Texture
        * Audio
        * Model
        * Cache
2. PyLE Driver
    * App
    * Render
        * Camera
        * Effects
        * Graphics
        * Pipeline
        * Postprocess
        * Builtin Shaders

# Pylon Core

Pylon is the core engine package for PyLE. Pylon handles most of the application facing API infrastructure such as input, and configuration.

## Application

The Application package handles the basic building blocks for interaction with the services that create the application window and draw to it.

### Context

An application context holds neccesary information that is passed to other APIs to allow them to perform application specific actions, such as logging to the app's logger. Or acessing the app's Window object, which holds the app's pygame display window.

#### AppContext

##### AppContext.\_\_init\_\_(**kwargs)
```python
"""kwargs any of: window, logger"""
AppContext.__init__(window: pylon.application.window.Window or Nonetype, logger: pylon.logger.log.Logger) -> None
```

##### AppContext.logger
Logger object instance of `pylon.logger.log.Logger` class.

##### AppContext.window
Window object instance of `pylon.application.window.Window` or `builtin.None`

##### AppContext.set_window(window)
```python
AppContext.set_window(window: pylon.application.window.Window) -> None
```

```
class: AppContext(self: class, window: pylon.application.window.Window or Nonetype, logger: pylon.logger.log.Logger)
attributes: {
    property window: pylon.application.window.Window
    property logger: pylon.logger.log.Logger
    method   set_window(self: class, window: pylon.application.window.Window): classmethod
}
```

### Handler

Handler classes for Pygame and ModernGL interfaces

#### PygameHandler

##### PygameHandler.\_\_init\_\_(context)

##### PygameHandler.clock

##### PygameHandler.app_ctx

##### PygameHandler.window

##### PygameHandler.create_window(options)

### Window

## Config

## Input

## Logger

## Resource

# PyLE Driver

## App

## Render

### Camera

### Effects

### Graphics

### Material

### Pipeline

`RenderScene` accepts multiple lights through `add_light()` or the `lights=`
argument to `render()`. The existing `light=` argument remains available for a
single per-frame light. The built-in Wavefront material shader supports up to
`MAX_SCENE_LIGHTS` lights per scene draw.

```python
scene.add_light(DirectionalLight(direction=(-0.5, 1.0, 0.6)))
scene.add_light(PointLight(position=(2.0, 3.0, 1.0), color=(1.0, 0.4, 0.2)))
scene.render(camera=camera)
```

Wavefront materials with a nonzero emissive color automatically add a point
light at the center of their material section, transformed by the model matrix.
Set `scene.auto_emissive_lighting = False` to disable those generated lights.
If the scene reaches its light limit, explicit lights take precedence over
generated emissive lights. Directional shadow mapping uses the first
shadow-enabled directional light in the scene.

### Postprocess

### Built-in Shaders
