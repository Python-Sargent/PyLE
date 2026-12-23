import sys
import math
import time
from array import array
import moderngl
import pygame
import glm

pygame.init()

window = pygame.display.set_mode((16 * 85, 9 * 80), pygame.OPENGL | pygame.DOUBLEBUF)
pygame.display.set_caption("ModernGL Test Window")

clock = pygame.time.Clock()

img_surface = pygame.image.load("assets/dev/test.png").convert_alpha()

ctx = moderngl.create_context()
ctx.screen.use()
ctx.viewport = (0, 0, *window.get_size())

ctx.enable(moderngl.BLEND)
ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA

quad = [
    -1.0, -1.0, 0.0,
    1.0, -1.0, 0.0,
    -1.0, 1.0, 0.0,
    1.0, 1.0, 0.0,
]

quad_buffer = ctx.buffer(data=array('f', quad))

def create_shader(vert_path, frag_path):
    f = open(vert_path, "r")
    vert_raw = f.read()
    f.close()

    f = open(frag_path, "r")
    frag_raw = f.read()
    f.close()
    return ctx.program(vert_raw, frag_raw)

shader_program = create_shader("pyle_dev/screen.vert", "pyle_dev/screen.frag")
quad_vao = ctx.vertex_array(shader_program, [(quad_buffer, '3f', 'vert_pos')])

elapsed = 0

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    ctx.screen.use()
    ctx.clear(0.0, 0.0, 0.0, 1.0)

    quad_vao.render(mode=moderngl.TRIANGLE_STRIP)

    shader_program['time'] = elapsed

    pygame.display.flip()

    elapsed += clock.tick(60)