class_name Enemy
extends Resource

var name: String
var title: String
var blinds: Array
var ante: int
var starting_stack: int
var perk_name: String
var perk_desc: String
var preflop_summary: Array
var postflop_rules: Dictionary
var postflop_notes: Dictionary

# initial start up set values
func _init(q = "", w = "", e= [], r=0, t=0, y="", u="", i=[], o={}, p={}) -> void:
	name = q
	title = w
	blinds = e
	ante = r
	starting_stack = t
	perk_name = y
	perk_desc = u
	preflop_summary = i
	postflop_rules = o
	postflop_notes = p 

func preflop_tier(hole: Array) -> int:

   
	#0 = Fold
	#1 = Call
	#2 = Open Raise / Bet Pot
	#3 = Call vs Shove (& Raise)
	#4 = Shove vs Raise (3-bet jam)

	hole.sort()
	hole.reverse()
	var r1:int = hole[0].rank
	var r2: int = hole[1].rank
	var suited: bool = (hole[0].suit == hole[1].suit)
	var pair:bool = (r1 == r2)
	var connector := ((r1 - r2 == 1) or (r1 == 14 and r2 == 2))
	var one_gap := (r1 - r2 == 2)

	if self.name == "Stringaightforward":
		if (pair and r1 >= 10) or (r1 == 14 and r2 >= 12):
			return 4  # TT+, AQ+
		if (pair and r1 >= 6) or (r1 == 14 and r2 >= 9) or (r1 == 13 and r2 >= 11):
			return 3  # 66-99, A9-AJ, KQ, KJ
		if pair or (r1 == 14 and r2 >= 7) or (r1 >= 11 and r2 >= 10) or (suited and connector and r2 >= 6):
			return 2  # All pairs, A7+, broadways, 76s+
		if suited or connector or (r1 >= 10 and r2 >= 9) or r1 == 14 or (r1 == 13 and r2 >= 6):
			return 1
		return 0

	if self.name == "Calling Station":
		if (pair and r1 >= 12) or (r1 == 14 and r2 == 13):
			return 4  # QQ+, AK
		if pair and r1 == 11:
			return 2  # JJ raises, doesn't 3-bet shove
		if pair or r1 == 14 or (r1 == 13 and r2 >= 8) or (r1 == 12 and r2 >= 9) or (suited and r1 >= 10 and r2 >= 9):
			return 3  # Calls shoves very wide
		if suited or connector or one_gap or r1 >= 10:
			return 1  # Calls almost anything
		return 0

	if self.name == "LAG":
		if (pair and r1 >= 8) or (r1 == 14 and r2 >= 10) or (r1 == 13 and r2 == 12):
			return 4  # 88+, AT+, KQ
		if (pair and r1 >= 5) or (r1 == 14 and r2 >= 7) or (r1 == 13 and r2 >= 10) or (suited and r1 >= 11 and r2 >= 9):
			return 3  # 55-77, A7-A9, KT-KJ, QJs/QTs/JTs
		if (
			pair
			or r1 == 14
			or (r1 == 13 and (suited or r2 >= 6))
			or (r1 >= 10 and r2 >= 9)
			or (suited and (connector or one_gap))
		):
			return 2  # Very wide open-raise range
		if suited or connector or (r1 == 12 and r2 >= 6) or (r1 == 11 and r2 >= 7):
			return 1
		return 0

	if self.name == "Nit":
		if (pair and r1 >= 11) or (r1 == 14 and r2 >= 12):
			return 4  # JJ+, AQ+
		if (pair and r1 >= 9) or (r1 == 14 and r2 >= 11) or (suited and r1 == 13 and r2 == 12):
			return 3  # 99-TT, AJ, KQs
		if (pair and r1 >= 7) or (r1 == 14 and r2 >= 10) or (r1 == 13 and r2 == 12):
			return 2  # 77-88, AT, KQo
		if (
			(pair and r1 >= 4)
			or (r1 == 14 and r2 >= 8)
			or (r1 == 13 and r2 >= 10)
			or (suited and r1 >= 11 and r2 >= 10)
			or (suited and connector and r2 >= 5)
		):
			return 1
		return 0

	return 0


func print_card():

	var bar = Utilities.paint(("=".repeat(76)), "cyan")
	print_rich("\n" + bar)

	print_rich(" " + Utilities.paint(("PROFILE CARD: "+ self.title + " "+ self.name), "cyan", true))
	print_rich(" " + Utilities.paint("PERK — "+ self.perk_name +": ", "red", true) + Utilities.paint(self.perk_desc, "yellow"))
	print_rich(bar)
	print_rich(" " + Utilities.paint("Preflop:", "white", true))
	#for line in self.preflop_summary:
		#label, rest = line.split(":", 1)
		#print_rich(f"   - {paint(label + ':', BOLD, YELLOW)}{rest}")
	#for street in ("flop", "turn", "river"):
		#r = self.postflop_rules[street]
		#st_lbl = paint(f"{street.capitalize():<5}", BOLD, WHITE)
		#print_rich(
			#f" {st_lbl}: "
			#f"{paint('Call Pot', CYAN)} {TIER_NAMES[r['call_pot']]}+ | "
			#f"{paint('Call Shove', YELLOW)} {TIER_NAMES[r['call_shove']]}+ | "
			#f"{paint('Bet Pot', MAGENTA)} {TIER_NAMES[r['bet_pot']]}+ | "
			#f"{paint('Shove', RED)} {TIER_NAMES[r['shove']]}+"
		#)
		#if street in self.postflop_notes:
			#print_rich(f"        {paint('↳ ' + self.postflop_notes[street], DIM)}")
	print_rich(" " + Utilities.paint("Universal: Calls tiny shoves getting 3:1+ pot odds w/ Any Pair or Draw.", "grey"))
	print_rich(bar)
