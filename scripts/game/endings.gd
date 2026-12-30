class_name Endings
extends RefCounted
## Picks the ending at sunrise from trust and how much of the city you saw.
## Thresholds are constants here so they are easy to tune in one place.

const LEGEND_MIN_TRUST := 40          ## every community at least "friend"
const LEGEND_MIN_EXPLORED := 0.8      ## share of community spots visited
const INSIDER_MIN_TRUST := 75         ## one community at "insider"
const OUTCAST_HOSTILE_COUNT := 2      ## this many communities at <= -40 ...
const OUTCAST_MAX_TOTAL := -30        ## ... or total trust at or below this


## Returns {id, title, text, community} where community is set for "insider".
static func evaluate(trust: Trust, explored: float) -> Dictionary:
	var ids := trust.values.keys()
	var best_id: StringName = &""
	var best := -1000
	var total := 0
	var all_friends := not ids.is_empty()
	var hostile := 0
	for id in ids:
		var v: int = trust.values[id]
		total += v
		if v > best:
			best = v
			best_id = id
		if v < LEGEND_MIN_TRUST:
			all_friends = false
		if v <= -40:
			hostile += 1

	if all_friends and explored >= LEGEND_MIN_EXPLORED:
		return {id = &"legend", title = "Legend of the night",
			text = "By sunrise every scene in the city knows your name. For one night, the whole city was one crowd.",
			community = &""}
	if best >= INSIDER_MIN_TRUST:
		var name := trust.communities[best_id].display_name if trust.communities.has(best_id) else String(best_id)
		return {id = &"insider", title = "One of them",
			text = "You walk home with the %s. Tomorrow night you won't be a guest any more." % name,
			community = best_id}
	if hostile >= OUTCAST_HOSTILE_COUNT or total <= OUTCAST_MAX_TOTAL:
		return {id = &"outcast", title = "Outcast",
			text = "Word travels fast. Nobody here wants to see you again, and the city already feels too small.",
			community = &""}
	return {id = &"newcomer", title = "Still new here",
		text = "The sun comes up. You saw a few things, met a few people. The city hasn't made up its mind about you yet.",
		community = &""}
