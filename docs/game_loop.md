# Game loop

Explore → meet a subculture → ritual → gain / lose trust → unlocks → explore again,
all in **one continuous night** (22:00 → 06:00). At sunrise the ending is picked.

| Piece | File | What it does |
|---|---|---|
| `Game` autoload | `scripts/game/game.gd` | Owns the state (trust, flags, unlocks, visited spots, time), runs talk / ritual steps, save / load, sunrise |
| Night clock | `scripts/game/night_clock.gd` | 22:00 → 06:00. 7.5 real s per game minute (60 min if you only walk). Talks cost 10 min, rituals 30. Pauses in menus |
| Trust | `scripts/game/trust.gd` | −100..100 per community. Levels: hostile < −40 ≤ wary < 0 ≤ stranger < 15 ≤ known < 40 ≤ friend < 75 ≤ insider |
| Communities | `data/communities/*.tres` | Name, colour, ritual, rivals, unlocks per level, music. Edit in the Inspector |
| Dialogue | `data/dialogue/<community>/*.json` | Conversations with conditions and trust effects. Format: `data/dialogue/README.md` |
| Rituals | `scripts/rituals/ritual.gd` | Base class for minigames. Placeholder for everyone: `scenes/rituals/rhythm_ritual.tscn` |
| Endings | `scripts/game/endings.gd` | legend / insider / outcast / newcomer from trust + explored share |
| Save | `scripts/game/save_game.gd` | One JSON slot, `user://savegame.json`. Save at the dorm door, autosave after every talk and ritual |
| UI | `scripts/ui/` (look: `ui_theme.gd`, frames: `tools/ui/make_ui_textures.py`) | Status bar (clock + animated trust badges), location plaque, E prompt, ribbons, journal (Tab), dialogue box with choice trust pills, ending, title |
| Gated content | `scripts/game/unlock_gate.gd` | Show / hide a node (door blocker, new NPC) when an unlock id is earned |

Controls: E interact at a spot, 1–4 or mouse to choose, Tab journal, Esc leaves a ritual.

## Plugging in later work (can run in parallel)

- **A real ritual per community**: make a scene whose root extends `Ritual`, call
  `finish(score 0..1)`, set it as `ritual_scene` in that community's `.tres`.
  The concert / mosh pit is the natural place for the course crowd physics.
- **NPC AI (decision trees + scheduler, course)**: read
  `Game.trust.get_level(community_id)` / `get_value()` and listen to
  `Game.trust_changed`, `Game.level_changed`, `Game.flag_set`. Lives in `systems/ai`.
- **Pathfinding (A*, LPA*)**: map changes like doors closing can listen to
  `Game.unlocked` and `Game.clock.time_changed`. Lives in `systems/pathfinding`.
- **Physics / collisions (Euler, sweep-and-prune)**: `systems/physics`, used by the
  crowd ritual and NPC movement; the loop does not depend on Godot physics.
- **Dialogue writing**: only JSON files, no code. Run the tests to check them.

## Tests

`godot --headless --path . res://tests/test_loop.tscn` checks the loop rules,
every dialogue file, save / load and the endings (exits 1 on failure).

Exporting: add `data/*` (the JSON) to the export preset's "non-resource files" filter.

## Where things are in the city

`scenes/main.tscn` loads `scenes/city/city_world.tscn`: the 10 district models
(`city_districts.tscn`), trimesh collision generated at load
(`scripts/city/city_collision.gd`), a safety floor, and the spots under `Spots/`.
Move a spot by moving its node in the editor.

| Spot | District | Why |
|---|---|---|
| Dorm (spawn, save point) | Lil Sapporo, start of Odori park | calm student area, central |
| J-pop fans (+ Holly) | Lil Sapporo, Odori park fountain | Japanese district |
| Emo-punks | New Otso skate plaza | skate plaza + graffiti walls |
| Boys from the block | Bullshit courtyards | panel-block microrayon, garages |
| Opium | Kitaygorod gate | darkest, black-glass district |
| Main square | Trade center square | exploration only |

The old one-block blockout (`scenes/city/district.tscn`) is no longer loaded.

## Graphics quality

`scripts/settings/graphics.gd` (autoload `Graphics`) holds a Low / Medium / High
preset, saved in `user://settings.cfg` and switchable on the title screen or in
the F1 toolbox. It only touches nodes in the `graphics` group (main.tscn's 3D
SubViewport, WorldEnvironment and MoonLight, the player camera and its PostFX
quad), so scenes keep their High values in the editor. Medium (default) caps at
60 fps, renders at 85 % with FSR 1, uses FXAA instead of MSAA, half-res SSAO,
3 glow levels, hard-edged moon shadows to 60 m and a 520 m far plane.
