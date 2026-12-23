#version 330

in vec3 vert_pos;
in vec2 vert_uv;
out vec3 frag_pos;
out vec2 frag_uv;

void main() {
    gl_Position = vec4(vert_pos, 1.0);
    frag_pos = vert_pos;
    frag_uv = vert_uv;
}