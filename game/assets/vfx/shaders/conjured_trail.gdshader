shader_type canvas_item;
render_mode unshaded;
// The flame a conjured blade leaves behind. UV.x is age (0 at the blade), UV.y runs from the tip inward.
uniform vec4 tones[5] : source_color;
uniform float beat = 0.0;

float grain(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.55); }

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(grain(i), grain(i + vec2(1.0, 0.0)), f.x),
			mix(grain(i + vec2(0.0, 1.0)), grain(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	float age = UV.x;
	float streak = noise(vec2(age * 5.0 - beat, UV.y * 11.0));
	float room = pow(max(1.0 - age, 0.0), 0.75);          // it thins toward the outer edge as it cools
	float depth = UV.y / max(room, 0.001) + (streak - 0.5) * 0.55;
	if (depth > 1.0 || age + (streak - 0.5) * 0.35 > 0.93) {
		discard;
	}
	float glow = (1.0 - depth) * (1.0 - age * 0.85) + (streak - 0.5) * 0.18;
	int tone = glow > 0.80 ? 4 : glow > 0.60 ? 3 : glow > 0.40 ? 2 : glow > 0.20 ? 1 : 0;
	COLOR = vec4(tones[tone].rgb, 1.0);
}
