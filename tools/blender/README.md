# Blender asset scripts

PS1-style models for Chiro Moon, built from code so they can be regenerated.
Palette: #E258B7 pink, #8FEBDC mint, #AC9ACC lavender, #3B2762 deep purple.
Textures are tiny (8–128 px) and imported with nearest filtering
(`scripts/import/ps1_material_import.gd`).

| Script | Output |
|---|---|
| `build_building.py` | `assets/models/buildings/arcade_building.glb` + `assets/models/source/arcade_building.blend` |
| `build_npc.py` | `assets/models/characters/npc_mika.glb` (rigged, `Idle` animation) + `.blend` |
| `holly/build.py` | `assets/models/characters/holly.glb` + painted atlases in `characters/holly/` + `assets/models/source/holly.blend`. Painterly hero style, about 129k triangles, rigged, `Idle` loop |
| `build_holly.py` | `assets/models/characters/holly_guitar.glb` only (the older Holly in it is retired) |

Run with Blender (needs Pillow and numpy in Blender's Python, or the `bpy` pip module):

```
blender --background --python tools/blender/build_building.py
blender --background --python tools/blender/build_npc.py
blender --background --python tools/blender/holly/build.py
```

Running a script overwrites the `.blend` and `.glb`, so hand edits made in the
`.blend` files should be exported to `.glb` from Blender instead.

## Holly (painterly characters)

- Body: "Human Base Meshes" v1.4.1 by Blender Studio, CC0 (`holly/holly_base_female.blend` holds the female mesh and eyes).
- `face.py` reshapes the face through landmarks, `body.py` sets the proportions through the rig, `cloth.py` grows the clothes
  from the body and drapes the poncho with a cloth simulation (result kept in `poncho_drape.npy`; delete it to simulate again).
- `paint.py` and `materials.py` paint the 2048 px atlases with brush strokes.
- Needs `scipy` besides numpy and Pillow. In Godot, `scripts/import/painterly_character_import.gd` applies
  `assets/shaders/painterly_character.gdshader`.
