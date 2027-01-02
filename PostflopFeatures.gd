class_name PostflopFeatures
extends Resource


var tier: int = 0
var flush_draw: bool = false
var oesd: bool = false
var gutshot: bool = false
var two_overcards: bool = false
var ace_overcard: bool = false
var ace_high: bool = false
var missed_any_draw: bool = false
var missed_strong_draw: bool = false
var scary_river_card: bool = false


func _init(q=0, w = false, e = false, r = false, t = false, y = false, u = false, i = false, o = false, p = false):
	tier = q
	flush_draw = w
	oesd = e
	gutshot = r
	two_overcards = t
	ace_overcard = y
	ace_high = u
	missed_any_draw = i
	missed_strong_draw = o
	scary_river_card = p

func any_draw() -> bool:
	return self.flush_draw or self.oesd or self.gutshot

func strong_draw() -> bool:
	return self.flush_draw or self.oesd

func combo_draw() -> bool:
	return self.flush_draw and (self.oesd or self.gutshot)
