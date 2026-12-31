#version 330

uniform sampler2D scene_color;
uniform vec2 blur_direction;
uniform float strength;

in vec2 frag_uv;
out vec4 f_color;

void main() {
    vec4 color = vec4(0.0);
    const int samples = 8;
    for (int i = 0; i < samples; ++i) {
        float offset = (float(i) / float(samples - 1)) - 0.5;
        vec2 uv = clamp(frag_uv + blur_direction * offset * strength, vec2(0.0), vec2(1.0));
        color += texture(scene_color, uv);
    }
    f_color = color / float(samples);
}
