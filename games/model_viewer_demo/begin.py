# ./games/model_viewer_demo/begin.py
# Gameloop handling for PyLE Demo: Model Viewer

import pygame
from pylon.logger.log import LogLevel
from pyle_driver.render import effects, graphics, material, pipeline, postprocess, text
from pyle_driver.render.camera import Camera, DirectionalLight, PointLight
from pylon.resource import texture, model, audio, cache
from pylon.input import control
from os.path import dirname, abspath, join
from moderngl import DEPTH_TEST, TRIANGLE_STRIP
from array import array
import glm
import pywavefront
from pygame.display import flip as swap_buffer
import math
import debug_hud

def start_game(context, pyg, mgl):
    mgl.ctx.enable(DEPTH_TEST)
    main_scene = pipeline.RenderScene(mgl.ctx)
    main_scene.ambient_light = (0.01, 0.01, 0.01)
    main_scene.resolve_shader(graphics.WavefrontMaterialShader())

    #main_scene._shadow_size = 256

    dbg_hud = debug_hud.DebugHUD(context.logger)

    input_manager = control.InputManager(context=context)

    # Dualshock layout
    # left stick: x = a0, y = a1
    # right stick: x = a3, y = a4
    # left trigger: a2
    # right trigger: a5

    input_manager.bind("quit", control.Key(pygame.K_ESCAPE))

    input_manager.bind("left_stick_x", control.Axis(0, 0))
    input_manager.bind("left_stick_y", control.Axis(1, 0))
    input_manager.bind("left_trigger", control.Axis(2, 0, direction=1))

    input_manager.bind("right_stick_x", control.Axis(3, 0))
    input_manager.bind("right_stick_y", control.Axis(4, 0))
    input_manager.bind("right_trigger", control.Axis(5, 0, direction=1))

    width, height = pyg.window.window.get_size()
    camera = Camera(
        position=(1.0, 3.0, 6.0),
        aspect=width / height,
        near=0.5
    )
    camera.add_effect(effects.DepthOfField(focus_range=8))
    camera.add_effect(effects.MotionBlur())
    key_light = DirectionalLight(
        direction=(-0.5, 1.0, 0.6),
        color=(1.0, 0.94, 0.82),
        intensity=1.0,
    )
    back_light = DirectionalLight(
        direction=(0, -0.2, -2),
        color=(1.0, 0.94, 0.82),
        intensity=0.5,
    )
    main_scene.add_light(key_light)
    main_scene.add_light(back_light)

    cam_light = PointLight(
        position=(0, 0, 0),
        color=(1.0, 1.0, 1.0),
        intensity=0.3,
    )

    test_path = "assets/dev/test.png"
    box_path = "assets/dev/box.obj"

    resource_cache = cache.ResourceCache()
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

    fps_label = text.TextRenderable(main_scene.renderer, "FPS: ?", font_size=12)
    fps_label.set_position((width-fps_label.text_size[0], 0))
    fps_label = main_scene.add_object(fps_label)

    context.logger.log("Starting viewer!", LogLevel.INFO)

    elapsed = 0

    while True:
        events = pygame.event.get()
        if any(ev.type == pygame.QUIT for ev in events) or input_manager.pressed("quit"):
            context.logger.log("Quitting viewer...", LogLevel.INFO)
            return
        input_manager.update(events)

        delta = pyg.clock.tick(60)
        elapsed += delta

        dx = input_manager.value("left_stick_x")
        dz = input_manager.value("left_stick_y")

        down = input_manager.value("left_trigger")
        up = input_manager.value("right_trigger")
        dy = up - down

        fps_label.set_text("FPS: " + str(int(pyg.clock.get_fps())))
        fps_label.set_position((width-fps_label.text_size[0], 0))

        yaw = input_manager.value("right_stick_x")
        pitch = input_manager.value("right_stick_y")

        seconds = delta / 1000.0
        camera.rotate_local_clamped(
            yaw=-yaw * math.pi * seconds,
            pitch=-pitch * math.pi * seconds,
        )
        camera.move_offset_world(x=dx * 5.0 * seconds, y=dy * 5.0 * seconds, z=dz * 5.0 * seconds, offset_axes=('z', 'x'))

        cam_light.set_position(camera.position)
        

        for dbg_renderable in dbg_hud.get_cached():
            main_scene.remove_object(dbg_renderable)
        for dbg_renderable in dbg_hud.get_debug(main_scene.renderer):
            main_scene.add_object(dbg_renderable)
        
        try:
            mgl.ctx.clear(0.1, 0.1, 0.1, 1.0, depth=1.0)
            main_scene.render(camera=camera, light=cam_light)
        except IndexError as e:
            context.logger.log(e, LogLevel.ERROR)
        
        swap_buffer()
    
