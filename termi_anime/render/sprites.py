"""High-resolution pixel-art pets for termi-anime.

Every pet is drawn once as a grid of *pixels* (one char = one palette key,
"." = transparent), facing right. Legs, wings, moods and a dark outline are
added by code, so all poses of a pet share one canvas size.

Terminals show two pixels per character cell using the half blocks "▀" / "▄"
with separate foreground and background colors, which doubles the vertical
resolution compared with full "█" cells and keeps the pixels square.
"""
from __future__ import annotations

from functools import lru_cache

from .ansi import bg, fg

RGB = tuple[int, int, int]

CANVAS_H = 18  # pixels, so every pet is 9 terminal rows tall
POSES = (
    "idle", "walk1", "walk2", "run1", "run2", "leap", "jump",
    "fast", "fly1", "fly2", "happy", "error", "sleep",
)

# Keys shared by all pets
_COMMON: dict[str, RGB] = {
    "o": (30, 26, 44),      # outline
    "e": (24, 20, 34),      # eye
    "i": (255, 255, 255),   # eye glint
    "X": (235, 50, 60),     # hurt eye
    "s": (255, 236, 110),   # sparkle
    "!": (255, 80, 80),     # alert
    "z": (150, 190, 255),   # sleep
}

PALETTES: dict[str, dict[str, RGB]] = {
    "cat": {
        "b": (255, 168, 66), "d": (214, 118, 34), "h": (255, 238, 208),
        "m": (184, 84, 22), "p": (255, 150, 170), "n": (232, 90, 120),
        "f": (255, 246, 228),
    },
    "dog": {
        "b": (242, 190, 104), "d": (200, 142, 62), "h": (255, 244, 220),
        "m": (132, 82, 46), "n": (44, 34, 34), "t": (255, 112, 130),
        "r": (222, 48, 58), "y": (255, 214, 70), "f": (255, 244, 220),
    },
    "unicorn": {
        "b": (250, 244, 255), "d": (204, 186, 230), "h": (255, 218, 232),
        "m": (240, 104, 190), "M": (150, 108, 240), "n": (255, 206, 56),
        "N": (222, 150, 30), "p": (206, 130, 170), "f": (136, 92, 206),
        "w": (150, 226, 255), "W": (216, 246, 255),
    },
    "seal": {
        "b": (136, 168, 192), "d": (92, 122, 148), "h": (222, 236, 244),
        "n": (40, 46, 60), "f": (100, 132, 158), "w": (96, 206, 248),
    },
    "parrot": {
        "r": (232, 50, 54), "d": (178, 28, 44), "h": (255, 250, 240),
        "k": (56, 52, 62), "K": (240, 226, 200), "y": (255, 208, 50),
        "g": (56, 180, 90), "u": (44, 112, 226), "U": (28, 72, 170),
        "f": (120, 112, 120), "w": (44, 112, 226), "W": (255, 208, 50),
    },
    "pigeon": {
        "b": (164, 176, 194), "d": (120, 132, 154), "g": (96, 112, 140),
        "v": (66, 170, 140), "V": (156, 92, 178), "h": (214, 222, 232),
        "k": (76, 74, 88), "c": (244, 244, 244), "O": (255, 140, 50),
        "K": (66, 72, 92), "f": (236, 92, 92), "w": (140, 152, 174),
        "W": (206, 214, 226),
    },
    "ant": {
        "b": (196, 72, 40), "d": (142, 42, 26), "h": (246, 142, 92),
        "a": (224, 116, 70), "k": (92, 30, 24), "f": (170, 62, 36), "X": (255, 236, 110),
    },
    "rabbit": {
        "b": (222, 206, 192), "d": (180, 158, 144), "h": (255, 250, 244),
        "p": (255, 164, 184), "n": (238, 104, 136), "f": (255, 250, 244),
    },
}
for _p in PALETTES.values():
    for _k, _v in _COMMON.items():
        _p.setdefault(_k, _v)

