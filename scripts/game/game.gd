extends Node
## Autoload "Game": the main loop of Chiro Moon.
##
##   explore -> meet a subculture -> ritual -> gain / lose trust -> unlocks -> explore
##
## All in one continuous night (NightClock) that ends at sunrise with an ending
## (Endings). Holds the whole game state and saves / loads it (SaveGame).
## UI is dumb: GameUI registers itself and Game tells it what to show.

signal state_reset
signal spot_changed(spot: CommunitySpot)                 ## null when you leave a spot
signal busy_changed(busy: bool)                          ## a menu, dialogue or ritual is open
signal trust_changed(community: StringName, value: int, delta: int)
signal level_changed(community: StringName, level: StringName, old_level: StringName)
signal unlocked(unlock_id: String)
signal flag_set(flag: String)
signal spot_visited(spot_id: StringName)
signal ritual_finished(community: StringName, score: float)
signal game_ended(ending: Dictionary)

const COMMUNITY_DIR := "res://data/communities"
const PLACEHOLDER_RITUAL := preload("res://scenes/rituals/rhythm_ritual.tscn")
const TITLE_SCENE := "res://scenes/title.tscn"
const WORLD_SCENE := "res://scenes/main.tscn"
const DORM := &"dorm"
const DEFAULT_TALK_MINUTES := 10

var communities: Dictionary[StringName, CommunityData] = {}
var trust := Trust.new()
var dialogues := DialogueLibrary.new()
var clock: NightClock

var flags: Dictionary[String, bool] = {}
var unlocks: PackedStringArray = []
var visited: Dictionary[StringName, bool] = {}
var ritual_counts: Dictionary[StringName, int] = {}

var ui: Node                 ## GameUI, set by GameUI.register
var current_spot: CommunitySpot
var busy := false
var ended := false
var _spots: Array[CommunitySpot] = []
var _pending_player: Dictionary = {}   ## position / yaw to apply when the world loads
var _music: AudioStreamPlayer


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	clock = NightClock.new()
	clock.name = "NightClock"
	add_child(clock)
	clock.dawn.connect(_on_dawn)
	clock.warning.connect(func(left: int): _toast("The sky is getting lighter. %d min until sunrise." % left))
	_music = AudioStreamPlayer.new()
	add_child(_music)
	_load_communities()
	dialogues.load_all()
	for e in dialogues.errors:
		push_error("Dialogue: " + e)
	trust.changed.connect(func(c, v, d): trust_changed.emit(c, v, d))
	trust.level_changed.connect(_on_level_changed)
	reset()


func _load_communities() -> void:
	var list: Array[CommunityData] = []
	var dir := DirAccess.open(COMMUNITY_DIR)
	if dir == null:
		push_error("No %s folder" % COMMUNITY_DIR)
		return
	for file in dir.get_files():
		file = file.trim_suffix(".remap")  # exported builds
		if file.get_extension() == "tres":
			var c := load(COMMUNITY_DIR.path_join(file)) as CommunityData
			if c and c.id != &"":
				communities[c.id] = c
				list.append(c)
	trust.setup(list)


# --- Game state ------------------------------------------------------------

## Fresh game state (new game).
func reset() -> void:
	for id in trust.values:
		trust.values[id] = 0
	flags.clear()
	unlocks.clear()
	visited.clear()
	ritual_counts.clear()
	_pending_player.clear()
	ended = false
	clock.stop()
	clock.minutes = 0
	state_reset.emit()


func new_game() -> void:
	reset()
	SaveGame.erase()
	get_tree().change_scene_to_file(WORLD_SCENE)


func continue_game() -> bool:
	var data := SaveGame.read()
	if data.is_empty():
		return false
	reset()
	apply_save(data)
	get_tree().change_scene_to_file(WORLD_SCENE)
	return true


func has_flag(flag: String) -> bool:
	return flags.get(flag, false)


func set_flag(flag: String) -> void:
	if not has_flag(flag):
		flags[flag] = true
		flag_set.emit(flag)


func has_unlock(unlock_id: String) -> bool:
	return unlock_id in unlocks


func grant_unlock(unlock_id: String) -> void:
	if unlock_id.is_empty() or has_unlock(unlock_id):
		return
	unlocks.append(unlock_id)
	unlocked.emit(unlock_id)


