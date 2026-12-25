extends RefCounted
## Native pixels for the 2x arena HUD. White glints, brass bevels and plum
## shadows echo Kiana's reds, golds and whites. All images are cached.
const HEART := [
	"   *****      *****   ",
	"  *+++++*    *+++++*  ",
	" *+=====+*  *+=====+* ",
	"*+=@@@===+**+=======+*",
	"*+@@============@@==+*",
	"*+@=================+*",
	"*+==================+*",
	"*+===============---+*",
	" *+===========-----+* ",
	"  *+========------+*  ",
	"   *+=====-------+*   ",
	"    *+==--------+*    ",
	"     *+--------+*     ",
	"      *+------+*      ",
	"       *+----+*       ",
	"        *+--+*        ",
	"         *++*         ",
	"          **          ",
]
const TRIM := Color("bd884f")
const LIGHT := Color("ffda84")
static var _hearts := {}

static func heart(quarters: int) -> Texture2D:
	if not _hearts.has(quarters):
		var image := Image.create(22, 20, false, Image.FORMAT_RGBA8)
		var palette := {"*": Color("210e2a"), "+": Color("fd9970"), "@": Color("fff3ca"),
				"=": Color("fb4056"), "-": Color("b41847")}
		for y in HEART.size():
			for x in HEART[y].length():
				var key: String = HEART[y][x]
				if key == " ":
					continue
				var color: Color = palette[key]
				if x * 4 >= quarters * 22 and key != "*":
					color = Color("896585") if key == "+" else Color("362642")
				image.set_pixel(x, y + 1, color)
		_hearts[quarters] = ImageTexture.create_from_image(image)
	return _hearts[quarters]


static func trim(panel: Control) -> void:
	panel.draw.connect(func():
		var rect := Rect2(Vector2.ZERO, panel.size)
		UIStyle.draw_frame(panel, rect, Color("1e1932"), TRIM)
		panel.draw_rect(Rect2(2, 1, panel.size.x - 4, 1), Color("453250"))
		for x in [1, panel.size.x - 3]:
			for y in [1, panel.size.y - 3]:
				panel.draw_rect(Rect2(x, y, 2, 2), LIGHT))