_BODY: dict[str, list[str]] = {
    "cat": [
        "..............b.......b.",
        ".mm...........bb.....bb.",
        "bb............bpb...bpb.",
        "mm............bpbbmbbpb.",
        "bb............bbbmbmbbb.",
        "mm...........bbbbbbbbbbb",
        ".bb..........bbiebbbiebb",
        ".mmbbmbbmbbmbbbeebbbeebb",
        "..bbbmbbmbbmbbphhhnhhhpb",
        "..bbbmbbmbbmbbbhhnhnhhb.",
        "..bbbbbbbbbbbbbbhhhhhb..",
        "..bbbbbbbbbbbbbbbbbb....",
        "..dbbhhhhhhhbbbbbb......",
    ],
    "dog": [
        "..............bbbbbbb...",
        ".............bbbbbbbbb..",
        "b...........mmbbbhbbbmm.",
        "bb..........mmbiehiebmm.",
        ".bb.........mmbeeheebmm.",
        ".bb.........mmbbhhhbbmm.",
        "..bb........mmbhnnnhbmm.",
        "..bbbbbbbbbb.mbhhnhhbm..",
        "..bbbbbbbbbbbbbhttthb...",
        "..bbbbbbbbbbbrrrtttrr...",
        "..bbbbbbbbbbbbrryrrr....",
        "..bbbbbbbbbbbbhhhbb.....",
        "..dbbhhhhhhhbbhhhb......",
    ],
    "unicorn": [
        ".....................n..",
        "....................nN..",
        "............m.b....nn...",
        "..........mmmmbb..nN....",
        ".........mMmmbbbbbbb....",
        "........mmMmbbbbiebbb...",
        ".mm....mmmMmbbbbeebbbbb.",
        "mMm....mMmmbbbbbbbbbbhhh",
        "mmMbbbbmMmbbbbbbhbbbhhph",
        "Mmmbbbbbmmbbbbbbbbbbhhh.",
        "mMmbbbbbbbbbbbbb........",
        "Mm.bbbbbbbbbbbb.........",
        "m..dbbbbbbbbbbd.........",
    ],
    "seal": [
        "................bbbbb...",
        "...............bbbbbbb..",
        "..............bbbbiebbb.",
        "..............bbbbeebbnn",
        "..............bbbbbbhhnn",
        ".............bbbbbbhhhh.",
        "............bbbbbbbhhh..",
        "f..........bbbbbbbhhhh..",
        "ff.......bbbbbbbbbhhhh..",
        "fff...bbbbbdbbbbbbhhhh..",
        ".fffbbbbbdbbbbbbbbhhh...",
        "ff.bbbbbbbbbbbbffbhhh...",
        "f...bbbbbbbbbbfffhhh....",
        ".....dhhhhhhhfffhh......",
        "............ffff........",
    ],
    "parrot": [
        "..............rrrrr.....",
        ".............rrrrrrr....",
        "............rrrhhhhkkk..",
        "............rrhhiehkkkk.",
        "............rrhheehKkkk.",
        "............rrrhhhhKK.k.",
        "...........rrrrrrrrkk...",
        "..........rrrrrrrrrr....",
        ".........yyyrrrrrrrr....",
        "........gyyyyrrrrrrr....",
        ".......uggyyyrrrrrrr....",
        "......uuuggyyrrrrrr.....",
        ".....uUuuuggrrrrrr......",
        "...ddrUUuuurrrrrd.......",
        ".ddrr..UUddrrrd.........",
        "rrr.....................",
    ],
    "pigeon": [
        "...............ggggg....",
        "..............ggggggg...",
        "..............gggOiegc..",
        "..............gggOeegkkk",
        "..............gggggggk..",
        "..............vVvVvg....",
        ".............vvVvVvV....",
        ".....bbbbbbbbvVvVvVv....",
        "...bbbbbbbbbbbbVvVbb....",
        "..bbbKKbbbbKbbbbbbbb....",
        "ddbbbbKKbbbKKbbbbbb.....",
        "dddbbbbKKbbbKbbhhh......",
        ".Kdd.bbbbbbbbbhhh.......",
        ".......bbbbbhhh.........",
    ],
    "ant": [
        ".................a...a..",
        "................a...a...",
        "................a...a...",
        ".................a.a....",
        "...............bbbbbb...",
        "..............bbhhbbbb..",
        "..bbbbb.......biebbieb..",
        ".bhhbbbb.....bbeebbeebb.",
        "bhhbbbbbb.bbbbbbbbbbbbb.",
        "bhbbbdbbbbbhhbbbbbkkbb..",
        "bbbbbdbbbbbbbbb.bbbbb...",
        "bbbbdbbb.bbdbb...k.k....",
        ".bbdbbb...ddb...........",
        "..ddd...................",
    ],
    "rabbit": [
        "...........bb....bb.....",
        "...........bpb..bpb.....",
        "...........bpb..bpb.....",
        "...........bpb..bpb.....",
        "............bpbbpb......",
        "............bbbbbbb.....",
        "...........bbbbbbbbb....",
        "...........biebbbieb....",
        "...bbbbb...beebbbeeb....",
        "..bbbbbbbb.phhhnhhhp....",
        ".bbbbbbbbbbbhhnhnhh.....",
        ".bbbdbbbbbbbbhhhhb......",
        "hhbdbbbbbbbbhhhhb.......",
        "hhbdbbbbbbbbhhhh........",
        "hhbbddbbbbbbhhhb........",
    ],
}

