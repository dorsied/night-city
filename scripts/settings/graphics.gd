extends Node
## Autoload "Graphics": one quality preset for the whole game (Low / Medium /
## High), saved in user://settings.cfg. It looks for the nodes that cost GPU
## time when they enter the tree (the 3D SubViewport, the night Environment,
## the moon light, the player camera and its PostFX quad) and sets them up for
## the current preset, so scenes can keep their "High" values in the editor.
##
## Where the GPU time went before (full-res 3D at the monitor's refresh rate):
## 4x MSAA + FXAA, SSAO, 5 glow levels, soft (PCSS) moon shadows, a 4 km
## camera far plane and a screen-copying post shader on every frame.

signal changed(level: int)

const LOW := 0
const MEDIUM := 1
const HIGH := 2
const NAMES := ["Low", "Medium", "High"]
const PATH := "user://settings.cfg"

## Per preset. render_scale < 1 uses FSR 1 upscaling (cheap, sharp).
## "lights" is the pool of shadowless lamp/shop OmniLights kept nearest the
## camera by scripts/city/city_lights.gd (it reads these keys itself), fading
## out from "light_fade" metres. Forward+ clusters them, so each costs only
## the pixels it reaches. Volumetric fog (lamp halos) and SSIL are High only.
const PRESETS := [
	{   # LOW: for laptops / integrated GPUs
		"fps": 60, "scale": 0.67, "msaa": Viewport.MSAA_DISABLED, "fxaa": true,
		"ssao": false, "glow_levels": [0.0, 0.8, 1.0, 0.5, 0.0], "shadows": true,
		"shadow_dist": 45.0, "soft_shadow": 0.0, "shadow_quality": RenderingServer.SHADOW_QUALITY_HARD,
		"far": 380.0, "post": false, "aniso": 1,
		"lights": 32, "light_fade": 40.0, "volumetric": false, "ssil": false,
	},
	{   # MEDIUM: default, 60 fps cap, everything that shows, at a fraction of the cost
		"fps": 60, "scale": 0.85, "msaa": Viewport.MSAA_DISABLED, "fxaa": true,
		"ssao": true, "ssao_half": true, "glow_levels": [0.0, 0.8, 1.0, 0.6, 0.0], "shadows": true,
		"shadow_dist": 60.0, "soft_shadow": 0.0, "shadow_quality": RenderingServer.SHADOW_QUALITY_SOFT_LOW,
		"far": 520.0, "post": true, "aniso": 2,
		"lights": 120, "light_fade": 65.0, "volumetric": false, "ssil": false,
	},
	{   # HIGH: the full look, also capped at 60 fps (uncapped it ran at the
		# monitor's refresh rate and kept the GPU at 100 %)
		"fps": 60, "scale": 1.0, "msaa": Viewport.MSAA_2X, "fxaa": true,
		"ssao": true, "ssao_half": false, "glow_levels": [0.4, 0.8, 1.0, 0.6, 0.3], "shadows": true,
		"shadow_dist": 90.0, "soft_shadow": 0.6, "shadow_quality": RenderingServer.SHADOW_QUALITY_SOFT_MEDIUM,
		"far": 900.0, "post": true, "aniso": 3,
		"lights": 300, "light_fade": 110.0, "volumetric": true, "ssil": true,
	},
]

var level: int = MEDIUM


func _ready() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) == OK:
		level = clampi(int(cfg.get_value("graphics", "level", MEDIUM)), LOW, HIGH)
	get_tree().node_added.connect(_on_node_added)
	_apply_global()


func set_level(l: int) -> void:
	level = clampi(l, LOW, HIGH)
	var cfg := ConfigFile.new()
	cfg.load(PATH)
	cfg.set_value("graphics", "level", level)
	cfg.save(PATH)
	_apply_global()
	for n in get_tree().get_nodes_in_group(&"graphics"):
		_on_node_added(n)
	changed.emit(level)


func cycle() -> void:
	set_level((level + 1) % NAMES.size())


func level_name() -> String:
	return NAMES[level]


func preset() -> Dictionary:
	return PRESETS[level]


func _apply_global() -> void:
	var p := preset()
	Engine.max_fps = p.fps
	RenderingServer.directional_soft_shadow_filter_set_quality(p.shadow_quality)
	RenderingServer.positional_soft_shadow_filter_set_quality(p.shadow_quality)
	if p.ssao:
		RenderingServer.environment_set_ssao_quality(
				RenderingServer.ENV_SSAO_QUALITY_LOW if p.ssao_half else RenderingServer.ENV_SSAO_QUALITY_MEDIUM,
				p.ssao_half, 0.5, 2, 50.0, 300.0)


## Only nodes in the "graphics" group are touched (main.tscn's 3D view, its
## environment and moon, the player camera and PostFX), so tool scenes such as
## the map bake keep their own settings.
func _on_node_added(n: Node) -> void:
	if not n.is_in_group(&"graphics"):
		return
	var p := preset()
	if n is SubViewport:
		var v := n as SubViewport
		v.msaa_3d = p.msaa
		v.scaling_3d_scale = p.scale
		# FXAA and FSR exist only in Forward+ (the Compatibility renderer warns).
		if RenderingServer.get_current_rendering_method() == "forward_plus":
			v.screen_space_aa = Viewport.SCREEN_SPACE_AA_FXAA if p.fxaa else Viewport.SCREEN_SPACE_AA_DISABLED
			v.scaling_3d_mode = Viewport.SCALING_3D_MODE_FSR if p.scale < 1.0 else Viewport.SCALING_3D_MODE_BILINEAR
			v.fsr_sharpness = 0.35
		v.anisotropic_filtering_level = p.aniso
	elif n is WorldEnvironment and (n as WorldEnvironment).environment:
		var e := (n as WorldEnvironment).environment
		e.ssao_enabled = p.ssao
		e.ssil_enabled = p.ssil
		e.volumetric_fog_enabled = p.volumetric
		# depth haze always ends inside the far plane, so the cut never shows
		e.fog_depth_end = minf(460.0, p.far - 20.0)
		for i in 5:
			e.set_glow_level(i, p.glow_levels[i])
	elif n is DirectionalLight3D:
		var d := n as DirectionalLight3D
		d.shadow_enabled = p.shadows
		d.directional_shadow_max_distance = p.shadow_dist
		d.light_angular_distance = p.soft_shadow
		d.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL if p.shadow_dist <= 50.0 \
				else DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	elif n is Camera3D:
		(n as Camera3D).far = p.far
	elif n is MeshInstance3D:
		(n as MeshInstance3D).visible = p.post
