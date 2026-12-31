#version 330

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;

in vec3 vert_pos;
in vec2 vert_uv;

out vec3 frag_pos;
out vec2 frag_uv;

void main() {
    vec4 world_pos = model * vec4(vert_pos, 1.0);
    gl_Position = projection * view * world_pos;
    frag_pos = world_pos.xyz;
    frag_uv = vert_uv;
}
