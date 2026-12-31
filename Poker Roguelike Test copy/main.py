#!/usr/bin/env python3
"""
Heads-Up Poker Roguelike — Floor 1 Illegal Deck & High Hand Prototype (ANSI Colored)
4 Battles: Straightforward -> Calling Station -> LAG -> Nit (Boss)
Includes: Permanent Deck-Mutation Cheats, Illegal Hands, High Hand Bonuses, Draft, Shop & 6 Charms
Run with: python3 poker_roguelike.py
"""

from collections import Counter
from dataclasses import dataclass, field, replace
from itertools import combinations
import os
import random
import sys

# Enable ANSI escape codes on Windows terminals too
if os.name == "nt":
    os.system("")

USE_COLOR = "NO_COLOR" not in os.environ

# Difficulty & Economy Constants
BASE_MAX_CHEAT_HAND = 3
MAX_CHEATS_PER_STREET = 2
BLIND_ESCALATION_HANDS = 8
MIN_CHEAT_DECK_SIZE = 6
MIN_MASTER_DECK_SIZE = 16
SHOP_MIN_RESERVE_BB = 10
BAD_BEAT_CUSHION_BB = 4
INFINITE_RUN = True         # True = endless looping floors; False = exact 4-battle Floor 1 run
INFINITE_FLOOR_SCALE = 6     # Multiplier applied to blinds, antes & enemy stacks each new floor


# High Hand Bonus Table: hand_category -> (bb_payout, bonus_cheat_draws)
HIGH_HAND_BONUSES = {
    6:  (2,  0),   # Full House
    7:  (5,  0),   # Four of a Kind
    8:  (8,  0),   # Straight Flush
    9:  (15,  1),   # Five of a Kind (Illegal)
    10: (40, 1),   # Flush House (Illegal)
    11: (50, 2),   # Flush Five (Illegal)
}
HIGH_HAND_RECORD_BONUS_BB = 8

SEVEN_DUECE_BOUNTY = 10 # 72o Lucky Charm Bounty

