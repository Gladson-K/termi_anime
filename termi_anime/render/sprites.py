"""Compact, recognizable colored pixel-art pets for termi-anime.

Each sprite is a grid of terminal cells (one char per cell) using palette keys:
  . transparent   b body        d shade        h highlight/muzzle
  e eye           n nose/horn   m mane/ear/tail f foot/hoof/flipper
  w wing/whisker  t tongue      s sparkle      ! alert

Drawn with █/▀/▄ and 24-bit RGB colors so eyes, horns, ears and whiskers
are crisp full cells instead of half-pixel smudges.
"""
from __future__ import annotations

PALETTES: dict[str, dict[str, tuple[int, int, int]]] = {
    "unicorn": {
        "b": (252, 246, 255),  # pearl white body
        "d": (196, 172, 224),  # lavender shade
        "h": (255, 255, 255),  # muzzle highlight
        "e": (38, 26, 58),     # dark eye
        "n": (255, 208, 48),   # golden horn
        "m": (238, 108, 196),  # pink mane & tail
        "f": (138, 90, 205),   # purple hooves
        "w": (155, 232, 255),  # wings
        "s": (255, 245, 140),
        "!": (255, 90, 90),
    },
    "cat": {
        "b": (255, 174, 72),   # orange tabby
        "d": (200, 100, 26),   # shade
        "h": (255, 236, 200),  # muzzle
        "e": (30, 32, 42),     # eyes
        "n": (244, 130, 170),  # pink nose
        "m": (168, 68, 16),    # ears / stripes / tail
        "f": (255, 248, 230),  # paws
        "w": (255, 244, 220),  # whiskers
        "s": (255, 245, 140),
        "!": (255, 90, 90),
    },
    "dog": {
        "b": (255, 212, 96),   # golden fur
        "d": (205, 140, 42),
        "h": (255, 246, 218),
        "e": (38, 26, 20),     # eyes
        "n": (34, 28, 26),     # black nose
        "m": (126, 78, 44),    # floppy ears
        "f": (255, 245, 220),
        "w": (225, 62, 62),    # red collar
        "t": (255, 112, 130),  # tongue
        "s": (255, 245, 140),
        "!": (255, 90, 90),
    },
    "seal": {
        "b": (146, 176, 194),  # grey-blue coat
        "d": (82, 112, 130),
        "h": (220, 236, 245),  # belly
        "e": (26, 38, 50),     # big eyes
        "n": (38, 48, 58),
        "m": (100, 134, 152),
        "f": (88, 120, 140),   # flippers
        "w": (80, 200, 245),   # water / whiskers
        "s": (190, 240, 255),
        "!": (255, 90, 90),
    },
}


def _g(*rows: str) -> list[str]:
    w = max(len(r) for r in rows)
    return [r.ljust(w, ".") for r in rows]


def _edit(grid: list[str], changes: dict[int, str]) -> list[str]:
    out = list(grid)
    for i, row in changes.items():
        if 0 <= i < len(out):
            out[i] = row
    w = max(len(r) for r in out)
    return [r.ljust(w, ".") for r in out]


def _eyes(grid: list[str], row: int, char: str) -> list[str]:
    return _edit(grid, {row: grid[row].replace("e", char)})


# --- Cell-level silhouettes (features are full cells, never half-pixel smudges) ---

_UNICORN = _g(
    ".....................n",   # golden horn tip
    "..........m........nn.",   # pointed ear + horn
    ".........mmm......nn..",   # pink mane + horn
    "........mmmm....nnbbb.",   # mane + horn base + forehead
    ".......dmmmm..bbbeebb.",   # mane + head + eye
    "......dmmmmbbbbbbbbbbn",   # neck, torso, muzzle
    "......dmmbbbbbbbbbbh..",   # jaw/shading
    "......fbb..fbb..fbb...",   # legs + hooves
)

_CAT = _g(
    "..m..........m..",         # pointed ears
    ".mbm........mbm.",
    ".mbbbmmmmmmbbbm.",         # forehead + tabby stripes
    ".mbbbeebbeebbbm.",         # two big eyes
    "wmbbbbbnbbbbbbmw",         # whiskers + pink nose
    ".mbbbbhhhbbbbbm.",         # muzzle
    "..fbb.fbbb.fbb..",         # front paws
)

_DOG = _g(
    "...bbbbbbbbbb...",         # round head
    "..mmbbbbbbbbmm..",         # floppy ears attach
    ".mm.bbeebbee.mm.",         # eyes + ear gaps
    ".mm.bbbbbbbb.mm.",         # ears hang down
    ".mm.bbbnnbbb.mm.",         # black nose
    "..m.bbbttbbb.m..",         # tongue
    "..wwbbbbbbbbww..",         # red collar
)

_SEAL = _g(
    "....bbbbbbbb....",         # round head
    "...bbbeebbeebb...",        # big dark eyes
    "w..bbbbnnbbbb..w",         # nose + whiskers
    "f.bbbhhhhhhbb.f",          # flippers + belly
    "ffbbbbbbbbbbbbff",         # flippers
    ".wwwwwwwwwwwwww.",         # water
)

# Wings spread above the unicorn's back while flying
_WINGS_1 = {
    1: "..wwwwwwm.......nn.",
    2: ".wwww..www.....nn..",
    3: "..www..wwmm..nnbbb.",
}
_WINGS_2 = {
    1: "...wwwwww.m.....nn.",
    2: "..ww....ww.m...nn..",
    3: "...www..wwmm.nnbbb.",
}

