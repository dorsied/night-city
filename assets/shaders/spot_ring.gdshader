// Marker on the ground at a community spot: a soft glowing outline with a
// faint fill, instead of a solid disc that hid the ground under it.
// Goes on a flat CylinderMesh; `radius` is the mesh radius in metres.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, shadows_disabled, cull_back;

uniform vec3 color : source_color = vec3(1.0);
uniform float radius = 6.0;

varying vec3 l_pos;

void vertex() {
	l_pos = VERTEX;
}

void fragment() {
	float d = radius - length(l_pos.xz);       // metres in from the edge
	float line = smoothstep(0.0, 0.08, d) * (1.0 - smoothstep(0.14, 0.26, d));
	float glow = exp(-max(d, 0.0) * 1.6) * 0.22 + 0.02;
	ALBEDO = color * (line * 0.9 + glow);
}
