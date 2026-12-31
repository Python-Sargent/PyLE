#version 330

uniform sampler2D tex;
uniform vec3 light_dir;
uniform float ambient;

in vec3 frag_normal;
in vec2 frag_uv;
out vec4 f_color;

void main() {
    vec4 tex_color = texture(tex, frag_uv);
    float diffuse = max(dot(normalize(frag_normal), normalize(light_dir)), 0.0);
    float lighting = ambient + (1.0 - ambient) * diffuse;
    f_color = vec4(tex_color.rgb * lighting, tex_color.a);
}
