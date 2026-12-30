// Tree crowns, hedges and flower beds. The mesh is a few smooth lumps
// (core.MB.blob); this shader breaks them into leaf clumps: small cells in
// world space, each with its own brightness and tilt, and cells near the
// outline are cut out so the silhouette is leafy instead of a ball.
// No textures. Past `far` metres the cells fade to a flat average.
shader_type spatial;
render_mode diffuse_lambert_wrap, specular_disabled, cull_back;

uniform vec3 leaf : source_color = vec3(0.16, 0.26, 0.16);
uniform vec3 flower : source_color = vec3(0.7, 0.5, 0.8);
uniform float flowers : hint_range(0.0, 1.0) = 0.0;   // share of cells that are blossoms
uniform float cell_m = 0.1;
uniform float ragged : hint_range(0.0, 1.0) = 0.6;    // how much of the outline is cut away
uniform float far = 70.0;

varying vec3 w_pos;
varying vec3 w_nrm;

vec3 h3(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
	q += dot(q, q.yxz + 33.33);
	return fract((q.xxy + q.yzz) * q.zyx);
}

void vertex() {
	w_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	w_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 an = abs(w_nrm);
	vec2 p = an.y > max(an.x, an.z) ? w_pos.xz : (an.x > an.z ? w_pos.zy : w_pos.xy);
	p /= cell_m;
	p += 0.45 * vec2(sin(p.y * 2.3 + p.x), sin(p.x * 2.7 - p.y));   // bend the cells: leaves, not pebbles
	float clump = 0.75 + 0.5 * sin(w_pos.x * 3.1 + w_pos.y * 2.3) * sin(w_pos.z * 2.9 - w_pos.y * 1.7);
	vec2 c = floor(p);
	float best = 9.0;
	vec3 r = vec3(0.5);
	for (int y = -1; y <= 1; y++) {
		for (int x = -1; x <= 1; x++) {
			vec2 g = c + vec2(float(x), float(y));
			vec3 h = h3(g);
			float d = distance(p, g + h.xy);
			if (d < best) { best = d; r = h; }
		}
	}
	float near = 1.0 - smoothstep(far * 0.5, far, -VERTEX.z);
	vec3 n = normalize(w_nrm + (r - 0.5) * 1.3 * near);
	NORMAL = normalize((VIEW_MATRIX * vec4(n, 0.0)).xyz);

	float shade = mix(0.8, (0.45 + 0.9 * r.z) * (1.15 - 0.6 * best), near);
	vec3 col = leaf * shade * clump;
	float is_flower = step(1.0 - flowers, r.x) * step(best, 0.42);
	col = mix(col, flower * (0.7 + 0.5 * r.y), mix(flowers * 0.5, is_flower, near));
	ALBEDO = col;
	ROUGHNESS = 0.9;
	// darker underneath and inside the crown
	AO = clamp(0.65 + 0.35 * w_nrm.y, 0.3, 1.0);
	AO_LIGHT_AFFECT = 0.5;
	BACKLIGHT = col * 0.35;

	// leafy outline
	float facing = abs(dot(normalize(w_nrm), normalize(CAMERA_POSITION_WORLD - w_pos)));
	if (near > 0.01 && facing < ragged * (0.25 + 0.55 * r.x) * near) {
		discard;
	}
}
