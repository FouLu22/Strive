// Blossom and leaves that hang in front of everyone. Same wind as stage.gdshader, in whole art pixels.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D sway : filter_nearest;
uniform float clock = 0.0;
uniform vec3 tint = vec3(1.08, 0.98, 1.02);
uniform vec3 glow = vec3(0.0);

void fragment() {
	vec2 size = vec2(textureSize(TEXTURE, 0));
	vec2 p = floor(UV * size);
	float gust = sin(clock * 1.7 - p.x * 0.021 + p.y * 0.012) + 0.6 * sin(clock * 3.1 + p.x * 0.05);
	float ripple = sin(clock * 2.3 + p.y * 0.16 + p.x * 0.07);
	float give = texelFetch(sway, ivec2(p), 0).r;
	vec2 q = clamp(p - vec2(round(gust * 1.2 + ripple * max(give, 0.4)), 0.0), vec2(0.0), size - 1.0);
	vec4 c = texelFetch(TEXTURE, ivec2(q), 0);
	COLOR = vec4(c.rgb * (tint + glow), c.a);
}
