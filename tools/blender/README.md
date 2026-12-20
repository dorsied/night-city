# Blender asset scripts

PS1-style models for Chiro Moon, built from code so they can be regenerated.
Palette: #E258B7 pink, #8FEBDC mint, #AC9ACC lavender, #3B2762 deep purple.
Textures are tiny (8–128 px) and imported with nearest filtering
(`scripts/import/ps1_material_import.gd`).

| Script | Output |
|---|---|
| `build_building.py` | `assets/models/buildings/arcade_building.glb` + `assets/models/source/arcade_building.blend` |
| `build_npc.py` | `assets/models/characters/npc_mika.glb` (rigged, `Idle` animation) + `.blend` |
| `build_holly.py` | `assets/models/characters/holly.glb` (detailed, ~55k tris, smooth-shaded with subdivided body, arms, hands and hair; head built from the measured side profile; proportions measured from the front reference; rigged, A-pose rest, `Idle` animation), `holly_guitar.glb` prop + `.blend`; `-- --turnaround` also renders `docs/renders/holly-{turnaround,face,bust,overlay}.png` |

Run with Blender (needs Pillow and numpy in Blender's Python, or the `bpy` pip module):

```
blender --background --python tools/blender/build_building.py
blender --background --python tools/blender/build_npc.py
blender --background --python tools/blender/build_holly.py -- --turnaround
```

Running a script overwrites the `.blend` and `.glb`, so hand edits made in the
`.blend` files should be exported to `.glb` from Blender instead.
