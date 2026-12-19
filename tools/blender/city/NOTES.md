# City map notes

## Group A (trade_center, lil_sapporo, bullshit, strange)

Helpers that live in the district files for now and may be worth moving into `core.py`:

- **River-aware lamps.** `core.street_lamps` walks every block edge, and blocks
  span the river, so lamps stood in the water (about 35 lamps in trade_center,
  25 in bullshit). `trade_center.tc_lamps` / `lil_sapporo.ls_lamps` skip points
  closer than `RIVER_W / 2 + 3` to the river or outside the zone. A
  `river_pad` check inside `street_lamps` / `street_trees` would fix every district.
- **Setback retry in `lay_out`.** A slot that hits an `Excl` shape, the river or
  the 6 m zone-edge margin is dropped, so blocks along parks and zone edges stay
  empty. `lil_sapporo.ls_lay_out` pushes such a slot deeper into its block in
  3 m steps (up to 18 m) first; pushed slots get rank 3 (no ads, they're off the street).
- **Small zones.** `split_blocks` + the 6 m edge margin left strange with one
  building and bullshit with 8. Both now place buildings themselves (packing
  with spacing checks against zone, river and each other), not with `lay_out`.
- trade_center's landmark hall used to reach 2 m into the river; it now
  sits 3 m inland of `LANDMARK` (same position, rotation and portico).

# City notes

## Group B (kitaygorod, furry_type_shi, new_otso)

Helpers written inside district files that could move to core.py if others want them:

- `edges(blocks, min_rank, max_rank, min_len)` (kitaygorod.py): iterate block edges as
  `(A, B, u, n, L, rank)` with `n` pointing into the block. street_lamps/street_trees and
  several districts re-implement this loop.
- `rrect(...)` (furry_type_shi.py): rounded-rectangle prism (stadium when r = d/2). Avoids
  the coplanar box-top + cylinder-cap overlap that z-fights.
- `pastel(...)` (furry_type_shi.py): `fac_mat` whose albedo also feeds a faint emission.
  An `emit=` argument on `fac_mat` would do the same.
- `infill(...)` (new_otso.py): drops extra low lots inside blocks wherever there is room
  (lay_out leaves big blocks almost empty when an Excl circle covers part of them).

Fixed in group B: the new_otso arena used to reach about 50 m into trade_center. It is now
centred at map px (1265, 240) with an 80 m plaza, which keeps it inside the zone.
