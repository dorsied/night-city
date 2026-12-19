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
