class_name SaveGame
extends RefCounted
## One JSON save slot in user:// (on macOS: ~/Library/Application Support/Godot/app_userdata/night-city/).

const PATH := "user://savegame.json"
const VERSION := 1


static func exists() -> bool:
	return FileAccess.file_exists(PATH)


static func write(data: Dictionary) -> bool:
	data["version"] = VERSION
	data["saved_at"] = Time.get_datetime_string_from_system()
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	if f == null:
		push_error("Could not save: %s" % error_string(FileAccess.get_open_error()))
		return false
	f.store_string(JSON.stringify(data, "\t"))
	return true


static func read() -> Dictionary:
	if not exists():
		return {}
	var data = JSON.parse_string(FileAccess.get_file_as_string(PATH))
	if typeof(data) != TYPE_DICTIONARY or int(data.get("version", 0)) != VERSION:
		push_warning("Save file is unreadable or from another version; ignoring it.")
		return {}
	return data


static func erase() -> void:
	if exists():
		DirAccess.remove_absolute(ProjectSettings.globalize_path(PATH))
