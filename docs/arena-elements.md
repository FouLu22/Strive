# Arena elemental field guide

Hold Space or RT while queuing. Release for forward, tap U or LB once for area or twice for self before releasing. H or LT puts the element on her fists; for now only a single Fire does. The three spell modes share a cooldown per recipe. Fire and Ice cancel, as do Lightning and Earth. Queuing Water alongside Lightning shocks Kiana. Use successive attacks for conduction.

## Status and self-cast keys

Each letter in a self cast grants its own boon. Its rank is the number of copies. It lasts 2 seconds plus rank. Refresh replaces the old rank.

| Letter | Contact | Self |
|---|---|---|
| F Fire | Burns for 1 + twice rank seconds, one damage each second. Primary burns spread on death. Heat caps at three. | Short fire pulse every 0.9 s |
| I Ice | Chill for 3 s at 60% speed. Two stacks or a wet target freeze for 2 s at standard resistance. | Retaliatory chill, rank two or higher absorbs one hit |
| L Lightning | Shock for 1.3 s with brief stun. | 18%, 24% or 30% haste |
| E Earth | Stagger with recovery protection, knockback and fracture | One absorbed hit per rank |
| W Water | Wet for 6 s, extinguish burns. | Heal half a heart immediately and every 1.5 s, cleanse one queue shock |

Hard control has a recovery window. Boars and enemies with poise resist control and have armor. Wolves take longer freezes. Slimes conduct more damage. Boss profiles shorten freezes and resist ordinary stun.

## Reactions

One primary reaction per hit. Each primary reaction locks for 0.85 s. Breaking ice or dousing a fresh burn can bypass the lock. Steam cannot repeat during its own lock. Secondary arcs and burst damage cannot emit additional reactions or gain the conductive bonus.

| Setup | Hit | Result |
|---|---|---|
| Wet | Lightning | Electrocution consumes wet for double base damage and arcs |
| Wet | Ice | Flash Freeze consumes wet |
| Burning | Water | Steam Burst extinguishes and staggers |
| Frozen | Lightning | Arc Fracture breaks ice for +3 and sends charged fragments to nearby foes |
| Frozen | Earth | Shatter breaks ice for +4 |
| Frozen | Fire | Thermal Shock breaks ice for +3 |
| Burning | Lightning | Plasma Burst consumes heat for +2 plus heat |
| Burning | Fire | Combustion at two heat or a heavy hit, +3 then reignite |
| Wet | Earth | Mud consumes wet, binds and slows |
| Armor | Heavy Earth | Armor Break, +2 and four seconds of fracture |
| Shocked | Water | Conductive Surge consumes shock for +2 and an arc |

## Spell balance

Forward and radial values are base damage budgets before reactions, protection, terrain and repeat effects. Shards list per-projectile power. Sprays list channel totals. Cooldowns use seconds. See ElementSpells.ARSENAL.

| Key | Forward shape | Forward | Area | Cooldown | Tactical use |
|---|---|---:|---:|---:|---|
| F | Flame cone | 3 | 2 | 2 | Build heat for Combustion |
| I | Frost dart | 2 | 1 | 2 | Prime a freeze |
| L | Lightning arc | 4 | 3 | 2.5 | Burst on a wet target |
| E | Stone lob | 3 | 2 | 2.5 | Interrupt after a wet hit or shatter ice |
| W | Jet | 1 | 1 | 2.5 | Peel enemies and set up Lightning |
| FF | Wide flame cone | 6 | 4 | 3.5 | Heat groups before a heavy fire hit |
| II | Three shards | 2 | 3 | 3.5 | Freeze directly for a stone |
| LL | Arc chain | 6 | 5 | 4 | Route lightning through a group of wet targets |
| EE | Stone breaker | 6 | 5 | 4.5 | Fracture armor before a combo |
| WW | Strong jet | 2 | 2 | 3 | Push pursuers through charged ground |
| FW | Steam cone | 4 | 3 | 3 | Extinguish burns for immediate burst |
| IW | Frost mist | 3 | 3 | 3.5 | Freeze on contact for a kick |
| FL | Burning arc | 5 | 4 | 4 | Prime Plasma Burst |
| IL | Frost arc | 4 | 3 | 4 | Shock and chill before closing in |
| FE | Incendiary stone | 4 | 3 | 3.5 | Stagger and ignite before Water |
| IE | Frost stone | 3 | 3 | 3.5 | Stop a rush |
| EW | Mud clod | 2 | 2 | 3 | Bog a pack |
| FFF | Expanding inferno | 9 | 7 | 7 | Hold the fire line then trigger steam |
| III | Glacier wave | 5 | 4 | 8 | Freeze a corridor |
| LLL | Pulsing storm | 11 | 9 | 8 | Detonate a wet pack with ranged burst |
| EEE | Rolling quake | 9 | 7 | 9 | Break the front line |
| WWW | Tidal wave | 3 | 3 | 6 | Crush against walls or pull then repel |
| FWW | Scalding geysers | 6 | 5 | 6 | Douse burns and leave steam on the floor |
| IWW | Frost flood | 4 | 4 | 7 | Halt a wide flank |
| FEE | Magma fragments | 7 | 6 | 8 | Crack armor then ignite scattered targets |
| IEE | Glacial rock | 6 | 5 | 8 | Lay an ice trail for shatter attacks |
| FEW | Steam rock | 5 | 4 | 7 | Soak a formation before Lightning |
| FFL | Blazing arcs | 7 | 6 | 7 | Build heat across a chain before plasma |
| FFE | Falling meteor | 8 | 6 | 7 | Pin a crowd in a burn zone |
| FFW | Steam vents | 6 | 5 | 7 | Spend existing burn stacks on pressure |
| FLL | Firestorm | 8 | 7 | 7 | Prime a burning group for shock |
| IIL | Frost blasts | 5 | 4 | 7 | Freeze several targets |
| IIE | Frozen shards | 5 | 4 | 7 | Freeze the front line |
| IIW | Ice vents | 4 | 4 | 7 | Lock movement |
| ILL | Ice storm | 7 | 6 | 7 | Chain shock and chill |
| IEW | Avalanche | 4 | 3 | 7 | Bog and freeze for a heavy strike |
| EEW | Mud roller | 5 | 4 | 7 | Break armor and muddy a lane |
| EWW | Swamp trap | 4 | 4 | 7 | Group enemies for chains |

Combat Lab metrics count healing and prevention in half-heart units, base burn ticks and primary reaction bonuses before multipliers, triggered reactions, stagger applications and cumulative enemy seconds spent under hard control. They are encounter-local and do not enter saves.
