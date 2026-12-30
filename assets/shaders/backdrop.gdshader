// Far skyline around the playable city (scripts/city/city_backdrop.gd): plain
// boxes with a window grid drawn in world metres. Only seen from a distance.
shader_type spatial;
render_mode diffuse_lambert, specular_disabled;

uniform float lit = 0.22;

varying vec3 o_pos;     // metres inside the box, y from the ground
varying vec3 o_nrm;
varying flat vec4 seed;

float h(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	vec3 size = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	o_pos = (VERTEX + 0.5) * size;
	o_nrm = NORMAL;
	seed = INSTANCE_CUSTOM;
}

void fragment() {
	vec3 wall = mix(vec3(0.10, 0.10, 0.13), vec3(0.17, 0.14, 0.13), seed.x);
	vec3 glow = vec3(0.0);
	if (abs(o_nrm.y) < 0.5) {
		vec2 uv = vec2(abs(o_nrm.x) > 0.5 ? o_pos.z : o_pos.x, o_pos.y) / vec2(3.4, 3.2);
		vec2 c = floor(uv);
		vec2 f = fract(uv);
		float win = step(0.28, f.x) * step(f.x, 0.72) * step(0.3, f.y) * step(f.y, 0.8);
		float r = h(vec3(c + 7.0, floor(seed.y * 900.0) + o_nrm.x * 3.0 + o_nrm.z * 5.0));
		float on = step(1.0 - lit, r) * step(1.0, c.y);
		glow = mix(vec3(1.0, 0.72, 0.42), vec3(0.75, 0.85, 1.0), step(0.8, fract(r * 57.0))) * win * on * 0.9;
		wall = mix(wall, wall * 0.35, win);
	}
	ALBEDO = wall;
	EMISSION = glow;
	ROUGHNESS = 1.0;
}
