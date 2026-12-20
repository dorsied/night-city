// Building facades, "grounded realistic" look.
//
// scripts/city/city_look.gd puts this on every facade material of the city.
// The original Blender texture (`layout_tex`, tiny pixel art) is kept only as
// a layout: where its colour is close to `wall_color` it is wall, anything
// else is window. Then:
//   - wall  = photo-scanned PBR set (plaster / brick / concrete, CC0 from Poly
//             Haven) in world space at real scale, recoloured to the wall
//             colour, with its normal and AO / roughness maps
//   - glass = dark, glossy, flat: it reflects the night sky (purple glow),
//             and a share of windows are lit warm from inside, picked per
//             window cell in world space so neighbours differ
// Emissive originals (shop fronts, lit signs) keep their emission.
//
// Cost: 5 texture fetches (layout, albedo, normal, arm, emission), one
// projection by dominant axis.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

uniform sampler2D layout_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D emission_tex : source_color, hint_default_black, filter_linear_mipmap;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm_tex : filter_linear_mipmap_anisotropic, repeat_enable;

uniform vec3 wall_color : source_color = vec3(0.6);
uniform float albedo_mean = 0.35;          // mean linear luminance of albedo_tex
uniform float wall_threshold = 0.2;       // colour distance that still counts as wall
uniform float tile_m = 3.0;
uniform float normal_strength = 1.0;
uniform vec3 emission_color : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform float lit_windows : hint_range(0.0, 1.0) = 0.0;   // off: random lit cells read as noise (pear)
uniform vec3 window_light : source_color = vec3(1.0, 0.78, 0.5);
uniform float window_light_energy = 0.6;
uniform float floor_m = 3.2;               // storey height for picking lit windows
uniform float bay_m = 2.6;

varying vec3 w_pos;
varying vec3 w_nrm;

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

float hash(vec3 p) {
	p = fract(p * 0.3183099 + vec3(0.71, 0.113, 0.419));
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

void fragment() {
	vec3 lay = texture(layout_tex, UV).rgb;
	float wall = 1.0 - smoothstep(wall_threshold * 0.6, wall_threshold, distance(lay, wall_color));

	vec3 an = abs(w_nrm);
	vec2 uv;
	vec3 t;
	vec3 b;
	float along;   // horizontal position along the wall, for window cells
	if (an.y >= an.x && an.y >= an.z) {
		uv = w_pos.xz; t = vec3(1.0, 0.0, 0.0); b = vec3(0.0, 0.0, 1.0); along = w_pos.x;
	} else if (an.x >= an.z) {
		uv = vec2(w_pos.z, -w_pos.y); t = vec3(0.0, 0.0, 1.0); b = vec3(0.0, -1.0, 0.0); along = w_pos.z;
	} else {
		uv = vec2(w_pos.x, -w_pos.y); t = vec3(1.0, 0.0, 0.0); b = vec3(0.0, -1.0, 0.0); along = w_pos.x;
	}
	vec2 tuv = uv / tile_m;
	vec3 base = texture(albedo_tex, tuv).rgb;
	vec3 arm = texture(arm_tex, tuv).rgb;

	// wall: scan detail, recoloured to the wall colour (scan brightness / mean)
	float lum = dot(base, vec3(0.2126, 0.7152, 0.0722));
	vec3 wall_col = wall_color * 0.8 * clamp(lum / albedo_mean, 0.3, 2.0);

	// glass: the layout's own glass colour, darkened, glossy
	vec3 glass_col = lay * 0.5;
	float cell = hash(vec3(floor(along / bay_m), floor(w_pos.y / floor_m), floor(dot(w_pos, w_nrm))));
	float lit = step(1.0 - lit_windows, cell) * (1.0 - wall);
	vec3 lit_col = window_light * (0.6 + 0.4 * hash(vec3(cell * 7.0)));

	ALBEDO = mix(glass_col, wall_col, wall);
	ROUGHNESS = mix(0.06, arm.g, wall);
	SPECULAR = mix(0.9, 0.5, wall);
	AO = mix(1.0, arm.r, wall);
	AO_LIGHT_AFFECT = 0.3;

	vec3 nt;
	nt.xy = (texture(normal_tex, tuv).rg * 2.0 - 1.0) * normal_strength * wall;
	nt.z = sqrt(max(1.0 - dot(nt.xy, nt.xy), 0.0));
	vec3 n_w = normalize(w_nrm * nt.z + t * nt.x - b * nt.y);
	NORMAL = normalize((VIEW_MATRIX * vec4(n_w, 0.0)).xyz);

	vec3 em = texture(emission_tex, UV).rgb * emission_color * emission_energy;
	EMISSION = em + lit_col * lit * window_light_energy;
}
