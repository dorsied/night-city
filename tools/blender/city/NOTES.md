# City map notes

## Group C (rabotyagi, what_in_the_hell_is_this, nature)

Possible core.py changes, for the lead to decide. Nothing here is needed for
the group C districts to build: they already do these things inside their
own files.

- `street_lamps(p, blocks, m=...)` never uses `m`: `lamp()` is called without
  it, so every district gets warm heads. Group C draws its own lamps (sodium
  in rabotyagi, cold white in what_in_the_hell_is_this). Fix: pass `m` on to
  `lamp()`, and let `lamp()` take a base `z` for lamps on terrain.
- `MB` writes separate vertices for every face, so a mesh can't be shade-smooth.
  nature welds and smooth-shades its terrain itself (`_smooth_shade` in
  `districts/nature.py`, bmesh `remove_doubles`). A shared `weld_smooth(ob)`
  would help any district with terrain or rounded shapes.
- Polygon clipping: nature clips its terrain grid cells to the zone polygon
  with `_clip`/`_ccw` (Sutherland-Hodgman, convex zones). Worth sharing if
  another district needs ground that follows its zone edge exactly.
