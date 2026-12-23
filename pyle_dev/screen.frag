#version 330

uniform int time;

in vec3 frag_pos;
in vec2 frag_uv;
out vec4 f_color;

void main() {
    vec3 rgb_color = vec3(0);
    rgb_color = 0.5 + 0.5*cos((time/60)+frag_pos.xyx+vec3(0, 2, 4));
    f_color = vec4(rgb_color, 1.0);
}