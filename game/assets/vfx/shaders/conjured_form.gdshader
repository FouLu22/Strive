shader_type canvas_item;
render_mode unshaded;
// A conjured weapon burns into shape from the grip outward and comes apart into embers.
uniform vec2 grip;            // sheet pixels
uniform vec2 axis = vec2(1.0, 0.0);
uniform float density = 2.0;  // sheet pixels per world unit
uniform float form = 1.0;     // 0 nothing, 1 whole
uniform float fade = 0.0;     // 0 whole, 1 gone
uniform float heat = 0.0;     // extra glow while it can hurt
uniform float reach = 46.0;   // world units from the grip to its far end
uniform bool across = false;  // it grows both ways from the grip, like a bow
uniform vec4 hot : source_color = vec4(1.0, 0.984, 0.863, 1.0);
uniform vec4 gold : source_color = vec4(1.0, 0.847, 0.353, 1.0);
uniform vec4 flame : source_color = vec4(0.933, 0.29, 0.133, 1.0);

float grain(vec2 p) { return fract(sin(dot(p, vec2(12.99, 78.23))) * 43758.55); }

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	vec2 px = floor(UV / TEXTURE_PIXEL_SIZE);
	float along = dot(px - grip, axis) / density;
	if (across) {
		along = abs(along);
	}
	float n = grain(floor((px - grip) / 2.0));
	float rim = mix(-16.0, reach + 14.0, form) - along - n * 9.0;
	float left = n * 0.62 + clamp(along / reach, 0.0, 1.0) * 0.38 - fade * 1.04;
	if (c.a < 0.5 || rim < 0.0 || left < 0.0) {
		discard;
	}
	if (rim < 5.0 || (fade > 0.0 && left < 0.09)) {
		c = hot;
	} else if (rim < 10.0 || (fade > 0.0 && left < 0.18)) {
		c = gold;
	} else if (fade > 0.0 && left < 0.27) {
		c = flame;
	}
	c.rgb = mix(c.rgb, gold.rgb, heat * 0.35 * step(0.35, c.g));
	COLOR = vec4(c.rgb, 1.0);
}
