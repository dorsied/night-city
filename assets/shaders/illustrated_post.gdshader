// Illustrated night look: full-screen post filter for the 3D world.
//
// Used by a 2x2 QuadMesh under the player's Camera3D (scenes/player/player.tscn,
// node PostFX). The vertex shader pins the quad to the whole screen, so it
// never needs to be placed or scaled. It lives on visual layer 20 only, so any
// other camera can leave it out with its cull mask.
//
// What it does, in order:
//   1. light unsharp mask, so the enlarged low-res textures stay crisp,
//   2. ink outlines from the depth buffer (silhouettes and creases), thin,
//      dark blue-black, fading out with distance (stylised, not cartoon),
//   3. colour grade: shadows lifted toward deep moonlit blue, split-tone
//      (warm highlights / cool shadows), warm/cool hue separation, slight
//      saturation and contrast,
//   4. chromatic aberration toward the screen edges, vignette, film grain.
//
// Works in Forward+ and Compatibility: it only reads the screen and depth
// textures (the normal-roughness texture is Forward+-only, so creases are
// found from depth curvature instead). Cost: 7 screen + 5 depth fetches per
// pixel, well under 0.3 ms at 1080p on a desktop GPU.
shader_type spatial;
render_mode unshaded, fog_disabled, depth_test_disabled, depth_draw_never, cull_disabled, shadows_disabled, ambient_light_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear, repeat_disable;
uniform sampler2D depth_tex : hint_depth_texture, filter_nearest, repeat_disable;

group_uniforms outlines;
// Ink line colour (blue-black).
uniform vec3 outline_color : source_color = vec3(0.035, 0.04, 0.07);
// 0 = no outlines, 1 = solid ink.
uniform float outline_strength : hint_range(0.0, 1.0) = 0.55;
// Sample distance in screen pixels (line width, about).
uniform float outline_width : hint_range(0.5, 3.0) = 1.0;
// Curvature needed for a line. Lower = more lines (creases), higher = only silhouettes.
uniform float outline_threshold : hint_range(0.001, 0.1) = 0.006;
// Lines fade between these view distances (metres).
uniform float outline_fade_start = 35.0;
uniform float outline_fade_end = 140.0;

group_uniforms grade;
// Colour that shadows are lifted toward (deep moonlit blue).
uniform vec3 shadow_tint : source_color = vec3(0.10, 0.14, 0.26);
uniform float shadow_lift : hint_range(0.0, 0.2) = 0.02;
// Split tone: highlights lean warm (lamp light), shadows lean cool (moonlight).
uniform vec3 highlight_tone : source_color = vec3(1.0, 0.74, 0.5);
uniform vec3 shadow_tone : source_color = vec3(0.62, 0.76, 1.0);
uniform float split_tone : hint_range(0.0, 0.5) = 0.12;
uniform float saturation : hint_range(0.0, 2.0) = 1.08;
// Pushes warm-lit (lamp, shop) and cool-lit (moon, sky) pixels apart in hue.
uniform float warm_cool : hint_range(0.0, 1.0) = 0.35;
uniform float contrast : hint_range(0.5, 1.5) = 1.08;
// Unsharp mask amount (0 = off).
uniform float sharpen : hint_range(0.0, 1.0) = 0.25;

group_uniforms lens;
uniform float vignette : hint_range(0.0, 1.0) = 0.3;
uniform float grain : hint_range(0.0, 0.1) = 0.012;
// Colour fringe at the screen edges, in pixels at the corners.
uniform float chromatic_aberration : hint_range(0.0, 4.0) = 0.8;
group_uniforms;


void vertex() {
	// Pin the 2x2 quad to the screen. z = 0.5 is inside the clip range of
	// both Forward+ (reversed 0..1) and Compatibility (-1..1).
	POSITION = vec4(VERTEX.xy, 0.5, 1.0);
}


float linear_depth(vec2 uv, mat4 inv_proj) {
	float d = texture(depth_tex, uv).r;
#if CURRENT_RENDERER == RENDERER_COMPATIBILITY
	vec3 ndc = vec3(uv, d) * 2.0 - 1.0;
#else
	vec3 ndc = vec3(uv * 2.0 - 1.0, d);
#endif
	vec4 view = inv_proj * vec4(ndc, 1.0);
	return -view.z / view.w;
}


