#version 330

uniform vec3 position;
uniform vec2 size;
uniform mat4 view;
uniform mat4 projection;

in vec2 vert_pos;
in vec2 vert_uv;
out vec2 frag_uv;

void main() {
    vec3 world_position = position + vec3(vert_pos * size, 0.0);
    gl_Position = projection * view * vec4(world_position, 1.0);
    // Texture upload is flipped for OpenGL; invert V so text reads upright
    // on the world plane whose positive Y axis points upward.
    frag_uv = vec2(vert_uv.x, 1.0 - vert_uv.y);
}
