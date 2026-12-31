#version 330

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;

in vec3 vert_pos;
in vec2 vert_uv;
in vec3 vert_normal;

out vec3 frag_world_pos;
out vec3 frag_world_normal;
out vec2 frag_uv;

void main() {
    vec4 world_pos = model * vec4(vert_pos, 1.0);
    gl_Position = projection * view * world_pos;
    frag_world_pos = world_pos.xyz;
    frag_world_normal = normalize(mat3(transpose(inverse(model))) * vert_normal);
    frag_uv = vert_uv;
}
