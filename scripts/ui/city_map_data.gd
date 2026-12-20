class_name CityMapData
extends RefCounted
## The city's 2D layout for the minimap and the full map (M).
## Copied from tools/blender/city/core.py (ZONES, RIVER_PTS, BRIDGES): points
## are pixels of the 2000 px map export (x right, y down); world() turns them
## into Godot world XZ (metres), the same way core.py's W() + the glTF export
## do: Blender (x, y) = ((px - 1000) * 0.45, (662 - py) * 0.45) and Godot
## (x, z) = (Bx, -By). If the districts move in core.py, update them here too,
## then re-bake the map art (tools/map/bake_city_map.gd).

const K := 0.45

## World rectangle the baked map textures cover (x, z, width, depth), metres.
const RECT := Rect2(-440, -290, 880, 580)

const ALBEDO := "res://assets/ui/map/city_albedo.png"
const HEIGHT := "res://assets/ui/map/city_height.png"
const ZONE_TEX := "res://assets/ui/map/city_zones.png"

## Order matters: zone index i + 1 is stored in the zones texture.
const ZONE_IDS: Array[StringName] = [
	&"strange", &"bullshit", &"trade_center", &"lil_sapporo", &"nature",
	&"new_otso", &"what_in_the_hell_is_this", &"kitaygorod", &"furry_type_shi", &"rabotyagi",
]

const NAMES := {
	&"strange": "Strange",
	&"bullshit": "Bullshit",
	&"trade_center": "Trade Center",
	&"lil_sapporo": "Lil Sapporo",
	&"nature": "Nature",
	&"new_otso": "New Otso",
	&"what_in_the_hell_is_this": "What In The Hell Is This",
	&"kitaygorod": "Kitaygorod",
	&"furry_type_shi": "Furry Type Shi",
	&"rabotyagi": "Rabotyagi",
}

const ZONE_PTS := {
	&"strange": [35, 28, 730, 28, 730, 112, 545, 252, 380, 172, 220, 108, 35, 68],
	&"bullshit": [35, 68, 220, 108, 380, 172, 545, 252, 362, 436, 157, 624, 35, 519],
	&"trade_center": [730, 112, 1507, 680, 1148, 1020, 362, 436, 545, 252],
	&"lil_sapporo": [362, 436, 1148, 1020, 882, 1268, 157, 624],
	&"nature": [35, 519, 157, 624, 882, 1268, 48, 1268],
	&"new_otso": [730, 28, 1507, 28, 1507, 680, 730, 112],
	&"what_in_the_hell_is_this": [1507, 28, 1970, 28, 1970, 462, 1507, 275],
	&"kitaygorod": [1507, 275, 1970, 462, 1970, 575, 1605, 575, 1507, 680],
	&"furry_type_shi": [1605, 575, 1970, 575, 1970, 1295, 1330, 848, 1507, 680],
	&"rabotyagi": [1148, 1020, 1330, 848, 1970, 1295, 882, 1268],
}

## Where the name sits on the full map (map px) and its angle in degrees
## (follows the district's street grid so long names fit their strip).
const LABELS := {
	&"strange": [400, 80, 0.0],
	&"bullshit": [180, 500, 0.0],
	&"trade_center": [880, 560, 36.6],
	&"lil_sapporo": [820, 968, 36.6],
	&"nature": [300, 1010, 36.6],
	&"new_otso": [1300, 68, 0.0],
	&"what_in_the_hell_is_this": [1740, 200, 0.0],
	&"kitaygorod": [1760, 515, 0.0],
	&"furry_type_shi": [1700, 860, 0.0],
	&"rabotyagi": [1330, 1150, 34.9],
}

const RIVER_PTS := [35, 68, 130, 88, 220, 108, 380, 172, 545, 252, 640, 318, 715, 375,
	800, 440, 895, 518, 970, 598, 1043, 688, 1090, 770, 1120, 860,
	1150, 960, 1180, 1043, 1230, 1105, 1300, 1165, 1400, 1212,
	1550, 1248, 1700, 1267, 1935, 1283]

static var _zones: Dictionary = {}


static func world(px: float, py: float) -> Vector2:
	return Vector2((px - 1000.0) * K, (py - 662.0) * K)


static func _poly(flat: Array) -> PackedVector2Array:
	var out := PackedVector2Array()
	for i in range(0, flat.size(), 2):
		out.append(world(flat[i], flat[i + 1]))
	return out


## District polygons in world XZ.
static func zones() -> Dictionary:
	if _zones.is_empty():
		for id in ZONE_IDS:
			_zones[id] = _poly(ZONE_PTS[id])
	return _zones


static func river() -> PackedVector2Array:
	return _poly(RIVER_PTS)


## District id at a world XZ point, or &"" outside the city.
static func zone_at(p: Vector2) -> StringName:
	var z := zones()
	for id in ZONE_IDS:
		if Geometry2D.is_point_in_polygon(p, z[id]):
			return id
	return &""


static func label_pos(id: StringName) -> Vector2:
	var l: Array = LABELS[id]
	return world(l[0], l[1])


static func label_angle(id: StringName) -> float:
	return deg_to_rad(LABELS[id][2])


## World XZ -> 0..1 UV of the baked map textures.
static func to_uv(p: Vector2) -> Vector2:
	return (p - RECT.position) / RECT.size
