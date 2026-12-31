#version 330

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;
uniform sampler2D heightmap;
uniform float height_scale;

in vec3 vert_pos;
in vec2 vert_uv;
in vec3 vert_normal;

out vec3 frag_pos;
out vec2 frag_uv;

void main() {
    float height = texture(heightmap, vert_uv).r * height_scale;
    vec3 displaced_pos = vert_pos + normalize(vert_normal) * height;
    vec4 world_pos = model * vec4(displaced_pos, 1.0);
    gl_Position = projection * view * world_pos;
    frag_pos = world_pos.xyz;
    frag_uv = vert_uv;
}
