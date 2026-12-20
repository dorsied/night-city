class_name NightClock
extends Node
## The game is one continuous night: 22:00 until sunrise at 06:00.
## Time flows in real time while you explore and jumps forward when an
## activity (conversation, ritual) uses some. Paused while a menu is open.

signal time_changed(minutes: int)          ## every in-game minute
signal warning(minutes_left: int)          ## once, when dawn gets close
signal dawn

const START_HOUR := 22
const NIGHT_MINUTES := 8 * 60              ## 22:00 -> 06:00

## Real seconds per in-game minute. 7.5 => the whole night is 60 real minutes
## if you only walk around. Activities make it shorter.
@export var seconds_per_minute := 7.5
@export var warning_minutes_left := 60

var minutes := 0                           ## minutes since 22:00
var paused := false
var running := false
var _accum := 0.0
var _warned := false


func start(from_minutes := 0) -> void:
	minutes = clampi(from_minutes, 0, NIGHT_MINUTES)
	_warned = minutes >= NIGHT_MINUTES - warning_minutes_left
	_accum = 0.0
	running = true
	paused = false
	time_changed.emit(minutes)


func stop() -> void:
	running = false


func _process(delta: float) -> void:
	if not running or paused:
		return
	_accum += delta
	if _accum >= seconds_per_minute:
		var whole := int(_accum / seconds_per_minute)
		_accum -= whole * seconds_per_minute
		advance(whole)


## Moves time forward (activities call this). Emits dawn when the night is over.
func advance(by_minutes: int) -> void:
	if not running or by_minutes <= 0:
		return
	minutes = mini(minutes + by_minutes, NIGHT_MINUTES)
	time_changed.emit(minutes)
	if not _warned and minutes >= NIGHT_MINUTES - warning_minutes_left and minutes < NIGHT_MINUTES:
		_warned = true
		warning.emit(NIGHT_MINUTES - minutes)
	if minutes >= NIGHT_MINUTES:
		running = false
		dawn.emit()


func minutes_left() -> int:
	return NIGHT_MINUTES - minutes


static func format_time(m: int) -> String:
	var total := (START_HOUR * 60 + m) % (24 * 60)
	return "%02d:%02d" % [floori(total / 60.0), total % 60]
