shader_type canvas_item;
// Night-palette map of the city, drawn on a ColorRect (UV 0..1 over the rect).
// Samples the baked top-down art (tools/map/bake_city_map.gd) and stylises it:
// gradient-map to plum/lavender, buildings lifted with cream rims and a soft
// drop shadow, mint river, cream district borders, paper grain, light posterise.
// Used by both the Minimap (rotating, rounded square) and the CityMapView.

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform sampler2D height_tex : filter_linear;
uniform sampler2D zone_tex : filter_nearest;

uniform vec4 map_rect = vec4(-440.0, -290.0, 880.0, 580.0); // world x, z, w, d (m)
uniform vec2 center_m = vec2(0.0);   // world XZ at the rect centre
uniform vec2 view_m = vec2(240.0);   // metres covered by the rect (w, h)
uniform float rotation = 0.0;        // radians, rotates the map around center_m
uniform float corner = 0.0;          // rounded-corner radius, 0..0.5 of the rect
uniform float rim_shade = 0.0;       // inner vignette strength (minimap)
uniform int highlight_zone = 0;      // 1-based zone index to lift, 0 = none
uniform float px_per_m = 1.0;        // screen pixels per metre (line widths)

const vec3 INK = vec3(0.110, 0.075, 0.157);
const vec3 PLUM_DARK = vec3(0.141, 0.094, 0.220);
const vec3 PLUM = vec3(0.231, 0.153, 0.384);
const vec3 LAVENDER = vec3(0.675, 0.604, 0.800);
const vec3 CREAM = vec3(0.953, 0.906, 0.847);
const vec3 MINT = vec3(0.561, 0.922, 0.863);
const vec3 PINK = vec3(0.886, 0.345, 0.718);

float hash(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float zone_at(vec2 uv) {
	return floor(texture(zone_tex, uv).r * 255.0 / 20.0 + 0.5);
}

float h_at(vec2 uv) {
	return texture(height_tex, uv).r;
}

vec3 ramp(float t) {
	// INK -> PLUM_DARK -> PLUM -> LAVENDER
	vec3 c = mix(INK, PLUM_DARK, smoothstep(0.0, 0.18, t));
	c = mix(c, PLUM, smoothstep(0.15, 0.45, t));
	c = mix(c, mix(PLUM, LAVENDER, 0.38), smoothstep(0.45, 0.95, t));
	return c;
}

void fragment() {
	vec2 local = (UV - 0.5) * view_m;
	float s = sin(rotation);
	float c = cos(rotation);
	vec2 world = center_m + vec2(c * local.x - s * local.y, s * local.x + c * local.y);
	vec2 uv = (world - map_rect.xy) / map_rect.zw;
	vec2 texel = 1.0 / vec2(textureSize(height_tex, 0));
	float m_per_uv = map_rect.z;
	// one screen pixel in uv
	float px_uv = 1.0 / (px_per_m * m_per_uv);

	bool inside = uv.x > 0.0 && uv.y > 0.0 && uv.x < 1.0 && uv.y < 1.0;
	float zone = inside ? zone_at(uv) : 0.0;

	vec3 alb = texture(albedo_tex, uv).rgb;
	float lum = dot(alb, vec3(0.299, 0.587, 0.114));
	float sat = max(alb.r, max(alb.g, alb.b)) - min(alb.r, min(alb.g, alb.b));

	// base: gradient map + a little of the original hue so districts differ
	vec3 col = ramp(lum * 1.15 + 0.05);
	vec3 hue = alb / max(max(alb.r, max(alb.g, alb.b)), 0.001);
	col = mix(col, col * hue * 1.25, 0.28 * clamp(sat * 2.5, 0.0, 1.0));

	// water: teal-ish albedo -> deep mint
	float water = smoothstep(0.04, 0.12, alb.b - alb.r) * smoothstep(0.02, 0.08, alb.g - alb.r);
	col = mix(col, mix(PLUM, MINT, 0.42) * (0.85 + 0.15 * vnoise(world * 0.25)), water * 0.9);

	// greenery: green albedo -> muted teal-green
	float green = smoothstep(0.03, 0.1, alb.g - max(alb.r, alb.b));
	col = mix(col, mix(PLUM_DARK, vec3(0.36, 0.62, 0.52), 0.45 + 0.2 * lum), green * 0.75);

	// buildings: height lifts and rims; shadow to the south-east
	float h = h_at(uv);
	float step_uv = max(px_uv * 1.2, texel.x);
	float hx = h_at(uv + vec2(step_uv, 0.0)) - h_at(uv - vec2(step_uv, 0.0));
	float hy = h_at(uv + vec2(0.0, step_uv)) - h_at(uv - vec2(0.0, step_uv));
	float edge = smoothstep(0.03, 0.09, length(vec2(hx, hy)));
	vec2 sh_off = vec2(-1.0, -1.3) * (4.0 / m_per_uv);  // shadow cast 4-5 m
	float caster = h_at(uv + sh_off);
	float shadow = smoothstep(0.02, 0.08, caster - h);
	float roof = smoothstep(0.03, 0.08, h) * (1.0 - smoothstep(0.55, 0.9, h) * green);
	col = mix(col, mix(col, LAVENDER, 0.35) + h * 0.12, roof * 0.65);
	col *= 1.0 - shadow * 0.38;
	col = mix(col, mix(LAVENDER, CREAM, 0.6), edge * 0.55);

	// district borders: cream line, ~2 screen px
	float bw = px_uv * 1.6;
	float zr = zone_at(uv + vec2(bw, 0.0));
	float zl = zone_at(uv - vec2(bw, 0.0));
	float zu = zone_at(uv + vec2(0.0, bw));
	float zd = zone_at(uv - vec2(0.0, bw));
	float border = (zr != zone || zl != zone || zu != zone || zd != zone) && inside ? 1.0 : 0.0;

	// highlighted district gets a soft pink lift
	if (highlight_zone > 0 && int(zone) == highlight_zone) {
		col += PINK * 0.07;
	}

	// outside the city: dark plum with a faint dot lattice
	if (zone < 0.5) {
		vec2 g = fract(world / 12.0) - 0.5;
		float dotm = 1.0 - smoothstep(0.05, 0.09, length(g));
		col = mix(PLUM_DARK * 0.8, PLUM * 0.75, dotm * 0.5);
	}
	col = mix(col, CREAM, border * 0.7);

	// paper grain + mild posterise
	float grain = vnoise(SCREEN_UV * 900.0) * 0.5 + hash(floor(world * 3.0)) * 0.5;
	col += (grain - 0.5) * 0.045;
	col = floor(col * 28.0 + 0.5) / 28.0;

	// rounded mask + inner shade
	vec2 q = abs(UV - 0.5) - (0.5 - corner);
	float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - corner;
	float aa = fwidth(d);
	float alpha = 1.0 - smoothstep(-aa, aa, d);
	float rim = smoothstep(-0.16, 0.0, d);
	col = mix(col, INK, rim * rim_shade);
	COLOR = vec4(col, alpha * COLOR.a);
}
