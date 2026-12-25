---
name: gameplay
description: "Implement Kiana controls, interactions, combat or game systems in Strive's Godot 4.8 project."
---

Trace the input action, player state and scene owner before changing behavior.
For interactions inspect game/scripts/player/kiana.gd and the probe's body and
area order. For transitions check game/scripts/core/main.gd, area.gd. Match physics layers and timing contracts in game/STUDIO.md.

Reproduce with player input. Test interruption, repeated input and recovery
after a menu or a restart as relevant. Choose affected game/tools tests.
If persisted data changes, check the save-system workflow. Route any visual
asset requests through the director.
