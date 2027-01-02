extends Node

@export var EnemyData = preload("res://EnemyData.gd")
@export var EnemyName : = "Straightforward"

var SUITS = ["♠", "♥", "♦", "♣"]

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
			
	# Placeholder
	var Enemy_whole_cards: Array[Card] = [self.get_child(1), self.get_child(2)]
	var board_cards: Array[Card] = [self.get_child(3), self.get_child(4), self.get_child(5)]
	print(EnemyData.ENEMIES[0].name)
	print(analyse_postflop(Enemy_whole_cards, board_cards).any_draw())
	print(decide_ai_action(EnemyData.ENEMIES[2], "flop", Enemy_whole_cards, board_cards, 100, 50, 100, false, true, 0, 1, 0, false, false, true))

	'''
	# PREFLOP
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
	'''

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

func best_hand_interpreter(best_hand):
	return str(HAND_NAMES[best_hand[0]], " ", best_hand[1], " high")


# Best possible 5-card hand from 5-7 cards
func evaluate_best(cards):
	#Return best 5-card score from 5 to 7 cards.
	
	var PossibleHandsPlayed := []
	for combo in Utilities.combinations(cards, 5):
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


func decide_ai_action(
	enemy: Enemy,
	street: String,
	opp_hole: Array[Card],
	board: Array[Card],
	pot: int,
	to_call: int,
	ai_stack: int,
	facing_shove: bool,
	facing_pot_bet: bool,
	street_raises: int,
	preflop_aggressor: int,
	tier_mod: int,
	intimidated: bool,
	heavy_splash_active: bool,
	can_shove: bool,):
	
	var note
	var eff_shove
	var eff_to_call
	var uncalled_excess
	var eff_pot
	var pot_odds
	
	var tier
	
	# Boss Perk: Norman is immune to Heavy Splash on Turn & River
	var splash_ignored = (
		enemy.name == "Nit"
		and street in ["turn", "river"]
		and facing_pot_bet
		and heavy_splash_active
	)
	if splash_ignored:
		note = "Iron Trap: Norman sees right through your Heavy Splash!"
		eff_shove = facing_shove
	else:
		eff_shove = facing_shove or (facing_pot_bet and heavy_splash_active)


	# Calculate true pot odds using the AI's effective stack when short
	eff_to_call = max(0, min(to_call, ai_stack))
	uncalled_excess = max(0, to_call - eff_to_call)
	eff_pot = max(0, pot - uncalled_excess)
	pot_odds = (eff_to_call / (eff_pot + eff_to_call)) if eff_to_call > 0 else 1.0

	if street == "preflop":
		tier = max(0, enemy.preflop_tier(opp_hole) + tier_mod)
		print(best_hand_interpreter(tier))
		if enemy.name == "Calling Station":
			if to_call <= 0:
				return [("bet_pot" if tier in [2, 4] else "check"), note]
			if eff_shove:
				if tier >= 3 or (pot_odds <= 0.25 and tier >= 1) or pot_odds <= 0.16:
					return ["call", note]
				return ["fold", note]
			if street_raises == 0:
				if tier in [2, 4]:
					return ["bet_pot", note]
				if tier >= 1 or pot_odds <= 0.25:
					return ["call", note]
				return ["fold", note]
			if tier >= 4 and can_shove:
				return ["shove", note]
			if tier >= 1 or pot_odds <= 0.25:
				return ["call", note]
			return ["fold", note]

		if to_call <= 0:
			return [("bet_pot" if tier >= 2 else "check"), note]
		if eff_shove:
			if tier >= 3 or (pot_odds <= 0.25 and tier >= 1) or pot_odds <= 0.16:
				return ["call", note]
			return ["fold", note]
		if street_raises == 0:
			if tier >= 2:
				return ["bet_pot", note]
			if tier >= 1 or pot_odds <= 0.25:
				return ["call", note]
			return ["fold", note]
		if tier >= 4 and can_shove:
			return ["shove", note]
		if tier >= 1 or pot_odds <= 0.25:
			return ["call", note]
		return ["fold", note]

	# Postflop (Flop, Turn, River)
	var feat = analyse_postflop(opp_hole, board)
	tier = max(0, feat.tier + tier_mod)
	var rules = enemy.postflop_rules[street]
	var is_pfa = (preflop_aggressor == 1)

	# Boss Perk: Norman slow-play traps Trips+ on the Flop when checked to
	if enemy.name == "Nit" and street == "flop" and to_call <= 0 and tier >= 5:
		return ["check", note]

	# Pot-odds call floor: don't fold pairs/draws when getting 3:1 or better
	var priced_in_call = (
		eff_to_call > 0
		and pot_odds <= 0.25
		and (tier >= 1 or (street in ["flop", "turn"] and feat.any_draw))
	)

	var can_draw_call_pot = false
	var can_draw_call_shove = false
	var can_draw_or_bluff_bet = false
	var can_draw_or_bluff_shove_vs_bet = false
	var can_draw_shove_open = false

	if enemy.name == "Straightforward":
		if street == "flop":
			can_draw_call_pot = feat.any_draw or ((not intimidated) and (feat.two_overcards or feat.ace_overcard))
			can_draw_call_shove = feat.strong_draw
			if is_pfa:
				can_draw_or_bluff_bet = (tier >= 1) or feat.any_draw or feat.two_overcards
		elif street == "turn":
			can_draw_call_pot = feat.any_draw
			can_draw_call_shove = feat.combo_draw

	elif enemy.name == "Calling Station":
		if street == "flop":
			can_draw_call_pot = feat.any_draw or ((not intimidated) and (feat.two_overcards or feat.ace_high))
			can_draw_call_shove = feat.strong_draw
		elif street == "turn":
			can_draw_call_pot = feat.any_draw or ((not intimidated) and feat.ace_high)
			can_draw_call_shove = feat.strong_draw
		elif street == "river":
			can_draw_call_pot = (not intimidated) and feat.ace_high

	elif enemy.name == "LAG":
		if street == "flop":
			can_draw_call_pot = feat.any_draw or ((not intimidated) and feat.two_overcards)
			can_draw_call_shove = feat.strong_draw
			can_draw_or_bluff_bet = is_pfa or feat.any_draw or feat.two_overcards
			can_draw_shove_open = feat.combo_draw
			can_draw_or_bluff_shove_vs_bet = feat.combo_draw
		elif street == "turn":
			can_draw_call_pot = feat.any_draw
			can_draw_call_shove = feat.strong_draw
			can_draw_or_bluff_bet = feat.any_draw
			can_draw_or_bluff_shove_vs_bet = feat.combo_draw
		elif street == "river":
			can_draw_or_bluff_bet = feat.missed_any_draw or (is_pfa and feat.scary_river_card and tier == 0)
			can_draw_or_bluff_shove_vs_bet = feat.missed_strong_draw

	elif enemy.name == "Nit":
		if street == "flop":
			can_draw_call_pot = feat.strong_draw
			can_draw_call_shove = feat.combo_draw
			if is_pfa:
				can_draw_or_bluff_bet = (tier >= 1) or feat.strong_draw
		elif street == "turn":
			can_draw_call_pot = feat.strong_draw

	if to_call <= 0:
		if (tier >= rules["shove"] or can_draw_shove_open) and can_shove:
			return ["shove", note]
		if tier >= rules["bet_pot"] or can_draw_or_bluff_bet:
			return ["bet_pot", note]
		return ["check", note]

	if eff_shove:
		if tier >= rules["call_shove"] or can_draw_call_shove or priced_in_call:
			return ["call", note]
		return ["fold", note]

	if (tier >= rules["shove"] or can_draw_or_bluff_shove_vs_bet) and can_shove:
		return ["shove", note]
	if tier >= rules["call_pot"] or can_draw_call_pot or priced_in_call:
		return ["call", note]
	return ["fold", note]