SPRITES: dict[str, dict[str, list[str]]] = {
    "unicorn": {
        "idle": _UNICORN,
        "walk1": _UNICORN,
        "walk2": _edit(_UNICORN, {7: ".....fbb..fbb.fbb...."}),
        "run1": _edit(_UNICORN, {
            5: ".....dmmmmbbbbbbbbbbn",
            7: "....fbb...fbb..fbb...",
        }),
        "run2": _edit(_UNICORN, {
            5: "......dmmmmbbbbbbbbbbn",
            7: "......fbb....fbb.fbb..",
        }),
        "fly1": _edit(_UNICORN, {
            **_WINGS_1,
            4: "...wwwdmmmm..bbbeebb.",
            7: ".....fbb...fbb..fbb...",
        }),
        "fly2": _edit(_UNICORN, {
            **_WINGS_2,
            4: "....wwdmmmm..bbbeebb.",
            7: "......fbb..fbb...fbb..",
        }),
        "happy": _edit(_eyes(_UNICORN, 4, "^"), {0: ".s...................n"}),
        "error": _edit(_eyes(_UNICORN, 4, "x"), {0: ".!...................n"}),
        "sleep": _edit(_eyes(_UNICORN, 4, "-"), {0: "z....................n"}),
    },
    "cat": {
        "idle": _CAT,
        "walk1": _CAT,
        "walk2": _edit(_CAT, {6: "..fbb..fbbb.fbb...."}),
        "run1": _edit(_CAT, {6: ".fbb...fbbb.fbb...."}),
        "run2": _edit(_CAT, {6: "..fbb..fbbb.fbb...."}),
        "leap": _edit(_CAT, {
            5: ".mbbbbhhhbbbbbm..s.",
            6: "..ff...ffff..ff....",
        }),
        "happy": _edit(_eyes(_CAT, 3, "^"), {0: ".s...........s...."}),
        "error": _edit(_eyes(_CAT, 3, "x"), {0: ".!...........!...."}),
        "sleep": _edit(_eyes(_CAT, 3, "-"), {0: "..m..........m..z."}),
    },
    "dog": {
        "idle": _DOG,
        "walk1": _DOG,
        "walk2": _edit(_DOG, {6: "...ff..ff........."}),
        "run1": _edit(_DOG, {5: "..m.bbbttbbb.m..s."}),
        "run2": _edit(_DOG, {5: ".s.m.bbbttbbb.m..."}),
        "jump": _edit(_DOG, {
            5: "..m.bbbttbbb.m..s.",
            6: "....ff..ff........",
        }),
        "happy": _edit(_eyes(_DOG, 2, "^"), {0: "...bbbbbbbbbb...s."}),
        "error": _edit(_eyes(_DOG, 2, "x"), {0: "..!bbbbbbbbbb..!.."}),
        "sleep": _edit(_eyes(_DOG, 2, "-"), {0: "...bbbbbbbbbb...z."}),
    },
    "seal": {
        "idle": _SEAL,
        "walk1": _SEAL,
        "walk2": _edit(_SEAL, {4: "ffbbbbbbbbbbbbff.s"}),
        "run1": _edit(_SEAL, {4: "wwbbbbbbbbbbbbff.s"}),
        "run2": _edit(_SEAL, {4: "ffbbbbbbbbbbbbww.s"}),
        "fast": _edit(_SEAL, {
            0: "w...bbbbbbbb....s",
            1: "ww..bbbeebbeebb..",
            4: "wwbbbbbbbbbbbbww.",
        }),
        "happy": _edit(_eyes(_SEAL, 1, "^"), {0: "..s.bbbbbbbb..s.."}),
        "error": _edit(_eyes(_SEAL, 1, "x"), {0: "..!.bbbbbbbb..!.."}),
        "sleep": _edit(_eyes(_SEAL, 1, "-"), {0: "....bbbbbbbb....z"}),
    },
}


def _rgb(c: tuple[int, int, int]) -> str:
    return f"\033[38;2;{c[0]};{c[1]};{c[2]}m"


def sprite_lines(species: str, pose: str, color: bool = True, rows: list[str] | None = None) -> list[str]:
    """Render each grid row as one terminal line of colored blocks."""
    poses = SPRITES.get(species, SPRITES["cat"])
    grid = rows or (poses.get(pose) or poses.get("idle"))
    pal = PALETTES.get(species, PALETTES["cat"])
    out: list[str] = []
    for row in grid:
        line = []
        for ch in row:
            if ch == ".":
                line.append(" ")
            elif color:
                line.append(_rgb(pal.get(ch, pal["b"])) + "█")
            else:
                line.append("#")
        if color:
            line.append("\033[0m")
        out.append("".join(line))
    return out


def sprite_width(species: str) -> int:
    poses = SPRITES.get(species, SPRITES["cat"])
    return max(len(r) for r in next(iter(poses.values())))


# Compact portrait used for inline shell reactions (head/horn/ears/eyes)
INLINE_SLICE: dict[str, tuple[int, int]] = {
    "unicorn": (0, 5),  # golden horn + ear + pink mane + eye + muzzle
    "cat": (0, 5),      # ears + stripes + eyes + nose + whiskers
    "dog": (0, 5),      # head + floppy ears + eyes + nose + tongue
    "seal": (0, 4),     # round head + big eyes + nose + whiskers + flippers
}


def inline_lines(species: str, pose: str, color: bool = True) -> list[str]:
    """Compact 4-5 line portrait for inline shell reactions."""
    poses = SPRITES.get(species, SPRITES["cat"])
    grid = poses.get(pose) or poses.get("idle")
    a, b = INLINE_SLICE.get(species, (0, min(5, len(grid))))
    return sprite_lines(species, pose, color=color, rows=grid[a:b])


def inline_line(species: str, pose: str, color: bool = True) -> str:
    """First line of the compact inline portrait."""
    return inline_lines(species, pose, color=color)[0]
