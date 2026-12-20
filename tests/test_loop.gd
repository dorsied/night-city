extends Node

const GameScript := preload("res://scripts/game/game.gd")
## Headless checks for the game loop rules (no rendering needed):
##   godot --headless --path . res://tests/test_loop.tscn
## Exits with code 1 if anything fails.

class FakeUI extends Node:
	var last_text := ""
	var last_options: Array[String] = []
	var on_pick: Callable
	var hosted: Node
	var ending: Dictionary
	func present(_s, text, options, cb, _effects = []): last_text = text; last_options = options; on_pick = cb
	func pick(i: int): on_pick.call(i)
	func close_panels(): on_pick = Callable()
	func host_ritual(r): hosted = r; add_child(r)
	func toast(_t, _c = null): pass
	func show_ending(e): ending = e

var failures := 0


func check(cond: bool, what: String) -> void:
	if cond:
		print("  ok   ", what)
	else:
		failures += 1
		printerr("  FAIL ", what)


func _ready() -> void:
	var ui := FakeUI.new()
	add_child(ui)
	Game.ui = ui
	Game.reset()

	print("data")
	check(Game.communities.size() == 4, "4 communities loaded")
	check(Game.dialogues.errors.is_empty(), "dialogue files valid %s" % [Game.dialogues.errors])
	check(Game.dialogues.conversations.size() >= 9, "conversations loaded")

	print("trust")
	check(Trust.level_for(0) == &"stranger" and Trust.level_for(40) == &"friend" and Trust.level_for(-41) == &"hostile", "levels")
	Game.change_trust(&"emo_punks", 500)
	check(Game.trust.get_value(&"emo_punks") == 100, "clamped to 100")
	check(Game.has_unlock("area/rehearsal_garage") and Game.has_unlock("music/basement_demo_tape"), "jumping to insider grants every level's unlocks")
	Game.reset()
	check(Game.unlocks.is_empty() and Game.trust.get_value(&"emo_punks") == 0, "reset clears state")

	print("meet -> talk -> ritual")
	Game.clock.start(0)
	Game.open_spot(&"jpop_fans")
	check(ui.last_options[0] == "Talk" and ui.last_options.size() == 2, "first visit offers Talk / Leave only")
	ui.pick(0)                       # Talk -> intro
	check(ui.last_text.begins_with("Oh! You're new"), "intro conversation picked")
	ui.pick(0)                       # +10
	ui.pick(0)                       # +5 and start ritual
	check(Game.has_flag("met_jpop_fans") and Game.has_flag("done:jpop_intro"), "met + done flags set")
	check(Game.clock.minutes == 10, "talk used 10 minutes")
	check(ui.hosted is Ritual and Game.busy, "ritual started from the dialogue choice")
	(ui.hosted as Ritual).finish(1.0)
	check(Game.trust.get_value(&"jpop_fans") == 29, "perfect ritual: 15 + 14 = 29")
	check(Game.trust.get_value(&"block_boys") == -7, "rivalry: block boys lose half the gain")
	check(Game.clock.minutes == 40, "ritual used 30 minutes")
	check(not Game.busy, "back to exploring")
	check(Game.has_unlock("music/idol_single"), "'known' unlock granted")
	check(SaveGame.exists(), "autosaved")
	check(Game.pick_conversation(&"jpop_fans").id == "jpop_smalltalk", "after intro only small talk is left")

	print("trade-off conversation")
	Game.set_flag("met_block_boys")
	Game.change_trust(&"jpop_fans", 11)
	check(Game.pick_conversation(&"jpop_fans").id == "jpop_sides", "sides conversation unlocks at friend + met block boys")

	print("save / load")
	var saved := Game.to_save()
	var json_round: Dictionary = JSON.parse_string(JSON.stringify(saved))
	Game.reset()
	Game.apply_save(json_round)
	check(Game.trust.get_value(&"jpop_fans") == 40 and Game.trust.get_value(&"block_boys") == -7, "trust restored")
	check(Game.has_flag("done:jpop_intro") and Game.has_unlock("move/wota_light_swing"), "flags + unlocks restored")
	check(Game.clock.minutes == 40, "time restored")

	print("clock + endings")
	check(GameScript.parse_time("01:00") == 180 and GameScript.parse_time("22:30") == 30, "parse_time")
	check(NightClock.format_time(0) == "22:00" and NightClock.format_time(479) == "05:59", "format_time")
	var t := Trust.new()
	t.setup(Game.communities.values())
	check(Endings.evaluate(t, 0.0).id == &"newcomer", "nothing done -> newcomer")
	for id in t.values: t.values[id] = 45
	check(Endings.evaluate(t, 1.0).id == &"legend", "all friends + explored -> legend")
	check(Endings.evaluate(t, 0.25).id == &"newcomer", "legend needs exploring")
	t.values[&"opium"] = 80
	t.values[&"emo_punks"] = 10
	check(Endings.evaluate(t, 1.0).id == &"insider" and Endings.evaluate(t, 1.0).community == &"opium", "one insider -> insider")
	for id in t.values: t.values[id] = -50
	check(Endings.evaluate(t, 1.0).id == &"outcast", "hostile everywhere -> outcast")

	Game.clock.start(470)
	Game.clock.advance(30)
	check(Game.ended and ui.ending.has("id"), "sunrise ends the game and shows an ending")
	check(not SaveGame.exists(), "finished game removes the save")

	Game.ui = null
	print("\n%s" % ("ALL PASSED" if failures == 0 else "%d FAILED" % failures))
	get_tree().quit(1 if failures else 0)
