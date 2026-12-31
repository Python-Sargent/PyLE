#version 330

uniform mat4 model;
uniform mat4 view;
uniform mat4 projection;

in vec3 vert_pos;
in vec2 vert_uv;
in vec3 vert_normal;

out vec3 frag_normal;
out vec2 frag_uv;

void main() {
    gl_Position = projection * view * model * vec4(vert_pos, 1.0);
    frag_normal = normalize(mat3(transpose(inverse(model))) * vert_normal);
    frag_uv = vert_uv;
}
