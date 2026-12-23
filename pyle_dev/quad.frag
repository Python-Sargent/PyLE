#version 330

uniform sampler2D tex;

in vec3 frag_pos;
in vec2 frag_uv;
out vec4 f_color;

void main() {
    vec4 tex_color = texture(tex, frag_uv);
    vec3 rgb_color = tex_color.rgb;
    f_color = vec4(rgb_color, tex_color.a);
}