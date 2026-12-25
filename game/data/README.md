# Game data (UI & systems)

Plain JSON, edited by hand. `GameState` loads `items.json` at start. It is included in exports
(see the `include_filter` of the Web preset).

## items.json
`id -> { name, description, kind, icon, equippable, stackable, max_count, price, shop_count, ammo }`
- `equippable`: can sit in the HUD item slot (cycle with Tab / RB).
- `stackable` + `max_count`: counted in `GameState.item_counts` (bombs, arrows, potions).
- `ammo`: the HUD shows the count of that item (the bow shows arrows).

Code: `GameState.give_item(&"bomb", 5)`, `has_item`, `item_count`, `consume_item`, `equip_item`.
