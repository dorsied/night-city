class_name CommunityData
extends Resource
## Everything the game loop needs to know about one subculture. One .tres per
## community in res://data/communities/. Edit these in the Inspector.

@export var id: StringName                  ## must match CommunitySpot.community_id
@export var display_name := ""              ## "Emo-punks"
@export var color := Color.WHITE            ## used in the HUD (trust bars, toasts)
@export_multiline var description := ""     ## shown in the journal (Tab)

@export_group("Ritual")
@export var ritual_name := "Hang out"       ## "Concert", "Learn the gestures", ...
@export var ritual_scene: PackedScene       ## must have a Ritual as its root; empty = placeholder
@export var ritual_minutes := 30            ## in-game minutes a ritual takes
@export var ritual_min_trust := 0           ## trust needed before they let you join
@export var ritual_trust_range := Vector2i(-6, 14)  ## trust change at score 0 .. score 1

@export_group("Rivalry")
## Other community id -> factor. When you GAIN trust here through a ritual,
## each rival changes by gain * factor (use negative factors). Dialogue choices
## don't use this; they list their trade-offs explicitly.
@export var rivals: Dictionary[StringName, float] = {}

@export_group("Unlocks")
## Trust level name ("known", "friend", "insider") -> unlock ids granted when
## you first reach it. Id format "kind/name": area/..., person/..., music/..., move/...
@export var level_unlocks: Dictionary[StringName, PackedStringArray] = {}

@export_group("Audio")
@export var music: AudioStream              ## plays while you are at their spot
