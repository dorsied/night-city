extends Node3D
## Tunes the point lights that come with city_map.glb (KHR_lights_punctual).
## glTF light intensities don't map 1:1 to Godot energy, so street lamps and
## billboard glows get fixed, readable values here. Lamps cast no shadows to
## keep the clustered renderer cheap; the moon is the only shadow caster.

@export var lamp_energy := 2.0
@export var lamp_range := 16.0
@export var glow_energy := 3.0
@export var glow_range := 12.0


func _ready() -> void:
	for light in find_children("*", "OmniLight3D", true, false):
		var omni := light as OmniLight3D
		var is_glow := omni.name.begins_with("AdGlow")
		omni.light_energy = glow_energy if is_glow else lamp_energy
		omni.omni_range = glow_range if is_glow else lamp_range
		omni.omni_attenuation = 1.0
		omni.shadow_enabled = false
		omni.light_volumetric_fog_energy = 1.5