func get_postflop_tier(hole: Array[Card], board: Array[Card]) -> int:
	#"""Classify relative hand strength on Flop/Turn/River for enemy Profile Cards."""
	var hand_category = evaluate_best(hole + board)[0]
	var tiebreakers = evaluate_best(hole + board)[1]
	if hand_category >= 7:
		return 9  # Quads+
	if hand_category == 6:
		return 8  # Full House
	if hand_category == 5:
		return 7  # Flush
	if hand_category == 4:
		return 6  # Straight
	if hand_category == 3:
		return 5  # Trips / Set
	if hand_category == 2:
		return 4  # Two Pair
	if hand_category == 1:
		var pair_rank = tiebreakers[0]
		var hole_ranks = hole.map(func(c): return c.rank)
		
		if not (pair_rank in hole_ranks):
			return 0
		var board_ranks = board.map(func(c): return c.rank)
		board_ranks.sort()
		board_ranks.reverse()
		if pair_rank >= board_ranks[0]:
			return 3  # Top Pair or Overpair
		if len(board_ranks) >= 2 and pair_rank >= board_ranks[1]:
			return 2  # 2nd Pair or mid pocket pair
		return 1      # Low Pair
	return 0

	

func analyse_postflop(hole: Array[Card], board: Array[Card]) -> PostflopFeatures:
	#"""Return hand tier, live draws, overcards, Ace-high, and river bluff triggers."""
	var feat = PostflopFeatures.new()
	feat.tier=get_postflop_tier(hole, board)
	if len(board) < 3:
		return feat

	var board_max = board.map(func(c): return c.rank).max()
	var overcards = 0
	for c in hole:
		if c.rank > board_max:
			overcards += 1
	
	feat.two_overcards = (overcards == 2)
	
	feat.ace_overcard = false
	for c in hole:
		if c.rank==14 and c.rank > board_max:
			feat.ace_overcard = true

	feat.ace_high = (feat.tier == 0) and feat.ace_overcard

	if len(board) in [3, 4]:
		var fd = detect_live_draws(hole, board)[0]
		var oesd = detect_live_draws(hole, board)[1]
		var gs = detect_live_draws(hole, board)[2]
		feat.flush_draw = fd
		feat.oesd = oesd
		feat.gutshot = gs

	elif len(board) == 5:
		var had_fd = detect_live_draws(hole, board.slice(0, 4))[0]
		var had_oesd = detect_live_draws(hole, board.slice(0, 4))[1]
		var had_gs = detect_live_draws(hole, board.slice(0, 4))[2]

		if feat.tier == 0:
			feat.missed_any_draw = had_fd or had_oesd or had_gs
			feat.missed_strong_draw = had_fd or had_oesd

		var suit_counts: Dictionary = {}
		for c in board:
			suit_counts[c.suit] = suit_counts.get(c.suit, 0) + 1
		feat.scary_river_card = (board[4].rank >= 13) or (max(suit_counts.values()) >= 3)
	
	return feat

