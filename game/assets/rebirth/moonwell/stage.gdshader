// Lights the arena that arenas/moonwell.py draws. It runs in a 960x540 viewport, so every result is one art pixel.
// Light is cool in the shade and warm in the sun, and it changes in visible steps, never in smooth gradients.
shader_type canvas_item;
render_mode unshaded, blend_disabled;

const int LIGHTS = 8;
const int CASTERS = 8;
const vec2 SIZE = vec2(960.0, 540.0);

uniform sampler2D painting : filter_nearest;
uniform sampler2D relief : filter_nearest;
uniform sampler2D masks : filter_nearest;
uniform sampler2D light : filter_nearest;
uniform sampler2D lamplight : filter_nearest;               // light that never moves: lanterns (r) and moonstones (g)
uniform sampler2D grain : filter_nearest, repeat_enable;   // two smooth noises (r, g) and one per-pixel noise (b)
uniform float clock = 0.0;
uniform vec3 shade = vec3(0.60, 0.61, 0.95);
uniform vec3 sun = vec3(0.68, 0.47, 0.10);
uniform vec3 runes = vec3(0.35, 0.9, 1.0);   // what the inlaid channels glow with
uniform float rune_power = 0.35;
uniform int light_count = 0;
uniform vec4 lamps[LIGHTS];    // x, y on the floor, height, radius
uniform vec4 tints[LIGHTS];    // colour, strength
uniform int caster_count = 0;
uniform vec4 casters[CASTERS]; // feet x, y, half width, height

vec4 at(sampler2D map, vec2 p) {
	return texelFetch(map, ivec2(clamp(p, vec2(0.0), SIZE - 1.0)), 0);
}

// How much of a light that comes from `from` a standing figure takes away at `p`. `reach` is the shadow's length.
float blocked(vec2 p, vec2 dir, vec4 body, float reach) {
	vec2 d = p - body.xy;
	d.y *= 1.35;
	float along = dot(d, dir);
	float wide = body.z * (1.0 - 0.35 * clamp(along / reach, 0.0, 1.0));
	return step(-2.0, along) * step(along, reach) * step(abs(dot(d, vec2(-dir.y, dir.x))), wide);
}

vec3 water_colour(float depth) {
	if (depth < 1.5) return vec3(0.52, 0.93, 0.83);
	if (depth < 2.5) return vec3(0.27, 0.82, 0.80);
	if (depth < 3.5) return vec3(0.15, 0.68, 0.76);
	if (depth < 4.5) return vec3(0.11, 0.55, 0.72);
	if (depth < 5.5) return vec3(0.09, 0.43, 0.66);
	if (depth < 6.5) return vec3(0.09, 0.33, 0.59);
	return vec3(0.09, 0.26, 0.52);
}

