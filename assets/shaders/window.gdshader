// Window glass with a fake room behind it (interior mapping), for the
// facade kit (tools/blender/city/kit.py). One quad per pane with UV 0..1;
// the vertex colour carries a per-window seed set in Blender:
//   R = room seed (wall tint, furniture), G = light on (1) / off (0),
//   B = blinds / curtain amount.
// The room is a box `room_depth` deep behind the glass; the view ray is
// intersected with its back wall, side walls, floor and ceiling in tangent
// space, so the room shifts with parallax as you walk past. No textures:
// everything is a few lines of maths, cheap at any distance.
// Glass on top: sky reflection via low roughness, frame and mullions.
shader_type spatial;
render_mode diffuse_burley, specular_schlick_ggx, cull_disabled;

uniform float room_depth = 1.0;          // in pane widths
uniform vec3 frame_color : source_color = vec3(0.16, 0.15, 0.17);
uniform float frame_width = 0.05;        // fraction of the pane
uniform bool mullions = true;
uniform bool shop = false;               // shop window: always lit, brighter, shelves
uniform vec3 shop_light : source_color = vec3(1.0, 0.8, 0.55);
uniform float light_energy = 1.4;

float h1(float x) { return fract(sin(x * 127.1) * 43758.5453); }

vec3 room_tint(float seed) {
	// warm and cool interiors: paper, wood, painted plaster, a few coloured ones
	vec3 a = vec3(0.92, 0.78, 0.58);
	vec3 b = vec3(0.70, 0.74, 0.80);
	vec3 c = vec3(0.86, 0.62, 0.62);
	vec3 col = mix(a, b, step(0.55, seed));
	return mix(col, c, step(0.88, seed));
}

// shop wall: shelf boards with rows of coloured goods between them
vec3 goods(vec3 wall, vec2 p, float seed) {
	vec2 q = vec2(p.x * 7.0, p.y * 2.5 + 0.2);
	vec2 c = floor(q);
	vec2 f = fract(q);
	float r = h1(c.x * 1.7 + c.y * 13.0 + seed * 50.0);
	float item = step(0.25, r) * step(f.y, 0.3 + 0.45 * fract(r * 7.0)) * step(0.1, f.x) * step(f.x, 0.9);
	vec3 paint = 0.3 + 0.2 * cos(6.28 * (fract(r * 31.0) + vec3(0.0, 0.33, 0.67)));
	vec3 col = mix(wall * 0.7, paint, item * 0.7);
	return mix(col, wall * 0.3, step(0.9, f.y));
}

void fragment() {
	vec2 uv = UV;
	float seed = COLOR.r;
	float lit = shop ? 1.0 : COLOR.g;
	float blinds = shop ? 0.0 : COLOR.b;

	// view ray in the pane's tangent space (x right, y up, z into the room)
	vec3 v = -VIEW;
	vec3 rd = normalize(vec3(dot(v, TANGENT), dot(v, -BINORMAL), -dot(v, NORMAL)));
	vec3 ro = vec3(uv * 2.0 - 1.0, 0.0);
	float depth = room_depth * 2.0;
	// distances to the planes x=±1, y=±1, z=depth
	vec3 inv = 1.0 / max(abs(rd), vec3(1e-4)) * sign(rd + 1e-6);
	float tx = ((rd.x > 0.0 ? 1.0 : -1.0) - ro.x) * inv.x;
	float ty = ((rd.y > 0.0 ? 1.0 : -1.0) - ro.y) * inv.y;
	float tz = (depth - ro.z) * inv.z;
	float t = min(min(tx, ty), tz);
	vec3 hit = ro + rd * t;

	// shop walls are pale: the light already carries the shop colour
	vec3 tint = shop ? mix(shop_light, vec3(0.8), 0.65) : room_tint(seed);
	vec3 col;
	float shade;
	if (t == tz) {
		// back wall: tint, a picture / shelf band, darker skirting
		col = tint * 0.8;
		float band = smoothstep(0.02, 0.0, abs(hit.y - (0.1 + 0.4 * h1(seed + 3.0)))) ;
		col = mix(col, col * 0.5, band * 0.6);
		if (shop) {
			col = goods(col, hit.xy, seed);
		} else if (h1(seed + 7.0) > 0.6) {
			// a frame on the wall
			vec2 q = abs(hit.xy - vec2(h1(seed) - 0.5, 0.2));
			col = mix(col, vec3(0.2, 0.18, 0.2), step(max(q.x, q.y), 0.25) * 0.8);
		}
		shade = 0.75;
	} else if (t == ty) {
		// floor (rd.y < 0) or ceiling
		col = rd.y < 0.0 ? vec3(0.32, 0.22, 0.16) : tint * 1.05;
		shade = rd.y < 0.0 ? 0.6 : 1.0;
	} else {
		col = tint * 0.7;   // side walls
		if (shop) {
			col = goods(col, hit.zy, seed + 0.37);
		}
		shade = 0.65;
	}
	// ceiling lamp falloff from the room centre top
	float lamp = 1.0 - smoothstep(0.2, 2.6, distance(hit, vec3(0.0, 0.9, depth * 0.5)));
	vec3 room = col * shade * (0.25 + 0.75 * lamp);

	// blinds / curtains from the top
	float bl = step(1.0 - blinds * 0.9, 1.0 - uv.y);
	vec3 blind_col = mix(vec3(0.85, 0.8, 0.7), tint, 0.4) * (0.6 + 0.4 * step(0.5, fract(uv.y * 30.0)));
	room = mix(room, blind_col * 0.8, bl);

	vec3 light = lit > 0.5 ? (shop ? shop_light : vec3(1.0, 0.82, 0.6)) * light_energy : vec3(0.0);
	// dark rooms: a faint cool fill so they are not pure black
	vec3 dark = room * vec3(0.05, 0.06, 0.1);

	// frame and mullions
	vec2 e = min(uv, 1.0 - uv);
	float frame = step(min(e.x, e.y), frame_width);
	if (mullions && !shop) {
		frame = max(frame, step(abs(uv.x - 0.5), frame_width * 0.5));
		frame = max(frame, step(abs(uv.y - 0.62), frame_width * 0.5));
	}

	ALBEDO = mix(vec3(0.02, 0.025, 0.035), frame_color, frame);
	ROUGHNESS = mix(0.05, 0.6, frame);
	SPECULAR = mix(0.6, 0.3, frame);
	EMISSION = (1.0 - frame) * (lit > 0.5 ? room * light : dark);
}
