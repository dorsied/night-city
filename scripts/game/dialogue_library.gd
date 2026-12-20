class_name DialogueLibrary
extends RefCounted
## Loads every conversation from res://data/dialogue/**/*.json and picks the
## right one for a community. File format: see res://data/dialogue/README.md.

const ROOT := "res://data/dialogue"

var conversations: Array[Dictionary] = []
var errors: PackedStringArray = []


func load_all(root := ROOT) -> void:
	conversations.clear()
	errors.clear()
	_scan(root)
	conversations.sort_custom(func(a, b): return int(a.get("priority", 0)) > int(b.get("priority", 0)))


func _scan(dir_path: String) -> void:
	var dir := DirAccess.open(dir_path)
	if dir == null:
		errors.append("missing folder %s" % dir_path)
		return
	for sub in dir.get_directories():
		_scan(dir_path.path_join(sub))
	for file in dir.get_files():
		if file.get_extension() == "json":
			_load_file(dir_path.path_join(file))


func _load_file(path: String) -> void:
	var data = JSON.parse_string(FileAccess.get_file_as_string(path))
	if typeof(data) != TYPE_DICTIONARY:
		errors.append("%s: not a JSON object" % path)
		return
	data["_path"] = path
	var problems := validate(data)
	if problems.is_empty():
		conversations.append(data)
	else:
		for p in problems:
			errors.append("%s: %s" % [path, p])


## Checks ids and links so a typo shows up at load time, not mid-conversation.
static func validate(c: Dictionary) -> PackedStringArray:
	var out := PackedStringArray()
	for key in ["id", "community", "nodes"]:
		if not c.has(key):
			out.append("missing \"%s\"" % key)
	if not out.is_empty():
		return out
	var nodes: Dictionary = c.nodes
	var start: String = c.get("start", "start")
	if not nodes.has(start):
		out.append("start node \"%s\" not found" % start)
	for node_id in nodes:
		var node: Dictionary = nodes[node_id]
		if not node.has("text"):
			out.append("node \"%s\" has no text" % node_id)
		var links: Array = []
		if node.has("next") and node.next != null:
			links.append(node.next)
		for choice in node.get("choices", []):
			if not choice.has("text"):
				out.append("a choice in \"%s\" has no text" % node_id)
			if choice.get("next") != null:
				links.append(choice.next)
		for link in links:
			if not nodes.has(link):
				out.append("node \"%s\" points to missing \"%s\"" % [node_id, link])
	return out


## The highest-priority conversation for this community whose conditions hold.
func pick(community: StringName, state: Callable) -> Dictionary:
	for c in conversations:
		if StringName(c.community) == community and state.call(c):
			return c
	return {}


func find(id: String) -> Dictionary:
	for c in conversations:
		if c.id == id:
			return c
	return {}
