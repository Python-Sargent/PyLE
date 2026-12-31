"""Configuration support for Pylon."""

from .configure import Configuration

global_config = Configuration("pyle_engine.yml")

__all__ = ["Configuration"]
