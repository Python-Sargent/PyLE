#version 330

uniform vec2 viewport_size;
uniform vec2 position;
uniform vec2 size;

in vec2 vert_pos;
in vec2 vert_uv;
out vec2 frag_uv;

void main() {
    vec2 pixel = position + vert_pos * size;
    vec2 clip = vec2(
        pixel.x / viewport_size.x * 2.0 - 1.0,
        1.0 - pixel.y / viewport_size.y * 2.0
    );
    gl_Position = vec4(clip, 0.0, 1.0);
    frag_uv = vert_uv;
}
