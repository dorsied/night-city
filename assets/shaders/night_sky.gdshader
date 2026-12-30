// Night sky over the city: deep blue zenith, a warm mauve/amber light-pollution
// glow at the horizon, stars, the moon (from the MoonLight direction) with a
// halo, and soft clouds lit from below by the city. No TIME, so Godot only
// re-renders the sky radiance when something changes: costs one pass over the
// background pixels, nothing per frame beyond that.
shader_type sky;
render_mode use_half_res_pass;

uniform vec3 zenith : source_color = vec3(0.012, 0.02, 0.055);
uniform vec3 mid : source_color = vec3(0.045, 0.06, 0.13);
uniform vec3 horizon : source_color = vec3(0.24, 0.17, 0.22);   // city glow, dusky mauve
uniform vec3 glow_warm : source_color = vec3(0.40, 0.23, 0.12);  // sodium amber low on the horizon
uniform vec3 cloud_lit : source_color = vec3(0.26, 0.18, 0.20);
uniform vec3 cloud_dark : source_color = vec3(0.04, 0.05, 0.10);
uniform vec3 moon_color : source_color = vec3(0.9, 0.94, 1.0);
uniform float moon_size = 0.018;
uniform float star_density : hint_range(0.0, 1.0) = 0.08;   // city sky: few stars
uniform float cloud_cover : hint_range(0.0, 1.0) = 0.6;

float hash3(vec3 p) {
	p = fract(p * 0.3183099 + 0.1);
	p *= 17.0;
	return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash3(vec3(i, 1.0));
	float b = hash3(vec3(i + vec2(1.0, 0.0), 1.0));
	float c = hash3(vec3(i + vec2(0.0, 1.0), 1.0));
	float d = hash3(vec3(i + vec2(1.0, 1.0), 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 5; i++) {
		v += a * vnoise(p);
		p = p * 2.03 + vec2(17.1, 9.3);
		a *= 0.5;
	}
	return v;
}

void sky() {
	vec3 d = EYEDIR;
	float h = d.y;
	// gradient
	vec3 col = mix(mid, zenith, smoothstep(0.15, 0.95, h));
	float hz = exp(-max(h, 0.0) * 5.0);
	col = mix(col, horizon, hz);
	col = mix(col, glow_warm, exp(-max(h, 0.0) * 30.0) * 0.6);
	if (h < 0.0) {
		col = mix(horizon * 0.6, vec3(0.02, 0.02, 0.04), smoothstep(0.0, -0.3, h));
	}

	if (AT_CUBEMAP_PASS) {
		// radiance for ambient light and fog aerial perspective: gradient
		// only, cooled so the city's shadows read moonlit, not pink
		COLOR = mix(col, vec3(dot(col, vec3(0.3, 0.5, 0.2))) * vec3(0.7, 0.85, 1.3), 0.4);
	} else {
		// stars, hidden by the horizon glow
		vec3 sp = floor(d * 380.0);
		float s = hash3(sp);
		float star = step(1.0 - star_density * 0.012, s) * smoothstep(0.3, 0.7, h);
		col += vec3(0.8, 0.85, 1.0) * star * (0.4 + 0.6 * hash3(sp + 3.0));

		// moon + halo from the first directional light
		vec3 md = -LIGHT0_DIRECTION;
		float md_dot = dot(d, normalize(md));
		float moon = smoothstep(1.0 - moon_size * 0.05, 1.0 - moon_size * 0.045, md_dot);
		col = mix(col, moon_color, moon);
		col += moon_color * pow(max(md_dot, 0.0), 300.0) * 0.25 + moon_color * pow(max(md_dot, 0.0), 30.0) * 0.04;

		// clouds on a plane, lit from below by the city glow
		if (h > 0.0) {
			vec2 cp = d.xz / (h + 0.08) * 1.6;
			float c = fbm(cp + vec2(3.0, 1.0));
			float cover = smoothstep(1.0 - cloud_cover, 1.0 - cloud_cover + 0.35, c);
			float fade = smoothstep(0.0, 0.12, h);
			vec3 cc = mix(cloud_lit, cloud_dark, smoothstep(0.1, 0.95, h));
			cc += moon_color * pow(max(md_dot, 0.0), 12.0) * 0.12;
			col = mix(col, cc, cover * fade * 0.9);
		}
		COLOR = col;
	}
}