func detect_live_draws(hole: Array[Card], board: Array[Card]):
	#"""Detect (flush_draw, oesd_or_double_gutshot, gutshot) on a 3- or 4-card board."""
	var hand_category = evaluate_best(hole + board)[0]
	var all_cards = hole + board

	var flush_draw = false
	
	if hand_category < 5:
		for s in SUITS:
			var total_s = 0
			for c in all_cards:
				if c.suit == s:
					total_s+=1
			var hole_s = 0
			for c in hole:
				if c.suit == s:
					hole_s +=1
					
			if total_s == 4 and hole_s >= 1:
				flush_draw = true
				break

	var oesd = false
	var gutshot = false
	if hand_category not in [4, 8]:
		var all_ranks = all_cards.map(func(c): return c.rank)
		var hole_ranks = hole.map(func(c): return c.rank)
		if 14 in all_ranks:
			all_ranks.append(1)
		if 14 in hole_ranks:
			hole_ranks.append(1)

		var straight_outs = []
		for low in range(1, 11):
			var window = [low, low+1, low+2, low+3, low+4]
			var present = window.filter(func(rank): return rank in all_ranks)
			if len(present) == 4 and Utilities.has_intersection(present, hole_ranks):
				var missing = window.filter(func(item): return not (item in present)).pop_back()
				straight_outs.append(14 if missing == 1 else missing)

		if len(straight_outs) >= 2:
			oesd = true
		elif len(straight_outs) == 1:
			gutshot = true

	return [flush_draw, oesd, gutshot]
