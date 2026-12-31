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
    -1.0, -1.0, 0.0, 0.0, 0.0,
    1.0, -1.0, 0.0, 1.0, 0.0,
    -1.0, 1.0, 0.0, 0.0, 1.0,
    1.0, 1.0, 0.0, 1.0, 1.0,
]

quad_buffer = ctx.buffer(data=array('f', quad))

def surface2tex(surface):
    channels = 4
    new_tex = ctx.texture(surface.get_size(), channels)
    new_tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
    new_tex.swizzle = "BGRA"
    new_tex.write(pygame.transform.flip(surface, False, True).get_view('1'))
    return new_tex

def create_shader(vert_path, frag_path):
    f = open(vert_path, "r")
    vert_raw = f.read()
    f.close()

    f = open(frag_path, "r")
    frag_raw = f.read()
    f.close()
    return ctx.program(vert_raw, frag_raw)

shader_program = create_shader("pyle_dev/quad.vert", "pyle_dev/quad.frag")
quad_vao = ctx.vertex_array(shader_program, [(quad_buffer, '3f 2f', 'vert_pos', 'vert_uv')])

test_tex = surface2tex(img_surface)
shader_program['tex'] = 0
test_tex.use(0)

elapsed = 0

while True:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit()
            sys.exit()

    ctx.screen.use()
    ctx.clear(0.1, 0.1, 0.1, 1.0)

    transform = glm.rotate(math.radians(elapsed/24 % 360), glm.vec3(0, 1, 0)) * glm.scale(glm.vec3(0.7, 0.7, 0.0))
    shader_program['transform'].write(transform.to_bytes())

    quad_vao.render(mode=moderngl.TRIANGLE_STRIP)

    pygame.display.flip()

    elapsed += clock.tick(60)

#test_tex.release() # performs automatically on program end so this is useless, keep in mind for later though
#quad_buffer.release()