## "move/wota_light_swing" -> "Dance move · Wota light swing"
static func pretty_unlock(unlock_id: String) -> String:
	var kinds := {"area": "Place", "person": "Person", "music": "Track", "move": "Dance move"}
	var parts := unlock_id.split("/", true, 1)
	if parts.size() == 2:
		var label := parts[1].replace("_", " ")
		return "%s · %s" % [kinds.get(parts[0], parts[0].capitalize()), label.left(1).to_upper() + label.substr(1)]
	return unlock_id


## Share of community spots (not the dorm or plaza) that you have visited.
func explored() -> float:
	if communities.is_empty():
		return 0.0
	var n := 0
	for id in communities:
		if visited.has(id):
			n += 1
	return float(n) / communities.size()


func change_trust(community: StringName, delta: int, use_rivalry := false) -> void:
	trust.change(community, delta, use_rivalry)


func _on_level_changed(community: StringName, level: StringName, old_level: StringName) -> void:
	level_changed.emit(community, level, old_level)
	var c: CommunityData = communities.get(community)
	if c == null:
		return
	var up := trust.get_value(community) > 0 and _level_rank(level) > _level_rank(old_level)
	if not up:
		return
	# Grant this level's unlocks and any level jumped over on the way up.
	for entry in Trust.LEVELS:
		if _level_rank(entry[0]) <= _level_rank(level) and _level_rank(entry[0]) > _level_rank(old_level):
			for u in c.level_unlocks.get(entry[0], PackedStringArray()):
				grant_unlock(u)


static func _level_rank(level: StringName) -> int:
	for i in Trust.LEVELS.size():
		if Trust.LEVELS[i][0] == level:
			return Trust.LEVELS.size() - i
	return 0


# --- World hookup ------------------------------------------------------------

## Called by GameUI when the world scene is ready.
func register_ui(game_ui: Node) -> void:
	ui = game_ui
	ui.tree_exiting.connect(func():
		ui = null
		_spots.clear()
		current_spot = null
		clock.stop()
		_set_busy(false), CONNECT_ONE_SHOT)
	_place_player()
	clock.start(clock.minutes)


## Called by every CommunitySpot in _ready.
func register_spot(spot: CommunitySpot) -> void:
	_spots.append(spot)
	spot.player_entered.connect(_on_spot_entered)
	spot.player_exited.connect(_on_spot_exited)


func get_spot(id: StringName) -> CommunitySpot:
	for s in _spots:
		if is_instance_valid(s) and s.community_id == id:
			return s
	return null


func get_player() -> Node3D:
	return get_tree().get_first_node_in_group(&"player") as Node3D


func _place_player() -> void:
	var player := get_player()
	if player == null:
		return
	if _pending_player.has("position"):
		var p: Array = _pending_player.position
		player.global_position = Vector3(p[0], p[1], p[2])
		if player.has_node("CameraPivot"):
			player.get_node("CameraPivot").rotation.y = float(_pending_player.get("yaw", 0.0))
	_pending_player.clear()


func _on_spot_entered(spot: CommunitySpot) -> void:
	current_spot = spot
	if not visited.has(spot.community_id):
		visited[spot.community_id] = true
		spot_visited.emit(spot.community_id)
	var c: CommunityData = communities.get(spot.community_id)
	if c and c.music:
		_play_music(c.music)
	spot_changed.emit(spot)


func _on_spot_exited(spot: CommunitySpot) -> void:
	if current_spot == spot:
		current_spot = null
		_play_music(null)
		spot_changed.emit(null)


func _play_music(stream: AudioStream) -> void:
	if _music.stream == stream:
		return
	_music.stop()
	_music.stream = stream
	if stream:
		_music.play()


## The text shown next to "E" when you stand in a spot, or "" if nothing to do.
func interact_prompt() -> String:
	if current_spot == null or busy or ended:
		return ""
	if current_spot.community_id == DORM:
		return "E  Dorm"
	var c: CommunityData = communities.get(current_spot.community_id)
	return "E  Hang out with the %s" % c.display_name if c else ""


func _unhandled_input(event: InputEvent) -> void:
	if ui == null or busy or ended:
		return
	if event.is_action_pressed("interact") and interact_prompt() != "":
		get_viewport().set_input_as_handled()
		open_spot(current_spot.community_id)


# --- Loop steps: meet, talk, ritual -----------------------------------------

