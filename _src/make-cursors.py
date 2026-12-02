"""Draws the retro desktop's mouse cursors (original pixel art) and writes them to assets/cursors/ as PNGs,
at 1x and 2x (for sharp high-resolution screens). Run: python3 _src/make-cursors.py   (no dependencies)

Navy outline, cream fill: readable on the light and dark desktop and on page backgrounds.
Each cursor: (rows, hotspot x, hotspot y). "N" navy, "W" cream, "." transparent.
"""
import pathlib, struct, zlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "cursors"
COLORS = {"N": (23, 36, 79, 255), "W": (253, 247, 226, 255), ".": (0, 0, 0, 0)}

CURSORS = {
    # The everyday arrow; the hotspot is its tip
    "arrow": ([
        "N...........",
        "NN..........",
        "NWN.........",
        "NWWN........",
        "NWWWN.......",
        "NWWWWN......",
        "NWWWWWN.....",
        "NWWWWWWN....",
        "NWWWWWWWN...",
        "NWWWWWWWWN..",
        "NWWWWWWWWWN.",
        "NWWWWWWNNNNN",
        "NWWWNWWN....",
        "NWWNNWWN....",
        "NWN..NWWN...",
        "NN...NWWN...",
        "N.....NWWN..",
        "......NWWN..",
        ".......NN...",
    ], 0, 0),
    # Pointing hand for links; the hotspot is the fingertip
    "hand": ([
        ".....NN.........",
        "....NWWN........",
        "....NWWN........",
        "....NWWN........",
        "....NWWNNN......",
        "....NWWNWWNNN...",
        "....NWWNWWNWWNN.",
        ".NN.NWWNWWNWWNWN",
        "NWWNNWWWWWWWWNWN",
        "NWWWNWWWWWWWWWWN",
        ".NWWWWWWWWWWWWWN",
        "..NWWWWWWWWWWWWN",
        "..NWWWWWWWWWWWN.",
        "...NWWWWWWWWWWN.",
        "....NWWWWWWWWN..",
        "....NWWWWWWWWN..",
        "....NNNNNNNNNN..",
    ], 5, 0),
    # I-beam for typing in text boxes; the hotspot is its middle
    "text": ([
        "WWWW.WWWW",
        "WNNNWNNNW",
        "WWWWNWWWW",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "...WNW...",
        "WWWWNWWWW",
        "WNNNWNNNW",
        "WWWW.WWWW",
    ], 4, 8),
}


def png(rows, scale):
    w, h = len(rows[0]) * scale, len(rows) * scale
    raw = b""
    for r in rows:
        line = b"".join(bytes(COLORS[c]) * scale for c in r)
        raw += (b"\x00" + line) * scale
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def values(name, fallback):
    """CSS cursor values, best last: a 1x image, then 1x/2x image sets for sharp screens, each with a system fallback."""
    rows, x, y = CURSORS[name]
    one, two = f"/assets/cursors/{name}.png", f"/assets/cursors/{name}@2x.png"
    return [f"url({one}) {x} {y},{fallback}",
            f"-webkit-image-set(url({one}) 1x,url({two}) 2x) {x} {y},{fallback}",
            f"image-set(url({one}) 1x,url({two}) 2x) {x} {y},{fallback}"]


def rule(selector, name, fallback):
    return selector + "{" + ";".join(f"cursor:{v} !important" for v in values(name, fallback)) + "}"


def stylesheet(scope):
    """Cursor rules for everything under `scope`: the arrow everywhere, a hand on links, an I-beam in text boxes.
    Turned off in forced-colors (high contrast) mode so the visitor's own cursor comes back."""
    s = lambda sel: ",".join(f"{scope} {x}".strip() for x in sel.split(","))
    return (rule(f"{scope},{scope} *", "arrow", "default")
            + rule(s("a,a *,summary"), "hand", "pointer")
            # Selectable text (the desktop's Read Me and Help windows); links inside them keep the hand
            + rule(s("textarea,input:not([type]),input[type=text],input[type=search],input[type=email],input[type=url],input[type=number],.body.text p,.body.text h2"), "text", "text")
            # The resize corner keeps the system's diagonal arrow, so it's clear what it does
            + s(".grip") + "{cursor:nwse-resize !important}"
            + "@media (forced-colors:active){" + f"{scope},{scope} *" + "{cursor:auto !important}}")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (rows, x, y) in CURSORS.items():
        assert len({len(r) for r in rows}) == 1, name
        (OUT / f"{name}.png").write_bytes(png(rows, 1))
        (OUT / f"{name}@2x.png").write_bytes(png(rows, 2))
    print("wrote", sorted(p.name for p in OUT.iterdir()))
