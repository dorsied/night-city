# Dialogue files

One JSON file per conversation, in a folder per community. Every file in
`data/dialogue/` is loaded at start; errors (missing nodes, typos in `next`)
are printed in the Output panel.

```jsonc
{
  "id": "jpop_intro",            // unique
  "community": "jpop_fans",      // CommunityData.id: whose spot it plays at
  "speaker": "Mika",             // default speaker (a node can override "speaker")
  "priority": 10,                // highest priority that matches is picked
  "once": true,                  // default true: plays once, then "done:<id>" is set
  "minutes": 10,                 // in-game minutes it takes (default 10)
  "requires": {                  // all optional
    "min_trust": {"jpop_fans": 40},
    "max_trust": {"block_boys": 0},
    "flags": ["met_block_boys"],
    "not_flags": ["met_jpop_fans"],
    "unlocks": ["area/opium_club_inside"],
    "after": "01:00", "before": "04:00"
  },
  "start": "start",
  "nodes": {
    "start": {
      "text": "…",
      "choices": [
        {"text": "Okay, show me.", "trust": {"jpop_fans": 5}, "ritual": true},
        {"text": "Bye.", "next": null}
      ]
    }
  }
}
```

A node or a choice can carry effects: `trust` (`{id: delta}`), `flags`,
`unlocks`, `minutes`. A choice goes to `next`, ends the talk when `next` is
null or missing, and with `"ritual": true` ends the talk and starts that
community's ritual. A node with no choices shows "…" and goes to its own `next`.

Trust from dialogue is exact: write trade-offs out (`{"jpop_fans": 15,
"block_boys": -15}`). Passive rivalries (CommunityData.rivals) only apply to
rituals.

Flags the game sets itself: `met_<community>` after the first talk,
`done:<id>` after a once-only conversation.
