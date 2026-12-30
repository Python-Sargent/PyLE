#version 330

uniform sampler2D map_diffuse;
uniform sampler2D map_specular;
uniform sampler2D map_normal;
uniform sampler2D map_bump;
uniform sampler2D shadow_map;

uniform bool has_diffuse_map;
uniform bool has_specular_map;
uniform bool has_normal_map;
uniform bool has_bump_map;
uniform bool has_shadow_map;
uniform bool receives_shadows;

uniform vec3 material_ambient;
uniform vec3 material_diffuse;
uniform vec3 material_specular;
uniform vec3 material_emissive;
uniform float material_shininess;
uniform float material_opacity;
uniform float material_bump_scale;

uniform vec3 camera_position;
uniform int light_kind;
uniform vec3 light_position;
uniform vec3 light_direction;
uniform vec3 light_color;
uniform vec3 ambient_light;
uniform vec3 light_attenuation;
uniform mat4 shadow_matrix;

in vec3 frag_world_pos;
in vec3 frag_world_normal;
in vec2 frag_uv;
out vec4 f_color;

vec3 mapped_normal(vec3 base_normal) {
    vec3 dp1 = dFdx(frag_world_pos);
    vec3 dp2 = dFdy(frag_world_pos);
    vec2 duv1 = dFdx(frag_uv);
    vec2 duv2 = dFdy(frag_uv);
    float determinant = duv1.x * duv2.y - duv1.y * duv2.x;

    if (abs(determinant) < 0.000001) {
        return base_normal;
    }

    vec3 tangent = normalize((dp1 * duv2.y - dp2 * duv1.y) / determinant);
    vec3 bitangent = normalize((-dp1 * duv2.x + dp2 * duv1.x) / determinant);
    mat3 tangent_basis = mat3(tangent, bitangent, base_normal);
    vec3 tangent_normal = vec3(0.0, 0.0, 1.0);

    if (has_normal_map) {
        tangent_normal = texture(map_normal, frag_uv).xyz * 2.0 - 1.0;
    }

    if (has_bump_map) {
        vec2 texel = 1.0 / vec2(textureSize(map_bump, 0));
        float left_height = texture(map_bump, frag_uv - vec2(texel.x, 0.0)).r;
        float right_height = texture(map_bump, frag_uv + vec2(texel.x, 0.0)).r;
        float down_height = texture(map_bump, frag_uv - vec2(0.0, texel.y)).r;
        float up_height = texture(map_bump, frag_uv + vec2(0.0, texel.y)).r;
        tangent_normal.xy += vec2(
            left_height - right_height,
            down_height - up_height
        ) * material_bump_scale;
    }

    return normalize(tangent_basis * normalize(tangent_normal));
}

float shadow_visibility(vec3 normal, vec3 light) {
    if (!has_shadow_map || !receives_shadows) {
        return 1.0;
    }

    vec4 light_clip = shadow_matrix * vec4(frag_world_pos, 1.0);
    vec3 projected = light_clip.xyz / light_clip.w;
    vec2 uv = projected.xy * 0.5 + 0.5;
    float current_depth = projected.z * 0.5 + 0.5;
    if (uv.x < 0.0 || uv.x > 1.0 || uv.y < 0.0 || uv.y > 1.0
            || current_depth < 0.0 || current_depth > 1.0) {
        return 1.0;
    }

    vec2 texel = 1.0 / vec2(textureSize(shadow_map, 0));
    float bias = max(0.0015 * (1.0 - dot(normal, light)), 0.00035);
    float occlusion = 0.0;
    for (int x = -1; x <= 1; ++x) {
        for (int y = -1; y <= 1; ++y) {
            float closest_depth = texture(shadow_map, uv + vec2(x, y) * texel).r;
            occlusion += current_depth - bias > closest_depth ? 1.0 : 0.0;
        }
    }
    return 1.0 - (occlusion / 9.0) * 0.75;
}

void main() {
    vec3 diffuse_map_color = vec3(1.0);
    float diffuse_map_alpha = 1.0;
    if (has_diffuse_map) {
        vec4 diffuse_sample = texture(map_diffuse, frag_uv);
        diffuse_map_color = diffuse_sample.rgb;
        diffuse_map_alpha = diffuse_sample.a;
    }

    vec3 specular_map_color = vec3(1.0);
    if (has_specular_map) {
        specular_map_color = texture(map_specular, frag_uv).rgb;
    }

    vec3 normal = normalize(frag_world_normal);
    if (has_normal_map || has_bump_map) {
        normal = mapped_normal(normal);
    }

    vec3 light;
    float attenuation = 1.0;
    if (light_kind == 0) {
        // light_direction points from the surface toward the directional light.
        light = normalize(light_direction);
    } else {
        vec3 to_light = light_position - frag_world_pos;
        float distance_to_light = length(to_light);
        light = normalize(to_light);
        float denominator = light_attenuation.x
            + light_attenuation.y * distance_to_light
            + light_attenuation.z * distance_to_light * distance_to_light;
        attenuation = 1.0 / max(denominator, 0.0001);
    }
    vec3 view = normalize(camera_position - frag_world_pos);
    float diffuse_strength = max(dot(normal, light), 0.0);
    float visibility = shadow_visibility(normal, light);

    vec3 ambient = material_ambient * ambient_light;
    vec3 diffuse = material_diffuse * diffuse_map_color * light_color * diffuse_strength * attenuation * visibility;

    vec3 specular = vec3(0.0);
    if (diffuse_strength > 0.0) {
        vec3 half_vector = normalize(light + view);
        float exponent = max(material_shininess, 1.0);
        float highlight = pow(max(dot(normal, half_vector), 0.0), exponent);
        specular = material_specular * specular_map_color * light_color * highlight * attenuation * visibility;
    }

    vec3 color = material_emissive + ambient + diffuse + specular;
    float alpha = clamp(material_opacity * diffuse_map_alpha, 0.0, 1.0);
    f_color = vec4(color, alpha);
}