# (x, is_far_leg) for each leg, leg width, foot length, leg height
_LEGS: dict[str, tuple[list[tuple[int, bool]], int, int, int, str]] = {
    "cat": ([(3, False), (6, True), (12, True), (15, False)], 2, 3, 3, "b"),
    "dog": ([(3, False), (6, True), (12, True), (15, False)], 2, 3, 3, "b"),
    "unicorn": ([(4, False), (7, True), (10, True), (13, False)], 2, 2, 3, "b"),
    "parrot": ([(12, False), (15, True)], 1, 2, 1, "f"),
    "pigeon": ([(9, True), (12, False)], 1, 3, 2, "f"),
    "ant": ([(5, True), (8, False), (12, True), (15, False)], 1, 1, 4, "a"),
    "rabbit": ([(4, False), (13, True)], 3, 4, 1, "b"),
}

_WING_UP = [
    "wW.......",
    "wwW......",
    ".wwWW....",
    ".wwwWW...",
    "..wwwWW..",
    "...wwwWW.",
    "....wwWW.",
]
_WING_DOWN = [
    "....wwWW.",
    "...wwwWW.",
    "..wwwWW..",
    ".wwwWW...",
    "wwwW.....",
    "ww.......",
]
# (x, y) of the wing's top-left corner for fly1 (up) and fly2 (down)
_WINGS: dict[str, tuple[tuple[int, int], tuple[int, int]]] = {
    "unicorn": ((1, 2), (1, 8)),
    "parrot": ((3, 2), (3, 8)),
    "pigeon": ((3, 1), (3, 8)),
}


def _put(px: list[list[str]], x: int, y: int, ch: str) -> None:
    if 0 <= y < len(px) and 0 <= x < len(px[0]):
        px[y][x] = ch


def _draw_legs(px: list[list[str]], species: str, pose: str, bottom: int) -> None:
    spec = _LEGS.get(species)
    if not spec:
        return
    legs, width, foot, height, key = spec
    for i, (x, far) in enumerate(sorted(legs, key=lambda leg: not leg[1])):
        front = x >= sum(leg[0] for leg in legs) / len(legs)
        swing = 1 if i % 2 else -1
        skew, lift = 0, 0
        if pose == "walk1":
            skew = swing
        elif pose == "walk2":
            skew = -swing
            lift = 1 if (i % 2 and height > 1) else 0
        elif pose == "run1" or pose in ("leap", "jump"):
            skew = 3 if front else -3       # stretched out
            lift = 1 if height > 1 else 0
        elif pose == "run2":
            skew = -2 if front else 2       # gathered under the body
        elif pose.startswith("fly"):
            skew, lift = -2, min(1, height - 1)
        if species == "ant":
            skew = skew // 2 + (2 if front else -2)  # legs always splay outwards
        rows = height - lift
        for r in range(rows):
            dx = round(skew * (r + 1) / max(1, rows))
            is_foot = r == rows - 1
            ch = "f" if is_foot and key != "a" else ("d" if far and key == "b" else key)
            for c in range(foot if is_foot else width):
                _put(px, x + 1 + dx + c, bottom + r, ch)


def _stamp(px: list[list[str]], art: list[str], x: int, y: int) -> None:
    for r, row in enumerate(art):
        for c, ch in enumerate(row):
            if ch != ".":
                _put(px, x + 1 + c, y + 1 + r, ch)


def _face(px: list[list[str]], pose: str) -> None:
    """Close eyes (sleep/happy) or cross them out (error)."""
    if pose not in ("happy", "error", "sleep"):
        return
    glints = [(x, y) for y, row in enumerate(px) for x, ch in enumerate(row) if ch == "i"]
    for x, y in glints:
        skin = px[y - 1][x]
        if pose == "happy":      # ‿ upside down: both top pixels
            px[y][x] = px[y][x + 1] = "e"
            px[y + 1][x] = px[y + 1][x + 1] = skin
        elif pose == "sleep":    # — bottom pixels only
            px[y][x] = px[y][x + 1] = skin
        else:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                px[y + dy][x + dx] = "X"


def _outline(px: list[list[str]]) -> list[list[str]]:
    out = [row[:] for row in px]
    h, w = len(px), len(px[0])
    for y in range(h):
        for x in range(w):
            if px[y][x] != ".":
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                # antennae stay thin; decorations are added after the outline
                if 0 <= nx < w and 0 <= ny < h and px[ny][nx] not in ".a":
                    out[y][x] = "o"
                    break
    return out