void fragment() {
	vec2 p = floor(UV * SIZE);
	vec4 mask = at(masks, p);

	// Wind: a gust crosses the arena and bends what can bend by whole pixels.
	float gust = sin(clock * 1.7 - p.x * 0.021 + p.y * 0.012) + 0.6 * sin(clock * 3.1 + p.x * 0.05);
	vec2 q = p - vec2(round(gust * mask.g * 1.6), 0.0);
	vec4 there = at(masks, q);
	if (there.g < 0.2) q = p;
	else mask = there;
	vec3 paint = at(painting, q).rgb;
	vec4 lit = at(light, q);
	vec2 face = at(relief, q).rg * 2.0 - 1.0;
	float depth = floor(mask.r * 7.0 + 0.5);
	bool wet = depth > 0.5;
	bool falling = lit.g > 0.5;
	float spark = 0.0;

	if (falling) {
		// Long streaks at two speeds. Foam gathers at the lip and at the foot.
		float a = texelFetch(grain, ivec2(int(p.x) & 127, int(p.y * 0.22 - clock * 26.0) & 127), 0).r;
		float b = texelFetch(grain, ivec2(int(p.x * 1.7) & 127, int(p.y * 0.35 - clock * 41.0) & 127), 0).g;
		float v = a * 0.6 + b * 0.55 + smoothstep(46.0, 78.0, p.y) * 0.35;
		paint = v > 0.80 ? vec3(0.95, 1.0, 0.97) : v > 0.64 ? vec3(0.60, 0.93, 0.92) : v > 0.46 ? vec3(0.27, 0.76, 0.85) : vec3(0.14, 0.52, 0.76);
		wet = false;
	} else if (wet) {
		vec2 drift = vec2(clock * 3.0, clock * 1.3);
		float a = texture(grain, (p * vec2(1.0, 1.5) + drift) / 128.0).r;
		float b = texture(grain, (p * vec2(1.0, 1.5) - drift.yx * 1.4 + 37.0) / 128.0).g;
		vec3 under = at(painting, p + vec2(round(sin(p.y * 0.35 + clock * 2.2)), 0.0)).rgb;
		float d = clamp(depth + (a - 0.5) * 1.6, 1.0, 7.0);
		paint = mix(under, water_colour(d), clamp(0.46 + d * 0.085, 0.0, 0.94));
		float line = abs(a - b);
		if (line < 0.010) { paint = mix(paint, vec3(0.70, 1.0, 0.92), 0.45); spark = 1.0; }
		else if (line < 0.03) paint = mix(paint, vec3(0.45, 0.93, 0.90), 0.28);
		// Foam breathes in and out along every shore, in pieces.
		float wash = sin(clock * 1.3 + a * 9.0);
		if (depth < 1.5 && b * 0.8 + a * 0.2 + wash * 0.07 > 0.64) paint = vec3(0.86, 1.0, 0.94);
		float glint = texelFetch(grain, ivec2(p) & ivec2(127), 0).b;
		if (glint > 0.985 && sin(clock * 2.6 + glint * 900.0) > 0.72) { paint = vec3(1.0, 1.0, 0.90); spark = 2.0; }
	}

	// Sun, with cloud shadow sliding over it.
	float cloud = texture(grain, (p * 0.22 + vec2(clock * 1.9, clock * 0.8)) / 128.0).r;
	float flutter = texture(grain, (p + vec2(sin(clock * 0.9) * 2.0, 0.0)) / 128.0).g;
	float day = floor(clamp(lit.r + (flutter - 0.5) * 0.22 * step(0.1, lit.r) * step(lit.r, 0.9), 0.0, 1.0) * 3.0 + 0.5) / 3.0;
	if (wet) day = max(day, 0.67);
	day *= cloud > 0.70 ? 0.45 : cloud > 0.64 ? 0.75 : 1.0;
	float under_foot = 0.0;
	if (lit.b < 0.3) {
		for (int c = 0; c < caster_count; c++) {
			day *= 1.0 - blocked(p, vec2(0.89, 0.45), casters[c], casters[c].w * 0.75);
			vec2 e = (p - casters[c].xy) / vec2(casters[c].z * 1.25, casters[c].z * 0.62);
			under_foot = max(under_foot, step(dot(e, e), 1.0));
		}
	}
	vec3 sum = shade * (1.0 - 0.22 * under_foot) + sun * day * (1.0 - 0.25 * (face.x + face.y));

	// Lanterns and moonstones are drawn beforehand and only flicker. Spells and the mage bring lights that move.
	vec2 still = at(lamplight, q).rg * 1.5;
	float beat = 0.90 + 0.07 * sin(clock * 9.0 + floor(p.x / 200.0) * 2.1) + 0.05 * sin(clock * 15.7 + floor(p.x / 200.0));
	vec3 beams = vec3(1.0, 0.62, 0.22) * still.r * 0.85 * beat + vec3(0.37, 0.83, 1.0) * still.g * 0.3;
	float rough = (texelFetch(grain, ivec2(p) & ivec2(127), 0).g - 0.5) * 0.10;
	vec3 normal = normalize(vec3(face * 1.2, 0.55));
	for (int i = 0; i < light_count; i++) {
		vec3 to = vec3(lamps[i].xy - p, 0.0);
		to.y *= 1.35;
		float far = length(to.xy) / lamps[i].w;
		if (far >= 1.0) continue;
		float power = 1.0 - far + rough;
		power = floor(smoothstep(0.0, 1.0, power) * 8.0 + 0.6) / 8.0;
		vec3 dir = normalize(vec3(to.xy, lamps[i].z + 6.0 - lit.b * 24.0));
		power *= mix(0.62, 1.5, clamp(dot(normal, dir), 0.0, 1.0));
		if (i < 4 && lit.b < 0.3) {
			for (int c = 0; c < caster_count; c++) {
				vec2 away = casters[c].xy - lamps[i].xy;
				away.y *= 1.35;
				float gap = length(away);
				if (gap > 7.0 && gap < lamps[i].w) {
					float reach = casters[c].w * clamp(gap / max(lamps[i].z, 8.0), 0.5, 2.6);
					power *= 1.0 - 0.8 * blocked(p, away / gap, casters[c], reach);
				}
			}
		}
		vec3 beam = tints[i].rgb * tints[i].a * power;
		beams += beam;
	}
	// Overlapping lamps never burn out to white: the sum bends towards a limit and keeps its colour.
	beams = beams * 1.5 / (1.0 + 0.75 * max(beams.r, max(beams.g, beams.b)));
	// Coloured light also takes the place of some daylight, so fire on violet stone turns orange and not pink.
	float most = max(beams.r, max(beams.g, beams.b));
	sum = mix(sum, sum * beams / max(most, 0.01), clamp(most * 0.55, 0.0, 0.62));
	vec3 done = paint * (sum + beams * (1.0 + spark)) + beams * (0.15 + 0.12 * spark);

	// Things that make their own light. Two thirds means an inlaid channel, which breathes and answers magic.
	float own = mask.b;
	if (own > 0.9) done = max(done, paint * 1.12);
	else if (own > 0.5) {
		float pulse = 0.75 + 0.25 * sin(clock * 1.6 + length(p - vec2(480.0, 270.0)) * -0.05);
		done = mix(done, runes * (0.55 + 0.75 * rune_power) * (0.65 + 0.5 * dot(paint, vec3(0.33))), clamp((0.45 + rune_power) * pulse, 0.0, 1.0));
	}
	COLOR = vec4(min(done, vec3(1.0)), 1.0);
}
