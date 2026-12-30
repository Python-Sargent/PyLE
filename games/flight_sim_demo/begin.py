# ./games/flight_sim_demo/begin.py
# Gameloop handling for PyLE Demo: Flight Sim

import pygame
from pylon.logger.log import LogLevel
from pyle_driver.render import pipeline
from pyle_driver.render import graphics
from pyle_driver.render import material
from pyle_driver.render import Camera, DirectionalLight
from pylon.resource import texture
from pylon.resource import cache
from os.path import dirname, abspath, join
from moderngl import DEPTH_TEST, TRIANGLE_STRIP
from array import array
import glm
import pywavefront
from pygame.display import flip as swap_buffer
import math

def start_game(context, pyg, mgl):
    mgl.ctx.enable(DEPTH_TEST)
    main_scene = pipeline.RenderScene(mgl.ctx)
    main_scene.resolve_shader(graphics.WavefrontMaterialShader())

    width, height = pyg.window.window.get_size()
    camera = Camera(
        position=(0.0, 3.0, 6.0),
        target=(0.0, 0.0, 0.0),
        aspect=width / height,
    )
    key_light = DirectionalLight(
        direction=(-0.5, 1.0, 0.6),
        color=(1.0, 0.94, 0.82),
        ambient=(0.02, 0.02, 0.02),
        intensity=1.0,
    )

    thing_path = join(dirname(abspath(__file__)), "resources/thing.png")
    test_path = "assets/dev/test.png"
    box_path = "assets/dev/box.obj"

    resource_cache = cache.ResourceCache()
    resource_cache.add_resource(cache.TextureOptions(thing_path, "RGBA", mgl.ctx))
    resource_cache.add_resource(cache.TextureOptions(test_path, "RGBA", mgl.ctx))
    resource_cache.add_resource(cache.ModelOptions(box_path, mgl.ctx, main_scene, None, collect_faces=True))

    resource_cache.load()

    quad_buffer = mgl.ctx.buffer(data=array('f', graphics.VertexShape.Quad))

    transform = glm.mat4(1)

    box_model = resource_cache.get(box_path)
    box_model.set_uniform("model", glm.mat4(1.0))
    main_scene.add_object(box_model)

    floor_model = (
        glm.translate(glm.mat4(1.0), glm.vec3(0.0, -3.0, 0.0))
        * glm.rotate(glm.mat4(1.0), glm.radians(-90.0), glm.vec3(1.0, 0.0, 0.0))
        * glm.scale(glm.mat4(1.0), glm.vec3(10.0, 10.0, 1.0))
    )
    floor = pipeline.Renderable(
        main_scene.renderer,
        graphics.WorldTextureShader(),
        quad_buffer,
        "3f 2f",
        ("vert_pos", "vert_uv"),
        4,
        mode=TRIANGLE_STRIP,
        uniforms={"model": floor_model},
        samplers={"tex": resource_cache.get(test_path)}
    )
    main_scene.add_object(floor)

    test_quad = pipeline.Renderable(
        main_scene.renderer,
        graphics.FlatShader(),
        quad_buffer,
        "3f 2f",
        ("vert_pos", "vert_uv"),
        4,
        mode=TRIANGLE_STRIP,
        uniforms={"transform": transform},
        samplers={"tex": resource_cache.get(thing_path)}
    )

    #main_scene.add_object(test_quad)

    elapsed = 0

    yaw = 0
    pitch = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                context.logger.log("Quitting game...", LogLevel.INFO)
                return
            elif event.type == pygame.MOUSEMOTION and event.buttons[0]:
                yaw -= event.rel[0] * 0.004
                pitch = min(max(pitch + event.rel[1] * 0.004, -math.pi), math.pi)
        
        delta = pyg.clock.tick(60)
        elapsed += delta

        main_scene.get_object(main_scene.get_index(box_model)).uniforms = {"model": camera.view_matrix * glm.rotate(pitch, glm.vec3(1, 0, 0)) * glm.rotate(-yaw, glm.vec3(0, 1, 0))}
        
        #mgl.ctx.start_frame()
        
        try:
            mgl.ctx.clear(0.1, 0.1, 0.1, 1.0, depth=1.0)
            main_scene.render(camera=camera, light=key_light)
        except IndexError as e:
            context.logger.log(e, LogLevel.ERROR)
        
        swap_buffer()
    
