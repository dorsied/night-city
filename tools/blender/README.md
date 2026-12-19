# Blender asset scripts

PS1-style models for Chiro Moon, built from code so they can be regenerated.
Palette: #E258B7 pink, #8FEBDC mint, #AC9ACC lavender, #3B2762 deep purple.
Textures are tiny (8–128 px) and imported with nearest filtering
(`scripts/import/ps1_material_import.gd`).

| Script | Output |
|---|---|
| `build_building.py` | `assets/models/buildings/arcade_building.glb` + `assets/models/source/arcade_building.blend` |
| `build_npc.py` | `assets/models/characters/npc_mika.glb` (rigged, `Idle` animation) + `.blend` |
| `build_city_map.py` | `assets/models/city/city_map.glb` + `assets/models/source/city_map.blend`: all 10 districts from `references/city/` (map-export.png layout, river + 5 bridges, irregular street network, district architecture, billboards on main streets only, PBR normal/roughness maps, wet asphalt, point lights for lamps and big screens, `View_*` street-level empties). Open `scenes/city/city_map.tscn` in Godot for the lit night setup. One `Ground_*`, `Buildings_*`, `Props_*` mesh and a `Zone_*` empty per district |

Run with Blender (needs Pillow and numpy in Blender's Python, or the `bpy` pip module):

```
blender --background --python tools/blender/build_building.py
blender --background --python tools/blender/build_npc.py
blender --background --python tools/blender/build_city_map.py
```

Running a script overwrites the `.blend` and `.glb`, so hand edits made in the
`.blend` files should be exported to `.glb` from Blender instead.
