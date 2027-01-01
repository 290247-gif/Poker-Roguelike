extends Node

@export var EnemyName : = "Straightforward"

@export var button: bool = false:
	set(new_value):
		if self.is_node_ready():
			TestPrint()
# Called when the node enters the scene tree for the first time.
func _ready() -> void:
	TestPrint()


func TestPrint():
	var best_hand = evaluate_best(self.get_children())
	print(evaluate_best(self.get_children()))
	print(best_hand_interpreter(best_hand))
	#print(preflop_tier([self.get_child(0), self.get_child(1)]))
	#match preflop_tier([self.get_child(0), self.get_child(1)]):
		#0:
			#print("fold")
		#1:
			#print("call")
		#2:
			#print("bet pot")
		#3: 
			#print("call vs shove (& raise)")
		#4: 
			#print("shove vs raise (& raise)")
	
	
	# Enemy Instance
	var enemy = Enemy.new(EnemyName)
	enemy.print_card()
	print_rich(enemy.preflop_tier([self.get_child(0), self.get_child(1)]))
	match enemy.preflop_tier([self.get_child(0), self.get_child(1)]):
		0:
			print("fold")
		1:
			print("call")
		2:
			print("bet pot")
		3: 
			print("call vs shove (& raise)")
		4: 
			print("shove vs raise (& raise)")

func best_hand_interpreter(best_hand):
	return str(HAND_NAMES[best_hand[0]], " ", best_hand[1], " high")


var HAND_NAMES := {
	11: "Flush Five",
	10: "Flush House",
	9: "Five of a Kind",
	8: "Straight Flush",
	7: "Four of a Kind",
	6: "Full House",
	5: "Flush",
	4: "Straight",
	3: "Three of a Kind",
	2: "Two Pair",
	1: "One Pair",
	0: "High Card",
}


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


# Best possible 5-card hand from 5-7 cards
func evaluate_best(cards):
	#Return best 5-card score from 5 to 7 cards.
	
	var PossibleHandsPlayed := []
	for combo in combinations(cards, 5):
		PossibleHandsPlayed.append(evaluate_5(combo))
	return PossibleHandsPlayed.max()
	


# Evaluates 5 cards
func evaluate_5(cards: Array):
	# Evaluate a 5-card hand, including illegal hands from deck mutations.
	var ranks: Array = cards.map(func(c): return c.rank)
	var SUIT_MAP = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
	
	
	# Cleaning up suits so that "h" registers has heart emoji
	var suits: Array = cards.map(func(c): 
		if SUIT_MAP.has(c.suit):
			c.suit = SUIT_MAP[c.suit]
		return c.suit
		)
	var is_flush: bool = suits.count(suits[0]) == suits.size()

	# Equivalent to Python's Counter(ranks)
	# Counts is a dict with keys of ranks and values of frequency
	var counts: Dictionary = {}
	for r in ranks:
		counts[r] = counts.get(r, 0) + 1

	# Build [rank, count] pairs and sort descending by count, then rank
	var freq_sorted: Array = []
	for r in counts:
		freq_sorted.append([r, counts[r]])

	freq_sorted.sort_custom(func(a, b):
		if a[1] != b[1]:
			return a[1] > b[1]
		return a[0] > b[0]
	)

	var pattern: Array = freq_sorted.map(func(pair): return pair[1])
	var tiebreakers: Array = freq_sorted.map(func(pair): return pair[0])

	var desc_ranks: Array = ranks.duplicate()
	desc_ranks.sort()
	desc_ranks.reverse()
	

	var is_straight = false
	var straight_high = 0
	
	
	var unique = counts.keys()
	unique.sort()
	unique.reverse()
	if len(unique) == 5:
		if unique[0] - unique[4] == 4:
			is_straight = true
			straight_high = unique[0]
		elif unique == [14, 5, 4, 3, 2]:
			is_straight = true
			straight_high = 5
			
	if pattern == [5] and is_flush:
		return [11, tiebreakers]
	if pattern == [3, 2] and is_flush:
		return [10, tiebreakers]
	if pattern == [5]:
		return [9, tiebreakers]
	if is_straight and is_flush:
		return [8, straight_high]
	if pattern == [4, 1]:
		return [7, tiebreakers]
	if pattern == [3, 2]:
		return [6, tiebreakers]
	if is_flush:
		return [5, desc_ranks]
	if is_straight:
		return [4, straight_high]
	if pattern == [3, 1, 1]:
		return [3, tiebreakers]
	if pattern == [2, 2, 1]:
		return [2, tiebreakers]
	if pattern == [2, 1, 1, 1]:
		return [1, tiebreakers]
	return [0, desc_ranks]
