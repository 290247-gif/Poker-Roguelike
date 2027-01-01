extends Node


# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	print(paint("blue text", "blue", true)) # Replace with function body.



func paint(text, color, bold = false):
	if bold:
		return str("[b]","[color=%s]" % [color], text, "[/color]", "[/b]" )
	return str("[color=%s]" % [color], text, "[/color]" )
	
	
