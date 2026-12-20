// Ground / roof surfaces of the city (asphalt, paving, concrete, grass, roofs).
//
// scripts/city/city_look.gd puts this on every surface whose Blender material
// is a ground material, with `tint` = that material's average colour, so each
// district keeps its own colour while the texture adds real detail.
//
// Cheap by design (Medium preset target): one projection per pixel picked by
// the dominant normal axis (not 3-way triplanar), so 3 texture fetches total:
// detail albedo+roughness, detail normal, macro variation.
//
//   - world-space UVs: no stretched or blocky Blender UVs, same scale everywhere
//   - macro texture (64 m) breaks up tiling: brightness drift, dirt
//   - puddles on flat surfaces: darker, glossy, flattened normal, so street
//     lights and neon leave highlights on the ground at night
shader_type spatial;
render_mode diffuse_lambert_wrap, specular_schlick_ggx;

// not source_color: the detail is a linear multiplier around 0.5, not a colour
uniform sampler2D detail_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D macro_tex : filter_linear_mipmap, repeat_enable;

uniform vec3 tint : source_color = vec3(0.4);
uniform float tile_m = 4.0;              // metres one detail tile covers
uniform float macro_m = 64.0;
uniform float detail_contrast = 1.0;      // how strongly the grey detail modulates the tint
uniform float normal_strength = 1.0;
uniform float macro_strength = 0.35;
uniform float puddles : hint_range(0.0, 1.0) = 0.0;
uniform float wetness : hint_range(0.0, 1.0) = 0.15;   // general night damp: a bit glossier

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
	vec4 d = texture(detail_tex, uv / tile_m);
	vec3 macro = texture(macro_tex, w_pos.xz / macro_m).rgb;

	// detail is centred on mid grey: 0.5 -> tint unchanged
	vec3 detail = mix(vec3(0.5), d.rgb, detail_contrast);
	vec3 col = tint * detail * 2.0;
	col *= 1.0 + (macro.r - 0.5) * macro_strength;
	col = mix(col, col * vec3(0.78, 0.74, 0.7), smoothstep(0.55, 0.9, macro.b) * macro_strength);

	float rough = d.a;
	// normal maps are imported RG-compressed: rebuild z from x and y
	vec3 nt;
	nt.xy = texture(normal_tex, uv / tile_m).rg * 2.0 - 1.0;
	nt.xy *= normal_strength;

	// puddles: only on flat ground
	float flat_ground = smoothstep(0.92, 0.99, w_nrm.y);
	float pud = smoothstep(0.62, 0.7, macro.g + (d.r - 0.5) * 0.25) * puddles * flat_ground;
	col *= 1.0 - pud * 0.45;
	rough = mix(rough * (1.0 - wetness * 0.35), 0.06, pud);
	nt.xy *= 1.0 - pud * 0.9;
	nt.z = sqrt(max(1.0 - dot(nt.xy, nt.xy), 0.0));

	vec3 n_w = normalize(w_nrm * nt.z + t * nt.x - b * nt.y);
	NORMAL = normalize((VIEW_MATRIX * vec4(n_w, 0.0)).xyz);
	ALBEDO = col;
	ROUGHNESS = rough;
	SPECULAR = 0.5;
}
