#version 330

uniform mat4 model;
uniform mat4 light_view_projection;
in vec3 vert_pos;

void main() {
    gl_Position = light_view_projection * model * vec4(vert_pos, 1.0);
}
