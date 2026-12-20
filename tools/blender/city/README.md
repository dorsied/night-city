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

## Rules from pear (2026-12-19)

- Calm, realistic colours; the palette (#E258B7 #8FEBDC #AC9ACC #3B2762) only as accents.
- No per-window facade detail. Light and colour come from Shibuya-style
  billboards, screens, blade signs and ad-holograms, and only where they are
  seen from main streets (street rank <= 1).
- Real-city feel: streets not always parallel or perpendicular, real
  architecture, no identical neighbours.
- Kitaygorod, Furry type shi and New otso must look clearly different.
- No trees in nature for now.
- No heavy realism pass (PBR maps, many lights): it was too heavy for pear's PC
  and looked too smooth. Keep tiny nearest-filtered textures.
- Ground layer heights stay separate (see `core.py` docstring) so nothing flickers.
- Karpathy-style working rules: state assumptions, keep it simple, surgical
  changes, check results against a clear goal.
