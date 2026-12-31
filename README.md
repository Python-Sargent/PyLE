# PyLE
Python Light Engine, a game engine built with PygameCE and ModernGL.
Plans for a lightweight networking stack and other various features, see ROADMAP.md

## Requirements
Performance varies by game, you should at least be able to run the test files in pyle_dev at a reasonable framerate.

* Python 3+
* OpenGL support

Python Modules:
* PIP (pip), to install other modules
* PygameCE (pygame-ce)
* PyGLM (pyglm)
* PyWavefront (pywavefront), to load .obj models

## How to Run
PyLE is setup with a minimal [setuptools](https://setuptools.pypa.io/en/latest/userguide/quickstart.html) installation. 

### Building for Development
Use the editable mode for development:
```shell
pip install --editable .
```
This installs the project without copying files to your interpreters directory, allowing you to edit and run without having to reinstall.

### Building for Production
Please read setuptools documentation if you intend to run PyLE in production mode. Especially as it is not currently setup/tested to do so.

### Games
Games should be put in the `games/` directory for the purpose of organization. There's a demo game there for reference. When PyLE is installed you can just run game files from the interpretor you installed it to. I.e:
```shell
python games/flight_sim_demo/init.py
```

## License and AI Disclaimer
LICENSE is MIT. Free  LLM/Generative models may be used in a limited capacity to test, debug, or verify code. Or to help design APIs that are otherwise too complicated to build entirely myself. Assets, docs, and the majority of the codebase is human-made. If a section of code is created with a generative tool, it will be marked as such. Directories with DISCLAIMER.md may have higher usage of AI which will be described in that markdown.

## Notes
TL;DR: Pygame is effectively deprecated, please use PygameCE.

This project uses PygameCE, not Pygame (classic). This is due to PygameCE being more actively developed. If you don't want to use PygameCE for any reason, you should generally be able to run Pygame in its place barring usage of totally new pygame-ce features, however there are no guaruntees that it will work properly even if the apis used are available with both.

For users of Python installations that disallow usage of PIP (for example, ARCH based distros), you will have to create a virtual environment. Once created you can use PIP as usual and install PygameCE and the other requirements.

## Engine Core
PyLE engine is built with the package/subpackage model. Pylon is the core engine, and PyLE Driver is the moderngl/app interface.

See ROADMAP.md and PLAN.md for more information on the engine structure and planned features.