float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}


void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 px = 1.0 / VIEWPORT_SIZE;
	vec2 from_center = uv - 0.5;

	// --- colour with edge fringe ---------------------------------------------
	vec2 ca = from_center * dot(from_center, from_center) * 4.0 * chromatic_aberration * px;
	vec3 col = texture(screen_tex, uv).rgb;
	col.r = texture(screen_tex, uv + ca).r;
	col.b = texture(screen_tex, uv - ca).b;

	// --- unsharp mask ---------------------------------------------------------
	vec3 blur = (texture(screen_tex, uv + vec2(px.x, 0.0)).rgb
			+ texture(screen_tex, uv - vec2(px.x, 0.0)).rgb
			+ texture(screen_tex, uv + vec2(0.0, px.y)).rgb
			+ texture(screen_tex, uv - vec2(0.0, px.y)).rgb) * 0.25;
	col = max(col + (col - blur) * sharpen, vec3(0.0));

	// --- ink outlines from depth curvature -----------------------------------
	// 1/z is affine across a flat surface in screen space, so its Laplacian is
	// ~0 on planes and spikes at creases and silhouettes.
	vec2 o = px * outline_width;
	float zc = linear_depth(uv, INV_PROJECTION_MATRIX);
	float wc = 1.0 / zc;
	float wl = 1.0 / linear_depth(uv - vec2(o.x, 0.0), INV_PROJECTION_MATRIX);
	float wr = 1.0 / linear_depth(uv + vec2(o.x, 0.0), INV_PROJECTION_MATRIX);
	float wd = 1.0 / linear_depth(uv - vec2(0.0, o.y), INV_PROJECTION_MATRIX);
	float wu = 1.0 / linear_depth(uv + vec2(0.0, o.y), INV_PROJECTION_MATRIX);
	float curv = (abs(wl + wr - 2.0 * wc) + abs(wu + wd - 2.0 * wc)) / max(wc, 1e-6);
	float edge = smoothstep(outline_threshold, outline_threshold * 3.0, curv);
	edge *= 1.0 - smoothstep(outline_fade_start, outline_fade_end, zc);
	// Keep glowing things (neon, lit windows) bright: ink only on what is dim.
	float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
	edge *= 1.0 - smoothstep(0.8, 2.0, lum);
	col = mix(col, outline_color * (0.6 + 0.4 * min(lum, 1.0)), edge * outline_strength);

	// --- colour grade ---------------------------------------------------------
	lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
	float shadows = 1.0 - smoothstep(0.0, 0.35, lum);
	float highs = smoothstep(0.25, 1.2, lum);
	col += shadow_tint * shadow_lift * shadows;
	col *= mix(vec3(1.0), shadow_tone * 1.25, split_tone * shadows);
	col *= mix(vec3(1.0), highlight_tone * 1.35, split_tone * highs);
	// warm/cool separation: lamp-lit pixels (red > blue) get warmer, moonlit
	// ones (blue > red) cooler, so pools of light stand out of the night
	float temp = clamp((col.r - col.b) / (lum + 0.04), -1.0, 1.0);
	col *= 1.0 + warm_cool * temp * vec3(0.12, 0.02, -0.12) * smoothstep(0.0, 0.08, lum);
	lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
	col = max(mix(vec3(lum), col, saturation), vec3(0.0));
	// Contrast as a power curve around mid grey. A linear (col - 0.18) * c + 0.18
	// clips everything under 0.013 to pure black, and in Forward+ (where this
	// runs on linear light, before the tonemapper) that is most of the night.
	col = 0.18 * pow(max(col, vec3(0.0)) / 0.18, vec3(contrast));

	// --- vignette and grain ---------------------------------------------------
	float v = 1.0 - smoothstep(0.2, 0.85, length(from_center * vec2(1.0, VIEWPORT_SIZE.y / VIEWPORT_SIZE.x) * 1.4));
	col *= mix(1.0 - vignette, 1.0, v);
	float n = hash(FRAGCOORD.xy + fract(TIME * 7.13) * 311.0) - 0.5;
	col += n * grain * (0.35 + lum);

	ALBEDO = col;
}
