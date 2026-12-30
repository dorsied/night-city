class_name Ritual
extends Control
## Base class for every ritual / minigame (concert, gestures, dressing up...).
## The game loop instances CommunityData.ritual_scene full-screen over the
## world, calls begin(), and waits for finished. A ritual only has to:
##   1. extend Ritual (root node of its scene),
##   2. call finish(score) once, with score 0.0 (awful) .. 1.0 (perfect).
## Trust, time and unlocks are handled by the game loop, not by the ritual.
## Esc quits early (counts as score 0) unless the ritual overrides _unhandled_input.

signal finished(score: float)

var community: CommunityData
var _done := false


## Called once after the ritual is added to the tree.
func begin(for_community: CommunityData) -> void:
	community = for_community
	_on_begin()


## Override to start your minigame.
func _on_begin() -> void:
	pass


func finish(score: float) -> void:
	if _done:
		return
	_done = true
	finished.emit(clampf(score, 0.0, 1.0))


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		finish(0.0)
