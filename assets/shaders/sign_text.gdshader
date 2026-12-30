// Glowing shop-sign letters (tools/blender/city/kit.py, K_SignText_<hex>).
// The quad's UVs point into the letter atlas; everything that is not a letter
// is cut away, so the dark sign board behind it shows.
shader_type spatial;
render_mode cull_back, shadows_disabled;

uniform sampler2D atlas : filter_linear_mipmap_anisotropic, repeat_disable;   // white letters on black
uniform vec3 glow : source_color = vec3(1.0, 0.8, 0.55);
uniform float energy = 2.2;

void fragment() {
	float a = texture(atlas, UV).r;
	ALBEDO = glow;
	EMISSION = glow * energy;
	ALPHA = smoothstep(0.3, 0.6, a);
}
