class_name UnlockGate
extends Node3D
## Put this on anything that should change once an unlock is earned, e.g. a
## door blocker in front of "area/opium_club_inside" or an NPC that only shows
## up with "person/...". Collision shapes below it are disabled when hidden.

@export var unlock_id := ""
## true: show this node only after the unlock (new person, new prop).
## false: remove it after the unlock (door blocker, bouncer).
@export var show_when_unlocked := false


func _ready() -> void:
	Game.unlocked.connect(func(_id): _refresh())
	Game.state_reset.connect(_refresh)
	_refresh()


func _refresh() -> void:
	var on := Game.has_unlock(unlock_id) == show_when_unlocked
	visible = on
	for shape in find_children("*", "CollisionShape3D", true, false):
		(shape as CollisionShape3D).set_deferred("disabled", not on)
