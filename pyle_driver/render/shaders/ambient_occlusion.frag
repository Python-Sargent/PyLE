#version 330

uniform sampler2D scene_color;
uniform sampler2D scene_depth;
uniform float strength;
uniform float radius;
uniform vec2 texel_size;

in vec2 frag_uv;
out vec4 f_color;

void main() {
    float center_depth = texture(scene_depth, frag_uv).r;
    float occlusion = 0.0;
    const vec2 directions[8] = vec2[](
        vec2( 1.0,  0.0), vec2(-1.0,  0.0),
        vec2( 0.0,  1.0), vec2( 0.0, -1.0),
        vec2( 0.707,  0.707), vec2(-0.707,  0.707),
        vec2( 0.707, -0.707), vec2(-0.707, -0.707)
    );

    for (int i = 0; i < 8; ++i) {
        float sample_depth = texture(
            scene_depth,
            frag_uv + directions[i] * texel_size * radius
        ).r;
        occlusion += sample_depth < center_depth - 0.0015 ? 1.0 : 0.0;
    }

    float factor = 1.0 - strength * (occlusion / 8.0);
    vec4 color = texture(scene_color, frag_uv);
    f_color = vec4(color.rgb * factor, color.a);
}
