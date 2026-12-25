extends Control
## Element magic HUD (training ground): a 3-slot queue next to the hearts card, the queued
## combo's name and cast type under it, then a row of combos still cooling
## down. What her fists carry stands top-right. Drawn in code in the minimal UI style (UIStyle).
const SLOT := 17
const GAP := 2
const PAD := 3
const ICONS := [
	preload("res://assets/ui/elements/fire.png"),
	preload("res://assets/ui/elements/ice.png"),
	preload("res://assets/ui/elements/lightning.png"),
	preload("res://assets/ui/elements/earth.png"),
	preload("res://assets/ui/elements/water.png"),
]
const MODE_NAMES := ["", "  around", "  fists", "  self"]
const MAX_CHIPS := 5

var magic: ElementMagic
var _sig := ""
var _dps := -1
var _touch := false


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(120, 60)


func _process(_delta: float) -> void:
	var player := get_tree().get_first_node_in_group(&"player")
	magic = player.get(&"elements") if player else null
	if magic == null or not magic.active():
		return
	# Redraw only when something visible changed (cooldowns in 0.1 s steps).
	var sig := "%s|%d|%s" % [magic.queue, magic.mode, ElementMagic.holding]
	var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
	_dps = trials.dps if trials and trials.show_dps else -1
	sig += "|%d|" % _dps
	var pad := get_tree().get_first_node_in_group(&"touch_pad") as Control
	_touch = pad != null and pad.visible
	sig += "%s%s" % [_touch, player.arts.element]
	for left in magic.support.timers.values():
		sig += "|%d" % ceili(left)
	if player.has_meta(&"combat_metrics"):
		sig += str(magic.support.metrics) + str(player.arts.strikes) + str(trials.last_hit if trials else 0)
	for k in magic.cooldowns:
		sig += "%s%d" % [k, int(magic.cooldowns[k] * 10.0)]
	if sig != _sig:
		_sig = sig
		queue_redraw()


func _draw() -> void:
	if magic == null:
		return
	_fists()
	var w := PAD * 2 + SLOT * 3 + GAP * 2
	var h := PAD * 2 + SLOT
	if _dps >= 0:
		_text_chip(Vector2(w + 3, 0), "%d DPS" % _dps, UIStyle.TEAL)
	UIStyle.draw_frame(self, Rect2(0, 0, w, h), Color(UIStyle.FILL, UIStyle.PANEL_ALPHA),
			UIStyle.TEAL if ElementMagic.holding else Color("bd884f"))
	var key := magic.queue_key()
	var wait := magic.cooldown_left(key) if key != "" else 0.0
	if magic.mode == ElementMagic.Cast.IMBUE:
		wait = 0.0
	for i in 3:
		var r := Rect2(PAD + i * (SLOT + GAP), PAD, SLOT, SLOT)
		draw_rect(r, UIStyle.INK)
		if i < magic.queue.size():
			var e: int = magic.queue[i]
			draw_texture(ICONS[e], r.position + Vector2(0.5, 0.5).floor())
			if wait > 0.0:
				draw_rect(r, Color(UIStyle.INK, 0.6))
		else:
			draw_rect(Rect2(r.position + Vector2(7, 7), Vector2(3, 3)), UIStyle.RAISE)
	var y := h + 11
	if key != "":
		var name: String = ElementSpells.spell_name(key) + MODE_NAMES[magic.mode]
		var color: Color = ElementSpells.COLORS[ElementSpells.dominant(key)]
		if magic.mode == ElementMagic.Cast.IMBUE:
			name = "Burning fists" if key == "F" else "Only Fire for now"
		elif wait > 0.0:
			name += "  %.1f s" % wait
			color = UIStyle.MUTED
		_text_chip(Vector2(0, h + 1), name, color)
		y = h + 18
	# Cooldown chips: the combo's main element, darkened from the top as it recovers.
	var x := 0.0
	var chips := 0
	var row_y := float(y) if key != "" else float(h + 2)
	var keys := magic.cooldowns.keys()
	keys.sort_custom(func(a, b): return magic.cooldowns[a] < magic.cooldowns[b])
	for k: String in keys:
		if chips >= MAX_CHIPS:
			break
		var left: float = magic.cooldowns[k]
		var frac := clampf(left / ElementSpells.cooldown(k), 0.0, 1.0)
		var r := Rect2(x, row_y, SLOT, SLOT)
		UIStyle.draw_frame(self, r, Color(UIStyle.FILL, UIStyle.PANEL_ALPHA), UIStyle.LINE)
		draw_texture(ICONS[ElementSpells.dominant(k)], r.position + Vector2(0.5, 0.5).floor())
		var dark := ceilf((SLOT - 2) * frac)
		draw_rect(Rect2(r.position + Vector2(1, 1), Vector2(SLOT - 2, dark)), Color(UIStyle.INK, 0.72))
		var ready := floorf((SLOT - 2) * (1.0 - frac))
		draw_rect(Rect2(r.position + Vector2(1, SLOT - 1), Vector2(ready, 1)),
				ElementSpells.COLORS[ElementSpells.dominant(k)])
		# one dot per element in the combo
		for d in k.length():
			draw_rect(Rect2(r.position + Vector2(2 + d * 3, SLOT - 3), Vector2(2, 1)), UIStyle.CREAM)
		x += SLOT + GAP
		chips += 1


