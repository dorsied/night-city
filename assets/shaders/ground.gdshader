// Ground / roof surfaces of the city (asphalt, paving, cobbles, concrete,
// grass, gravel roofs), "grounded realistic" look.
//
// scripts/city/city_look.gd puts this on every surface whose Blender material
// is a ground material. Textures are photo-scanned CC0 PBR sets from Poly
// Haven (assets/textures/pbr, fetched by tools/textures/fetch_polyhaven.py).
//
// Cost (Medium preset target): one projection per pixel picked by the
// dominant normal axis (not 3-way triplanar), so 4 texture fetches:
// albedo, normal, AO/rough/metal, macro variation.
//
//   - world-space UVs at real-world scale, the same on every mesh
//   - macro texture (64 m) breaks up tiling: brightness drift, dirt
//   - `tint` keeps a little of each district's colour (tint_amount)
//   - puddles on flat surfaces: darker, glossy, flattened normal, so street
//     lights and neon leave reflections on the ground at night
shader_type spatial;
// cull_disabled: kit walls and generic props use this shader too, and a wall
// whose faces point inward must not vanish (see-through buildings)
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D arm_tex : filter_linear_mipmap_anisotropic, repeat_enable;   // AO, roughness, metallic
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;

uniform vec3 tint : source_color = vec3(0.5);
uniform float tint_amount : hint_range(0.0, 1.0) = 0.25;   // how much district colour to keep
uniform float brightness = 1.0;
// 1 = take the colour fully from `tint` and only the light/dark detail from
// the scan (kit walls and trims keep their Blender colour)
uniform float recolor : hint_range(0.0, 1.0) = 0.0;
uniform float albedo_mean = 0.3;           // mean linear luminance of albedo_tex
uniform float tile_m = 3.0;              // metres one texture tile covers
uniform float macro_m = 64.0;
uniform float normal_strength = 1.0;
uniform float macro_strength = 0.35;
uniform float puddles : hint_range(0.0, 1.0) = 0.0;
uniform float wetness : hint_range(0.0, 1.0) = 0.05;   // general night damp: a bit glossier
// weak warm street glow (a district's own lighting mood, e.g. the trade
// center): strongest at street level, fading out up the facades
uniform vec3 warm_fill : source_color = vec3(0.0);
uniform float warm_top = 40.0;            // metres above the street where it is gone

varying vec3 w_pos;
varying vec3 w_nrm;

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 an = abs(w_nrm);
	// pick the projection plane; t/b = world directions of the texture's x/y
	vec2 uv;
	vec3 t;
	vec3 b;
	if (an.y >= an.x && an.y >= an.z) {
		uv = w_pos.xz; t = vec3(1.0, 0.0, 0.0); b = vec3(0.0, 0.0, 1.0);
	} else if (an.x >= an.z) {
		uv = vec2(w_pos.z, -w_pos.y); t = vec3(0.0, 0.0, 1.0); b = vec3(0.0, -1.0, 0.0);
	} else {
		uv = vec2(w_pos.x, -w_pos.y); t = vec3(1.0, 0.0, 0.0); b = vec3(0.0, -1.0, 0.0);
	}
	vec2 tuv = uv / tile_m;
	vec3 base = texture(albedo_tex, tuv).rgb;
	vec3 arm = texture(arm_tex, tuv).rgb;
	vec3 macro = texture(macro_tex, w_pos.xz / macro_m).rgb;

	// keep a hint of the district colour: tint the scan by the tint's hue,
	// at the scan's own brightness
	float lum = dot(base, vec3(0.2126, 0.7152, 0.0722));
	float tlum = max(dot(tint, vec3(0.2126, 0.7152, 0.0722)), 0.001);
	vec3 col = mix(base, tint / tlum * lum, tint_amount) * brightness;
	col = mix(col, tint * clamp(lum / albedo_mean, 0.3, 2.0), recolor);
	col *= 1.0 + (macro.r - 0.5) * macro_strength;
	col = mix(col, col * vec3(0.78, 0.74, 0.7), smoothstep(0.55, 0.9, macro.b) * macro_strength);

	float rough = max(arm.g, 0.6);
	// normal maps are imported RG-compressed: rebuild z from x and y
	vec3 nt;
	nt.xy = texture(normal_tex, tuv).rg * 2.0 - 1.0;
	nt.xy *= normal_strength;

	// puddles: only on flat ground
	float flat_ground = smoothstep(0.92, 0.99, w_nrm.y) * (1.0 - recolor);
	float pud = smoothstep(0.62, 0.7, macro.g + (lum - 0.25) * 0.4) * puddles * flat_ground;
	col *= 1.0 - pud * 0.45;
	rough = mix(rough * (1.0 - wetness * 0.35), 0.06, pud);
	nt.xy *= 1.0 - pud * 0.9;
	nt.z = sqrt(max(1.0 - dot(nt.xy, nt.xy), 0.0));

	vec3 n_w = normalize(w_nrm * nt.z + t * nt.x - b * nt.y);
	if (!FRONT_FACING) {
		n_w = -n_w;
	}
	NORMAL = normalize((VIEW_MATRIX * vec4(n_w, 0.0)).xyz);
	ALBEDO = col;
	ROUGHNESS = rough;
	AO = arm.r;
	AO_LIGHT_AFFECT = 0.3;
	// low base specular: at grazing angles a glossy ground mirrors the bright
	// horizon glow and turns white (pear's screenshots); puddles stay shiny
	SPECULAR = mix(0.2, 0.5, pud);
	EMISSION = col * warm_fill * mix(1.0, 0.3, smoothstep(0.0, warm_top, w_pos.y));
}
