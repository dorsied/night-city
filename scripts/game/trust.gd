class_name Trust
extends RefCounted
## Trust per community, -100..100, plus the named levels the rest of the game
## reads. Pure data + rules: no nodes, so it is easy to test and save.

signal changed(community: StringName, value: int, delta: int)
signal level_changed(community: StringName, level: StringName, old_level: StringName)

const MIN := -100
const MAX := 100
## Lower bound of each level, checked from the top. Keep in sync with endings.
const LEVELS: Array[Array] = [
	[&"insider", 75],
	[&"friend", 40],
	[&"known", 15],
	[&"stranger", 0],
	[&"wary", -40],
	[&"hostile", -100],
]

var values: Dictionary[StringName, int] = {}
var communities: Dictionary[StringName, CommunityData] = {}


func setup(datas: Array[CommunityData]) -> void:
	for c in datas:
		communities[c.id] = c
		values[c.id] = values.get(c.id, 0)


func get_value(id: StringName) -> int:
	return values.get(id, 0)


static func level_for(value: int) -> StringName:
	for entry in LEVELS:
		if value >= entry[1]:
			return entry[0]
	return &"hostile"


func get_level(id: StringName) -> StringName:
	return level_for(get_value(id))


## Changes trust with one community. With use_rivalry, a gain also costs trust
## with that community's rivals (see CommunityData.rivals).
## Returns every change actually applied: {community: delta}.
func change(id: StringName, delta: int, use_rivalry := false) -> Dictionary[StringName, int]:
	var applied: Dictionary[StringName, int] = {}
	_apply(id, delta, applied)
	if use_rivalry and delta > 0 and communities.has(id):
		for rival in communities[id].rivals:
			_apply(rival, roundi(delta * communities[id].rivals[rival]), applied)
	return applied


func _apply(id: StringName, delta: int, applied: Dictionary[StringName, int]) -> void:
	if delta == 0 or not values.has(id):
		return
	var old := values[id]
	var new_value := clampi(old + delta, MIN, MAX)
	if new_value == old:
		return
	values[id] = new_value
	applied[id] = applied.get(id, 0) + new_value - old
	changed.emit(id, new_value, new_value - old)
	var old_level := level_for(old)
	var new_level := level_for(new_value)
	if old_level != new_level:
		level_changed.emit(id, new_level, old_level)


func to_dict() -> Dictionary:
	var d := {}
	for id in values:
		d[String(id)] = values[id]
	return d


func from_dict(d: Dictionary) -> void:
	for key in d:
		if values.has(StringName(key)):
			values[StringName(key)] = clampi(int(d[key]), MIN, MAX)