## A line of text on a small flat panel, like the HUD's other chips. Returns its rect.
func _text_chip(at: Vector2, text: String, color: Color, extra_h := 0) -> Rect2:
	var r := Rect2(at, Vector2(_width(text), 15 + extra_h))
	UIStyle.draw_frame(self, r, Color(UIStyle.FILL, UIStyle.PANEL_ALPHA), UIStyle.LINE)
	UIStyle.draw_text(self, at + Vector2(3, 11), text, color)
	return r


func _width(text: String) -> float:
	return ceilf(UIStyle.BODY_FONT.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, UIStyle.BODY_SIZE).x) + 7.0


## Top right: what her fists carry, the hint to light them, and the boons she gave herself.
func _fists() -> void:
	var hero := magic.player
	var arts: MartialArts = hero.arts
	var lit := arts.element != ""
	var right := (399.0 if _touch else 472.0) - position.x
	var tint: Color = ElementSpells.COLORS[ElementSpells.dominant(arts.element)] if lit else UIStyle.CREAM
	var label := "Burning fists" if lit else "Martial arts"
	var card := _text_chip(Vector2(right - _width(label), 0), label, tint, 4)
	draw_rect(Rect2(card.position + Vector2(3, 14), Vector2(card.size.x - 6, 2)), tint)
	var at := Vector2(right, 21)
	var key := magic.queue_key()
	if ElementMagic.holding and magic.mode != ElementMagic.Cast.IMBUE and key != "" and key in arts.ELEMENTS:
		var hint := "H / LT  Burning fists"
		_text_chip(Vector2(right - _width(hint), 21), hint, ElementSpells.COLORS[ElementSpells.dominant(key)])
		at.y += 17
	elif ElementMagic.holding and magic.mode == ElementMagic.Cast.IMBUE and key == "":
		_text_chip(Vector2(right - _width("Let go"), 21), "Let go", UIStyle.CREAM)
		at.y += 17
	for k in magic.support.timers:
		var t: float = magic.support.timers[k]
		if t > 0:
			at.x -= 24
			_text_chip(at,k+str(ceili(t)),ElementSpells.COLORS[ElementSpells.LETTERS.find(k)])
	if hero.has_meta(&"combat_metrics"):
		var m: Dictionary = magic.support.metrics
		var trials := get_tree().get_first_node_in_group(&"combat_trials") as CombatTrials
		if trials:
			_text_chip(Vector2(-position.x+7,199),"Last %d   Peak %d   Attack %d ms" %
				[trials.last_hit, trials.max_hit, roundi(1000 * arts.last_attack_seconds)],UIStyle.CREAM)
		_text_chip(Vector2(-position.x+7,215),"Strikes %d   Switches %d   DoT %d   Reactions %d (+%d)" %
			[arts.strikes, arts.switches, m.dot,m.reactions,m.bonus],UIStyle.TEAL)
		_text_chip(Vector2(-position.x+7,231),"Heal %d   Block %d   Stagger %d   Control %.1fs" %
			[m.healing,m.prevented,m.staggers,m.control],UIStyle.CREAM)
