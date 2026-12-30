class_name MapMarkers
extends RefCounted
## Shared look of the map markers (minimap + full map): round icon chips for
## the spots, the player arrow and the edge arrows of the minimap.


## What a spot looks like on the map: icon, colour, title, subtitle, and
## whether you know it yet (unmet communities and unvisited places are muted).
static func spot_info(spot: CommunitySpot) -> Dictionary:
	var id := spot.community_id
	var visited: bool = Game.visited.get(id, false)
	if id == Game.DORM:
		return {icon = &"home", color = UITheme.MINT, title = "Dorm", sub = "save point", known = true, visited = visited}
	if id == &"plaza":
		return {icon = &"plaza", color = UITheme.CREAM, title = "Main square", sub = spot.display_name, known = true, visited = visited}
	var c: CommunityData = Game.communities.get(id)
	var met := Game.has_flag("met_" + id)
	return {
		icon = id,
		color = c.color if c else UITheme.LAVENDER,
		title = c.display_name if c else spot.display_name,
		sub = spot.display_name,
		known = met,
		visited = visited,
	}


static func draw_chip(ci: CanvasItem, pos: Vector2, r: float, info: Dictionary, alpha := 1.0) -> void:
	var known: bool = info.known
	var col: Color = info.color if known else UITheme.MUTED
	var a := alpha * (1.0 if (known or info.visited) else 0.8)
	ci.draw_circle(pos + Vector2(0, r * 0.18), r + 2.0, Color(UITheme.INK, 0.55 * a))
	ci.draw_circle(pos, r + 1.5, Color(UITheme.INK, a))
	ci.draw_circle(pos, r, Color(UITheme.PLUM_DARK.lerp(col, 0.18 if known else 0.06), a))
	var w := maxf(2.0, r * 0.14)
	if info.visited:
		ci.draw_arc(pos, r - 1.2, 0, TAU, 32, Color(col, a), w, true)
	else:  # not been there yet: dashed ring
		for i in 8:
			var a0 := TAU * i / 8.0 + 0.12
			ci.draw_arc(pos, r - 1.2, a0, a0 + TAU / 8.0 - 0.3, 6, Color(col, a), w, true)
	var s := r * 1.05
	ci.draw_texture_rect(UITheme.icon(info.icon), Rect2(pos - Vector2(s, s) / 2, Vector2(s, s)), false, Color(col.lightened(0.15), a))


## Player arrow; `dir` is the facing in the canvas (unit vector).
static func draw_player(ci: CanvasItem, pos: Vector2, dir: Vector2, size := 13.0, glow := 1.0) -> void:
	var ang := dir.angle() + PI / 2
	var pts := PackedVector2Array([Vector2(0, -1.15), Vector2(0.8, 0.85), Vector2(0, 0.42), Vector2(-0.8, 0.85)])
	var shadow := PackedVector2Array()
	var shape := PackedVector2Array()
	for p in pts:
		shape.append(pos + (p * size).rotated(ang))
		shadow.append(pos + (p * size).rotated(ang) + Vector2(0, 2.5))
	if glow > 0.0:
		ci.draw_circle(pos, size * 1.9, Color(UITheme.PINK, 0.13 * glow))
		ci.draw_circle(pos, size * 1.25, Color(UITheme.PINK, 0.16 * glow))
	ci.draw_colored_polygon(shadow, Color(UITheme.INK, 0.55))
	ci.draw_colored_polygon(shape, UITheme.PINK)
	var outline := shape.duplicate()
	outline.append(shape[0])
	ci.draw_polyline(outline, UITheme.CREAM, 2.5, true)


## Small chevron at the minimap edge for a spot that is out of view.
static func draw_edge_arrow(ci: CanvasItem, pos: Vector2, dir: Vector2, info: Dictionary) -> void:
	var col: Color = info.color if info.known else UITheme.MUTED
	var ang := dir.angle()
	var tip := pos + dir * 4.0
	var pts := PackedVector2Array([Vector2(9, 0), Vector2(-3, -8), Vector2(-3, 8)])
	var shape := PackedVector2Array()
	for p in pts:
		shape.append(tip + p.rotated(ang))
	var outline := shape.duplicate()
	outline.append(shape[0])
	ci.draw_polyline(outline, UITheme.INK, 5.0, true)
	ci.draw_colored_polygon(shape, col)
	var back := pos - dir * 9.0
	ci.draw_circle(back + Vector2(0, 2), 12.5, Color(UITheme.INK, 0.5))
	ci.draw_circle(back, 12.5, UITheme.INK)
	ci.draw_circle(back, 11.0, UITheme.PLUM_DARK.lerp(col, 0.15))
	ci.draw_arc(back, 10.0, 0, TAU, 24, col, 2.0, true)
	ci.draw_texture_rect(UITheme.icon(info.icon), Rect2(back - Vector2(7.5, 7.5), Vector2(15, 15)), false, col.lightened(0.15))
