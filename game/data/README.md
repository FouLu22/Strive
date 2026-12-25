# Game data (UI & systems)

Plain JSON, edited by hand. `GameState` loads `items.json` at start. It is included in exports
(see the `include_filter` of the Web preset).

## items.json
`id -> { name, description, kind, icon, equippable, stackable, max_count, price, shop_count }`
- `equippable`: `GameState.equip_item` accepts it. Nothing in the arena uses an equipped item.
- `stackable` + `max_count`: counted in `GameState.item_counts` (potions).

Code: `GameState.give_item(&"potion", 1)`, `has_item`, `item_count`, `consume_item`, `equip_item`.
