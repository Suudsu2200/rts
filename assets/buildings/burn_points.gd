extends RefCounted
## Written by art/soft/burn_points.py: where each building catches fire, in texture px from its anchor.

const POINTS := {
	"altar": [Vector2(-3, -27), Vector2(-65, 21), Vector2(60, 18), Vector2(-62, -67), Vector2(56, -52)],
	"ancient": [Vector2(-4, -131), Vector2(99, 1), Vector2(-108, 0), Vector2(97, -179), Vector2(-5, -24)],
	"armory": [Vector2(0, -78), Vector2(57, 5), Vector2(-61, 2), Vector2(-76, -77), Vector2(67, -111)],
	"barracks": [Vector2(-1, -69), Vector2(71, 4), Vector2(-47, 7), Vector2(68, -114), Vector2(-78, -97)],
	"bestiary": [Vector2(0, -90), Vector2(-107, 21), Vector2(102, 19), Vector2(-118, -125), Vector2(115, -93)],
	"bonespire": [Vector2(-1, -67), Vector2(-14, -12), Vector2(0, -38), Vector2(-1, -86), Vector2(-6, -74)],
	"depot": [Vector2(-2, -57), Vector2(33, -18), Vector2(-26, -14), Vector2(31, -52), Vector2(-10, -89)],
	"enchanted": [Vector2(1, -62), Vector2(-30, -156), Vector2(-82, -18), Vector2(85, -22), Vector2(45, -127)],
	"grove": [Vector2(0, -146), Vector2(-97, -3), Vector2(93, -1), Vector2(-115, -192), Vector2(71, -246)],
	"hellmaw": [Vector2(-2, -111), Vector2(-111, 13), Vector2(108, 5), Vector2(-114, -106), Vector2(109, -111)],
	"hollow": [Vector2(5, -85), Vector2(-59, -10), Vector2(41, 3), Vector2(47, -143), Vector2(-25, -141)],
	"hq": [Vector2(1, -125), Vector2(106, 9), Vector2(-100, 11), Vector2(-118, -164), Vector2(109, -179)],
	"lantern": [Vector2(-4, -51), Vector2(14, -7), Vector2(-26, -24), Vector2(-4, -80), Vector2(17, -36)],
	"moonwell": [Vector2(-2, -107), Vector2(-71, -2), Vector2(61, 0), Vector2(-6, -34), Vector2(63, -124)],
	"nest": [Vector2(0, -35), Vector2(-64, 18), Vector2(56, 22), Vector2(-60, -47), Vector2(57, -39)],
	"reliquary": [Vector2(-1, -112), Vector2(-101, 10), Vector2(99, 8), Vector2(102, -102), Vector2(-103, -114)],
	"thornspire": [Vector2(2, -56), Vector2(-24, -15), Vector2(-15, -91), Vector2(15, -22), Vector2(-10, -36)],
	"totem": [Vector2(0, -46), Vector2(8, -9), Vector2(1, -76), Vector2(-5, -24), Vector2(-4, -61)],
	"tower": [Vector2(-1, -88), Vector2(56, -6), Vector2(-52, -4), Vector2(-10, -154), Vector2(2, -33)],
	"vigil": [Vector2(3, -79), Vector2(-111, 18), Vector2(101, 27), Vector2(-67, -157), Vector2(-6, 28)],
	"warren": [Vector2(-2, -25), Vector2(59, 21), Vector2(-58, 18), Vector2(-59, -42), Vector2(58, -37)],
	"watchtower": [Vector2(3, -75), Vector2(-17, -24), Vector2(-22, -117), Vector2(16, -113), Vector2(22, -46)],
	"works": [Vector2(8, -78), Vector2(-105, 15), Vector2(98, 25), Vector2(-85, -126), Vector2(-6, 20)],
}
