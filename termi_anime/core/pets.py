from __future__ import annotations

from dataclasses import dataclass, field

MOODS = ("idle", "running", "happy", "error", "sleep")


@dataclass(frozen=True)
class PetDef:
    name: str
    label: str
    emoji: str
    color: str  # ANSI color name key
    personality: str
    frames: dict[str, list[str]]
    catchphrases: dict[str, list[str]]
    compact: list[str] = field(default_factory=lambda: ["(o.o)", "(^.^)"])


def _f(*lines: str) -> list[str]:
    return list(lines)


PETS: dict[str, PetDef] = {
    "cat": PetDef(
        name="cat",
        label="Cat",
        emoji="🐱",
        color="magenta",
        personality="curious and elegant",
        frames={
            "idle": _f(
                "  /\\_/\\  ",
                " ( o.o ) ",
                "  > ^ <  ",
                " /|   |\\ ",
                "(_|   |_)"
            ),
            "walk1": _f(
                "  /\\_/\\  ",
                " ( o.o ) ",
                "  > ^ <  ",
                " /|   |\\ ",
                "(_|  /_) "
            ),
            "walk2": _f(
                "  /\\_/\\  ",
                " ( o.o ) ",
                "  > ^ <  ",
                " /|   |\\ ",
                " (_\\  |_)"
            ),
            "run1": _f(
                "  /\\_/\\  ",
                " ( >.> ) ",
                "  > ~ <  ",
                " /|   |\\ ",
                "(_/   \\_)"
            ),
            "run2": _f(
                "  /\\_/\\  ",
                " ( >.> )~",
                "  > ~ <  ",
                " /|   |\\ ",
                " ( \\ / ) "
            ),
            "happy": _f(
                "  /\\_/\\  ",
                " ( ^.^ ) ",
                "  > w <  ",
                " /|   |\\ ",
                "(_|   |_)"
            ),
            "error": _f(
                "  /\\_/\\  ",
                " ( x.x )!",
                "  > n <  ",
                " /|   |\\ ",
                "(_|   |_)"
            ),
            "sleep": _f(
                "  /\\_/\\ z",
                " ( -.- )z",
                "  > _ < Z",
                " /|   |\\ ",
                "(_|___|_)"
            ),
        },
        compact=[
            " /\\_/\\ (o.o) >^< ",
            " /\\_/\\ (^.^) >w< ",
        ],
        catchphrases={
            "running": ["paws ready...", "hopping to it~", "chasing the command!"],
            "happy": ["purrfect!", "nailed it!", "that was smooth~"],
            "error": ["oops, missed that jump.", "hiss... bad command.", "let's try again."],
            "idle": ["stretching paws.", "watching you type.", "ready when you are."],
        },
    ),
    "dog": PetDef(
        name="dog",
        label="Dog",
        emoji="🐶",
        color="yellow",
        personality="loyal and upbeat",
        frames={
            "idle": _f(
                "  /^ ^\\  ",
                " / 0 0 \\ ",
                " V\\ Y /V ",
                "  / - \\  ",
                " /  |  \\ ",
                "(___|___)"
            ),
            "walk1": _f(
                "  /^ ^\\  ",
                " / 0 0 \\ ",
                " V\\ Y /V ",
                "  / - \\  ",
                " /  |  \\ ",
                "(__/ \\__)"
            ),
            "walk2": _f(
                "  /^ ^\\  ",
                " / 0 0 \\ ",
                " V\\ Y /V ",
                "  / - \\  ",
                " /  |  \\ ",
                "(_/   \\_)"
            ),
            "run1": _f(
                "  /^ ^\\  ",
                " / o o \\ ",
                " V\\ Y /V~",
                "  / - \\  ",
                " /  |  \\ ",
                "(_/   \\_)"
            ),
            "run2": _f(
                "  /^ ^\\  ",
                " / o o \\~",
                " V\\ Y /V ",
                "  / - \\  ",
                " /  |  \\ ",
                "(__/ \\__)"
            ),
            "happy": _f(
                "  /^ ^\\  ",
                " / ^ ^ \\ ",
                " V\\ w /V ",
                "  / - \\  ",
                " /  |  \\ ",
                "(___|___)"
            ),
            "error": _f(
                "  /^ ^\\  ",
                " / . . \\ ",
                " V\\ ~ /V ",
                "  / - \\  ",
                " /  |  \\ ",
                "(___|___)"
            ),
            "sleep": _f(
                "  /^ ^\\ z",
                " / - - \\z",
                " V\\ _ /V ",
                "  / - \\  ",
                " /____ \\ ",
                "         "
            ),
        },
        compact=[
            " /^ ^\\ (0.0) VYV ",
            " /^ ^\\ (^.^) VwV ",
        ],
        catchphrases={
            "running": ["fetching that!", "zoom zoom!", "on the trail!"],
            "happy": ["good job! *wag*", "treat time!", "we did it!"],
            "error": ["ruff... that failed.", "no worries, try again!", "I still believe in you."],
            "idle": ["tail wagging.", "ready to go!", "sitting pretty."],
        },
    ),
    "unicorn": PetDef(
        name="unicorn",
        label="Unicorn",
        emoji="🦄",
        color="cyan",
        personality="magical and cheerful",
        frames={
            "idle": _f(
                "     /| ",
                "  \\_/ | ",
                " =( o )=",
                "  /   \\ ",
                " /|   |\\",
                "(_|   |_)"
            ),
            "walk1": _f(
                "     /| ",
                "  \\_/ | ",
                " =( o )=",
                "  /   \\ ",
                " /|   |\\",
                "(_/   |_)"
            ),
            "walk2": _f(
                "     /| ",
                "  \\_/ | ",
                " =( o )=",
                "  /   \\ ",
                " /|   |\\",
                "(_|   \\_)"
            ),
            "run1": _f(
                "   * /| ",
                "  \\_/ |*",
                " =( > )=",
                " ~/   \\~",
                " /|   |\\",
                "(_/   \\_)"
            ),
            "run2": _f(
                "  *  /|*",
                "  \\_/ | ",
                " =( > )=",
                "~ /   \\ ",
                " /|   |\\",
                "( \\   / )"
            ),
            "happy": _f(
                "  *  /|*",
                "  \\_/ | ",
                " =( ^ )=",
                "  /   \\ ",
                " /|   |\\",
                "(_|   |_)"
            ),
            "error": _f(
                "  !  /| ",
                "  \\_/ | ",
                " =( x )=",
                "  /   \\ ",
                " /|   |\\",
                "(_|   |_)"
            ),
            "sleep": _f(
                "     /|z",
                "  \\_/ |z",
                " =( - )=",
                "  /___\\ ",
                " /|   |\\",
                "         "
            ),
        },
        compact=[
            "   /| =(o)= /|\\ ",
            " * /| =(^)= /|\\ ",
        ],
        catchphrases={
            "running": ["sparkle sprint!", "magic in motion~", "galloping!"],
            "happy": ["magical success!", "sparkles everywhere!", "glorious!"],
            "error": ["oops, tripped on a rainbow.", "magic hiccup!", "we can fix it."],
            "idle": ["shimmering.", "ready to sparkle.", "horn polished."],
        },
    ),
    "seal": PetDef(
        name="seal",
        label="Seal",
        emoji="🦭",
        color="blue",
        personality="chill and adorable",
        frames={
            "idle": _f(
                "   .---.   ",
                "  ( o.o )  ",
                " /(     )\\ ",
                "(  \\___/  )",
                " ^^     ^^ "
            ),
            "walk1": _f(
                "   .---.   ",
                "  ( o.o )  ",
                " /(     )\\~",
                "(  \\___/  )",
                " ^^    ^^  "
            ),
            "walk2": _f(
                "   .---.   ",
                "  ( o.o )  ",
                "~/(     )\\ ",
                "(  \\___/  )",
                "  ^^    ^^ "
            ),
            "run1": _f(
                "   .---.   ",
                "  ( o.O )~ ",
                "~/(     )\\~",
                "(  \\___/  )",
                " ~~     ~~ "
            ),
            "run2": _f(
                "   .---.  ~",
                " ~( o.O )  ",
                "~/(     )\\~",
                "(  \\___/  )",
                "  ~~   ~~  "
            ),
            "happy": _f(
                "   .---.   ",
                "  ( ^.^ )  ",
                " /(     )\\ ",
                "(  \\___/  )",
                " ^^     ^^ "
            ),
            "error": _f(
                "   .---.   ",
                "  ( ;.; )  ",
                " /(     )\\ ",
                "(  \\___/  )",
                " vv     vv "
            ),
            "sleep": _f(
                "   .---. z ",
                "  ( -.- )z ",
                " /(     )\\ ",
                "(  \\___/  )",
                " ~~     ~~ "
            ),
        },
        compact=[
            " (o.o) /(   )\\ ",
            " (^.^) /(   )\\ ",
        ],
        catchphrases={
            "running": ["sliding in!", "waddle hop!", "ar ar! going!"],
            "happy": ["seal of approval!", "splash!", "nice and smooth!"],
            "error": ["bonk... slipped.", "argh, try again!", "still cute though."],
            "idle": ["sunbathing.", "blub blub.", "comfy."],
        },
    ),
}