# =============================================================================
# ANSI COLOR HELPERS
# =============================================================================

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[90m"
RED = "\033[91m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
MAGENTA = "\033[95m"
CYAN = "\033[96m"
WHITE = "\033[97m"


def paint(text: str, *styles: str) -> str:
    if not USE_COLOR or not styles:
        return text
    return f"{''.join(styles)}{text}{RESET}"


def round_chip(val: float, step: int = 25) -> int:
    return max(step, int(round(val / step)) * step)


# =============================================================================
# CARDS, PERSISTENT DECK, ILLEGAL-HAND & DRAW EVALUATOR
# =============================================================================

RANK_STR = {
    2: "2", 3: "3", 4: "4", 5: "5", 6: "6", 7: "7", 8: "8",
    9: "9", 10: "T", 11: "J", 12: "Q", 13: "K", 14: "A",
}
RANK_PARSE = {
    "2": 2, "3": 3, "4": 4, "5": 5, "6": 6, "7": 7, "8": 8,
    "9": 9, "10": 10, "t": 10, "j": 11, "q": 12, "k": 13, "a": 14,
}
SUIT_MAP = {"s": "♠", "h": "♥", "d": "♦", "c": "♣"}
SUITS = ["♠", "♥", "♦", "♣"]

HAND_NAMES = {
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

TIER_NAMES = {
    0: "High Card",
    1: "Any Pair",
    2: "2nd Pair",
    3: "Top Pair / Overpair",
    4: "Two Pair",
    5: "Trips / Set",
    6: "Straight",
    7: "Flush",
    8: "Full House",
    9: "Quads+",
}


@dataclass
class Card:
    rank: int
    suit: str
    painted: bool = False
    forged: bool = False

    def __str__(self) -> str:
        marks = ("*" if self.painted else "") + ("+" if self.forged else "")
        return f"{RANK_STR[self.rank]}{self.suit}{marks}"

    def colored(self) -> str:
        base_color = RED if self.suit in ("♥", "♦") else WHITE
        face = paint(f"{RANK_STR[self.rank]}{self.suit}", BOLD, base_color)
        suffix = ""
        if self.painted:
            suffix += paint("*", BOLD, MAGENTA)
        if self.forged:
            suffix += paint("+", BOLD, CYAN)
        return face + suffix


@dataclass
class PostflopFeatures:
    tier: int = 0
    flush_draw: bool = False
    oesd: bool = False
    gutshot: bool = False
    two_overcards: bool = False
    ace_overcard: bool = False
    ace_high: bool = False
    missed_any_draw: bool = False
    missed_strong_draw: bool = False
    scary_river_card: bool = False

    @property
    def any_draw(self) -> bool:
        return self.flush_draw or self.oesd or self.gutshot

    @property
    def strong_draw(self) -> bool:
        return self.flush_draw or self.oesd

    @property
    def combo_draw(self) -> bool:
        return self.flush_draw and (self.oesd or self.gutshot)


def make_master_deck() -> list[Card]:
    return [Card(r, s) for s in SUITS for r in range(2, 15)]


def evaluate_5(cards: tuple[Card, ...]) -> tuple[int, list[int]]:
    """Evaluate a 5-card hand, including illegal hands from deck mutations."""
    ranks = [c.rank for c in cards]
    suits = [c.suit for c in cards]
    is_flush = len(set(suits)) == 1

    counts = Counter(ranks)
    freq_sorted = sorted(counts.items(), key=lambda x: (x[1], x[0]), reverse=True)
    pattern = [cnt for _, cnt in freq_sorted]
    tiebreakers = [r for r, _ in freq_sorted]
    desc_ranks = sorted(ranks, reverse=True)

    unique = sorted(counts.keys(), reverse=True)
    is_straight = False
    straight_high = 0
    if len(unique) == 5:
        if unique[0] - unique[4] == 4:
            is_straight = True
            straight_high = unique[0]
        elif unique == [14, 5, 4, 3, 2]:
            is_straight = True
            straight_high = 5

    if pattern == [5] and is_flush:
        return (11, tiebreakers)
    if pattern == [3, 2] and is_flush:
        return (10, tiebreakers)
    if pattern == [5]:
        return (9, tiebreakers)
    if is_straight and is_flush:
        return (8, [straight_high])
    if pattern == [4, 1]:
        return (7, tiebreakers)
    if pattern == [3, 2]:
        return (6, tiebreakers)
    if is_flush:
        return (5, desc_ranks)
    if is_straight:
        return (4, [straight_high])
    if pattern == [3, 1, 1]:
        return (3, tiebreakers)
    if pattern == [2, 2, 1]:
        return (2, tiebreakers)
    if pattern == [2, 1, 1, 1]:
        return (1, tiebreakers)
    return (0, desc_ranks)


def evaluate_best(cards: list[Card]) -> tuple[int, list[int]]:
    """Return best 5-card score from 5 to 7 cards."""
    return max(evaluate_5(combo) for combo in combinations(cards, 5))


def evaluate_best_detail(cards: list[Card]) -> tuple[tuple[int, list[int]], list[Card]]:
    """Return (best_score, best_5_cards) from 5 to 7 cards."""
    best_combo = max(combinations(cards, 5), key=evaluate_5)
    return evaluate_5(best_combo), list(best_combo)


def describe_hand_rank(hole: list[Card], board: list[Card]) -> str:
    """Return a colored hand-rank label plus live High Hand Bonus preview badge."""
    if len(hole) + len(board) < 5:
        if hole[0].rank == hole[1].rank:
            return paint("(Pocket Pair)", BOLD, CYAN)
        return paint("(High Card)", DIM)

    cat, _ = evaluate_best(hole + board)
    name = HAND_NAMES[cat]
    if cat >= 9:
        label = paint(f"({name})", BOLD, MAGENTA)
    elif cat >= 3:
        label = paint(f"({name})", BOLD, GREEN)
    elif cat >= 1:
        label = paint(f"({name})", CYAN)
    else:
        label = paint(f"({name})", DIM)

    if cat in HIGH_HAND_BONUSES:
        bb_mult, cheat_draws = HIGH_HAND_BONUSES[cat]
        draw_sfx = f" +{cheat_draws} Cheat{'s' if cheat_draws > 1 else ''}" if cheat_draws else ""
        badge_col = MAGENTA if cat >= 9 else YELLOW
        label += " " + paint(f"[HH +{bb_mult} BB{draw_sfx}]", BOLD, badge_col)

    return label


def get_postflop_tier(hole: list[Card], board: list[Card]) -> int:
    """Classify relative hand strength on Flop/Turn/River for enemy Profile Cards."""
    cat, tiebreakers = evaluate_best(hole + board)
    if cat >= 7:
        return 9  # Quads+
    if cat == 6:
        return 8  # Full House
    if cat == 5:
        return 7  # Flush
    if cat == 4:
        return 6  # Straight
    if cat == 3:
        return 5  # Trips / Set
    if cat == 2:
        return 4  # Two Pair
    if cat == 1:
        pair_rank = tiebreakers[0]
        hole_ranks = {c.rank for c in hole}
        if pair_rank not in hole_ranks:
            return 0
        board_ranks = sorted({c.rank for c in board}, reverse=True)
        if pair_rank >= board_ranks[0]:
            return 3  # Top Pair or Overpair
        if len(board_ranks) >= 2 and pair_rank >= board_ranks[1]:
            return 2  # 2nd Pair or mid pocket pair
        return 1      # Low Pair
    return 0


def detect_live_draws(hole: list[Card], board: list[Card]) -> tuple[bool, bool, bool]:
    """Detect (flush_draw, oesd_or_double_gutshot, gutshot) on a 3- or 4-card board."""
    cat, _ = evaluate_best(hole + board)
    all_cards = hole + board

    flush_draw = False
    if cat < 5:
        for s in SUITS:
            total_s = sum(1 for c in all_cards if c.suit == s)
            hole_s = sum(1 for c in hole if c.suit == s)
            if total_s == 4 and hole_s >= 1:
                flush_draw = True
                break

    oesd = False
    gutshot = False
    if cat not in (4, 8):
        all_ranks = {c.rank for c in all_cards}
        hole_ranks = {c.rank for c in hole}
        if 14 in all_ranks:
            all_ranks.add(1)
        if 14 in hole_ranks:
            hole_ranks.add(1)

        straight_outs = set()
        for low in range(1, 11):
            window = set(range(low, low + 5))
            present = window & all_ranks
            if len(present) == 4 and (present & hole_ranks):
                missing = (window - present).pop()
                straight_outs.add(14 if missing == 1 else missing)

        if len(straight_outs) >= 2:
            oesd = True
        elif len(straight_outs) == 1:
            gutshot = True

    return flush_draw, oesd, gutshot


def analyze_postflop(hole: list[Card], board: list[Card]) -> PostflopFeatures:
    """Return hand tier, live draws, overcards, Ace-high, and river bluff triggers."""
    feat = PostflopFeatures(tier=get_postflop_tier(hole, board))
    if len(board) < 3:
        return feat

    board_max = max(c.rank for c in board)
    overcards = sum(1 for c in hole if c.rank > board_max)
    feat.two_overcards = overcards == 2
    feat.ace_overcard = any(c.rank == 14 and c.rank > board_max for c in hole)
    feat.ace_high = (feat.tier == 0) and any(c.rank == 14 for c in hole)

    if len(board) in (3, 4):
        fd, oesd, gs = detect_live_draws(hole, board)
        feat.flush_draw = fd
        feat.oesd = oesd
        feat.gutshot = gs
    elif len(board) == 5:
        had_fd, had_oesd, had_gs = detect_live_draws(hole, board[:4])
        if feat.tier == 0:
            feat.missed_any_draw = had_fd or had_oesd or had_gs
            feat.missed_strong_draw = had_fd or had_oesd
        suit_counts = Counter(c.suit for c in board)
        feat.scary_river_card = (board[4].rank >= 13) or (max(suit_counts.values()) >= 3)

    return feat


# =============================================================================
# ENEMY ARCHETYPES & PROFILE CARDS
# =============================================================================

@dataclass
class EnemyProfile:
    name: str
    title: str
    blinds: tuple[int, int]
    ante: int
    starting_stack: int
    perk_name: str
    perk_desc: str
    preflop_summary: list[str]
    postflop_rules: dict[str, dict[str, int]]
    postflop_notes: dict[str, str] = field(default_factory=dict)

    def preflop_tier(self, hole: list[Card]) -> int:
        """
        0 = Fold
        1 = Call
        2 = Open Raise / Bet Pot
        3 = Call vs Shove (& Raise)
        4 = Shove vs Raise (3-bet jam)
        """
        r1, r2 = sorted([hole[0].rank, hole[1].rank], reverse=True)
        suited = hole[0].suit == hole[1].suit
        pair = r1 == r2
        connector = (r1 - r2 == 1) or (r1 == 14 and r2 == 2)
        one_gap = (r1 - r2 == 2)

        if self.name == "Straightforward":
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

    def print_card(self) -> None:
        bar = paint("=" * 76, CYAN)
        print("\n" + bar)
        print(" " + paint(f"PROFILE CARD: {self.title} ({self.name})", BOLD, CYAN))
        print(" " + paint(f"PERK — {self.perk_name}: ", BOLD, RED) + paint(self.perk_desc, YELLOW))
        print(bar)
        print(" " + paint("Preflop:", BOLD, WHITE))
        for line in self.preflop_summary:
            label, rest = line.split(":", 1)
            print(f"   - {paint(label + ':', BOLD, YELLOW)}{rest}")
        for street in ("flop", "turn", "river"):
            r = self.postflop_rules[street]
            st_lbl = paint(f"{street.capitalize():<5}", BOLD, WHITE)
            print(
                f" {st_lbl}: "
                f"{paint('Call Pot', CYAN)} {TIER_NAMES[r['call_pot']]}+ | "
                f"{paint('Call Shove', YELLOW)} {TIER_NAMES[r['call_shove']]}+ | "
                f"{paint('Bet Pot', MAGENTA)} {TIER_NAMES[r['bet_pot']]}+ | "
                f"{paint('Shove', RED)} {TIER_NAMES[r['shove']]}+"
            )
            if street in self.postflop_notes:
                print(f"        {paint('↳ ' + self.postflop_notes[street], DIM)}")
        print(" " + paint("Universal: Calls tiny shoves getting 3:1+ pot odds w/ Any Pair or Draw.", DIM))
        print(bar)


ENEMIES = [
    EnemyProfile(
        name="Straightforward",
        title="Battle 1 — Straightforward Eddie",
        blinds=(50, 100),
        ante=0,
        starting_stack=1500,
        perk_name="Table Bully",
        perk_desc="C-Bets Flop w/ Any Pair, Any Draw, or 2 Overcards; sticky on wet boards.",
        preflop_summary=[
            "Call: Any suited, connectors, T9+, any Ace, K6+",
            "Raise: All pairs, A7+, broadways (JT+), suited connectors 76s+",
            "Call vs Shove: 66+, A9+, KJ+  |  Shove vs Raise: TT+, AQ+",
        ],
        postflop_rules={
            "flop":  {"call_pot": 1, "call_shove": 2, "bet_pot": 2, "shove": 4},
            "turn":  {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 4},
            "river": {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
        },
        postflop_notes={
            "flop": "Calls Pot w/ ANY Draw (incl. Gutshot), 2 Overcards, or Ace Overcard; Calls Shove w/ FD/OESD.",
            "turn": "Calls Pot w/ ANY Draw (incl. Gutshot); Calls Shove w/ Combo Draw.",
        },
    ),
    EnemyProfile(
        name="Calling Station",
        title="Battle 2 — Calling Station Carl",
        blinds=(100, 200),
        ante=25,
        starting_stack=2400,
        perk_name="Glue Factory",
        perk_desc="Never bluffs; Calls down Any Pair even vs Shoves & Hero-Calls Ace-High on the River!",
        preflop_summary=[
            "Call: Almost everything (any pair, any suited, connectors/1-gappers, any T+)",
            "Raise: ONLY JJ+, AK (limps/calls everything else)",
            "Call vs Shove: Any pair, any Ace, K8+, Q9+, JTs  |  Shove vs Raise: QQ+, AK",
        ],
        postflop_rules={
            "flop":  {"call_pot": 1, "call_shove": 1, "bet_pot": 5, "shove": 6},
            "turn":  {"call_pot": 1, "call_shove": 1, "bet_pot": 5, "shove": 7},
            "river": {"call_pot": 1, "call_shove": 1, "bet_pot": 5, "shove": 7},
        },
        postflop_notes={
            "flop":  "NEVER bluffs. Calls Pot w/ Any Pair, Any Draw (incl. Gutshot), 2 Overcards, or Ace-High; Calls Shove w/ Any Pair or FD/OESD.",
            "turn":  "Calls Pot w/ Any Pair, Any Draw (incl. Gutshot), or Ace-High; Calls Shove w/ Any Pair or FD/OESD.",
            "river": "Calls Pot w/ Any Pair OR Ace-High! Only bets/shoves Trips+ / Flush+.",
        },
    ),
    EnemyProfile(
        name="LAG",
        title="Battle 3 — Loose-Aggressive Leo",
        blinds=(150, 300),
        ante=50,
        starting_stack=3900,
        perk_name="Relentless Pressure",
        perk_desc="50 Ante every hand; C-Bets 100% of Flops as Preflop Aggressor; Bluffs scary Rivers!",
        preflop_summary=[
            "Call: Any suited, connectors, Q6+, J7+",
            "Raise: Any pair, any Ace, K6+/Kxs, T9+, suited connectors & 1-gappers",
            "Call vs Shove: 55+, A7+, KT+, QJs+  |  Shove vs Raise: 88+, AT+, KQ",
        ],
        postflop_rules={
            "flop":  {"call_pot": 1, "call_shove": 2, "bet_pot": 1, "shove": 4},
            "turn":  {"call_pot": 1, "call_shove": 2, "bet_pot": 1, "shove": 4},
            "river": {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
        },
        postflop_notes={
            "flop":  "C-Bets 100% as PFA; Bets/Calls ANY Draw & 2 Overcards; Shoves Combo Draws; Calls Shove w/ FD/OESD.",
            "turn":  "Barrels & Calls ANY Draw (incl. Gutshot); Shoves Combo Draws; Calls Shove w/ FD/OESD.",
            "river": "BLUFFS Missed Draws & Scary Rivers (A/K/3-flush) as PFA; Bluff-Shoves Missed FD/OESD vs Pot Bet!",
        },
    ),
    EnemyProfile(
        name="Nit",
        title="Battle 4 — Tight-Fisted Norman (BOSS)",
        blinds=(250, 500),
        ante=75,
        starting_stack=6000,
        perk_name="Iron Trap",
        perk_desc="75 Ante; Slow-plays Trips+ on Flop (checks to trap, shoves vs bets); IMMUNE to Heavy Splash on Turn/River!",
        preflop_summary=[
            "Call: 44-66, A8-A9, KT-KJ, QTs+, 65s+",
            "Raise: 77+, AT+, KQo",
            "Call vs Shove: 99+, AJ+, KQs  |  Shove vs Raise: JJ+, AQ+",
        ],
        postflop_rules={
            "flop":  {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 4},
            "turn":  {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
            "river": {"call_pot": 1, "call_shove": 3, "bet_pot": 2, "shove": 5},
        },
        postflop_notes={
            "flop":  "TRAPS Trips+ (checks when first, shoves if you bet); Calls Pot w/ FD/OESD; C-Bets Pair/FD/OESD as PFA.",
            "turn":  "Immune to Heavy Splash! Calls Pot w/ FD/OESD.",
            "river": "Immune to Heavy Splash! Never folds Top Pair+ to Pot Bets.",
        },
    ),
]


def build_enemy_for_battle(battle_index: int) -> EnemyProfile:
    """Return the exact Floor 1 enemy for Battles 1-4, or a scaled loop enemy on Floor 2+."""
    if battle_index < len(ENEMIES):
        return ENEMIES[battle_index]

    floor_num = (battle_index // len(ENEMIES)) + 1
    battle_num = battle_index + 1
    template = ENEMIES[battle_index % len(ENEMIES)]
    scale = INFINITE_FLOOR_SCALE ** (floor_num - 1)

    sb = round_chip(template.blinds[0] * scale, 25)
    bb = sb * 2
    ante = round_chip(template.ante * scale, 25) if template.ante > 0 else round_chip(bb * 0.15, 25)
    starting_stack = round_chip(template.starting_stack * scale, 25)

    base_name = template.title.split("—", 1)[1].strip() if "—" in template.title else template.title
    title = f"Battle {battle_num} (Floor {floor_num}) — {base_name}"

    if template.ante > 0 and f"{template.ante} Ante" in template.perk_desc:
        perk_desc = template.perk_desc.replace(f"{template.ante} Ante", f"{ante:,} Ante", 1)
    else:
        perk_desc = f"{ante:,} Ante every hand; {template.perk_desc}"

    return replace(
        template,
        title=title,
        blinds=(sb, bb),
        ante=ante,
        starting_stack=starting_stack,
        perk_desc=perk_desc,
    )


# =============================================================================
# CHEAT CARDS & LUCKY CHARMS
# =============================================================================

# name -> (category, color, shop_bb_cost, description)
CHEAT_META = {
    "Marked Card":     ("Info",    CYAN,    2, "Peek at 1 of the opponent's hole cards."),
    "Second Sight":    ("Info",    CYAN,    3, "Reveal BOTH of the opponent's hole cards."),
    "Peek the Runout": ("Info",    CYAN,    2, "Look at the next 3 cards on top of the deck."),
    "Up the Sleeve":   ("Sleight", MAGENTA, 2, "Discard 1 of your hole cards and draw a replacement."),
    "Cold Deck":       ("Sleight", MAGENTA, 3, "Swap 1 hole card with your choice of the top 3 deck cards."),
    "The Switch":      ("Sleight", MAGENTA, 3, "Swap your 2 hole cards with the opponent's 2 hole cards."),
    "Paintbrush":      ("Sleight", MAGENTA, 2, "Permanently change the suit of 1 hole card for the run."),
    "Paint Bucket":    ("Sleight", MAGENTA, 3, "Permanently paint BOTH hole cards to 1 chosen suit."),
    "Board Brush":     ("Sleight", MAGENTA, 2, "Permanently paint up to 2 board cards (or top 2 deck preflop) to 1 suit."),
    "Carbon Copy":     ("Sleight", MAGENTA, 3, "Permanently clone 1 hole card twice (1 near top of deck, 1 shuffled)."),
    "Mirror Match":    ("Sleight", MAGENTA, 3, "Permanently turn 1 hole card into an exact copy of your other hole card."),
    "Rank Forger":     ("Sleight", MAGENTA, 3, "Permanently change 1 hole card's rank (2-A, keeps suit)."),
    "Shredder":        ("Sleight", MAGENTA, 2, "Destroy 1 hole card (redraw) + burn up to 2 unmodified deck cards."),
    "Twin the Board":  ("Sleight", MAGENTA, 3, "Overwrite 1 board card (or top deck preflop) w/ an exact copy of 1 hole card."),
    "Heavy Splash":    ("Angling", YELLOW,  2, "Your next 100% Pot bet this street is treated as a Shove."),
    "Hollywood":       ("Angling", YELLOW,  2, "Opponent evaluates their hand +1 tier stronger this street."),
    "Intimidate":      ("Angling", YELLOW,  2, "Opponent evaluates their hand -1 tier weaker & drops Ace-High calls."),
    "House Money":     ("Angling", YELLOW,  3, "Add 2 BB from the bank straight into the pot immediately."),
    "Double Dip":      ("Angling", YELLOW,  3, "Draw 2 Cheat Cards; does not count toward your 1/street Cheat limit."),
}

DECK_MUTATION_CHEATS = {
    "Paintbrush",
    "Paint Bucket",
    "Board Brush",
    "Carbon Copy",
    "Mirror Match",
    "Rank Forger",
    "Shredder",
    "Twin the Board",
}

STARTER_CHEAT_DECK = [
    "Marked Card",
    "Peek the Runout",
    "Up the Sleeve",
    "The Switch",
    "Heavy Splash",
    "Hollywood",
    "House Money",
    "Paintbrush",
    "Paint Bucket",
    "Carbon Copy",
    "Mirror Match",
    "Rank Forger",
    "Shredder",
]

CHARM_DESCRIPTIONS = {
    "Totem of Undying": "Once per battle, if you bust, get a free 4 BB rebuy.",
    "72o Bounty":       f"Win +{SEVEN_DUECE_BOUNTY} BB from the bank whenever you win a pot holding 7-2 offsuit.",
    "Patience Pays":    "Every 3rd time you fold, draw 2 Cheat Cards instead of 1.",
    "Run It Twice":     "On a pre-river all-in loss, deal a 2nd board; win it to split the pot!",
    "Sleeved Ace":      "Max Cheat Hand +1 (to 4) and start every battle with 3 Cheat Cards.",
    "House Rake":       "Win +1.5 BB bonus from the bank whenever you win a pot of 6+ BB.",
}


def color_cheat_name(name: str) -> str:
    _, col, _, _ = CHEAT_META[name]
    return paint(name, BOLD, col)


# =============================================================================
# GAME ENGINE & META-LOOP (DRAFT + SHOP)
# =============================================================================

@dataclass
class RunState:
    master_deck: list[Card] = field(default_factory=make_master_deck)
    cheat_deck: list[str] = field(default_factory=lambda: STARTER_CHEAT_DECK.copy())
    player_stack: int = 2000
    charms: set[str] = field(default_factory=set)
    cheat_draw: list[str] = field(default_factory=list)
    cheat_discard: list[str] = field(default_factory=list)
    cheat_hand: list[str] = field(default_factory=list)
    fold_counter: int = 0
    # High Hand Bonus tracking
    high_hands_hit: int = 0
    high_hand_bonus_chips: int = 0
    best_hand_score: tuple[int, list[int]] | None = None
    best_hand_name: str = ""
    best_hand_cards: list[Card] = field(default_factory=list)
    # Playtest stats
    battles_cleared: int = 0
    hands_played: int = 0
    total_folds: int = 0
    cheats_played: int = 0
    painted_count: int = 0
    forged_count: int = 0
    shredded_count: int = 0
    illegal_hands_hit: int = 0
    chips_spent_shop: int = 0

    def max_cheat_hand(self) -> int:
        return BASE_MAX_CHEAT_HAND + (1 if "Sleeved Ace" in self.charms else 0)

    def reset_cheats_for_battle(self) -> None:
        self.cheat_draw = self.cheat_deck.copy()
        random.shuffle(self.cheat_draw)
        self.cheat_discard.clear()
        self.cheat_hand.clear()
        opening_draw = 3 if "Sleeved Ace" in self.charms else 2
        self.draw_cheats(opening_draw)

    def draw_cheats(self, n: int) -> list[str]:
        drawn = []
        cap = self.max_cheat_hand()
        for _ in range(n):
            if len(self.cheat_hand) >= cap:
                print(paint(f"  (Cheat hand full at {cap}/{cap} — extra draw discarded.)", DIM))
                break
            if not self.cheat_draw:
                if not self.cheat_discard:
                    break
                self.cheat_draw = self.cheat_discard.copy()
                self.cheat_discard.clear()
                random.shuffle(self.cheat_draw)
                print(paint("  (Reshuffled cheat discard pile into draw pile.)", DIM))
            card = self.cheat_draw.pop()
            self.cheat_hand.append(card)
            drawn.append(card)
        return drawn


def fmt_chips(amount: int, bb: int) -> str:
    return f"{amount:,} ({amount / bb:.1f} BB)"


def format_cards(cards: list[Card]) -> str:
    return " ".join(c.colored() for c in cards) if cards else paint("(none)", DIM)


def is_72o(hole: list[Card]) -> bool:
    return {hole[0].rank, hole[1].rank} == {7, 2} and hole[0].suit != hole[1].suit


def refund_uncalled(
    stacks: list[int],
    contrib: list[int],
    pot: int,
    enemy_name: str,
) -> int:
    """Return any unmatchable excess bet when one player is all-in."""
    for p in (0, 1):
        opp = 1 - p
        if stacks[p] == 0 and contrib[p] < contrib[opp]:
            excess = contrib[opp] - contrib[p]
            stacks[opp] += excess
            contrib[opp] -= excess
            pot -= excess
            owner = paint("YOU", BOLD, GREEN) if opp == 0 else paint(enemy_name, BOLD, RED)
            print(paint(f"  (Returned {excess:,} uncalled chips to ", DIM) + owner + paint(".)", DIM))
    return pot


def ask_choice(prompt: str, valid: list[str]) -> str:
    valid_lower = {v.lower() for v in valid}
    while True:
        try:
            ans = input(paint(prompt, BOLD, WHITE)).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n" + paint("Exiting playtest.", DIM))
            sys.exit(0)
        if ans in valid_lower:
            return ans
        print(paint(f"  Invalid choice. Options: {', '.join(valid)}", RED))


def ask_suit() -> str:
    suit_prompt = (
        f"  Choose suit (s={paint('♠', WHITE)}, h={paint('♥', RED)}, "
        f"d={paint('♦', RED)}, c={paint('♣', WHITE)}): "
    )
    return SUIT_MAP[ask_choice(suit_prompt, ["s", "h", "d", "c"])]


def ask_rank() -> int:
    key = ask_choice("  New rank (2-10, J, Q, K, A): ", list(RANK_PARSE.keys()))
    return RANK_PARSE[key]


def print_high_hand_table(state: RunState, bb: int) -> None:
    """Display the High Hand Bonus payout chart and current run record."""
    bar = paint("=" * 76, YELLOW)
    print("\n" + bar)
    print(" " + paint("HIGH HAND BONUS PAYOUTS (Showdown Win/Chop or Postflop Enemy Fold)", BOLD, YELLOW))
    print(bar)
    for cat, (bb_mult, cheat_draws) in sorted(HIGH_HAND_BONUSES.items()):
        name = HAND_NAMES[cat]
        is_illegal = cat >= 9
        col = MAGENTA if is_illegal else CYAN
        raw_label = f"{name}{' [ILLEGAL]' if is_illegal else ''}"
        chips_txt = f"{bb_mult * bb:,} ({bb_mult} BB)"
        draw_txt = f"  + Draw {cheat_draws} Cheat{'s' if cheat_draws > 1 else ''}" if cheat_draws else ""
        print(f"  {paint(f'{raw_label:<25}', BOLD, col)}: {paint(chips_txt, BOLD, GREEN)}{paint(draw_txt, MAGENTA)}")
    rec_chips = HIGH_HAND_RECORD_BONUS_BB * bb
    print(
        f"\n  {paint('NEW RUN RECORD JACKPOT:', BOLD, YELLOW)} "
        f"+{paint(f'{rec_chips:,} ({HIGH_HAND_RECORD_BONUS_BB} BB)', BOLD, GREEN)} "
        f"each time you beat your best qualifying hand!"
    )
    if state.best_hand_name:
        print(
            f"  Current Record: {paint(state.best_hand_name, BOLD, YELLOW)} "
            f"({format_cards(state.best_hand_cards)})  |  "
            f"Total Earned: {paint(f'{state.high_hand_bonus_chips:,} chips', GREEN)}"
        )
    else:
        print(f"  Current Record: {paint('None yet — your first Full House+ claims the jackpot!', DIM)}")
    print(bar)


def award_high_hand_bonus(
    state: RunState,
    player_hole: list[Card],
    active_board: list[Card],
    bb: int,
    context_label: str = "",
) -> int:
    """Pay High Hand Bonus (+ Record Jackpot & Illegal hand Cheat draws). Returns chips won."""
    if len(player_hole) + len(active_board) < 5:
        return 0

    score, best_five = evaluate_best_detail(player_hole + active_board)
    cat = score[0]
    if cat not in HIGH_HAND_BONUSES:
        return 0

    bb_mult, cheat_draws = HIGH_HAND_BONUSES[cat]
    hand_name = HAND_NAMES[cat]
    bonus_chips = bb_mult * bb
    is_new_record = (state.best_hand_score is None) or (score > state.best_hand_score)
    record_chips = HIGH_HAND_RECORD_BONUS_BB * bb if is_new_record else 0
    total_chips = bonus_chips + record_chips

    state.high_hands_hit += 1
    state.high_hand_bonus_chips += total_chips

    badge_col = MAGENTA if cat >= 9 else YELLOW
    ctx = f" ({context_label})" if context_label else ""
    print(
        paint(
            f"\n  $$$ HIGH HAND BONUS{ctx}: {hand_name.upper()} — "
            f"+{fmt_chips(bonus_chips, bb)} from the house! $$$",
            BOLD, badge_col,
        )
    )
    if is_new_record:
        state.best_hand_score = score
        state.best_hand_name = hand_name
        state.best_hand_cards = [Card(c.rank, c.suit, c.painted, c.forged) for c in best_five]
        print(
            paint(
                f"  $$$ NEW RUN HIGH HAND RECORD! +{fmt_chips(record_chips, bb)} Record Jackpot! "
                f"({format_cards(state.best_hand_cards)}) $$$",
                BOLD, GREEN,
            )
        )

    if cheat_draws > 0:
        drawn = state.draw_cheats(cheat_draws)
        if drawn:
            print(
                f"  {paint('$$$ ILLEGAL HAND DRAW:', BOLD, MAGENTA)} "
                + ", ".join(color_cheat_name(c) for c in drawn)
            )

    return total_chips


def view_cheat_deck(state: RunState) -> None:
    counts = Counter(state.cheat_deck)
    print(f"\n  {paint(f'YOUR CHEAT DECK ({len(state.cheat_deck)} cards):', BOLD, MAGENTA)}")
    for name in sorted(counts, key=lambda n: (CHEAT_META[n][0], n)):
        cat, col, _, desc = CHEAT_META[name]
        print(f"    {paint(f'{counts[name]}x', BOLD, WHITE)} {paint(name, BOLD, col)} {paint(f'[{cat}]', col)} — {desc}")


def view_master_deck(state: RunState) -> None:
    deck = state.master_deck
    suit_counts = Counter(c.suit for c in deck)
    painted_n = sum(1 for c in deck if c.painted)
    forged_n = sum(1 for c in deck if c.forged)
    suit_txt = "  ".join(
        paint(f"{suit_counts[s]}{s}", BOLD, RED if s in ("♥", "♦") else WHITE)
        for s in SUITS
    )
    print(f"\n  {paint(f'MASTER DECK ({len(deck)} cards):', BOLD, CYAN)}  {suit_txt}")
    print(
        f"    Mutations: {paint(f'{painted_n} Painted (*)', MAGENTA)}  |  "
        f"{paint(f'{forged_n} Forged/Cloned (+)', CYAN)}"
    )

    exact_counts = Counter((c.rank, c.suit) for c in deck)
    dupes = sorted(
        [(r, s, cnt) for (r, s), cnt in exact_counts.items() if cnt >= 2],
        key=lambda x: (-x[2], -x[0], x[1]),
    )
    if dupes:
        dupe_strs = []
        for r, s, cnt in dupes:
            col = RED if s in ("♥", "♦") else WHITE
            dupe_strs.append(f"{paint(f'{cnt}x', BOLD, CYAN)}{paint(f'{RANK_STR[r]}{s}', BOLD, col)}")
        print(f"    {paint('Duplicates:', BOLD, YELLOW)} " + "  ".join(dupe_strs))
    else:
        print(f"    {paint('Duplicates:', DIM)} None yet — clone, mirror, paint, or twin cards to stack Flush Houses!")

    for s in SUITS:
        s_cards = sorted([c for c in deck if c.suit == s], key=lambda c: -c.rank)
        s_col = RED if s in ("♥", "♦") else WHITE
        line = " ".join(c.colored() for c in s_cards) if s_cards else paint("(empty)", DIM)
        print(f"    {paint(f'{s} ({len(s_cards):>2}):', BOLD, s_col)} {line}")


def run_cheat_draft(state: RunState, battle_num: int) -> None:
    """Free post-battle 3-card Cheat Draft (guarantees at least 1 Deck-Mutation card)."""
    mut_pick = random.choice(list(DECK_MUTATION_CHEATS))
    other_pool = [k for k in CHEAT_META if k != mut_pick]
    choices = [mut_pick] + random.sample(other_pool, 2)
    random.shuffle(choices)

    bar = paint("=" * 76, MAGENTA)
    print("\n" + bar)
    print(" " + paint(f"BATTLE {battle_num} CLEARED — FREE CHEAT CARD DRAFT", BOLD, MAGENTA))
    print(bar)

    while True:
        for i, name in enumerate(choices, 1):
            cat, col, _, desc = CHEAT_META[name]
            tag = paint(" [DECK MUT]", BOLD, CYAN) if name in DECK_MUTATION_CHEATS else ""
            print(f"  {paint(f'[{i}]', BOLD, col)} {paint(name, BOLD, col)} {paint(f'[{cat}]', col)}{tag} — {desc}")
        print(
            f"  {paint('[0]', DIM)} Skip (keep deck lean at {len(state.cheat_deck)} cards)   |   "
            f"{paint('[d]', CYAN)} Cheat Deck   |   {paint('[m]', CYAN)} Master Deck"
        )
        pick = ask_choice("Draft a Cheat Card: ", ["0", "1", "2", "3", "d", "m"])
        if pick == "d":
            view_cheat_deck(state)
            print()
            continue
        if pick == "m":
            view_master_deck(state)
            print()
            continue
        if pick == "0":
            print(paint("  Skipped draft.", DIM))
            return
        chosen = choices[int(pick) - 1]
        state.cheat_deck.append(chosen)
        print(f"  {paint('Added to Cheat Deck:', GREEN)} {color_cheat_name(chosen)} (Deck size: {len(state.cheat_deck)})")
        return


def run_chip_shop(state: RunState, next_enemy: EnemyProfile) -> None:
    """Between-battle Chip Shop (stocks 1 common, 1 rare, 1 guaranteed Deck-Mutation card)."""
    next_sb, next_bb = next_enemy.blinds
    min_reserve = SHOP_MIN_RESERVE_BB * next_bb

    mut_pick = random.choice(list(DECK_MUTATION_CHEATS))
    common_pool = [k for k, v in CHEAT_META.items() if v[2] == 2 and k != mut_pick]
    common_pick = random.choice(common_pool)
    rare_pool = [k for k, v in CHEAT_META.items() if v[2] == 3 and k not in (mut_pick, common_pick)]
    rare_pick = random.choice(rare_pool)

    unowned_charms = [c for c in CHARM_DESCRIPTIONS if c not in state.charms]
    shop_charm = random.choice(unowned_charms) if unowned_charms else None

    items = [
        {"kind": "cheat", "name": mut_pick,    "price": CHEAT_META[mut_pick][2] * next_bb,    "sold": False, "mut": True},
        {"kind": "cheat", "name": common_pick, "price": CHEAT_META[common_pick][2] * next_bb, "sold": False, "mut": common_pick in DECK_MUTATION_CHEATS},
        {"kind": "cheat", "name": rare_pick,   "price": CHEAT_META[rare_pick][2] * next_bb,   "sold": False, "mut": rare_pick in DECK_MUTATION_CHEATS},
    ]
    if shop_charm:
        items.append({"kind": "charm", "name": shop_charm, "price": 4 * next_bb, "sold": False})
    items.append({"kind": "trim", "name": "Trim Cheat Deck (Remove 1 Card)", "price": 2 * next_bb, "sold": False})

    bar = paint("=" * 76, YELLOW)
    while True:
        print("\n" + bar)
        print(" " + paint("BACKROOM CHIP SHOP", BOLD, YELLOW) + paint(f"  (Next: {next_enemy.name} @ {next_sb}/{next_bb}, Ante {next_enemy.ante})", CYAN))
        print(
            f" Your Stack: {paint(fmt_chips(state.player_stack, next_bb), BOLD, GREEN)}   |   "
            f"Spendable (keeps {SHOP_MIN_RESERVE_BB} BB floor): "
            f"{paint(fmt_chips(max(0, state.player_stack - min_reserve), next_bb), BOLD, YELLOW)}"
        )
        charms_txt = ", ".join(paint(c, YELLOW) for c in sorted(state.charms)) if state.charms else paint("None", DIM)
        print(f" Charms: {charms_txt}   |   Cheat Deck: {len(state.cheat_deck)}   |   Master Deck: {len(state.master_deck)}")
        print(bar)

        valid = ["0", "d", "m"]
        for i, item in enumerate(items, 1):
            price = item["price"]
            price_txt = f"{price:,} ({price / next_bb:.0f} BB)"
            affordable = (state.player_stack - price) >= min_reserve

            if item["sold"]:
                print(f"  {paint(f'[{i}]', DIM)} {paint('SOLD OUT', DIM)} — {paint(item['name'], DIM)}")
                continue

            if item["kind"] == "trim" and len(state.cheat_deck) <= MIN_CHEAT_DECK_SIZE:
                print(f"  {paint(f'[{i}]', DIM)} {item['name']} — {paint(f'Min deck size ({MIN_CHEAT_DECK_SIZE}) reached', DIM)}")
                continue

            valid.append(str(i))
            cost_col = YELLOW if affordable else RED
            if item["kind"] == "cheat":
                cat, col, _, desc = CHEAT_META[item["name"]]
                mut_tag = paint(" [DECK MUT]", BOLD, CYAN) if item.get("mut") else ""
                print(f"  {paint(f'[{i}]', BOLD, col)} {paint(item['name'], BOLD, col)} {paint(f'[{cat}]', col)}{mut_tag} — {paint(price_txt, BOLD, cost_col)}")
                print(f"      {DIM}{desc}{RESET}")
            elif item["kind"] == "charm":
                print(f"  {paint(f'[{i}]', BOLD, YELLOW)} {paint('LUCKY CHARM: ' + item['name'], BOLD, YELLOW)} — {paint(price_txt, BOLD, cost_col)}")
                print(f"      {DIM}{CHARM_DESCRIPTIONS[item['name']]}{RESET}")
            elif item["kind"] == "trim":
                print(f"  {paint(f'[{i}]', BOLD, RED)} {paint(item['name'], BOLD, WHITE)} — {paint(price_txt, BOLD, cost_col)}")
                print(f"      {DIM}Permanently remove 1 card from your Cheat Deck.{RESET}")

        print(
            f"\n  {paint('[d]', CYAN)} Cheat Deck   |   "
            f"{paint('[m]', CYAN)} Master Deck   |   "
            f"{paint('[0]', BOLD, GREEN)} Leave Shop & Enter Next Battle"
        )
        pick = ask_choice("Shop action: ", valid)

        if pick == "0":
            return
        if pick == "d":
            view_cheat_deck(state)
            continue
        if pick == "m":
            view_master_deck(state)
            continue

        item = items[int(pick) - 1]
        if (state.player_stack - item["price"]) < min_reserve:
            print(paint(f"  Not enough spendable chips! You must keep at least {fmt_chips(min_reserve, next_bb)}.", RED))
            continue

        if item["kind"] == "cheat":
            state.player_stack -= item["price"]
            state.chips_spent_shop += item["price"]
            state.cheat_deck.append(item["name"])
            item["sold"] = True
            print(f"  {paint('Purchased:', GREEN)} {color_cheat_name(item['name'])} for {item['price']:,} chips!")

        elif item["kind"] == "charm":
            state.player_stack -= item["price"]
            state.chips_spent_shop += item["price"]
            state.charms.add(item["name"])
            item["sold"] = True
            print(f"  {paint('Equipped Lucky Charm:', GREEN)} {paint(item['name'], BOLD, YELLOW)} for {item['price']:,} chips!")

        elif item["kind"] == "trim":
            unique_cards = sorted(set(state.cheat_deck), key=lambda n: (CHEAT_META[n][0], n))
            counts = Counter(state.cheat_deck)
            print("\n  " + paint("Remove which Cheat Card from your deck?", BOLD, RED))
            for idx, cname in enumerate(unique_cards, 1):
                print(f"    [{idx}] {color_cheat_name(cname)} (currently {counts[cname]}x)")
            print("    [0] Cancel")
            rem_valid = [str(x) for x in range(len(unique_cards) + 1)]
            rem_pick = int(ask_choice("  Cut card #: ", rem_valid))
            if rem_pick == 0:
                continue
            target = unique_cards[rem_pick - 1]
            state.cheat_deck.remove(target)
            state.player_stack -= item["price"]
            state.chips_spent_shop += item["price"]
            item["sold"] = True
            print(f"  {paint('Removed:', RED)} 1x {color_cheat_name(target)} for {item['price']:,} chips (Deck size: {len(state.cheat_deck)}).")


def decide_ai_action(
    enemy: EnemyProfile,
    street: str,
    opp_hole: list[Card],
    board: list[Card],
    pot: int,
    to_call: int,
    ai_stack: int,
    facing_shove: bool,
    facing_pot_bet: bool,
    street_raises: int,
    preflop_aggressor: int | None,
    tier_mod: int,
    intimidated: bool,
    heavy_splash_active: bool,
    can_shove: bool,
) -> tuple[str, str | None]:
    """Return (action, optional_flavor_note)."""
    note: str | None = None

    # Boss Perk: Norman is immune to Heavy Splash on Turn & River
    splash_ignored = (
        enemy.name == "Nit"
        and street in ("turn", "river")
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

        if enemy.name == "Calling Station":
            if to_call <= 0:
                return ("bet_pot" if tier in (2, 4) else "check"), note
            if eff_shove:
                if tier >= 3 or (pot_odds <= 0.25 and tier >= 1) or pot_odds <= 0.16:
                    return "call", note
                return "fold", note
            if street_raises == 0:
                if tier in (2, 4):
                    return "bet_pot", note
                if tier >= 1 or pot_odds <= 0.25:
                    return "call", note
                return "fold", note
            if tier >= 4 and can_shove:
                return "shove", note
            if tier >= 1 or pot_odds <= 0.25:
                return "call", note
            return "fold", note

        if to_call <= 0:
            return ("bet_pot" if tier >= 2 else "check"), note
        if eff_shove:
            if tier >= 3 or (pot_odds <= 0.25 and tier >= 1) or pot_odds <= 0.16:
                return "call", note
            return "fold", note
        if street_raises == 0:
            if tier >= 2:
                return "bet_pot", note
            if tier >= 1 or pot_odds <= 0.25:
                return "call", note
            return "fold", note
        if tier >= 4 and can_shove:
            return "shove", note
        if tier >= 1 or pot_odds <= 0.25:
            return "call", note
        return "fold", note

    # Postflop (Flop, Turn, River)
    feat = analyze_postflop(opp_hole, board)
    tier = max(0, feat.tier + tier_mod)
    rules = enemy.postflop_rules[street]
    is_pfa = (preflop_aggressor == 1)

    # Boss Perk: Norman slow-play traps Trips+ on the Flop when checked to
    if enemy.name == "Nit" and street == "flop" and to_call <= 0 and tier >= 5:
        return "check", note

    # Pot-odds call floor: don't fold pairs/draws when getting 3:1 or better
    priced_in_call = (
        eff_to_call > 0
        and pot_odds <= 0.25
        and (tier >= 1 or (street in ("flop", "turn") and feat.any_draw))
    )

    can_draw_call_pot = False
    can_draw_call_shove = False
    can_draw_or_bluff_bet = False
    can_draw_or_bluff_shove_vs_bet = False
    can_draw_shove_open = False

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
            return "shove", note
        if tier >= rules["bet_pot"] or can_draw_or_bluff_bet:
            return "bet_pot", note
        return "check", note

    if eff_shove:
        if tier >= rules["call_shove"] or can_draw_call_shove or priced_in_call:
            return "call", note
        return "fold", note

    if (tier >= rules["shove"] or can_draw_or_bluff_shove_vs_bet) and can_shove:
        return "shove", note
    if tier >= rules["call_pot"] or can_draw_call_pot or priced_in_call:
        return "call", note
    return "fold", note


def play_cheat_menu(
    state: RunState,
    street: str,
    player_hole: list[Card],
    opp_hole: list[Card],
    board: list[Card],
    live_deck: list[Card],
    revealed_opp: set[int],
    pot: int,
    bb: int,
    street_flags: dict,
) -> int:
    """Allow player to play Cheat Cards up to street limit. Returns updated pot."""
    if street_flags["cheats_used"] >= street_flags["cheat_limit"]:
        print(paint(f"  Limit reached: max {street_flags['cheat_limit']} Cheat Card(s) this street!", YELLOW))
        return pot
    if not state.cheat_hand:
        print(paint("  You have no Cheat Cards in hand.", DIM))
        return pot

    cap = state.max_cheat_hand()
    rem_plays = street_flags["cheat_limit"] - street_flags["cheats_used"]
    print("\n  " + paint(f"Cheat Hand ({len(state.cheat_hand)}/{cap}) — {rem_plays} play(s) left this street:", BOLD, MAGENTA))
    for i, name in enumerate(state.cheat_hand, 1):
        cat, col, _, desc = CHEAT_META[name]
        print(f"    {paint(f'[{i}]', BOLD, col)} {paint(name, BOLD, col)} {paint(f'[{cat}]', col)} — {desc}")
    print(f"    {paint('[0]', DIM)} Cancel")

    valid = [str(i) for i in range(len(state.cheat_hand) + 1)]
    pick = int(ask_choice("  Play which cheat? ", valid))
    if pick == 0:
        return pot

    card_name = state.cheat_hand[pick - 1]
    consumed = True
    free_action = False

    if card_name == "Marked Card":
        hidden = [i for i in (0, 1) if i not in revealed_opp]
        if not hidden:
            print(paint("  Both of the opponent's hole cards are already revealed!", YELLOW))
            consumed = False
        else:
            idx = hidden[0]
            revealed_opp.add(idx)
            print(f"  {paint('>> MARKED CARD:', BOLD, CYAN)} Opponent holds {opp_hole[idx].colored()}!")

    elif card_name == "Second Sight":
        if len(revealed_opp) == 2:
            print(paint("  Both of the opponent's hole cards are already revealed!", YELLOW))
            consumed = False
        else:
            revealed_opp.update({0, 1})
            print(f"  {paint('>> SECOND SIGHT:', BOLD, CYAN)} Opponent holds {format_cards(opp_hole)}!")

    elif card_name == "Peek the Runout":
        if not live_deck:
            print(paint("  No cards left in deck!", RED))
            consumed = False
        else:
            peek_n = min(3, len(live_deck))
            print(f"  {paint(f'>> PEEK THE RUNOUT (next {peek_n}):', BOLD, CYAN)} {format_cards(live_deck[:peek_n])}")

    elif card_name == "Up the Sleeve":
        if not live_deck:
            print(paint("  No cards left in deck!", RED))
            consumed = False
        else:
            print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
            slot = int(ask_choice("  Discard which card? ", ["1", "2"])) - 1
            old = player_hole[slot]
            new_card = live_deck.pop(0)
            player_hole[slot] = new_card
            print(
                f"  {paint('>> UP THE SLEEVE:', BOLD, MAGENTA)} Swapped {old.colored()} -> {new_card.colored()}! "
                f"{describe_hand_rank(player_hole, board)}"
            )

    elif card_name == "Cold Deck":
        if not live_deck:
            print(paint("  No cards left in deck!", RED))
            consumed = False
        else:
            peek_n = min(3, len(live_deck))
            top_cards = live_deck[:peek_n]
            print("  Top of deck: " + "   ".join(f"[{i}] {c.colored()}" for i, c in enumerate(top_cards, 1)))
            print(f"  Your hand  : [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
            slot = int(ask_choice("  Discard which hole card? ", ["1", "2"])) - 1
            d_pick = int(ask_choice("  Take which deck card? ", [str(i) for i in range(1, peek_n + 1)])) - 1
            old = player_hole[slot]
            new_card = live_deck.pop(d_pick)
            player_hole[slot] = new_card
            print(
                f"  {paint('>> COLD DECK:', BOLD, MAGENTA)} Swapped {old.colored()} -> {new_card.colored()}! "
                f"{describe_hand_rank(player_hole, board)}"
            )

    elif card_name == "The Switch":
        player_hole[0], opp_hole[0] = opp_hole[0], player_hole[0]
        player_hole[1], opp_hole[1] = opp_hole[1], player_hole[1]
        revealed_opp.update({0, 1})
        print(
            f"  {paint('>> THE SWITCH!', BOLD, MAGENTA)} "
            f"Your new hand: {format_cards(player_hole)} {describe_hand_rank(player_hole, board)} "
            f"(Opponent now has: {format_cards(opp_hole)})"
        )

    elif card_name == "Paintbrush":
        print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
        slot = int(ask_choice("  Paint which card? ", ["1", "2"])) - 1
        target_suit = ask_suit()
        old_colored = player_hole[slot].colored()
        player_hole[slot].suit = target_suit
        player_hole[slot].painted = True
        state.painted_count += 1
        print(
            f"  {paint('>> PAINTBRUSH:', BOLD, MAGENTA)} "
            f"{old_colored} permanently became {player_hole[slot].colored()}! "
            f"{describe_hand_rank(player_hole, board)}"
        )

    elif card_name == "Paint Bucket":
        print(f"  Your hand: {format_cards(player_hole)}")
        target_suit = ask_suit()
        old_disp = format_cards(player_hole)
        for c in player_hole:
            c.suit = target_suit
            c.painted = True
            state.painted_count += 1
        print(
            f"  {paint('>> PAINT BUCKET:', BOLD, MAGENTA)} "
            f"{old_disp} permanently became {format_cards(player_hole)}! "
            f"{describe_hand_rank(player_hole, board)}"
        )

    elif card_name == "Board Brush":
        if board:
            target_suit = ask_suit()
            picks_remaining = min(2, len(board))
            available_indices = list(range(len(board)))
            changes = []
            for pick_num in range(picks_remaining):
                if pick_num == 1:
                    print("  Pick a 2nd board card (or [0] to stop):")
                opts_str = "   ".join(f"[{idx + 1}] {board[idx].colored()}" for idx in available_indices)
                print(f"  Board cards: {opts_str}")
                valid_b = [str(idx + 1) for idx in available_indices]
                if pick_num == 1:
                    valid_b.append("0")
                b_ans = int(ask_choice("  Paint which board card? ", valid_b))
                if b_ans == 0:
                    break
                b_idx = b_ans - 1
                old_c = board[b_idx].colored()
                board[b_idx].suit = target_suit
                board[b_idx].painted = True
                state.painted_count += 1
                changes.append(f"{old_c} -> {board[b_idx].colored()}")
                available_indices.remove(b_idx)
            print(
                f"  {paint('>> BOARD BRUSH:', BOLD, MAGENTA)} "
                f"Permanently painted {', '.join(changes)}! "
                f"{describe_hand_rank(player_hole, board)}"
            )
        else:
            if not live_deck:
                print(paint("  No cards left in deck!", RED))
                consumed = False
            else:
                target_suit = ask_suit()
                n = min(2, len(live_deck))
                changes = []
                for c in live_deck[:n]:
                    old_c = c.colored()
                    c.suit = target_suit
                    c.painted = True
                    state.painted_count += 1
                    changes.append(f"{old_c} -> {c.colored()}")
                print(
                    f"  {paint('>> BOARD BRUSH (Top of Deck):', BOLD, MAGENTA)} "
                    f"Permanently painted {', '.join(changes)}!"
                )

    elif card_name == "Carbon Copy":
        print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
        slot = int(ask_choice("  Clone which card 2x into your Master Deck? ", ["1", "2"])) - 1
        src = player_hole[slot]
        clone_top = Card(src.rank, src.suit, painted=src.painted, forged=True)
        clone_deep = Card(src.rank, src.suit, painted=src.painted, forged=True)
        state.master_deck.extend([clone_top, clone_deep])
        live_deck.insert(random.randint(0, min(3, len(live_deck))), clone_top)
        live_deck.insert(random.randint(0, len(live_deck)), clone_deep)
        state.forged_count += 2
        total_like = sum(1 for c in state.master_deck if c.rank == src.rank and c.suit == src.suit)
        print(
            f"  {paint('>> CARBON COPY:', BOLD, CYAN)} Added 2 permanent copies of {src.colored()} "
            f"(1 slipped near top of deck)! You now own {paint(f'{total_like}x {RANK_STR[src.rank]}{src.suit}', BOLD, YELLOW)}."
        )

    elif card_name == "Mirror Match":
        print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
        keep_slot = int(ask_choice("  Keep which card (overwrites the other)? ", ["1", "2"])) - 1
        src = player_hole[keep_slot]
        dst = player_hole[1 - keep_slot]
        old_c = dst.colored()
        dst.rank = src.rank
        dst.suit = src.suit
        dst.painted = src.painted
        dst.forged = True
        state.forged_count += 1
        print(
            f"  {paint('>> MIRROR MATCH:', BOLD, CYAN)} {old_c} permanently became {dst.colored()}! "
            f"Your hand: {format_cards(player_hole)} {describe_hand_rank(player_hole, board)}"
        )

    elif card_name == "Rank Forger":
        print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
        slot = int(ask_choice("  Forge the rank of which card? ", ["1", "2"])) - 1
        new_rank = ask_rank()
        old_c = player_hole[slot].colored()
        player_hole[slot].rank = new_rank
        player_hole[slot].forged = True
        state.forged_count += 1
        print(
            f"  {paint('>> RANK FORGER:', BOLD, CYAN)} {old_c} permanently became {player_hole[slot].colored()}! "
            f"{describe_hand_rank(player_hole, board)}"
        )

    elif card_name == "Shredder":
        can_burn = len(state.master_deck) - MIN_MASTER_DECK_SIZE
        if can_burn <= 0:
            print(paint(f"  Master Deck is already at minimum size ({MIN_MASTER_DECK_SIZE} cards)!", YELLOW))
            consumed = False
        elif not live_deck:
            print(paint("  No cards left in live deck to draw a replacement!", RED))
            consumed = False
        else:
            print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
            slot = int(ask_choice("  Shred which card permanently? ", ["1", "2"])) - 1
            old = player_hole[slot]
            old_id = id(old)
            new_card = live_deck.pop(0)
            player_hole[slot] = new_card
            state.master_deck[:] = [c for c in state.master_deck if id(c) != old_id]

            unmod_indices = [i for i, c in enumerate(live_deck) if not c.painted and not c.forged]
            random.shuffle(unmod_indices)
            burn_n = min(2, can_burn - 1, len(unmod_indices))
            to_burn_ids = {id(live_deck[i]) for i in unmod_indices[:burn_n]}
            burned = [c for c in live_deck if id(c) in to_burn_ids]
            live_deck[:] = [c for c in live_deck if id(c) not in to_burn_ids]
            state.master_deck[:] = [c for c in state.master_deck if id(c) not in to_burn_ids]
            state.shredded_count += 1 + len(burned)

            extra_txt = f" + burned {format_cards(burned)}" if burned else ""
            print(
                f"  {paint('>> SHREDDER:', BOLD, RED)} Destroyed {old.colored()}{extra_txt} "
                f"(drew {new_card.colored()})! Master Deck: {len(state.master_deck)} cards. "
                f"{describe_hand_rank(player_hole, board)}"
            )

    elif card_name == "Twin the Board":
        print(f"  Your hand: [1] {player_hole[0].colored()}   [2] {player_hole[1].colored()}")
        h_slot = int(ask_choice("  Copy which hole card? ", ["1", "2"])) - 1
        src = player_hole[h_slot]
        if board:
            opts_str = "   ".join(f"[{idx + 1}] {c.colored()}" for idx, c in enumerate(board))
            print(f"  Board: {opts_str}")
            b_slot = int(ask_choice("  Overwrite which board card? ", [str(i + 1) for i in range(len(board))])) - 1
            dst = board[b_slot]
            old_c = dst.colored()
            dst.rank = src.rank
            dst.suit = src.suit
            dst.painted = src.painted
            dst.forged = True
            state.forged_count += 1
            print(
                f"  {paint('>> TWIN THE BOARD:', BOLD, CYAN)} {old_c} permanently became {dst.colored()}! "
                f"Board: {format_cards(board)}  {describe_hand_rank(player_hole, board)}"
            )
        else:
            if not live_deck:
                print(paint("  No cards left in deck!", RED))
                consumed = False
            else:
                dst = live_deck[0]
                old_c = dst.colored()
                dst.rank = src.rank
                dst.suit = src.suit
                dst.painted = src.painted
                dst.forged = True
                state.forged_count += 1
                print(
                    f"  {paint('>> TWIN THE BOARD (Top of Deck):', BOLD, CYAN)} "
                    f"Top card {old_c} permanently became {dst.colored()}!"
                )

    elif card_name == "Heavy Splash":
        street_flags["heavy_splash"] = True
        print(paint("  >> HEAVY SPLASH active: Your next 100% Pot bet this street reads as a Shove!", BOLD, YELLOW))

    elif card_name == "Hollywood":
        street_flags["tier_mod"] += 1
        print(paint(f"  >> HOLLYWOOD active: Opponent hand evaluation modifier is now {street_flags['tier_mod']:+d} tier(s)!", BOLD, YELLOW))

    elif card_name == "Intimidate":
        street_flags["tier_mod"] -= 1
        street_flags["intimidated"] = True
        print(paint(f"  >> INTIMIDATE active: Opponent hand evaluation is now {street_flags['tier_mod']:+d} tier(s) & Ace-High calls suppressed!", BOLD, YELLOW))

    elif card_name == "House Money":
        bonus = 2 * bb
        pot += bonus
        print(
            f"  {paint('>> HOUSE MONEY:', BOLD, YELLOW)} "
            f"+{paint(f'{bonus:,} (2.0 BB)', BOLD, GREEN)} added from the bank! "
            f"Pot is now {paint(fmt_chips(pot, bb), BOLD, YELLOW)}."
        )

    elif card_name == "Double Dip":
        state.cheat_hand.pop(pick - 1)
        state.cheat_discard.append(card_name)
        state.cheats_played += 1
        drawn = state.draw_cheats(2)
        if drawn:
            print(f"  {paint('>> DOUBLE DIP:', BOLD, YELLOW)} Drew {', '.join(color_cheat_name(c) for c in drawn)} (free street play)!")
        else:
            print(paint("  >> DOUBLE DIP: Hand full or deck empty!", DIM))
        return pot

    if consumed:
        state.cheat_hand.pop(pick - 1)
        state.cheat_discard.append(card_name)
        state.cheats_played += 1
        if not free_action:
            street_flags["cheats_used"] += 1

    return pot


def print_table(
    enemy: EnemyProfile,
    state: RunState,
    opp_stack: int,
    sb: int,
    bb: int,
    ante: int,
    pot: int,
    street: str,
    board: list[Card],
    player_hole: list[Card],
    opp_hole: list[Card],
    revealed_opp: set[int],
    sb_idx: int,
    street_flags: dict,
) -> None:
    opp_disp = " ".join(opp_hole[i].colored() if i in revealed_opp else paint("??", DIM) for i in (0, 1))
    pos_you = paint(" (SB)", CYAN) if sb_idx == 0 else paint(" (BB)", DIM)
    pos_opp = paint(" (SB)", CYAN) if sb_idx == 1 else paint(" (BB)", DIM)

    opp_stack_txt = paint(f"{fmt_chips(opp_stack, bb):<18}", RED if opp_stack < 5 * bb else YELLOW)
    you_stack_txt = paint(f"{fmt_chips(state.player_stack, bb):<18}", RED if state.player_stack < 5 * bb else GREEN)
    ante_txt = f" (Ante {ante})" if ante > 0 else ""
    rank_txt = describe_hand_rank(player_hole, board)

    suit_counts = Counter(c.suit for c in state.master_deck)
    deck_suits = " ".join(
        paint(f"{suit_counts[s]}{s}", RED if s in ("♥", "♦") else WHITE)
        for s in SUITS
    )
    mut_parts = []
    p_n = sum(1 for c in state.master_deck if c.painted)
    f_n = sum(1 for c in state.master_deck if c.forged)
    if p_n:
        mut_parts.append(paint(f"{p_n}*", MAGENTA))
    if f_n:
        mut_parts.append(paint(f"{f_n}+", CYAN))
    mut_txt = f" [{','.join(mut_parts)}]" if mut_parts else ""

    if state.best_hand_name:
        rec_col = MAGENTA if (state.best_hand_score and state.best_hand_score[0] >= 9) else YELLOW
        hh_line = f"{paint(state.best_hand_name, BOLD, rec_col)} ({format_cards(state.best_hand_cards)})"
    else:
        hh_line = paint("None yet — Full House+ pays 2–20 BB (+2 BB record) [h]", DIM)

    sep = paint("-" * 76, DIM)
    print("\n" + sep)
    print(
        f" STREET: {paint(f'{street.upper():<8}', BOLD, CYAN)} | "
        f"BLINDS: {paint(f'{sb}/{bb}{ante_txt}', WHITE)} | "
        f"POT: {paint(fmt_chips(pot, bb), BOLD, YELLOW)}"
    )
    print(f" {paint(f'{enemy.name:<15}', BOLD, RED)}{pos_opp}: {opp_stack_txt} Hand: {opp_disp}")
    print(f" {paint('BOARD          ', BOLD, WHITE)}     : {format_cards(board)}")
    print(f" {paint('YOU            ', BOLD, GREEN)}{pos_you}: {you_stack_txt} Hand: {format_cards(player_hole)} {rank_txt}")

    charms_str = ", ".join(paint(c, YELLOW) for c in sorted(state.charms)) if state.charms else paint("None", DIM)
    print(f" {paint('CHARMS         ', DIM)}     : {charms_str}")
    print(f" {paint(f'DECK ({len(state.master_deck):>2})      ', DIM)}     : {deck_suits}{mut_txt}")
    print(f" {paint('BEST HIGH HAND ', DIM)}     : {hh_line}")

    cap = state.max_cheat_hand()
    cheats_str = ", ".join(color_cheat_name(c) for c in state.cheat_hand) if state.cheat_hand else paint("None", DIM)
    used_tag = paint(" [street limit used]", DIM) if street_flags["cheats_used"] >= street_flags["cheat_limit"] else ""
    print(f" {paint(f'CHEATS ({len(state.cheat_hand)}/{cap})   ', DIM)}     : {cheats_str}{used_tag}")

    effects = []
    if street_flags["heavy_splash"]:
        effects.append(paint("Heavy Splash", BOLD, YELLOW))
    if street_flags["tier_mod"] != 0:
        label = "Hollywood" if street_flags["tier_mod"] > 0 else "Intimidate"
        effects.append(paint(f"{label} ({street_flags['tier_mod']:+d})", BOLD, YELLOW))
    if effects:
        print(f" {paint('ACTIVE EFFECTS ', BOLD, MAGENTA)}     : {', '.join(effects)}")
    print(sep)


def compute_enemy_starting_stack(player_stack: int, enemy: EnemyProfile) -> int:
    """Ensure the player starts with a larger stack to survive one bad beat."""
    _, bb = enemy.blinds
    cushion = BAD_BEAT_CUSHION_BB * bb
    if player_stack > cushion + bb:
        max_allowed = round_chip(player_stack - cushion, 25)
    else:
        max_allowed = max(25, round_chip(player_stack * 0.75, 25))
    opp_stack = min(enemy.starting_stack, max_allowed)
    if opp_stack >= player_stack:
        opp_stack = max(25, player_stack - 25)
    return opp_stack


def run_battle(state: RunState, enemy: EnemyProfile) -> bool:
    """Play heads-up hands until player or enemy busts. Returns True if player wins."""
    sb, bb = enemy.blinds
    ante = enemy.ante
    opp_stack = compute_enemy_starting_stack(state.player_stack, enemy)
    totem_used = False
    sb_idx = 0  # 0 = Player is SB (acts first), 1 = Enemy is SB (acts first)
    hand_num = 0

    state.reset_cheats_for_battle()
    enemy.print_card()
    print(f"\n{paint(f'Starting {enemy.title}!', BOLD, WHITE)}")
    cushion_chips = state.player_stack - opp_stack
    print(
        f"Your Stack: {paint(fmt_chips(state.player_stack, bb), BOLD, GREEN)} | "
        f"Enemy Stack: {paint(fmt_chips(opp_stack, bb), BOLD, YELLOW)} | "
        f"Bad-Beat Cushion: {paint(f'+{cushion_chips / bb:.1f} BB', CYAN)}"
    )
    print("Opening Cheat Hand: " + ", ".join(color_cheat_name(c) for c in state.cheat_hand))

    while state.player_stack > 0 and opp_stack > 0:
        hand_num += 1
        state.hands_played += 1

        # Escalate blinds every BLIND_ESCALATION_HANDS hands to prevent fold-stalling
        if hand_num > 1 and (hand_num - 1) % BLIND_ESCALATION_HANDS == 0:
            sb = round_chip(sb * 1.5, 25)
            bb = sb * 2
            if ante > 0:
                ante = round_chip(ante * 1.5, 25)
            else:
                ante = round_chip(bb * 0.15, 25)
            print(
                f"\n  {paint('!!! BLINDS ESCALATED !!!', BOLD, RED)} "
                f"Now {paint(f'{sb}/{bb} (Ante {ante})', BOLD, YELLOW)}!"
            )

        ante_banner = f" (Ante {ante})" if ante > 0 else ""
        banner = paint("#" * 76, BLUE)
        print(f"\n{banner}")
        print(paint(f" HAND #{hand_num} ({enemy.name}) | Blinds {sb}/{bb}{ante_banner}", BOLD, WHITE))
        print(banner)

        live_deck = state.master_deck.copy()
        random.shuffle(live_deck)
        player_hole = [live_deck.pop(0), live_deck.pop(0)]
        opp_hole = [live_deck.pop(0), live_deck.pop(0)]
        board: list[Card] = []
        revealed_opp: set[int] = set()

        stacks = [state.player_stack, opp_stack]
        contrib = [0, 0]
        pot = 0

        if ante > 0:
            eff_ante = min(ante, stacks[0], stacks[1])
            stacks[0] -= eff_ante
            stacks[1] -= eff_ante
            pot += 2 * eff_ante

        bb_idx = 1 - sb_idx
        sb_post = min(stacks[sb_idx], sb)
        bb_post = min(stacks[bb_idx], bb)
        stacks[sb_idx] -= sb_post
        stacks[bb_idx] -= bb_post
        contrib[sb_idx] = sb_post
        contrib[bb_idx] = bb_post
        pot += sb_post + bb_post

        # Refund unmatchable excess blinds immediately, EXCEPT when BB is all-in
        # for strictly more than SB and SB still has chips left to Call or Fold.
        if (stacks[sb_idx] == 0 and contrib[sb_idx] < contrib[bb_idx]) or (
            stacks[bb_idx] == 0 and contrib[bb_idx] <= contrib[sb_idx]
        ):
            pot = refund_uncalled(stacks, contrib, pot, enemy.name)

        sb_owner = paint("YOU", BOLD, GREEN) if sb_idx == 0 else paint(enemy.name, BOLD, RED)
        print(
            f"  Small Blind (first to act): {sb_owner} | "
            f"Your Hand: {format_cards(player_hole)} {describe_hand_rank(player_hole, board)}"
        )
        if stacks[1] == 0:
            print(paint(f"  [ALL-IN BLIND] {enemy.name} is all-in from the blind!", BOLD, YELLOW))
        elif stacks[0] == 0:
            print(paint("  [ALL-IN BLIND] You are all-in from the blind!", BOLD, YELLOW))

        winner: int | None = None
        preflop_aggressor: int | None = None
        all_in_board_snapshot: list[Card] | None = None
        streets = [("preflop", 0), ("flop", 3), ("turn", 1), ("river", 1)]

        for street, deal_n in streets:
            if deal_n > 0:
                if (stacks[0] == 0 or stacks[1] == 0) and all_in_board_snapshot is None and len(board) < 5:
                    all_in_board_snapshot = board.copy()

                new_cards = [live_deck.pop(0) for _ in range(deal_n)]
                board.extend(new_cards)
                contrib = [0, 0]

                if stacks[0] == 0 or stacks[1] == 0:
                    print(
                        f"\n  {paint('[ALL-IN RUNOUT]', BOLD, YELLOW)} "
                        f"{paint(street.upper(), BOLD, CYAN)}: {format_cards(board)}"
                    )
                    continue

                if street == "flop":
                    print(
                        f"\n  {paint('>>> FLOP DEALT:', BOLD, CYAN)} {format_cards(board)}   "
                        f"{paint('Your Hand:', DIM)} {format_cards(player_hole)} {describe_hand_rank(player_hole, board)}"
                    )
                else:
                    print(
                        f"\n  {paint(f'>>> {street.upper()} DEALT:', BOLD, CYAN)} "
                        f"{format_cards(board[:-1])}  {paint('+', DIM)} {new_cards[0].colored()}   "
                        f"{paint('Your Hand:', DIM)} {format_cards(player_hole)} {describe_hand_rank(player_hole, board)}"
                    )
            elif stacks[0] == 0 or stacks[1] == 0:
                # Only skip preflop if contributions already match or SB has no chips left to act.
                if contrib[0] == contrib[1] or stacks[sb_idx] == 0:
                    pot = refund_uncalled(stacks, contrib, pot, enemy.name)
                    continue

            street_flags = {
                "heavy_splash": False,
                "tier_mod": 0,
                "intimidated": False,
                "cheats_used": 0,
                "cheat_limit": MAX_CHEATS_PER_STREET,
            }
            acted = [False, False]
            street_raises = 0
            facing_shove = False
            facing_pot_bet = False
            turn = sb_idx

            while True:
                opp = 1 - turn
                to_call = contrib[opp] - contrib[turn]
                max_add = max(0, min(stacks[turn], stacks[opp] + contrib[opp] - contrib[turn]))
                can_shove = (not facing_shove) and (max_add > max(0, to_call))

                raw_pot_add = pot if to_call <= 0 else pot + 2 * to_call
                pot_add = min(raw_pot_add, max_add)
                pot_is_shove = pot_add >= max_add
                can_pot_bet = (
                    (street_raises == 0)
                    and (not facing_shove)
                    and (not pot_is_shove)
                    and (pot_add > max(0, to_call))
                )

                if turn == 0:
                    state.player_stack = stacks[0]
                    opp_stack = stacks[1]

                    while True:
                        print_table(
                            enemy, state, opp_stack, sb, bb, ante, pot, street, board,
                            player_hole, opp_hole, revealed_opp, sb_idx, street_flags,
                        )
                        opts = []
                        valid_keys = ["p", "m", "h"]
                        if to_call > 0:
                            opts.append(f"{paint('[f]', BOLD, MAGENTA)} Fold (draw Cheat)")
                            valid_keys.append("f")
                            call_amt = max(0, min(stacks[0], to_call))
                            opts.append(f"{paint('[c]', BOLD, GREEN)} Call {call_amt:,}")
                            valid_keys.append("c")
                        else:
                            opts.append(f"{paint('[k]', BOLD, WHITE)} Check")
                            valid_keys.append("k")
                        if can_pot_bet:
                            opts.append(f"{paint('[b]', BOLD, YELLOW)} Bet Pot ({pot_add:,})")
                            valid_keys.append("b")
                        if can_shove:
                            opts.append(f"{paint('[s]', BOLD, RED)} Shove ({max_add:,})")
                            valid_keys.append("s")
                        if state.cheat_hand and street_flags["cheats_used"] < street_flags["cheat_limit"]:
                            opts.append(f"{paint('[x]', BOLD, MAGENTA)} Cheat")
                            valid_keys.append("x")
                        opts.append(f"{paint('[m]', CYAN)} Deck")
                        opts.append(f"{paint('[h]', YELLOW)} High Hands")
                        opts.append(f"{paint('[p]', CYAN)} Profile")

                        print("  Actions: " + " | ".join(opts))
                        cmd = ask_choice("  Your move: ", valid_keys)

                        if cmd == "p":
                            enemy.print_card()
                            continue
                        if cmd == "m":
                            view_master_deck(state)
                            continue
                        if cmd == "h":
                            print_high_hand_table(state, bb)
                            continue
                        if cmd == "x":
                            pot = play_cheat_menu(
                                state, street, player_hole, opp_hole, board,
                                live_deck, revealed_opp, pot, bb, street_flags,
                            )
                            raw_pot_add = pot if to_call <= 0 else pot + 2 * to_call
                            pot_add = min(raw_pot_add, max_add)
                            pot_is_shove = pot_add >= max_add
                            can_pot_bet = (
                                (street_raises == 0)
                                and (not facing_shove)
                                and (not pot_is_shove)
                                and (pot_add > max(0, to_call))
                            )
                            continue
                        break

                    if cmd == "f":
                        print(paint("  You FOLD.", DIM))
                        tag = paint(f"[{enemy.name}]", BOLD, RED)
                        if len(board) >= 3:
                            e_score = evaluate_best(opp_hole + board)
                            e_hand_name = paint(HAND_NAMES[e_score[0]], BOLD, MAGENTA if e_score[0] >= 9 else WHITE)
                            print(f"  {tag} shows: {format_cards(opp_hole)}  -> {e_hand_name}")
                        else:
                            print(f"  {tag} shows: {format_cards(opp_hole)}")
                        state.total_folds += 1
                        state.fold_counter += 1
                        draw_n = 2 if ("Patience Pays" in state.charms and state.fold_counter % 3 == 0) else 1
                        drawn = state.draw_cheats(draw_n)
                        if drawn:
                            print("  Drew Cheat Card(s): " + ", ".join(color_cheat_name(c) for c in drawn))
                        else:
                            print(paint("  No Cheat Card drawn.", DIM))
                        winner = 1
                        break
                    elif cmd == "k":
                        print(paint("  You CHECK.", WHITE))
                        acted[0] = True
                    elif cmd == "c":
                        call_amt = max(0, min(stacks[0], to_call))
                        stacks[0] -= call_amt
                        contrib[0] += call_amt
                        pot += call_amt
                        all_in_tag = paint(" (ALL-IN)", BOLD, RED) if stacks[0] == 0 else ""
                        print(paint(f"  You CALL {call_amt:,}", GREEN) + all_in_tag + ".")
                        pot = refund_uncalled(stacks, contrib, pot, enemy.name)
                        acted[0] = True
                    elif cmd == "b":
                        stacks[0] -= pot_add
                        contrib[0] += pot_add
                        pot += pot_add
                        street_raises += 1
                        if street == "preflop":
                            preflop_aggressor = 0
                        facing_pot_bet = True
                        facing_shove = False
                        acted[0] = True
                        acted[1] = False
                        tag = paint(" (HEAVY SPLASH!)", BOLD, MAGENTA) if street_flags["heavy_splash"] else ""
                        print(paint(f"  You BET POT ({pot_add:,})", BOLD, YELLOW) + tag + ".")
                    elif cmd == "s":
                        stacks[0] -= max_add
                        contrib[0] += max_add
                        pot += max_add
                        street_raises += 1
                        if street == "preflop":
                            preflop_aggressor = 0
                        facing_shove = True
                        facing_pot_bet = False
                        acted[0] = True
                        acted[1] = False
                        print(paint(f"  You SHOVE ALL-IN ({max_add:,})!", BOLD, RED))

                else:
                    ai_move, ai_note = decide_ai_action(
                        enemy=enemy,
                        street=street,
                        opp_hole=opp_hole,
                        board=board,
                        pot=pot,
                        to_call=to_call,
                        ai_stack=stacks[1],
                        facing_shove=facing_shove,
                        facing_pot_bet=facing_pot_bet,
                        street_raises=street_raises,
                        preflop_aggressor=preflop_aggressor,
                        tier_mod=street_flags["tier_mod"],
                        intimidated=street_flags["intimidated"],
                        heavy_splash_active=street_flags["heavy_splash"],
                        can_shove=can_shove,
                    )
                    if ai_note:
                        print(f"  {paint('!! ' + ai_note, BOLD, RED)}")
                    if facing_pot_bet and street_flags["heavy_splash"]:
                        street_flags["heavy_splash"] = False

                    if ai_move == "bet_pot" and not can_pot_bet:
                        ai_move = "shove" if can_shove else ("call" if to_call > 0 else "check")
                    if ai_move == "shove" and not can_shove:
                        ai_move = "call" if to_call > 0 else "check"

                    tag = paint(f"[{enemy.name}]", BOLD, RED)
                    if ai_move == "fold":
                        print(f"  {tag} {paint('FOLDS!', BOLD, GREEN)}")
                        winner = 0
                        break
                    elif ai_move == "check":
                        print(f"  {tag} CHECKS.")
                        acted[1] = True
                    elif ai_move == "call":
                        call_amt = max(0, min(stacks[1], to_call))
                        stacks[1] -= call_amt
                        contrib[1] += call_amt
                        pot += call_amt
                        all_in_tag = paint(" (ALL-IN)", BOLD, RED) if stacks[1] == 0 else ""
                        print(f"  {tag} {paint(f'CALLS {call_amt:,}', YELLOW)}{all_in_tag}.")
                        pot = refund_uncalled(stacks, contrib, pot, enemy.name)
                        acted[1] = True
                    elif ai_move == "bet_pot":
                        stacks[1] -= pot_add
                        contrib[1] += pot_add
                        pot += pot_add
                        street_raises += 1
                        if street == "preflop":
                            preflop_aggressor = 1
                        facing_pot_bet = True
                        facing_shove = False
                        acted[1] = True
                        acted[0] = False
                        print(f"  {tag} {paint(f'BETS POT ({pot_add:,})!', BOLD, YELLOW)}")
                    elif ai_move == "shove":
                        stacks[1] -= max_add
                        contrib[1] += max_add
                        pot += max_add
                        street_raises += 1
                        if street == "preflop":
                            preflop_aggressor = 1
                        facing_shove = True
                        facing_pot_bet = False
                        acted[1] = True
                        acted[0] = False
                        print(f"  {tag} {paint(f'SHOVES ALL-IN ({max_add:,})!', BOLD, RED)}")

                if winner is not None:
                    break
                if (acted[0] and acted[1] and contrib[0] == contrib[1]) or (
                    (stacks[0] == 0 or stacks[1] == 0) and contrib[0] == contrib[1]
                ):
                    break

                turn = 1 - turn

            if winner is not None:
                break

        # Showdown & pot settlement
        pot_awarded = False
        hh_board: list[Card] | None = None
        hh_ctx = ""

        if winner is None:
            p_score = evaluate_best(player_hole + board)
            e_score = evaluate_best(opp_hole + board)
            p_hand_name = paint(HAND_NAMES[p_score[0]], BOLD, MAGENTA if p_score[0] >= 9 else WHITE)
            e_hand_name = paint(HAND_NAMES[e_score[0]], BOLD, MAGENTA if e_score[0] >= 9 else WHITE)

            print("\n  " + paint("================ SHOWDOWN ================", BOLD, CYAN))
            print(f"  Board     : {format_cards(board)}")
            print(f"  You       : {format_cards(player_hole)}  -> {p_hand_name}")
            print(f"  {enemy.name:<10}: {format_cards(opp_hole)}  -> {e_hand_name}")

            if p_score[0] >= 9:
                state.illegal_hands_hit += 1
                print(paint(f"\n  *** ILLEGAL HAND UNLEASHED: {HAND_NAMES[p_score[0]].upper()}! ***", BOLD, MAGENTA))

            if p_score > e_score:
                winner = 0
                hh_board = board
                hh_ctx = "Showdown"
                print(paint(f"  >> YOU WIN {fmt_chips(pot, bb)}!", BOLD, GREEN))
            elif e_score > p_score:
                if "Run It Twice" in state.charms and all_in_board_snapshot is not None:
                    needed = 5 - len(all_in_board_snapshot)
                    board2 = all_in_board_snapshot + [live_deck.pop(0) for _ in range(needed)]
                    p2 = evaluate_best(player_hole + board2)
                    e2 = evaluate_best(opp_hole + board2)
                    print(paint("\n  *** RUN IT TWICE TRIGGERED! Dealing 2nd Board... ***", BOLD, YELLOW))
                    print(f"  Board #2  : {format_cards(board2)}")
                    print(f"  You       : {format_cards(player_hole)}  -> {paint(HAND_NAMES[p2[0]], BOLD, MAGENTA if p2[0] >= 9 else WHITE)}")
                    print(f"  {enemy.name:<10}: {format_cards(opp_hole)}  -> {paint(HAND_NAMES[e2[0]], BOLD, WHITE)}")
                    if p2[0] >= 9:
                        state.illegal_hands_hit += 1
                        print(paint(f"  *** ILLEGAL HAND ON BOARD #2: {HAND_NAMES[p2[0]].upper()}! ***", BOLD, MAGENTA))
                    if p2 > e2:
                        half = pot // 2
                        stacks[0] += pot - half
                        stacks[1] += half
                        pot_awarded = True
                        hh_board = board2
                        hh_ctx = "Board #2"
                        print(paint(f"  >> YOU WIN BOARD #2 — POT CHOPPED ({pot - half:,} each)!", BOLD, YELLOW))
                    elif p2 == e2:
                        q = pot // 4
                        stacks[0] += q
                        stacks[1] += pot - q
                        pot_awarded = True
                        hh_board = board2
                        hh_ctx = "Board #2"
                        print(paint(f"  >> BOARD #2 TIES — YOU SALVAGE {q:,} CHIPS!", YELLOW))
                    else:
                        winner = 1
                        print(paint(f"  >> {enemy.name.upper()} SCOOPS BOTH BOARDS ({fmt_chips(pot, bb)})!", BOLD, RED))
                else:
                    winner = 1
                    print(paint(f"  >> {enemy.name.upper()} WINS {fmt_chips(pot, bb)}!", BOLD, RED))
            else:
                half = pot // 2
                stacks[0] += pot - half
                stacks[1] += half
                pot_awarded = True
                hh_board = board
                hh_ctx = "Chopped Pot"
                print(paint(f"  >> SPLIT POT ({pot:,} chips)!", BOLD, YELLOW))
        else:
            if winner == 0:
                print(paint(f"  >> YOU WIN {fmt_chips(pot, bb)} (uncontested)!", BOLD, GREEN))
                if len(board) >= 3:
                    hh_board = board
                    hh_ctx = "Enemy Folded"
                    if evaluate_best(player_hole + board)[0] >= 9:
                        state.illegal_hands_hit += 1
            else:
                print(paint(f"  >> {enemy.name.upper()} WINS {fmt_chips(pot, bb)}!", RED))

        if not pot_awarded:
            if winner == 0:
                stacks[0] += pot
                if "72o Bounty" in state.charms and is_72o(player_hole):
                    bounty = SEVEN_DUECE_BOUNTY * bb
                    stacks[0] += bounty
                    print(paint(f"  ** 72o BOUNTY TRIGGERED! +{fmt_chips(bounty, bb)} from the bank! **", BOLD, YELLOW))
                if "House Rake" in state.charms and pot >= 6 * bb:
                    rake_bonus = round_chip(1.5 * bb, 25)
                    stacks[0] += rake_bonus
                    print(paint(f"  ** HOUSE RAKE TRIGGERED! +{fmt_chips(rake_bonus, bb)} from the bank! **", BOLD, YELLOW))
            elif winner == 1:
                stacks[1] += pot

        if hh_board is not None:
            stacks[0] += award_high_hand_bonus(state, player_hole, hh_board, bb, hh_ctx)

        state.player_stack = stacks[0]
        opp_stack = stacks[1]

        if state.player_stack == 0 and "Totem of Undying" in state.charms and not totem_used:
            totem_used = True
            rebuy = 4 * bb
            state.player_stack = rebuy
            print(paint(f"\n  *** TOTEM OF UNDYING SHATTERS! Free rebuy of {fmt_chips(rebuy, bb)}! ***", BOLD, YELLOW))

        sb_idx = 1 - sb_idx

    if state.player_stack > 0:
        print(paint(f"\n>>> VICTORY! You busted {enemy.name}. Carry-over stack: {state.player_stack:,} chips. <<<", BOLD, GREEN))
        return True
    print(paint(f"\n>>> BUSTED! {enemy.name} took your last chips. <<<", BOLD, RED))
    return False


def main() -> None:
    bar = paint("=" * 76, CYAN)
    print(bar)
    print(" " + paint("HEADS-UP POKER ROGUELIKE — FLOOR 1 ILLEGAL DECK PROTOTYPE", BOLD, YELLOW))
    print(bar)
    print(
        " Rules: "
        + paint("SB acts first", CYAN) + " | "
        + paint(f"Max {MAX_CHEATS_PER_STREET} Cheat/street", MAGENTA) + " | "
        + paint("No River locks", MAGENTA) + " | "
        + paint(f"+{BAD_BEAT_CUSHION_BB} BB min cushion", GREEN)
    )
    print(" High Hand Bonus: Full House+ pays 2–20 BB (+2 BB new record & Illegal Cheat draws)!")
    if INFINITE_RUN:
        print(
            " Mode: "
            + paint("INFINITE RUN", BOLD, YELLOW)
            + f" — loops Straightforward -> Calling Station -> LAG -> Nit ({INFINITE_FLOOR_SCALE}x/floor)."
        )
    else:
        print(" Clear 4 opponents: Straightforward -> Calling Station -> LAG -> Nit (Boss).")
    print(
        f" Card marks: {paint('*', BOLD, MAGENTA)} = Painted suit  |  "
        f"{paint('+', BOLD, CYAN)} = Forged/Cloned card  |  "
        f"Press {paint('[m]', CYAN)} Deck, {paint('[h]', YELLOW)} High Hands."
    )

    state = RunState(player_stack=3000)

    won_all = True
    battle_index = 0
    floor_num = 1
    while INFINITE_RUN or battle_index < len(ENEMIES):
        enemy = build_enemy_for_battle(battle_index)
        floor_num = (battle_index // len(ENEMIES)) + 1
        if INFINITE_RUN and battle_index > 0 and battle_index % len(ENEMIES) == 0:
            floor_bar = paint("*" * 76, YELLOW)
            print(f"\n{floor_bar}")
            print(
                " "
                + paint(
                    f"FLOOR {floor_num} REACHED! Opponents return with {INFINITE_FLOOR_SCALE ** (floor_num - 1):,}x blinds & stacks!",
                    BOLD, YELLOW,
                )
            )
            print(floor_bar)

        if not run_battle(state, enemy):
            won_all = False
            break

        state.battles_cleared += 1
        if INFINITE_RUN or battle_index < len(ENEMIES) - 1:
            next_enemy = build_enemy_for_battle(battle_index + 1)
            run_cheat_draft(state, battle_index + 1)
            run_chip_shop(state, next_enemy)
        battle_index += 1

    print("\n" + bar)
    print(" " + paint("PLAYTEST RUN SUMMARY", BOLD, CYAN))
    print(bar)
    if INFINITE_RUN:
        result_str = paint(f"BUSTED ON BATTLE {battle_index + 1} (FLOOR {floor_num})", BOLD, RED)
    else:
        result_str = paint("CLEARED FLOOR 1 (ALL 4 BATTLES)!", BOLD, GREEN) if won_all else paint("BUSTED", BOLD, RED)
    print(f" Result            : {result_str}")
    if INFINITE_RUN:
        print(f" Battles Cleared   : {paint(str(state.battles_cleared), BOLD, GREEN)}")
        print(f" Highest Floor     : {paint(str(floor_num), BOLD, YELLOW)}")
    print(f" Final Stack       : {paint(f'{state.player_stack:,} chips', BOLD, YELLOW)}")
    print(f" Chips Spent Shop  : {paint(f'{state.chips_spent_shop:,} chips', YELLOW)}")
    print(f" Hands Played      : {state.hands_played}")
    print(f" Folds Made        : {state.total_folds}")
    print(f" Cheats Played     : {paint(str(state.cheats_played), MAGENTA)}")
    print(f" Paint Mutations   : {paint(str(state.painted_count), MAGENTA)}")
    print(f" Forge/Clone Mods  : {paint(str(state.forged_count), CYAN)}")
    print(f" Cards Shredded    : {paint(str(state.shredded_count), RED)}")
    print(f" Illegal Hands Hit : {paint(str(state.illegal_hands_hit), BOLD, MAGENTA)}")
    print(f" High Hands Hit    : {paint(str(state.high_hands_hit), BOLD, YELLOW)}")
    print(f" High Hand Bonuses : {paint(f'+{state.high_hand_bonus_chips:,} chips', BOLD, GREEN)}")
    if state.best_hand_name:
        print(f" Best High Hand    : {paint(state.best_hand_name, BOLD, MAGENTA)} ({format_cards(state.best_hand_cards)})")
    print(f" Final Master Deck : {len(state.master_deck)} cards")
    print(f" Final Cheat Deck  : {len(state.cheat_deck)} cards")
    charms_str = ", ".join(paint(c, YELLOW) for c in sorted(state.charms)) if state.charms else "None"
    print(f" Charms            : {charms_str}")
    print(bar)


if __name__ == "__main__":
    main()