func open_spot(id: StringName) -> void:
	if id == DORM:
		_present("Dorm", "Your room. It's %s, %s until sunrise." % [NightClock.format_time(clock.minutes), _left_text()],
			["Save the game", "Head back out"], func(i: int):
				if i == 0:
					save_game()
					_toast("Game saved", &"save")
				_close())
		return
	var c: CommunityData = communities.get(id)
	if c == null:
		return
	var options: Array[String] = []
	var actions: Array[Callable] = []
	var convo := pick_conversation(id)
	if not convo.is_empty():
		options.append("Talk")
		actions.append(func(): start_conversation(convo))
	if can_join_ritual(id):
		options.append("%s  (%d min)" % [c.ritual_name, c.ritual_minutes])
		actions.append(func(): start_ritual(id))
	options.append("Leave")
	actions.append(_close)
	var text := "They see you as: %s (%d)" % [trust.get_level(id), trust.get_value(id)]
	if not has_flag("met_" + id):
		text = "You haven't talked to them yet."
	elif not can_join_ritual(id):
		text += "\nThey won't let you join the %s yet." % c.ritual_name.to_lower()
	var show_menu := func(): _present(c.display_name, text, options, func(i: int): actions[i].call())
	if ui and ui.has_method("play_cutin"):
		_set_busy(true)
		ui.play_cutin(&"meet", c, show_menu)
	else:
		show_menu.call()


func can_join_ritual(id: StringName) -> bool:
	var c: CommunityData = communities.get(id)
	return c != null and has_flag("met_" + id) and trust.get_value(id) >= c.ritual_min_trust


## Does a conversation's "requires" block match the current state?
func conversation_allowed(convo: Dictionary) -> bool:
	if convo.get("once", true) and has_flag("done:" + convo.id):
		return false
	var req: Dictionary = convo.get("requires", {})
	for id in req.get("min_trust", {}):
		if trust.get_value(StringName(id)) < int(req.min_trust[id]):
			return false
	for id in req.get("max_trust", {}):
		if trust.get_value(StringName(id)) > int(req.max_trust[id]):
			return false
	for f in req.get("flags", []):
		if not has_flag(f):
			return false
	for f in req.get("not_flags", []):
		if has_flag(f):
			return false
	for u in req.get("unlocks", []):
		if not has_unlock(u):
			return false
	if req.has("after") and clock.minutes < parse_time(req.after):
		return false
	if req.has("before") and clock.minutes >= parse_time(req.before):
		return false
	return true


func pick_conversation(id: StringName) -> Dictionary:
	return dialogues.pick(id, conversation_allowed)


## "01:30" -> minutes since 22:00
static func parse_time(hhmm: String) -> int:
	var p := hhmm.split(":")
	var m := int(p[0]) * 60 + (int(p[1]) if p.size() > 1 else 0)
	return posmod(m - NightClock.START_HOUR * 60, 24 * 60)


func start_conversation(convo: Dictionary) -> void:
	_show_node(convo, convo.get("start", "start"))


func _show_node(convo: Dictionary, node_id: String) -> void:
	var node: Dictionary = convo.nodes[node_id]
	apply_effects(node, StringName(convo.community))
	var speaker: String = node.get("speaker", convo.get("speaker", ""))
	var choices: Array = node.get("choices", [])
	var labels: Array[String] = []
	var effects: Array = []  # shown as trust badges on each choice
	for ch in choices:
		labels.append(ch.text)
		effects.append(ch.get("trust", {}))
	# no choices = "continue" (the UI shows an advance arrow and calls back with 0)
	_present(speaker, node.text, labels, func(i: int):
		var next = node.get("next")
		var ritual := false
		if not choices.is_empty():
			var choice: Dictionary = choices[i]
			apply_effects(choice, StringName(convo.community))
			next = choice.get("next")
			ritual = choice.get("ritual", false)
		if next != null and not ritual:
			_show_node(convo, next)
		else:
			_end_conversation(convo, ritual), effects)


func _end_conversation(convo: Dictionary, then_ritual: bool) -> void:
	set_flag("done:" + convo.id)
	set_flag("met_" + convo.community)
	clock.advance(int(convo.get("minutes", DEFAULT_TALK_MINUTES)))
	autosave()
	if ended:
		return
	if then_ritual and can_join_ritual(StringName(convo.community)):
		start_ritual(StringName(convo.community))
	else:
		_close()