_MARKS = {
    "happy": [(".s.", "sss", ".s.")],
    "error": [("!", "!", ".", "!")],
    "sleep": [("zzzz", "..z.", ".z..", "zzzz")],
}


def _build(species: str, pose: str) -> list[str]:
    body = _BODY[species]
    width = 28  # 24 art pixels + 1px outline margin + room for stretched legs
    px = [["."] * width for _ in range(CANVAS_H)]
    leg_h = _LEGS[species][3] if species in _LEGS else 0
    top = CANVAS_H - 1 - leg_h - len(body)
    bob = 1 if pose == "run2" and top > 1 and species != "ant" else 0
    if pose in ("leap", "jump") and top > 1:
        bob = 1
    y0 = max(1, top - bob)
    _draw_legs(px, species, pose, y0 + len(body))
    for r, row in enumerate(body):
        for c, ch in enumerate(row):
            if ch != ".":
                _put(px, c + 1, y0 + r, ch)
    if species == "seal":
        if pose in ("walk2", "run2"):          # tail flips up, body dips
            for x in range(1, 5):
                col = [px[y][x] for y in range(CANVAS_H)]
                for y in range(CANVAS_H):
                    px[y][x] = col[y + 1] if y + 1 < CANVAS_H else "."
        if pose in ("run1", "run2", "fast"):   # water spray
            shift = {"run1": 0, "run2": 2, "fast": 1}[pose]
            for x in range(0, width, 3):
                _put(px, x + shift, CANVAS_H - 1, "w")
            if pose == "fast":
                for x, y in ((0, 6), (1, 5), (3, 7), (5, 6), (2, 15), (6, 16)):
                    _put(px, x, y, "w")
    if pose.startswith("fly") and species in _WINGS:
        up, down = _WINGS[species]
        x, y = up if pose == "fly1" else down
        _stamp(px, _WING_UP if pose == "fly1" else _WING_DOWN, x, y)
    _face(px, pose)
    px = _outline(px)
    for mark in _MARKS.get(pose, []):
        for r, row in enumerate(mark):
            for c, ch in enumerate(row):
                if ch != ".":
                    _put(px, 5 + c, 1 + r, ch)
    return ["".join(row) for row in px]


SPRITES: dict[str, dict[str, list[str]]] = {
    species: {pose: _build(species, pose) for pose in POSES} for species in _BODY
}


def pixels(species: str, pose: str, flip: bool = False) -> list[str]:
    """Pixel rows for a pose; ``flip`` mirrors the pet so it faces left."""
    poses = SPRITES.get(species, SPRITES["cat"])
    grid = poses.get(pose) or poses["idle"]
    return [row[::-1] for row in grid] if flip else grid


def palette(species: str) -> dict[str, RGB]:
    return PALETTES.get(species, PALETTES["cat"])


def half_block(top: RGB | None, bottom: RGB | None) -> tuple[str, RGB | None, RGB | None]:
    """(char, foreground, background) that shows two stacked pixels."""
    if top is None and bottom is None:
        return " ", None, None
    if bottom is None:
        return "▀", top, None
    if top is None:
        return "▄", bottom, None
    if top == bottom:
        return "█", top, None
    return "▀", top, bottom


@lru_cache(maxsize=512)
def _render(species: str, pose: str, color: bool, flip: bool, depth: str) -> tuple[str, ...]:
    grid = pixels(species, pose, flip)
    pal = palette(species)
    out = []
    for y in range(0, len(grid), 2):
        cells = []
        last: tuple = (None, None)
        for t, b in zip(grid[y], grid[y + 1]):
            if not color:
                # monochrome: outline and eyes become gaps so features stay readable
                top, bottom = t not in ".oeiX", b not in ".oeiX"
                cells.append("█" if top and bottom else "▀" if top else "▄" if bottom else " ")
                continue
            ch, f, k = half_block(pal[t] if t != "." else None, pal[b] if b != "." else None)
            if (f, k) != last:
                cells.append("\033[0m" + (fg(f, depth) if f else "") + (bg(k, depth) if k else ""))
                last = (f, k)
            cells.append(ch)
        if color:
            cells.append("\033[0m")
        out.append("".join(cells))
    return tuple(out)


def sprite_lines(species: str, pose: str, color: bool = True, flip: bool = False) -> list[str]:
    """Render a pose as terminal lines (two pixel rows per line)."""
    from .ansi import color_depth

    return list(_render(species, pose, color, flip, color_depth()))


def sprite_width(species: str) -> int:
    return len(SPRITES.get(species, SPRITES["cat"])["idle"][0])
