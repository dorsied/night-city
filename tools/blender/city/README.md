# City map: one project per district

`build_city.py <district>` builds one district into its own
`assets/models/source/city/<district>.blend` and
`assets/models/city/districts/<district>.glb`. Districts are placed in world
space, so all `.glb` files line up in `scenes/city/city_districts.tscn`.
`build_city.py all` builds the combined overview `city_map.blend`/`.glb`.

| File | What |
|---|---|
| `core.py` | Map outline (ZONES, river, bridges, `W()` map px -> metres), materials, ad/hologram textures, `MB` mesh builder, street network (`lay_out`, `street_ad`, `Picker`, ...) |
| `districts/<name>.py` | One district, defines `build()` |

## Who owns what (parallel work)

| Group | Districts | Branch |
|---|---|---|
| A | trade_center, lil_sapporo, bullshit, strange | `claude/city-a-old-town` |
| B | kitaygorod, furry_type_shi, new_otso | `claude/city-b-alt-east` |
| C | rabotyagi, what_in_the_hell_is_this, nature | `claude/city-c-edges` |
| lead | core.py, river.py, build_city.py, combined city_map | `claude/project-thread-sr2a9v` |

Edit only your own district files. Need a change in `core.py` (new shared
helper, zone outline)? Put the helper in your district file first; if it
truly must be shared, describe it in `city/NOTES.md` on your branch and the
lead moves it into core. Commit your rebuilt `.blend`/`.glb` together with the
script that made them. Don't commit the combined `city_map.*` (the lead
rebuilds it after merging).

## Rules from pear (updated 2026-12-20)

pear's newest direction replaces the 2026-12-19 look rules: the city must look
polished and detailed, stylised but solid like Deadlock, never cheap. So:

- Real geometry, not painted detail: windows, doors and shop fronts come from
  the facade kit (`kit.py`, see its docstring). `fac_mat()` / `shop_pool()`
  register kit Specs automatically; custom facades use `kit.register(mat, kit.Spec(...))`.
- UVs in metres. No tiny pixel textures for new things: give materials plain
  colours and a name the Godot side maps to a PBR scan (`scripts/city/city_look.gd`:
  KINDS for ground, `K_*` for kit parts, GENERIC keywords such as Metal, Wood,
  Brick, Roof, Corr for everything else).
- Nothing may intersect or z-fight: offset coplanar layers, don't stack boxes
  inside each other's faces. Single faces seen from below need an underside.
- Doors and shop fronts face the street (box side 0 = local -y = street front).
- Calm colours with the palette (#E258B7 #8FEBDC #AC9ACC #3B2762) as accents;
  light comes from billboards, signs, shop fronts and lit windows.
- Real-city feel: non-grid streets, real architecture, no identical neighbours.
  Kitaygorod, Furry type shi and New otso must look clearly different.
- Ground layer heights stay separate (see `core.py` docstring) so nothing flickers.
- Budget: about 250k triangles of buildings per district; check with Blender
  before committing.
- Karpathy-style working rules: state assumptions, keep it simple, surgical
  changes, check results against a clear goal.
