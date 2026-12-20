extends Control
## Title screen: Continue (if there is a save), New night, Quit.

@onready var continue_button: Button = %Continue


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	continue_button.visible = SaveGame.exists()
	(continue_button if continue_button.visible else %NewGame).grab_focus()


func _on_continue_pressed() -> void:
	if not Game.continue_game():
		continue_button.hide()


func _on_new_game_pressed() -> void:
	Game.new_game()


func _on_quit_pressed() -> void:
	get_tree().quit()
