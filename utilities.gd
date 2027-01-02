extends Node


# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	print(paint("blue text", "blue", true)) # Replace with function body.



func paint(text, color, bold = false):
	if bold:
		return str("[b]","[color=%s]" % [color], text, "[/color]", "[/b]" )
	return str("[color=%s]" % [color], text, "[/color]" )
	
	
# combinatorics DO NOT TOUCH
func combinations(arr: Array, r: int) -> Array:
	var result: Array = []
	var n: int = arr.size()
	
	# Edge cases matching Python's behavior
	if r > n or r < 0:
		return result
	if r == 0:
		return [[]]
		
	_combine_recursive(arr, r, 0, [], result)
	return result
func _combine_recursive(arr: Array, r: int, start: int, current: Array, result: Array) -> void:
	if current.size() == r:
		result.append(current.duplicate())
		return
		
	for i in range(start, arr.size()):
		current.append(arr[i])
		_combine_recursive(arr, r, i + 1, current, result)
		current.pop_back()


func has_intersection(set_a: Array, set_b: Array) -> bool:
	for item in set_b:
		if item in set_a:
			return true
	return false
