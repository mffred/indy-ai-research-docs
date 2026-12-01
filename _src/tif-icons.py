"""Original 16x16 pixel icons for the TIF explorer's page tabs, in the spirit of late-90s desktop icons.

Each icon is a grid of palette letters ("." is transparent). Run this to print the inline SVGs, then paste
them into the subnav in _src/tif.html:  python3 _src/tif-icons.py
"""
PAL = {"K": "#17244f", "W": "#fffdf5", "G": "#3d9868", "B": "#a9c6f0", "R": "#c8432b", "Y": "#e2b43b", "S": "#9aa3b8", "D": "#b8891f"}

ICONS = {
    # Overview: a folded map with a pin
    "overview": [
        "......KKKK......",
        ".....KRRRRK.....",
        "....KRRWWRRK....",
        "....KRRWWRRK....",
        "....KRRRRRRK....",
        ".....KRRRRK.....",
        "......KRRK......",
        ".KKKKKKKKKKKKKK.",
        ".KGGGKBBBBKGGGK.",
        ".KGGGKBBBBKGGGK.",
        ".KGWGKBBBBKGGGK.",
        ".KGGGKBBWBKGWGK.",
        ".KGGGKBBBBKGGGK.",
        ".KGGGKBBBBKGGGK.",
        ".KKKKKKKKKKKKKK.",
        "................",
    ],
    # Money in and out: a stack of coins
    "money": [
        "................",
        "....KKKKKKKK....",
        "..KKYYYYYYYYKK..",
        ".KYYWWYYYYYYYYK.",
        ".KDYYYYYYYYYYDK.",
        ".KKDDYYYYYYDDKK.",
        ".KYKKKKKKKKKKYK.",
        ".KDYYYYYYYYYYDK.",
        ".KKDDYYYYYYDDKK.",
        ".KYKKKKKKKKKKYK.",
        ".KDYYYYYYYYYYDK.",
        ".KKDDYYYYYYDDKK.",
        ".KYKKKKKKKKKKYK.",
        "..KKDDDDDDDDKK..",
        "....KKKKKKKK....",
        "................",
    ],
    # Borrowing and debt: a bond certificate with a seal
    "debt": [
        "................",
        ".KKKKKKKKKKKKKK.",
        ".KWWWWWWWWWWWWK.",
        ".KWKKKKKKKKKKWK.",
        ".KWWWWWWWWWWWWK.",
        ".KWSSSSSSSSSSWK.",
        ".KWWWWWWWWWWWWK.",
        ".KWSSSSSSSSSSWK.",
        ".KWWWWWWWKKKWWK.",
        ".KWSSSSSKRRRKWK.",
        ".KWWWWWKRRWRRKK.",
        ".KWSSSSKRRRRRKK.",
        ".KWWWWWWKRRRKWK.",
        ".KKKKKKKKRKRKKK.",
        ".........RK.R...",
        "................",
    ],
    # Research and limits: a magnifying glass
    "research": [
        "....KKKKK.......",
        "..KKBBBBBKK.....",
        ".KBBWWBBBBBK....",
        ".KBWBBBBBBBK....",
        "KBBBBBBBBBBBK...",
        "KBBBBBBBBBBBK...",
        "KBBBBBBBBBBBK...",
        ".KBBBBBBBBBK....",
        ".KBBBBBBBBBK....",
        "..KKBBBBBKKK....",
        "....KKKKKKSSK...",
        "..........KSSK..",
        "...........KSSK.",
        "............KSSK",
        ".............KKK",
        "................",
    ],
    # Help improve this: a pencil
    "contribute": [
        ".............KK.",
        "............KRRK",
        "...........KRRRK",
        "..........KSSRK.",
        ".........KYSSK..",
        "........KYYDK...",
        ".......KYYDK....",
        "......KYYDK.....",
        ".....KYYDK......",
        "....KYYDK.......",
        "...KYYDK........",
        "..KWYDK.........",
        "..KWWK..........",
        ".KKWK...........",
        ".KKK............",
        "................",
    ],
    # District kinds, for the district "Get Info" window
    "t_housing": [
        "................",
        ".......KK.......",
        "......KRRK......",
        ".....KRRRRK.....",
        "....KRRRRRRK....",
        "...KRRRRRRRRK...",
        "..KKKKKKKKKKKK..",
        "...KWWWWWWWWK...",
        "...KWBBWWYYWK...",
        "...KWBBWWYYWK...",
        "...KWWWWWYYWK...",
        "...KWWWWWYYWK...",
        "...KKKKKKKKKK...",
        "..GGGGGGGGGGGG..",
        "................",
        "................",
    ],
    "t_project": [
        "................",
        ".....KKKKKK.....",
        ".....KSSSSK.....",
        ".....KBSBSK.....",
        ".....KSSSSK.....",
        ".....KBSBSK.....",
        "..KKKKSSSSKKKK..",
        "..KSSKBSBSKSSK..",
        "..KBSKSSSSKBSK..",
        "..KSSKBSBSKSSK..",
        "..KBSKSSSSKBSK..",
        "..KSSKBSYSKSSK..",
        "..KBSKSYYSKBSK..",
        "..KKKKKKKKKKKK..",
        "................",
        "................",
    ],
    "t_flood": [
        "................",
        "................",
        "................",
        "................",
        ".KKK...KKK...KKK",
        "KBBBK.KBBBK.KBBB",
        "BBBBBKBBBBBKBBBB",
        "BBBBBBBBBBBBBBBB",
        ".KKK...KKK...KKK",
        "KBBBK.KBBBK.KBBB",
        "BBBBBKBBBBBKBBBB",
        "BBBBBBBBBBBBBBBB",
        "KKKKKKKKKKKKKKKK",
        "................",
        "................",
        "................",
    ],
}


def svg(rows, size=18):
    assert len(rows) == 16 and all(len(r) == 16 for r in rows), [len(r) for r in rows]
    rects = []
    for y, row in enumerate(rows):
        x = 0
        while x < 16:
            c = row[x]
            if c == ".":
                x += 1
                continue
            w = 1
            while x + w < 16 and row[x + w] == c:
                w += 1
            rects.append(f'<rect x="{x}" y="{y}" width="{w}" height="1" fill="{PAL[c]}"/>')
            x += w
    return (f'<svg class="px" viewBox="0 0 16 16" width="{size}" height="{size}" shape-rendering="crispEdges" aria-hidden="true">'
            + "".join(rects) + "</svg>")


if __name__ == "__main__":
    for k, rows in ICONS.items():
        print(k, svg(rows))
