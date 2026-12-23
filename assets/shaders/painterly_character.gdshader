shader_type spatial;
// Hand-painted character look: light falls in a few soft bands whose edges are broken up like
// brush strokes, shadows shift cool, lit areas shift warm, and a rim light keeps the silhouette clear.
render_mode specular_disabled, cull_disabled;

uniform sampler2D painted : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 shadow_tint : source_color = vec3(0.36, 0.34, 0.52);
uniform vec3 light_tint : source_color = vec3(1.0, 0.95, 0.86);
uniform vec3 rim_color : source_color = vec3(0.55, 0.85, 0.80);
uniform float rim_strength : hint_range(0.0, 2.0) = 0.45;
uniform float bands : hint_range(2.0, 6.0) = 3.0;
uniform float band_softness : hint_range(0.02, 0.5) = 0.22;
uniform float stroke_scale = 38.0;
uniform float stroke_breakup : hint_range(0.0, 0.5) = 0.16;
// Part of the painted colour that glows on its own, so faces stay readable at night.
uniform float self_light : hint_range(0.0, 0.6) = 0.10;

varying vec3 rest_position;

float hash(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.1, 0.2, 0.3));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float value_noise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(hash(i), hash(i + vec3(1, 0, 0)), f.x), mix(hash(i + vec3(0, 1, 0)), hash(i + vec3(1, 1, 0)), f.x), f.y),
		mix(mix(hash(i + vec3(0, 0, 1)), hash(i + vec3(1, 0, 1)), f.x), mix(hash(i + vec3(0, 1, 1)), hash(i + vec3(1, 1, 1)), f.x), f.y),
		f.z);
}

void vertex() {
	rest_position = VERTEX;
}

void fragment() {
	vec3 color = texture(painted, UV).rgb;
	ALBEDO = color;
	// Strokes run diagonally: the noise is stretched along one direction.
	vec3 p = rest_position * stroke_scale;
	float stroke = value_noise(vec3(p.x + p.y * 0.6, p.y * 0.35 - p.x * 0.2, p.z));
	ROUGHNESS = 1.0;
	EMISSION = color * self_light;
	// The light pass reads the stroke pattern through the normal.
	NORMAL = normalize(NORMAL + (stroke - 0.5) * stroke_breakup * vec3(1.0, 0.7, 0.0));
}

void light() {
	float wrapped = dot(NORMAL, LIGHT) * 0.5 + 0.5;
	float level = wrapped * bands;
	float step_edge = smoothstep(0.5 - band_softness, 0.5 + band_softness, fract(level));
	float banded = clamp((floor(level) + step_edge) / bands, 0.0, 1.0);
	banded = mix(banded, wrapped, 0.35);
	float lit = banded * mix(0.35, 1.0, clamp(ATTENUATION, 0.0, 1.0));
	vec3 tint = mix(shadow_tint, light_tint, smoothstep(0.15, 0.85, lit));
	DIFFUSE_LIGHT += LIGHT_COLOR * tint * lit * lit * min(ATTENUATION, 1.0) / PI * 1.15;
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.5);
	DIFFUSE_LIGHT += LIGHT_COLOR * rim_color * rim * rim_strength * smoothstep(0.35, 0.8, wrapped) * ATTENUATION / PI;
}
