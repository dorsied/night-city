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
