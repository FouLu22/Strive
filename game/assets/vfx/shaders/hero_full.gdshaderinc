// Draws the mage at full detail. Her sprite's frames hold a stand-in laid out like the 128 px sheet. The picture comes from
// the clip's page (written by characters/mage/full.py): four times finer, in palette numbers, trimmed and packed. A clip
// without a page is drawn from its 128 px sheet.
// Each screen pixel averages the drawn pixels it covers, so she is exact at 4K and even at every other window size.
const float CELL = 512.0;

uniform sampler2D page : filter_nearest, repeat_disable;
uniform sampler2D palette : filter_nearest, repeat_disable;
uniform sampler2D places : filter_nearest, repeat_disable;   // two texels a frame: page x, y, width, height; cell x, y
uniform sampler2D small : filter_nearest, repeat_disable;
uniform vec2 grid = vec2(0.0);                               // frames and headings on the sheet; zero without a page
uniform vec4 flash_color = vec4(1.0);
uniform float flash_amount = 0.0;
varying vec4 tint;

void vertex() {
	tint = COLOR;
}

vec4 full(vec2 uv, vec2 span) {
	vec2 spot = uv * grid;
	ivec2 cell = ivec2(floor(spot));
	vec4 place = texelFetch(places, ivec2(cell.x * 2, cell.y), 0);
	vec2 at = fract(spot) * CELL - texelFetch(places, ivec2(cell.x * 2 + 1, cell.y), 0).xy;
	span = clamp(span * grid * CELL, vec2(0.01), vec2(5.0));
	vec2 low = max(at - span * 0.5, vec2(0.0));
	vec2 high = min(at + span * 0.5, place.zw);
	vec4 sum = vec4(0.0);
	for (float y = floor(low.y); y < high.y; y += 1.0) {
		for (float x = floor(low.x); x < high.x; x += 1.0) {
			int number = int(texelFetch(page, ivec2(place.xy + vec2(x, y)), 0).r * 255.0 + 0.5);
			if (number > 0) {
				vec2 share = min(high, vec2(x, y) + 1.0) - max(low, vec2(x, y));
				sum += vec4(texelFetch(palette, ivec2(number - 1, 0), 0).rgb, 1.0) * share.x * share.y;
			}
		}
	}
	return sum.a > 0.0 ? vec4(sum.rgb / sum.a, sum.a / (span.x * span.y)) : vec4(0.0);
}

void fragment() {
	vec2 span = fwidth(UV);
	// Anything else drawn with this material (a weapon, a guide line) keeps its own picture.
	bool hers = textureSize(TEXTURE, 0) == ivec2(3, 5);   // BLANK in hero_full.gd
	vec4 c = (!hers ? texture(TEXTURE, UV) : grid.x > 0.0 ? full(UV, span) : texture(small, UV)) * tint;
	COLOR = vec4(mix(c.rgb, flash_color.rgb, flash_amount), c.a);
}