def _simple_frames(top: str, face: str, body: str, feet: tuple[str, str]) -> dict[str, list[str]]:
    """ASCII fallback frames (used with NO_COLOR); ``{e}`` in face is the eye."""
    def frame(eye: str, mark: str, step: int) -> list[str]:
        return [top + mark, face.replace("{e}", eye), body, feet[step]]

    return {
        "idle": frame("o", "", 0), "walk1": frame("o", "", 0), "walk2": frame("o", "", 1),
        "run1": frame(">", " ~", 0), "run2": frame(">", " ~", 1),
        "happy": frame("^", " *", 0), "error": frame("x", " !", 0), "sleep": frame("-", " z", 0),
    }


PETS.update({
    "parrot": PetDef(
        name="parrot", label="Parrot", emoji="🦜", color="red",
        personality="chatty and colorful",
        frames=_simple_frames("   ,--. ", "  ( {e} )>", " //|  | ", (" ~~\"-\"- ", " ~~-\"-\" ")),
        catchphrases={
            "running": ["squawk! on it!", "wings out!", "repeat after me: go!"],
            "happy": ["pretty command!", "cracker earned!", "squaaawk, nice!"],
            "error": ["rawk! wrong word.", "squawk... say again?", "feathers ruffled."],
            "idle": ["preening.", "who's a good shell?", "listening closely."],
        },
    ),
    "pigeon": PetDef(
        name="pigeon", label="Pigeon", emoji="🐦", color="blue",
        personality="calm city messenger",
        frames=_simple_frames("    __  ", "   ({e} )>", " \\\\_)  ", ("   ^ ^  ", "   ^^   ")),
        catchphrases={
            "running": ["coo, delivering!", "message sent!", "head bob, go!"],
            "happy": ["coo-roo, delivered!", "found a crumb!", "smooth landing!"],
            "error": ["coo... lost the letter.", "wrong rooftop.", "flap and retry."],
            "idle": ["pecking about.", "coo.", "watching the street."],
        },
    ),
    "ant": PetDef(
        name="ant", label="Ant", emoji="🐜", color="orange",
        personality="tiny and tireless",
        frames=_simple_frames("      \\/ ", "()()({e}{e})", " /|\\/|\\ ", ("/ | | \\ ", "\\ | | / ")),
        catchphrases={
            "running": ["march march!", "carrying it!", "the colony is on it!"],
            "happy": ["crumb secured!", "teamwork!", "50x my weight, easy!"],
            "error": ["dropped the crumb.", "trail lost.", "regroup, colony!"],
            "idle": ["antennae up.", "digging.", "scouting."],
        },
    ),
    "rabbit": PetDef(
        name="rabbit", label="Rabbit", emoji="🐰", color="white",
        personality="gentle and quick",
        frames=_simple_frames(" (\\(\\  ", " ( {e}.{e})", " o_(\")(\")", ("        ", "  \"  \"  ")),
        catchphrases={
            "running": ["hop hop hop!", "ears back, go!", "binky time!"],
            "happy": ["carrot time!", "happy binky!", "hopped right over it!"],
            "error": ["thump! that hurt.", "wrong burrow.", "nose twitch... retry?"],
            "idle": ["nibbling.", "nose twitching.", "ears up."],
        },
    ),
})

DEFAULT_PET = "cat"


def get_pet(name: str) -> PetDef:
    key = (name or DEFAULT_PET).lower().strip()
    return PETS.get(key, PETS[DEFAULT_PET])


def list_pets() -> list[str]:
    return list(PETS.keys())
