#version 330

uniform sampler2D tex;
uniform vec4 tint;

in vec2 frag_uv;
out vec4 f_color;

void main() {
    f_color = texture(tex, frag_uv) * tint;
}