## Effects a dialogue node or choice can carry:
## trust {id: delta}, flags [..], unlocks [..], minutes n
func apply_effects(e: Dictionary, _community: StringName) -> void:
	for id in e.get("trust", {}):
		change_trust(StringName(id), int(e.trust[id]))
	for f in e.get("flags", []):
		set_flag(f)
	for u in e.get("unlocks", []):
		grant_unlock(u)
	if e.has("minutes"):
		clock.advance(int(e.minutes))


func start_ritual(id: StringName) -> void:
	var c: CommunityData = communities[id]
	var scene := c.ritual_scene if c.ritual_scene else PLACEHOLDER_RITUAL
	var ritual := scene.instantiate() as Ritual
	if ritual == null:
		push_error("%s ritual_scene root must extend Ritual" % id)
		_close()
		return
	_set_busy(true)
	ritual.finished.connect(func(score: float):
		ritual.queue_free()
		finish_ritual(id, score), CONNECT_ONE_SHOT)
	var begin := func():
		ui.host_ritual(ritual)
		ritual.begin(c)
	if ui.has_method("play_cutin"):
		ui.play_cutin(&"ritual", c, begin)
	else:
		begin.call()


## Applies a ritual result. Public so tests and debug tools can call it.
func finish_ritual(id: StringName, score: float) -> void:
	var c: CommunityData = communities[id]
	ritual_counts[id] = ritual_counts.get(id, 0) + 1
	var delta := roundi(lerpf(c.ritual_trust_range.x, c.ritual_trust_range.y, score))
	trust.change(id, delta, true)  # GameUI toasts every trust change
	ritual_finished.emit(id, score)
	clock.advance(c.ritual_minutes)
	autosave()
	if not ended:
		_close()


# --- Night end ------------------------------------------------------------

func _on_dawn() -> void:
	if ended:
		return
	ended = true
	var ending := Endings.evaluate(trust, explored())
	SaveGame.erase()
	_set_busy(true)
	game_ended.emit(ending)
	if ui:
		ui.show_ending(ending)


func back_to_title() -> void:
	_set_busy(false)
	reset()
	get_tree().change_scene_to_file(TITLE_SCENE)


# --- Save / load ------------------------------------------------------------

func to_save() -> Dictionary:
	var data := {
		minutes = clock.minutes,
		trust = trust.to_dict(),
		flags = flags.keys(),
		unlocks = Array(unlocks),
		visited = visited.keys().map(func(k): return String(k)),
		ritual_counts = ritual_counts.keys().reduce(func(acc, k):
			acc[String(k)] = ritual_counts[k]
			return acc, {}),
	}
	var player := get_player()
	if player:
		var p := player.global_position
		data.player = {position = [p.x, p.y, p.z],
			yaw = player.get_node("CameraPivot").rotation.y if player.has_node("CameraPivot") else 0.0}
	return data


func apply_save(data: Dictionary) -> void:
	clock.minutes = clampi(int(data.get("minutes", 0)), 0, NightClock.NIGHT_MINUTES)
	trust.from_dict(data.get("trust", {}))
	for f in data.get("flags", []):
		flags[f] = true
	unlocks = PackedStringArray(data.get("unlocks", []))
	for v in data.get("visited", []):
		visited[StringName(v)] = true
	var rc: Dictionary = data.get("ritual_counts", {})
	for k in rc:
		ritual_counts[StringName(k)] = int(rc[k])
	_pending_player = data.get("player", {})


func save_game() -> void:
	if not ended:
		SaveGame.write(to_save())


func autosave() -> void:
	save_game()


# --- UI plumbing ------------------------------------------------------------

func _present(speaker: String, text: String, options: Array[String], on_pick: Callable, effects: Array = []) -> void:
	if ui == null:
		return
	_set_busy(true)
	ui.present(speaker, text, options, on_pick, effects)


func _close() -> void:
	if ui:
		ui.close_panels()
	_set_busy(false)


func _set_busy(value: bool) -> void:
	if busy == value:
		return
	busy = value
	clock.paused = value
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE if value else Input.MOUSE_MODE_CAPTURED
	busy_changed.emit(value)


func _toast(text: String, icon := &"moon") -> void:
	if ui:
		ui.toast(text, icon)


func _left_text() -> String:
	var left := clock.minutes_left()
	return "%dh %02dm" % [floori(left / 60.0), left % 60]
