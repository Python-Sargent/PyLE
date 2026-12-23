# Structure (This is planned, some packages are still a WIP)
* [PyLE DEV](#development): Development and testing
    * Error Checking: Testing exception handling
* [PyLE Driver](#driver): Rendering/App APIs
    * render: ModernGL Pipeline
        * Pygame >> ModernGL conversion
        * Screenspace/Worldspace shaders
        * Post processing shaders
    * audio: Pygame mixer and other audio components
    * app: App APIs and integration
        * DiscordRPC
    * net: networking for p2p and server/client frameworks
* [Pylon](#pylon): Core Engine components
    * Config: Configuration and settings APIs
    * Resource Loading: Preloading, Caching
    * Input/capture: Textinput, Control, and Video/Audio capture
    * Logging: Debug, etc.
    * Menu: Basic menu functionality, html5-like element interaction. example: Shaders for hover/click

# Planning

## Development

### Error Checking
Error checking allows you to ensure exception handling works properly, and that traceback makes logical sense.

## Driver

### Render
Rendering is handled by ModernGL, pygame surfaces can be converted to texes and applied in with shaders to vertex matrices with UVs provided by the surface rect property.

### Audio
Pygame mixer should handle most of this just fine, might implement audio effects and env interaction later.

### App
DiscordRPC for rich presence defined by games

### Net
Networking framework for syncing and communication

## Pylon

### Config
Configuration APIs for packages, optional modules, and games. Allows for different types of configs.

### Resource loading
Asset preloading and caching, shaders, textures, surfaces, sounds, etc.

### Input/Capture
Input and data capture including:
* Controls (Keyboard/Controller)
* Textinput, typing in text to forms
* Capture, audio from mics, video from webcams, etc. (IMPLEMENT PERMISSION WARNINGS)

### Logging
Debugging and logging API

### Menu
Interaction API frameworks for simple interaction and html5-like reactive elements.
* Tooltips
* Buttons
* Markdown
* Icons
* etc.