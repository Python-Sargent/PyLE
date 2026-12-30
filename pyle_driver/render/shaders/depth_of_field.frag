#version 330

uniform sampler2D scene_color;
uniform sampler2D scene_depth;
uniform float near_plane;
uniform float far_plane;
uniform float focus_distance;
uniform float focus_range;
uniform float blur_strength;
uniform vec2 texel_size;

in vec2 frag_uv;
out vec4 f_color;

float linear_depth(float depth) {
    float z = depth * 2.0 - 1.0;
    return (2.0 * near_plane * far_plane)
        / (far_plane + near_plane - z * (far_plane - near_plane));
}

void main() {
    float depth = linear_depth(texture(scene_depth, frag_uv).r);
    float coc = clamp(abs(depth - focus_distance) / max(focus_range, 0.001), 0.0, 1.0);
    float radius = coc * blur_strength;
    vec4 color = texture(scene_color, frag_uv) * 0.2;
    color += texture(scene_color, frag_uv + vec2( radius, 0.0) * texel_size) * 0.2;
    color += texture(scene_color, frag_uv + vec2(-radius, 0.0) * texel_size) * 0.2;
    color += texture(scene_color, frag_uv + vec2(0.0,  radius) * texel_size) * 0.2;
    color += texture(scene_color, frag_uv + vec2(0.0, -radius) * texel_size) * 0.2;
    f_color = mix(texture(scene_color, frag_uv), color, coc);
}
