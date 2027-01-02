class_name EnemyData
extends Resource 

static var ENEMIES = [
	Enemy.new(
		"Straightforward", # Name
		"Battle 1 — Straightforward Eddie", # title
		[50, 100], # blinds
		0, # ante
		1500, # starting stack
		"Table Bully", # perk name
		"C-Bets Flop w/ Any Pair, Any Draw, or 2 Overcards; sticky on wet boards.", # perk desc
		# preflop summary
		[
			"Call: Any suited, connectors, T9+, any Ace, K6+",
			"Raise: All pairs, A7+, broadways (JT+), suited connectors 76s+",
			"Call vs Shove: 66+, A9+, KJ+  |  Shove vs Raise: TT+, AQ+",
		],
		
		# postflop rules
		{
			"flop":  {"call_pot": 1, "call_shove": 2, "bet_pot": 2, "shove": 4},
			"turn":  {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 4},
			"river": {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
		},
		#postflop notes
		{
			"flop": "Calls Pot w/ ANY Draw (incl. Gutshot), 2 Overcards, or Ace Overcard; Calls Shove w/ FD/OESD.",
			"turn": "Calls Pot w/ ANY Draw (incl. Gutshot); Calls Shove w/ Combo Draw.",
		},
	),
	
	Enemy.new(
		"Calling Station",
		"Battle 2 — Calling Station Carl",
		[100, 200],
		25,
		2400,
		"Glue Factory",
		"Never bluffs; Calls down Any Pair even vs Shoves & Hero-Calls Ace-High on the River!",
		[
			"Call: Almost everything (any pair, any suited, connectors/1-gappers, any T+)",
			"Raise: ONLY JJ+, AK (limps/calls everything else)",
			"Call vs Shove: Any pair, any Ace, K8+, Q9+, JTs  |  Shove vs Raise: QQ+, AK",
		],
		{
			"flop":  {"call_pot": 1, "call_shove": 1, "bet_pot": 5, "shove": 6},
			"turn":  {"call_pot": 1, "call_shove": 1, "bet_pot": 5, "shove": 7},
			"river": {"call_pot": 1, "call_shove": 1, "bet_pot": 5, "shove": 7},
		},
		{
			"flop":  "NEVER bluffs. Calls Pot w/ Any Pair, Any Draw (incl. Gutshot), 2 Overcards, or Ace-High; Calls Shove w/ Any Pair or FD/OESD.",
			"turn":  "Calls Pot w/ Any Pair, Any Draw (incl. Gutshot), or Ace-High; Calls Shove w/ Any Pair or FD/OESD.",
			"river": "Calls Pot w/ Any Pair OR Ace-High! Only bets/shoves Trips+ / Flush+.",
		},
	),

	Enemy.new(
		"LAG",
		"Battle 3 — Loose-Aggressive Leo",
		[150, 300],
		50,
		3900,
		"Relentless Pressure",
		"50 Ante every hand; C-Bets 100% of Flops as Preflop Aggressor; Bluffs scary Rivers!",
		[
			"Call: Any suited, connectors, Q6+, J7+",
			"Raise: Any pair, any Ace, K6+/Kxs, T9+, suited connectors & 1-gappers",
			"Call vs Shove: 55+, A7+, KT+, QJs+  |  Shove vs Raise: 88+, AT+, KQ",
		],
		{
			"flop":  {"call_pot": 1, "call_shove": 2, "bet_pot": 1, "shove": 4},
			"turn":  {"call_pot": 1, "call_shove": 2, "bet_pot": 1, "shove": 4},
			"river": {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
		},
		{
			"flop":  "C-Bets 100% as PFA; Bets/Calls ANY Draw & 2 Overcards; Shoves Combo Draws; Calls Shove w/ FD/OESD.",
			"turn":  "Barrels & Calls ANY Draw (incl. Gutshot); Shoves Combo Draws; Calls Shove w/ FD/OESD.",
			"river": "BLUFFS Missed Draws & Scary Rivers (A/K/3-flush) as PFA; Bluff-Shoves Missed FD/OESD vs Pot Bet!",
		},
	),
	Enemy.new(
		"Nit",
		"Battle 4 — Tight-Fisted Norman (BOSS)",
		[250, 500],
		75,
		6000,
		"Iron Trap",
		"75 Ante; Slow-plays Trips+ on Flop (checks to trap, shoves vs bets); IMMUNE to Heavy Splash on Turn/River!",
		[
			"Call: 44-66, A8-A9, KT-KJ, QTs+, 65s+",
			"Raise: 77+, AT+, KQo",
			"Call vs Shove: 99+, AJ+, KQs  |  Shove vs Raise: JJ+, AQ+",
		],
		{
			"flop":  {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 4},
			"turn":  {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
			"river": {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
		},
		{
			"flop":  "TRAPS Trips+ (checks when first, shoves if you bet); Calls Pot w/ FD/OESD; C-Bets Pair/FD/OESD as PFA.",
			"turn":  "Immune to Heavy Splash! Calls Pot w/ FD/OESD.",
			"river": "Immune to Heavy Splash! Never folds Top Pair+ to Pot Bets.",
		},
	),
]
