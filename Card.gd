class_name Card
extends Node

@export var rank: int = 14:
	set(new_value):
		rank = new_value
		if is_node_ready():
			print_rich(colored())
@export var suit : String:
	set(new_value):
		suit = new_value
		if is_node_ready():
			if SUIT_MAP.has(suit):
				suit = SUIT_MAP[suit]
			print_rich(colored())
@export var painted: bool = true:
	set(new_value):
		painted = new_value
		if is_node_ready():
			print_rich(colored())
@export var forged: bool = true:
	set(new_value):
		forged = new_value
		if is_node_ready():
			print_rich(colored())
	


var SUIT_MAP = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
var SUITS = ["♠", "♥", "♦", "♣"]

var base_color = "[color=white]"
var painted_color = "[color=white]"

const RESET := char(27)

const  RANK_STR := {
	2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8",
	9: "9", 10: "T", 11: "J", 12: "Q", 13: "K", 14: "A",
}
	
func colored() -> String:
	if (["♥", "♦", "h", "d"].has)(self.suit):
		base_color = "[color=red]"
	else:
		base_color = "[color=white]"
	
	
	if SUIT_MAP.has(suit):
		self.suit = SUIT_MAP[suit]
	var face: String = (str(RANK_STR[self.rank]) + str(self.suit) + "\uFE0E")
	
	var suffix = ""
	if self.painted:
		suffix += "*"
		painted_color = "[color=magenta]"
	if self.forged:
		suffix += "+"
		painted_color = "[color=cyan]"

	if !self.forged and !self.painted: 
		suffix = ""
		painted_color = "[color=white]"

	if self.painted and self.forged:
		painted_color = "[color=yellow]"
		
	var print_color = base_color if (painted_color == "[color=white]") else painted_color
	return str(print_color + str(face + suffix) + "[/color]")

# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	#print("%RANK_STR[self.rank]  %{self.suit}%{marks}") # Replace with function body.
	#print_rich(colored())
	pass
